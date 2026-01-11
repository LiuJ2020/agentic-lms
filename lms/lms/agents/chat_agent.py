"""Main chat agent for conversational AI."""

import json
from typing import List, Optional

import frappe

from lms.lms.agents.base_agent import AgentRegistry, BaseAgent
from lms.lms.agents.llm_client import LLMClient


class ChatAgent(BaseAgent):
	"""Main conversational agent with extensible context system."""

	def __init__(
		self,
		name: str = "chat_agent",
		system_prompt: Optional[str] = None,
		model: str = "gpt-4o-mini",
	):
		"""Initialize the chat agent.

		Args:
		        name: Agent name
		        system_prompt: Custom system prompt (uses default if None)
		        model: LLM model to use
		"""
		super().__init__(name)
		self.llm_client = LLMClient(model=model)
		self.system_prompt = system_prompt or self._default_system_prompt()
		self.registry = AgentRegistry()

	def _default_system_prompt(self) -> str:
		"""Get the default system prompt.

		Returns:
		        Default system prompt text
		"""
		return """You are an AI learning assistant for a Learning Management System (LMS).
Your role is to help students and instructors with questions about courses, learning materials,
and educational content. Be helpful, concise, and encouraging.

You have access to the user's enrolled courses, their progress, and current lessons through the
course_content context. Use this information to provide personalized, relevant answers.

When answering questions:
- Be clear and educational
- Reference the user's specific courses when relevant
- Provide personalized guidance based on their progress
- Encourage learning and exploration
- Provide specific examples when helpful
- Ask clarifying questions if needed
- Admit when you don't know something

If the user asks about their courses, progress, or what they're learning, use the course context
provided to give accurate, specific information."""

	def get_context(self, user: str, session_data: dict) -> dict:
		"""Get context for the chat agent.

		Args:
		        user: Email/username of the current user
		        session_data: Dictionary containing session information

		Returns:
		        Context dictionary
		"""
		# Get user information
		user_doc = frappe.get_doc("User", user)

		context = {
			"user_name": user_doc.full_name,
			"user_email": user,
			"session_id": session_data.get("session_id"),
		}

		# Collect contexts from other registered agents
		additional_contexts = self.registry.get_all_contexts(user, session_data)
		if additional_contexts:
			context["additional_contexts"] = additional_contexts

		return context

	def process(self, message: str, context: dict) -> str:
		"""Process a message and generate a response.

		Args:
		        message: User's message
		        context: Context dictionary

		Returns:
		        AI-generated response
		"""
		# Build messages array for LLM
		messages = self._build_messages(message, context)

		# Get response from LLM
		try:
			response = self.llm_client.chat_completion(messages=messages, temperature=0.7)
			return response
		except Exception as e:
			frappe.log_error(f"Chat agent error: {str(e)}", "Chat Agent Error")
			return "I apologize, but I'm having trouble responding right now. Please try again later."

	def _build_messages(self, current_message: str, context: dict) -> List[dict]:
		"""Build the messages array for the LLM.

		Args:
		        current_message: The current user message
		        context: Context dictionary including conversation history

		Returns:
		        List of message dictionaries
		"""
		messages = []

		# Add system prompt with context
		system_content = self.system_prompt
		if context.get("user_name"):
			system_content += f"\n\nYou are currently helping {context['user_name']}."

		# Add additional context from other agents if available
		if context.get("additional_contexts"):
			system_content += "\n\nAdditional context:"
			for ctx in context["additional_contexts"]:
				system_content += f"\n- {json.dumps(ctx)}"

			# Debug logging - log what context is being sent
			frappe.log_error(
				f"ChatAgent: Sending {len(context['additional_contexts'])} context(s) to LLM",
				"Chat Context Debug",
			)

		messages.append({"role": "system", "content": system_content})

		# Add conversation history (last N messages)
		if context.get("conversation_history"):
			for msg in context["conversation_history"]:
				messages.append({"role": msg["role"], "content": msg["content"]})

		# Add current message
		messages.append({"role": "user", "content": current_message})

		return messages

	def register_agent(self, agent: BaseAgent):
		"""Register an additional agent for context.

		Args:
		        agent: Agent to register
		"""
		self.registry.register(agent)

	def unregister_agent(self, name: str):
		"""Unregister an agent.

		Args:
		        name: Name of agent to unregister
		"""
		self.registry.unregister(name)


