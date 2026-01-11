"""Knowledge Assessment Agent - LLM-based conversation analysis for student understanding.

This module provides functionality to analyze student-tutor conversations and assess
student understanding of course chapters, identifying knowledge gaps and recommending
interventions.
"""

import json
import logging
from typing import Dict, List

import frappe

from lms.lms.agents.llm_client import LLMClient

logger = logging.getLogger(__name__)

# System prompt for the assessment LLM
ASSESSMENT_SYSTEM_PROMPT = """You are an expert educational assessor specializing in analyzing student-tutor conversations to evaluate student understanding.

Your task is to:
1. Analyze the conversation carefully for evidence of understanding or confusion
2. Assess the student's mastery level based on their questions, responses, and explanations
3. Identify specific knowledge gaps or misconceptions
4. Provide actionable recommendations for improvement
5. Determine if the student needs immediate instructor intervention

Be objective, evidence-based, and provide specific examples from the conversation to support your assessment.
"""


class KnowledgeAssessmentAgent:
	"""Agent for assessing student knowledge from conversations using LLM analysis."""

	def __init__(self, model: str = "gpt-4o-mini"):
		"""
		Initialize the knowledge assessment agent.

		Args:
		        model: OpenAI model to use for assessment
		"""
		self.llm_client = LLMClient(model=model)
		self.model = model

	def assess_conversation(
		self, user: str, conversation_messages: List[dict], chapter: str
	) -> Dict:
		"""
		Analyze a conversation to determine student understanding level.

		Args:
		        user: User email/identifier
		        conversation_messages: List of message dicts with role and content
		        chapter: Course Chapter name/ID

		Returns:
		        Assessment dictionary with:
		            - understanding_level: str
		            - confidence_score: float (0-100)
		            - evidence: list[str]
		            - knowledge_gaps: list[str]
		            - recommended_actions: str
		            - intervention_priority: int (0-10)
		"""
		logger.info(f"Assessing conversation for user {user} on chapter {chapter}")

		try:
			# Get chapter details
			chapter_doc = frappe.get_doc("Course Chapter", chapter)
			chapter_title = chapter_doc.title
			learning_objectives = getattr(chapter_doc, "learning_objectives", None) or "Not specified"

			# Format conversation for analysis
			conversation_text = self._format_conversation(conversation_messages)

			# Build assessment prompt
			assessment_prompt = self._build_assessment_prompt(
				conversation_text, chapter_title, learning_objectives
			)

			# Call LLM for assessment
			logger.info("Calling LLM for assessment")
			response = self.llm_client.chat_completion(
				messages=[
					{"role": "system", "content": ASSESSMENT_SYSTEM_PROMPT},
					{"role": "user", "content": assessment_prompt},
				],
				temperature=0.3,  # Lower temperature for consistency
			)

			# Parse and validate response
			assessment = self._parse_assessment_response(response)

			# Add metadata
			assessment["conversation_sample"] = conversation_text[:1000]  # First 1000 chars
			assessment["chapter"] = chapter
			assessment["chapter_title"] = chapter_title

			logger.info(
				f"Assessment complete: {assessment['understanding_level']} (confidence: {assessment['confidence_score']}%)"
			)

			return assessment

		except Exception as e:
			logger.error(f"Error assessing conversation: {str(e)}")
			# Return a default assessment on error
			return {
				"understanding_level": "Not Measured",
				"confidence_score": 0,
				"evidence": [],
				"knowledge_gaps": [f"Assessment failed: {str(e)}"],
				"recommended_actions": "Unable to assess. Please try again or contact instructor.",
				"intervention_priority": 0,
				"error": str(e),
			}

	def _format_conversation(self, messages: List[dict]) -> str:
		"""
		Format conversation messages into a readable text format.

		Args:
		        messages: List of message dictionaries

		Returns:
		        Formatted conversation string
		"""
		formatted_lines = []
		for msg in messages:
			role = msg.get("role", "unknown").upper()
			content = msg.get("content", "")
			formatted_lines.append(f"{role}: {content}")

		return "\n\n".join(formatted_lines)

	def _build_assessment_prompt(
		self, conversation: str, chapter_title: str, learning_objectives: str
	) -> str:
		"""
		Build the assessment prompt for the LLM.

		Args:
		        conversation: Formatted conversation text
		        chapter_title: Title of the chapter
		        learning_objectives: Learning objectives for the chapter

		Returns:
		        Assessment prompt string
		"""
		return f"""Analyze this conversation between a student and AI tutor about "{chapter_title}".

Learning Objectives for this chapter:
{learning_objectives}

Conversation:
{conversation}

Based on this conversation, assess the student's understanding and provide your analysis in JSON format with the following structure:

{{
    "understanding_level": "<one of: Not Measured, Needs Intervention, Struggling, Developing, Proficient, Mastery>",
    "confidence_score": <0-100>,
    "evidence": [
        "Specific quote or observation from conversation",
        "Another piece of evidence"
    ],
    "knowledge_gaps": [
        "Concept or topic the student is missing",
        "Another gap identified"
    ],
    "recommended_actions": "Specific actionable recommendations for the student",
    "intervention_priority": <0-10>
}}

Assessment Guidelines:

**Understanding Levels:**
- **Not Measured**: Insufficient conversation to assess (very brief or off-topic)
- **Needs Intervention**: Student is severely confused or expressing frustration; immediate help needed
- **Struggling**: Student has significant misconceptions and is having trouble with basics
- **Developing**: Student understands some concepts but needs more practice and guidance
- **Proficient**: Student demonstrates solid understanding and can apply concepts correctly
- **Mastery**: Student shows deep understanding, can explain to others, handles edge cases

**Confidence Score:**
Rate your confidence in this assessment (0-100%). Consider:
- Length and depth of conversation
- Clarity of student's responses
- Number of examples/questions covered
- Consistency of understanding demonstrated

**Evidence:**
Provide 2-4 specific quotes or observations from the conversation that support your assessment.

**Knowledge Gaps:**
List specific concepts, topics, or skills that the student needs to develop.
If student is proficient/mastery, this can be empty or contain minor refinements.

**Recommended Actions:**
Provide specific, actionable next steps for the student. Examples:
- "Review the section on X and try practice problems 5-10"
- "Schedule office hours to discuss Y concept in more depth"
- "Practice explaining Z concept in your own words"

**Intervention Priority:**
Rate 0-10 how urgently the student needs instructor intervention:
- 0-2: No intervention needed, student is doing well
- 3-5: Monitor progress, may need support if continues to struggle
- 6-8: Should reach out within a week, student needs guidance
- 9-10: Urgent - student is at risk and needs immediate instructor contact

Return ONLY the JSON object, no additional text.
"""

	def _parse_assessment_response(self, response: str) -> Dict:
		"""
		Parse and validate the LLM assessment response.

		Args:
		        response: JSON string from LLM

		Returns:
		        Validated assessment dictionary
		"""
		try:
			# Try to parse as JSON
			assessment = json.loads(response)

			# Validate required fields
			required_fields = [
				"understanding_level",
				"confidence_score",
				"evidence",
				"knowledge_gaps",
				"recommended_actions",
				"intervention_priority",
			]

			for field in required_fields:
				if field not in assessment:
					logger.warning(f"Missing field in assessment: {field}")
					assessment[field] = self._get_default_value(field)

			# Validate understanding level
			valid_levels = [
				"Not Measured",
				"Needs Intervention",
				"Struggling",
				"Developing",
				"Proficient",
				"Mastery",
			]
			if assessment["understanding_level"] not in valid_levels:
				logger.warning(
					f"Invalid understanding level: {assessment['understanding_level']}, defaulting to 'Not Measured'"
				)
				assessment["understanding_level"] = "Not Measured"

			# Validate numeric ranges
			assessment["confidence_score"] = max(
				0, min(100, float(assessment.get("confidence_score", 0)))
			)
			assessment["intervention_priority"] = max(
				0, min(10, int(assessment.get("intervention_priority", 0)))
			)

			# Ensure lists are lists
			if not isinstance(assessment.get("evidence"), list):
				assessment["evidence"] = []
			if not isinstance(assessment.get("knowledge_gaps"), list):
				assessment["knowledge_gaps"] = []

			return assessment

		except json.JSONDecodeError as e:
			logger.error(f"Failed to parse assessment JSON: {str(e)}")
			logger.error(f"Raw response: {response[:500]}")

			# Return default assessment on parse failure
			return {
				"understanding_level": "Not Measured",
				"confidence_score": 0,
				"evidence": [],
				"knowledge_gaps": ["Assessment parsing failed"],
				"recommended_actions": "Unable to complete assessment. Please try again.",
				"intervention_priority": 0,
			}

	def _get_default_value(self, field: str):
		"""Get default value for a missing field."""
		defaults = {
			"understanding_level": "Not Measured",
			"confidence_score": 0,
			"evidence": [],
			"knowledge_gaps": [],
			"recommended_actions": "No recommendations available",
			"intervention_priority": 0,
		}
		return defaults.get(field)

	def update_knowledge_state(self, user: str, chapter: str, assessment: Dict):
		"""
		Update or create knowledge state record based on assessment.

		Args:
		        user: User email/identifier
		        chapter: Course Chapter name/ID
		        assessment: Assessment dictionary from assess_conversation()

		Returns:
		        Updated LMS Knowledge State document
		"""
		logger.info(f"Updating knowledge state for {user} on chapter {chapter}")

		try:
			# Import here to avoid circular dependency
			from lms.lms.doctype.lms_knowledge_state.lms_knowledge_state import (
				LMSKnowledgeState,
			)

			# Get or create knowledge state
			doc = LMSKnowledgeState.get_or_create(user, chapter)

			# Update from assessment
			doc.update_from_assessment(assessment)

			# Save
			doc.save()
			frappe.db.commit()

			logger.info(f"Knowledge state updated successfully: {doc.name}")

			return doc

		except Exception as e:
			logger.error(f"Error updating knowledge state: {str(e)}")
			frappe.log_error(f"Knowledge State Update Error: {str(e)}", "Knowledge Assessment")
			raise

	def assess_and_update(
		self, user: str, conversation_messages: List[dict], chapter: str
	) -> Dict:
		"""
		Convenience method to assess conversation and update knowledge state in one call.

		Args:
		        user: User email/identifier
		        conversation_messages: List of message dictionaries
		        chapter: Course Chapter name/ID

		Returns:
		        Dictionary with assessment and updated knowledge state
		"""
		# Perform assessment
		assessment = self.assess_conversation(user, conversation_messages, chapter)

		# Update knowledge state
		try:
			knowledge_state = self.update_knowledge_state(user, chapter, assessment)
			return {
				"success": True,
				"assessment": assessment,
				"knowledge_state": knowledge_state.as_dict(),
			}
		except Exception as e:
			return {
				"success": False,
				"assessment": assessment,
				"error": str(e),
			}


