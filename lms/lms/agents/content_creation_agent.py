"""Content Creation Agent - AI-powered content generation for LMS.

This module provides an intelligent agent that can understand natural language requests
and generate various types of LMS content including courses, chapters, lessons, quizzes,
and assignments using LLM-powered generation.
"""

import json
import logging
from datetime import datetime
from typing import Dict, List, Optional

import frappe

from lms.lms.agents.base_agent import BaseAgent
from lms.lms.agents.llm_client import LLMClient
from lms.lms.utils import has_course_instructor_role, has_course_moderator_role

logger = logging.getLogger(__name__)

# Keyword patterns for fast intent detection
CREATION_KEYWORDS = {
	"course": ["create course", "new course", "make a course", "build course", "generate course"],
	"chapter": ["create chapter", "new chapter", "add chapter", "make chapter", "build chapter"],
	"lesson": ["create lesson", "new lesson", "add lesson", "write lesson", "make lesson"],
	"quiz": ["create quiz", "new quiz", "make quiz", "generate quiz", "add quiz", "build quiz"],
	"assignment": [
		"create assignment",
		"new assignment",
		"make assignment",
		"generate assignment",
		"add assignment",
	],
}

# LLM Intent Classification Prompt
INTENT_CLASSIFICATION_PROMPT = """Analyze this user message and determine if they want to create LMS content.

User message: "{message}"

Previous context: {context}

Respond with JSON only (no additional text):
{{
  "is_creation_request": true/false,
  "content_type": "course"|"chapter"|"lesson"|"quiz"|"assignment"|null,
  "confidence": 0.0-1.0,
  "extracted_info": {{
    "title": "extracted title if mentioned",
    "topic": "main topic",
    "parent_context": "parent course/chapter if mentioned"
  }}
}}

Only classify as creation request if confidence >= 0.7.
Return ONLY the JSON object, no additional text.
"""

# Content Generation Prompts
COURSE_GENERATION_PROMPT = """Generate a comprehensive course structure for: "{user_request}"

Create a JSON object (return ONLY the JSON, no additional text):
{{
  "title": "Course title (max 200 chars)",
  "short_introduction": "1-2 sentence overview",
  "description": "Detailed markdown description with:\\n- Course overview (what students will learn)\\n- Target audience\\n- Prerequisites (if any)\\n- Learning outcomes (3-5 key outcomes)",
  "suggested_chapters": [
    {{"title": "Chapter 1 title", "description": "Brief chapter overview"}},
    {{"title": "Chapter 2 title", "description": "Brief chapter overview"}}
  ]
}}

Make it educational, well-structured, and engaging. Generate 4-8 chapters.
Return ONLY the JSON object.
"""

CHAPTER_GENERATION_PROMPT = """Create a course chapter for: {course_title}

User request: "{user_request}"

Generate JSON (return ONLY the JSON, no additional text):
{{
  "title": "Chapter title",
  "description": "Chapter overview (2-3 sentences)",
  "suggested_lessons": [
    {{"title": "Lesson 1 title", "description": "What this lesson covers"}},
    {{"title": "Lesson 2 title", "description": "What this lesson covers"}}
  ]
}}

Generate 3-6 lessons for this chapter.
Return ONLY the JSON object.
"""

LESSON_GENERATION_PROMPT = """Create a lesson for chapter: {chapter_title}

User request: "{user_request}"

Generate JSON (return ONLY the JSON, no additional text):
{{
  "title": "Lesson title",
  "body": "Full lesson content in markdown format with:\\n\\n## Introduction\\nBrief intro (1-2 paragraphs)\\n\\n## Main Concepts\\n- Concept 1 with explanation and examples\\n- Concept 2 with explanation and examples\\n(Include code examples if relevant)\\n\\n## Key Takeaways\\n- Bullet point summary (3-5 points)\\n\\n## Practice\\nSuggested exercises or questions for students",
  "youtube": null
}}

Make it detailed (800-1500 words), educational, with practical examples.
Return ONLY the JSON object.
"""