class CourseContentAgent(BaseAgent):
	"""Agent for providing course content context.

	This agent retrieves information about the user's enrolled courses,
	progress, and current learning state to help provide contextual responses.
	"""

	def __init__(self):
		"""Initialize the course content agent."""
		super().__init__("course_content_agent")

	def get_context(self, user: str, session_data: dict) -> dict:
		"""Get course content context for the user.

		Args:
		        user: Email/username of the current user
		        session_data: Dictionary containing session information

		Returns:
		        Course context dictionary with enrolled courses and progress
		"""
		context = {
			"type": "course_content",
			"enrolled_courses": [],
			"total_courses": 0,
			"in_progress_count": 0,
			"completed_count": 0,
		}

		try:
			# Get all enrollments for the user
			enrollments = frappe.get_all(
				"LMS Enrollment",
				filters={"member": user},
				fields=[
					"name",
					"course",
					"progress",
					"current_lesson",
					"member_type",
				],
			)

			# Debug logging (using logger instead of log_error to avoid email triggers)
			import logging

			logger = logging.getLogger(__name__)
			logger.info(f"CourseContentAgent: Found {len(enrollments)} enrollments for user {user}")

			# Get course details for each enrollment
			courses_data = []
			for enrollment in enrollments:
				course = frappe.get_doc("LMS Course", enrollment.course)

				course_info = {
					"title": course.title,
					"name": enrollment.course,
					"progress": enrollment.progress or 0,
					"current_lesson": enrollment.current_lesson,
					"role": enrollment.member_type,
				}

				# Get current lesson details if available
				if enrollment.current_lesson:
					try:
						lesson = frappe.get_doc("Course Lesson", enrollment.current_lesson)
						course_info["current_lesson_title"] = lesson.title
					except Exception:
						pass

				# Get chapter count
				chapters = frappe.get_all(
					"Course Chapter", filters={"parent": enrollment.course}, fields=["name", "title"]
				)
				course_info["chapter_count"] = len(chapters)

				# Get total lesson count
				lessons = frappe.get_all(
					"Course Lesson", filters={"parent": enrollment.course}, fields=["name"]
				)
				course_info["lesson_count"] = len(lessons)

				courses_data.append(course_info)

				# Track progress stats
				if enrollment.progress and enrollment.progress >= 100:
					context["completed_count"] += 1
				elif enrollment.progress and enrollment.progress > 0:
					context["in_progress_count"] += 1

			context["enrolled_courses"] = courses_data
			context["total_courses"] = len(courses_data)

			# Debug logging - log final context
			import json
			import logging

			logger = logging.getLogger(__name__)
			logger.info(f"CourseContentAgent: Final context:\n{json.dumps(context, indent=2)}")

		except Exception as e:
			frappe.log_error(f"Error getting course context: {str(e)}", "CourseContentAgent Error")
			# Return empty context on error but don't fail
			pass

		return context

	def process(self, message: str, context: dict) -> str:
		"""Process course-related queries.

		Args:
		        message: User's message
		        context: Context dictionary

		Returns:
		        Empty string (context injection only)
		"""
		# This agent only provides context, doesn't process directly
		return ""


class StudentKnowledgeAgent(BaseAgent):
	"""Agent for providing student knowledge state context.

	This agent queries the LMS Knowledge State DocType to provide
	information about student understanding across chapters.
	"""

	def __init__(self):
		"""Initialize the student knowledge agent."""
		super().__init__("student_knowledge_agent")

	def get_context(self, user: str, session_data: dict) -> dict:
		"""Get student knowledge state context.

		Args:
		        user: Email/username of the current user
		        session_data: Dictionary containing session information

		Returns:
		        Knowledge state dictionary with assessment data
		"""
		import logging

		logger = logging.getLogger(__name__)

		try:
			# Get all knowledge states for this user
			knowledge_states = frappe.get_all(
				"LMS Knowledge State",
				filters={"member": user},
				fields=[
					"name",
					"course",
					"chapter",
					"chapter_title",
					"understanding_level",
					"confidence_score",
					"last_assessed",
					"recommended_actions",
					"intervention_priority",
					"improvement_trend",
					"assessment_count",
				],
				order_by="intervention_priority desc, last_assessed desc",
			)

			logger.info(f"StudentKnowledgeAgent: Found {len(knowledge_states)} knowledge states for user {user}")

			# Calculate aggregate statistics
			needs_intervention_count = len([
				k for k in knowledge_states
				if k.understanding_level in ["Needs Intervention", "Struggling"]
			])

			proficient_count = len([
				k for k in knowledge_states
				if k.understanding_level in ["Proficient", "Mastery"]
			])

			developing_count = len([
				k for k in knowledge_states
				if k.understanding_level == "Developing"
			])

			# Get high-priority areas (priority >= 7)
			priority_areas = [
				{
					"chapter": k.chapter_title,
					"level": k.understanding_level,
					"priority": k.intervention_priority,
					"actions": k.recommended_actions,
				}
				for k in knowledge_states
				if k.intervention_priority >= 7
			]

			# Get recently assessed chapters
			recent_assessments = [
				{
					"chapter": k.chapter_title,
					"level": k.understanding_level,
					"confidence": k.confidence_score,
					"trend": k.improvement_trend,
				}
				for k in knowledge_states[:5]  # Last 5 assessed
			]

			# Build comprehensive context
			context = {
				"type": "student_knowledge",
				"total_chapters_assessed": len(knowledge_states),
				"needs_intervention": needs_intervention_count,
				"proficient_chapters": proficient_count,
				"developing_chapters": developing_count,
				"priority_areas": priority_areas,
				"recent_assessments": recent_assessments,
				"has_knowledge_data": len(knowledge_states) > 0,
			}

			logger.info(
				f"StudentKnowledgeAgent: Context prepared - {proficient_count} proficient, "
				f"{needs_intervention_count} needing intervention"
			)

			return context

		except Exception as e:
			logger.error(f"StudentKnowledgeAgent: Error getting knowledge context: {str(e)}")
			# Return empty context on error but don't fail
			return {
				"type": "student_knowledge",
				"total_chapters_assessed": 0,
				"has_knowledge_data": False,
				"error": str(e),
			}

	def process(self, message: str, context: dict) -> str:
		"""Process knowledge-related queries.

		Args:
		        message: User's message
		        context: Context dictionary

		Returns:
		        Empty string (context injection only)
		"""
		# This agent only provides context, doesn't process directly
		return ""