# Helper function for external use
def assess_conversation_for_chapter(
	user: str, session_id: str, chapter: str = None
) -> Dict:
	"""
	Assess a conversation session and update knowledge state.

	This is a convenience function that can be called from API or scheduled jobs.

	Args:
	        user: User email/identifier
	        session_id: LMS Chat Session ID
	        chapter: Course Chapter name/ID (optional, will be inferred if not provided)

	Returns:
	        Assessment result dictionary
	"""
	try:
		# Get conversation messages
		messages = frappe.get_all(
			"LMS Chat Message",
			filters={"session": session_id},
			fields=["role", "content", "timestamp"],
			order_by="timestamp asc",
		)

		if not messages:
			return {"success": False, "error": "No messages found in conversation"}

		# If chapter not provided, try to infer from conversation
		if not chapter:
			chapter = _infer_chapter_from_conversation(messages, user)

		if not chapter:
			return {
				"success": False,
				"error": "Could not determine chapter context. Please specify chapter.",
			}

		# Create assessor and run assessment
		assessor = KnowledgeAssessmentAgent()
		result = assessor.assess_and_update(user, messages, chapter)

		return result

	except Exception as e:
		logger.error(f"Error in assess_conversation_for_chapter: {str(e)}")
		return {"success": False, "error": str(e)}


def _infer_chapter_from_conversation(messages: List[dict], user: str) -> str:
	"""
	Attempt to infer which chapter the conversation is about.

	This can be enhanced with more sophisticated logic or LLM-based inference.

	Args:
	        messages: List of message dictionaries
	        user: User email (to check current lesson)

	Returns:
	        Chapter name/ID or None if cannot be determined
	"""
	try:
		# Strategy 1: Check user's current lesson
		enrollment = frappe.db.get_value(
			"LMS Enrollment",
			{"member": user},
			["current_lesson"],
			as_dict=True
		)

		if enrollment and enrollment.get("current_lesson"):
			lesson = frappe.get_doc("Course Lesson", enrollment["current_lesson"])
			if lesson.chapter:
				logger.info(f"Inferred chapter from current lesson: {lesson.chapter}")
				return lesson.chapter

		# Strategy 2: Use LLM to analyze conversation content (future enhancement)
		# For now, we'll return None if we can't determine from current lesson
		return None

	except Exception as e:
		logger.warning(f"Error inferring chapter: {str(e)}")
		return None