# Error Messages
ERROR_MESSAGES = {
	"no_permission": "You need Course Creator or Moderator role to create content.",
	"missing_field": "Required field '{field}' is missing.",
	"parent_not_found": "{parent_type} '{parent_name}' not found.",
	"duplicate": "{content_type} '{name}' already exists.",
	"invalid_type": "Invalid content type: {type}",
}


class ContentCreationAgent(BaseAgent):
	"""Agent for creating LMS content through natural language.

	Capabilities:
	- Detects content creation intent from natural language
	- Generates structured content using LLM
	- Validates permissions and creates Frappe DocTypes
	- Manages multi-step creation workflows with confirmation
	"""

	def __init__(self):
		"""Initialize the content creation agent."""
		super().__init__("content_creation_agent")
		self.llm_client = LLMClient(model="gpt-4o-mini")
		self.creation_state = {}  # Track ongoing creations per session

	def get_context(self, user: str, session_data: dict) -> dict:
		"""Provide content creation capabilities to system prompt.

		Args:
		        user: User email/identifier
		        session_data: Session information including session_id

		Returns:
		        Context dictionary with creation capabilities
		"""
		# Check if user has permission to create content
		can_create = can_create_content(user)

		context = {
			"type": "content_creation",
			"can_create_content": can_create,
			"capabilities": [
				"Create courses with chapters and lessons",
				"Generate quizzes with multiple choice questions",
				"Create assignments for students",
				"Build complete course structures",
			]
			if can_create
			else [],
		}

		# Add pending creation info if exists
		session_id = session_data.get("session_id")
		if session_id and session_id in self.creation_state:
			state = self.creation_state[session_id]
			if "pending_creation" in state:
				context["pending_creation"] = {
					"type": state["pending_creation"]["type"],
					"title": state["pending_creation"]["data"].get("title", ""),
				}

		return context

	def process(self, message: str, context: dict) -> str:
		"""Detect and handle content creation requests.

		Returns empty string if not a creation request, allowing
		the main chat agent to handle it.

		Args:
		        message: User's message
		        context: Context dictionary

		Returns:
		        Response string or empty string if not creation request
		"""
		user = context.get("user", frappe.session.user)
		session_id = context.get("session_id", "")

		# Check permission first
		if not can_create_content(user):
			# Check if this looks like a creation request
			intent = self.detect_intent(message, context)
			if intent.get("is_creation_request"):
				return ERROR_MESSAGES["no_permission"]
			return ""  # Not a creation request, let main chat handle

		# Detect intent
		intent = self.detect_intent(message, context)

		if not intent.get("is_creation_request"):
			return ""  # Not a creation request

		# Check for confirmation of pending creation
		if session_id in self.creation_state:
			pending = self.creation_state[session_id].get("pending_creation")
			if pending and not pending.get("confirmed"):
				# Check if this is a confirmation
				if self._is_confirmation(message):
					return self._handle_confirmation(session_id, user)
				elif self._is_rejection(message):
					return self._handle_rejection(session_id)
				# If ambiguous, treat as new request

		# Generate content
		try:
			content_type = intent["content_type"]
			params = {
				"user_request": message,
				"user": user,
				"context": context,
				**intent.get("extracted_info", {}),
			}

			draft = self.generate_content(content_type, params)

			# Store pending creation
			self.creation_state[session_id] = {
				"pending_creation": {
					"type": content_type,
					"data": draft,
					"timestamp": datetime.now().isoformat(),
					"confirmed": False,
				}
			}

			# Format preview
			preview = self.format_preview(content_type, draft)
			return preview

		except Exception as e:
			logger.error(f"Error in content creation process: {str(e)}")
			return f"I encountered an error while generating content: {str(e)}"

	def detect_intent(self, message: str, context: dict) -> dict:
		"""Classify if message is content creation request.

		Uses two-phase detection:
		1. Fast keyword matching
		2. LLM-based classification if keywords don't match

		Args:
		        message: User message
		        context: Context dictionary

		Returns:
		        Intent classification result
		"""
		message_lower = message.lower()

		# Phase 1: Fast keyword matching
		for content_type, keywords in CREATION_KEYWORDS.items():
			for keyword in keywords:
				if keyword in message_lower:
					logger.info(f"Intent detected via keyword: {content_type}")
					return {
						"is_creation_request": True,
						"content_type": content_type,
						"confidence": 0.9,
						"extracted_info": self._extract_basic_info(message, content_type),
					}

		# Phase 2: LLM classification for ambiguous cases
		try:
			context_str = json.dumps(
				{
					"user": context.get("user", ""),
					"course_context": context.get("course_context", {}),
					"recent_creation": self.creation_state.get(context.get("session_id", ""), {}).get(
						"recently_created", {}
					),
				},
				indent=2,
			)

			prompt = INTENT_CLASSIFICATION_PROMPT.format(message=message, context=context_str)

			response = self.llm_client.chat_completion(
				messages=[{"role": "user", "content": prompt}], temperature=0.3
			)

			# Parse JSON response
			intent = json.loads(response.strip())

			logger.info(f"LLM intent classification: {intent}")
			return intent

		except Exception as e:
			logger.error(f"Error in LLM intent classification: {str(e)}")
			return {
				"is_creation_request": False,
				"content_type": None,
				"confidence": 0.0,
				"extracted_info": {},
			}

	def generate_content(self, content_type: str, params: dict) -> dict:
		"""Generate content structure using LLM.

		Args:
		        content_type: Type of content (course, chapter, lesson, quiz, assignment)
		        params: Parameters including user_request, context, etc.

		Returns:
		        Generated content dictionary
		"""
		user_request = params.get("user_request", "")

		if content_type == "course":
			return self._generate_course(user_request)
		elif content_type == "chapter":
			return self._generate_chapter(user_request, params.get("context", {}))
		elif content_type == "lesson":
			return self._generate_lesson(user_request, params.get("context", {}))
		else:
			raise ValueError(f"Content type '{content_type}' not yet implemented")

	def validate_and_create(self, content_type: str, data: dict, user: str) -> dict:
		"""Validate permissions and create Frappe DocType.

		Args:
		        content_type: Type of content to create
		        data: Content data dictionary
		        user: User creating the content

		Returns:
		        Creation result dictionary
		"""
		# Verify permissions
		if not can_create_content(user):
			frappe.throw(ERROR_MESSAGES["no_permission"])

		if content_type == "course":
			return self._create_course(data, user)
		elif content_type == "chapter":
			return self._create_chapter(data, user)
		elif content_type == "lesson":
			return self._create_lesson(data, user)
		else:
			raise ValueError(f"Content type '{content_type}' not supported")

	def format_preview(self, content_type: str, data: dict) -> str:
		"""Format content preview for user confirmation.

		Args:
		        content_type: Type of content
		        data: Content data dictionary

		Returns:
		        Formatted preview string
		"""
		if content_type == "course":
			return self._format_course_preview(data)
		elif content_type == "chapter":
			return self._format_chapter_preview(data)
		elif content_type == "lesson":
			return self._format_lesson_preview(data)
		else:
			return f"Preview for {content_type} not yet implemented"

	# Private helper methods

	def _extract_basic_info(self, message: str, content_type: str) -> dict:
		"""Extract basic information from message using simple parsing."""
		info = {}

		# Try to extract title - look for quotes or "about X"
		if '"' in message:
			parts = message.split('"')
			if len(parts) >= 3:
				info["title"] = parts[1]
		elif " about " in message.lower():
			parts = message.lower().split(" about ")
			if len(parts) > 1:
				info["topic"] = parts[1].strip()

		return info

	def _is_confirmation(self, message: str) -> bool:
		"""Check if message is a confirmation."""
		message_lower = message.lower().strip()
		confirmations = [
			"yes",
			"y",
			"sure",
			"ok",
			"okay",
			"create it",
			"looks good",
			"go ahead",
			"proceed",
			"confirm",
		]
		return any(conf in message_lower for conf in confirmations)

	def _is_rejection(self, message: str) -> bool:
		"""Check if message is a rejection."""
		message_lower = message.lower().strip()
		rejections = ["no", "n", "cancel", "don't", "stop", "nevermind", "never mind"]
		return any(rej in message_lower for rej in rejections)

	def _handle_confirmation(self, session_id: str, user: str) -> str:
		"""Handle confirmation of pending creation."""
		if session_id not in self.creation_state:
			return "No pending creation to confirm."

		pending = self.creation_state[session_id].get("pending_creation")
		if not pending:
			return "No pending creation to confirm."

		try:
			result = self.validate_and_create(pending["type"], pending["data"], user)

			# Update state
			self.creation_state[session_id]["recently_created"] = {
				pending["type"]: result.get("name", result.get("course_name")),
				"timestamp": datetime.now().isoformat(),
			}
			del self.creation_state[session_id]["pending_creation"]

			return result.get("message", f"{pending['type'].title()} created successfully!")

		except Exception as e:
			logger.error(f"Error creating content: {str(e)}")
			return f"Error creating {pending['type']}: {str(e)}"

	def _handle_rejection(self, session_id: str) -> str:
		"""Handle rejection of pending creation."""
		if session_id in self.creation_state and "pending_creation" in self.creation_state[session_id]:
			del self.creation_state[session_id]["pending_creation"]
			return "Okay, I've cancelled that creation. What else can I help you with?"
		return "Nothing to cancel."

	# Content generation methods

	def _generate_course(self, user_request: str) -> dict:
		"""Generate course structure using LLM."""
		prompt = COURSE_GENERATION_PROMPT.format(user_request=user_request)

		response = self.llm_client.chat_completion(
			messages=[{"role": "user", "content": prompt}], temperature=0.7
		)

		# Parse JSON response
		try:
			course_data = json.loads(response.strip())
			return course_data
		except json.JSONDecodeError as e:
			logger.error(f"Failed to parse course JSON: {str(e)}")
			logger.error(f"Raw response: {response}")
			# Fallback: create basic structure
			return {
				"title": f"Course about {user_request[:50]}",
				"short_introduction": "AI-generated course",
				"description": response,  # Use raw response as description
				"suggested_chapters": [],
			}

	def _generate_chapter(self, user_request: str, context: dict) -> dict:
		"""Generate chapter structure using LLM."""
		# Try to determine course context
		course_title = "the course"
		# TODO: Extract from context or recent creations

		prompt = CHAPTER_GENERATION_PROMPT.format(
			course_title=course_title, user_request=user_request
		)

		response = self.llm_client.chat_completion(
			messages=[{"role": "user", "content": prompt}], temperature=0.7
		)

		try:
			chapter_data = json.loads(response.strip())
			return chapter_data
		except json.JSONDecodeError as e:
			logger.error(f"Failed to parse chapter JSON: {str(e)}")
			return {
				"title": f"Chapter: {user_request[:50]}",
				"description": response,
				"suggested_lessons": [],
			}

	def _generate_lesson(self, user_request: str, context: dict) -> dict:
		"""Generate lesson content using LLM."""
		chapter_title = "the chapter"
		# TODO: Extract from context or recent creations

		prompt = LESSON_GENERATION_PROMPT.format(
			chapter_title=chapter_title, user_request=user_request
		)

		response = self.llm_client.chat_completion(
			messages=[{"role": "user", "content": prompt}], temperature=0.7
		)

		try:
			lesson_data = json.loads(response.strip())
			return lesson_data
		except json.JSONDecodeError as e:
			logger.error(f"Failed to parse lesson JSON: {str(e)}")
			return {"title": f"Lesson: {user_request[:50]}", "body": response, "youtube": None}

	# Content creation methods

	def _create_course(self, data: dict, user: str) -> dict:
		"""Create LMS Course DocType."""
		doc = frappe.new_doc("LMS Course")
		doc.update(
			{
				"title": data["title"],
				"short_introduction": data.get("short_introduction", ""),
				"description": data.get("description", ""),
				"published": 0,  # Draft by default
				"owner": user,
			}
		)
		doc.insert(ignore_permissions=True)
		frappe.db.commit()

		return {
			"success": True,
			"course_name": doc.name,
			"slug": doc.name,
			"message": f"✓ Course '{data['title']}' created successfully! View at /lms/courses/{doc.name}",
		}

	def _create_chapter(self, data: dict, user: str) -> dict:
		"""Create Course Chapter DocType."""
		# TODO: Get course from context or recent creations
		# For now, this will fail without a course - needs integration work
		course = data.get("course")
		if not course:
			raise ValueError("Course must be specified to create chapter")

		doc = frappe.new_doc("Course Chapter")
		doc.update({"course": course, "title": data["title"]})
		doc.insert(ignore_permissions=True)
		frappe.db.commit()

		return {
			"success": True,
			"name": doc.name,
			"message": f"✓ Chapter '{data['title']}' created successfully!",
		}

	def _create_lesson(self, data: dict, user: str) -> dict:
		"""Create Course Lesson DocType."""
		# TODO: Get chapter from context or recent creations
		chapter = data.get("chapter")
		if not chapter:
			raise ValueError("Chapter must be specified to create lesson")

		doc = frappe.new_doc("Course Lesson")
		doc.update(
			{"chapter": chapter, "title": data["title"], "body": data.get("body", ""), "youtube": data.get("youtube")}
		)
		doc.insert(ignore_permissions=True)
		frappe.db.commit()

		return {
			"success": True,
			"name": doc.name,
			"message": f"✓ Lesson '{data['title']}' created successfully!",
		}

	# Preview formatting methods

	def _format_course_preview(self, data: dict) -> str:
		"""Format course preview for confirmation."""
		preview = "I've generated a course structure:\n\n"
		preview += f"**Title**: {data['title']}\n\n"
		preview += f"**Introduction**: {data.get('short_introduction', '')}\n\n"
		preview += f"**Description**:\n{data.get('description', '')[:300]}...\n\n"

		if data.get("suggested_chapters"):
			preview += "**Suggested Chapters**:\n"
			for i, chapter in enumerate(data["suggested_chapters"][:5], 1):
				preview += f"{i}. {chapter['title']}\n"

		preview += "\nWould you like me to create this course? Reply 'yes' to confirm, or tell me what changes you'd like."
		return preview

	def _format_chapter_preview(self, data: dict) -> str:
		"""Format chapter preview for confirmation."""
		preview = "I've generated a chapter structure:\n\n"
		preview += f"**Title**: {data['title']}\n\n"
		preview += f"**Description**: {data.get('description', '')}\n\n"

		if data.get("suggested_lessons"):
			preview += "**Suggested Lessons**:\n"
			for i, lesson in enumerate(data["suggested_lessons"][:5], 1):
				preview += f"{i}. {lesson['title']}\n"

		preview += "\nWould you like me to create this chapter? Reply 'yes' to confirm."
		return preview

	def _format_lesson_preview(self, data: dict) -> str:
		"""Format lesson preview for confirmation."""
		preview = "I've generated a lesson:\n\n"
		preview += f"**Title**: {data['title']}\n\n"
		preview += f"**Content Preview**:\n{data.get('body', '')[:400]}...\n\n"

		preview += "Would you like me to create this lesson? Reply 'yes' to confirm."
		return preview


# Permission check helper function
def can_create_content(user: str) -> bool:
	"""Check if user has permission to create content.

	Args:
	        user: User email/identifier

	Returns:
	        True if user can create content
	"""
	return (
		frappe.has_role("System Manager", user)
		or has_course_instructor_role(user)
		or has_course_moderator_role(user)
	)
