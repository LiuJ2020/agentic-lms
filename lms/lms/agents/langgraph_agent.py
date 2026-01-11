"""LangGraph-based agent implementation for LMS chatbot.

This module provides a state machine approach to chatbot conversations using LangGraph,
allowing for more sophisticated workflows with course content and student knowledge integration.
"""

import logging
from typing import Annotated, Sequence, TypedDict

import frappe
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages

from lms.lms.agents.llm_client import load_env_file

logger = frappe.logger()


# Define the state structure for the conversation
class ConversationState(TypedDict):
	"""State for the conversation workflow."""

	messages: Annotated[Sequence[BaseMessage], add_messages]
	user: str
	course_context: dict
	knowledge_context: dict
	next_action: str


class LangGraphChatAgent:
	"""Chat agent using LangGraph for workflow orchestration."""

	def __init__(self, model: str = "gpt-4o-mini"):
		"""Initialize the LangGraph chat agent.

		Args:
		        model: OpenAI model to use
		"""
		# Load environment variables
		load_env_file()

		# Get API key
		api_key = frappe.conf.get("openai_api_key")
		if not api_key:
			import os

			api_key = os.getenv("OPENAI_API_KEY")

		if not api_key:
			frappe.throw("OpenAI API key not configured")

		# Initialize LLM
		self.llm = ChatOpenAI(model=model, api_key=api_key, temperature=0.7)

		# Build the workflow graph
		self.workflow = self._build_workflow()

	def _build_workflow(self) -> StateGraph:
		"""Build the LangGraph workflow.

		Returns:
		        Compiled workflow graph
		"""
		# Create the graph
		workflow = StateGraph(ConversationState)

		# Add nodes
		workflow.add_node("gather_course_context", self._gather_course_context)
		workflow.add_node("gather_knowledge_context", self._gather_knowledge_context)
		workflow.add_node("generate_response", self._generate_response)

		# Define the flow
		workflow.set_entry_point("gather_course_context")
		workflow.add_edge("gather_course_context", "gather_knowledge_context")
		workflow.add_edge("gather_knowledge_context", "generate_response")
		workflow.add_edge("generate_response", END)

		# Compile the workflow
		return workflow.compile()

	def _gather_course_context(self, state: ConversationState) -> ConversationState:
		"""Node to gather course-related context.

		Args:
		        state: Current conversation state

		Returns:
		        Updated state with course context
		"""
		logger.info(f"LangGraph: Gathering course context for user {state['user']}")

		try:
			# Get user's enrollments
			enrollments = frappe.get_all(
				"LMS Enrollment",
				filters={"member": state["user"]},
				fields=["name", "course", "progress", "current_lesson", "member_type"],
			)

			logger.info(f"LangGraph: Found {len(enrollments)} enrollments")

			courses_data = []
			for enrollment in enrollments:
				try:
					course = frappe.get_doc("LMS Course", enrollment.course)

					# Get chapters and lessons
					chapters = frappe.get_all(
						"Course Chapter",
						filters={"course": course.name},
						fields=["name", "title", "idx"],
						order_by="idx asc",
					)

					total_lessons = 0
					for chapter in chapters:
						lessons = frappe.get_all(
							"Course Lesson", filters={"chapter": chapter.name}, fields=["name"]
						)
						total_lessons += len(lessons)

					course_info = {
						"title": course.title,
						"short_introduction": course.short_introduction,
						"progress": enrollment.progress or 0,
						"current_lesson": enrollment.current_lesson,
						"member_type": enrollment.member_type,
						"total_chapters": len(chapters),
						"total_lessons": total_lessons,
					}

					# Add current lesson details if available
					if enrollment.current_lesson:
						try:
							current_lesson = frappe.get_doc("Course Lesson", enrollment.current_lesson)
							course_info["current_lesson_title"] = current_lesson.title
							course_info["current_lesson_body"] = current_lesson.body[:500]  # First 500 chars
						except Exception as e:
							logger.warning(f"Could not fetch current lesson: {e}")

					courses_data.append(course_info)
				except Exception as e:
					logger.error(f"Error fetching course {enrollment.course}: {e}")
					continue

			course_context = {
				"enrolled_courses": courses_data,
				"total_courses": len(courses_data),
			}

			logger.info(f"LangGraph: Course context gathered - {len(courses_data)} courses")

		except Exception as e:
			logger.error(f"LangGraph: Error gathering course context: {e}")
			course_context = {"enrolled_courses": [], "total_courses": 0}

		state["course_context"] = course_context
		return state

	def _gather_knowledge_context(self, state: ConversationState) -> ConversationState:
		"""Node to gather student knowledge state context.

		Args:
		        state: Current conversation state

		Returns:
		        Updated state with knowledge context
		"""
		logger.info(f"LangGraph: Gathering knowledge context for user {state['user']}")

		try:
			# Import StudentKnowledgeAgent
			from lms.lms.agents.chat_agent import StudentKnowledgeAgent

			# Create agent and get context
			knowledge_agent = StudentKnowledgeAgent()
			session_data = {"session_id": state.get("session_id", "")}
			knowledge_context = knowledge_agent.get_context(state["user"], session_data)

			logger.info(
				f"LangGraph: Knowledge context gathered - "
				f"{knowledge_context.get('total_chapters_assessed', 0)} chapters assessed"
			)

			state["knowledge_context"] = knowledge_context

		except Exception as e:
			logger.error(f"LangGraph: Error gathering knowledge context: {e}")
			# Provide empty context on error
			state["knowledge_context"] = {
				"type": "student_knowledge",
				"total_chapters_assessed": 0,
				"has_knowledge_data": False,
				"error": str(e),
			}

		return state

	def _generate_response(self, state: ConversationState) -> ConversationState:
		"""Node to generate AI response using gathered context.

		Args:
		        state: Current conversation state

		Returns:
		        Updated state with AI response
		"""
		logger.info("LangGraph: Generating response")

		# Build system prompt with context
		system_prompt = self._build_system_prompt(state["course_context"], state["knowledge_context"])

		# Prepare messages
		messages = [SystemMessage(content=system_prompt)] + list(state["messages"])

		logger.info(f"LangGraph: Sending {len(messages)} messages to LLM")
		logger.info(
			f"LangGraph: Course context includes {state['course_context'].get('total_courses', 0)} courses"
		)

		# Generate response
		try:
			response = self.llm.invoke(messages)
			state["messages"] = add_messages(state["messages"], [response])
			logger.info("LangGraph: Response generated successfully")
		except Exception as e:
			logger.error(f"LangGraph: Error generating response: {e}")
			error_msg = AIMessage(
				content="I apologize, but I encountered an error while processing your request. Please try again."
			)
			state["messages"] = add_messages(state["messages"], [error_msg])

		return state

	def _build_system_prompt(self, course_context: dict, knowledge_context: dict) -> str:
		"""Build system prompt with context information.

		Args:
		        course_context: Course-related context
		        knowledge_context: Student knowledge context

		Returns:
		        System prompt string
		"""
		prompt = """You are an AI learning assistant for a Learning Management System (LMS).
Your role is to help students with their courses, answer questions, and provide guidance.

Be helpful, encouraging, and specific in your responses. When you have information about
the user's courses or progress, use it to provide personalized assistance.

"""

		# Add course context
		if course_context.get("total_courses", 0) > 0:
			prompt += "\n## Current Course Information:\n"
			for course in course_context["enrolled_courses"]:
				prompt += f"\n### {course['title']}\n"
				if course.get("short_introduction"):
					prompt += f"- Introduction: {course['short_introduction']}\n"
				prompt += f"- Progress: {course.get('progress', 0)}%\n"
				prompt += f"- Total Chapters: {course.get('total_chapters', 0)}\n"
				prompt += f"- Total Lessons: {course.get('total_lessons', 0)}\n"
				if course.get("current_lesson_title"):
					prompt += f"- Current Lesson: {course['current_lesson_title']}\n"
					if course.get("current_lesson_body"):
						prompt += f"- Lesson Preview: {course['current_lesson_body']}\n"

		# Add knowledge context
		if knowledge_context.get("has_knowledge_data"):
			prompt += "\n## Student Knowledge Assessment:\n"
			prompt += f"- Total Chapters Assessed: {knowledge_context.get('total_chapters_assessed', 0)}\n"
			prompt += f"- Proficient Chapters: {knowledge_context.get('proficient_chapters', 0)}\n"
			prompt += f"- Developing Chapters: {knowledge_context.get('developing_chapters', 0)}\n"
			prompt += f"- Needs Intervention: {knowledge_context.get('needs_intervention', 0)}\n"

			# Add priority areas if any
			if knowledge_context.get("priority_areas"):
				prompt += "\n### High Priority Areas (Need Attention):\n"
				for area in knowledge_context["priority_areas"][:3]:  # Top 3
					prompt += f"- **{area['chapter']}**: {area['level']} (Priority: {area['priority']}/10)\n"
					if area.get("actions"):
						prompt += f"  Recommendation: {area['actions']}\n"

			# Add recent assessments
			if knowledge_context.get("recent_assessments"):
				prompt += "\n### Recent Knowledge Assessments:\n"
				for assessment in knowledge_context["recent_assessments"][:3]:  # Top 3
					trend = assessment.get("trend", "N/A")
					prompt += f"- {assessment['chapter']}: {assessment['level']} "
					prompt += f"(Confidence: {assessment.get('confidence', 0)}%, Trend: {trend})\n"

		prompt += """

When answering questions:
1. Reference specific courses, lessons, or chapters when relevant
2. Use knowledge assessment data to provide targeted guidance
3. If student is struggling in an area, offer encouragement and specific help
4. Celebrate proficiency and suggest next challenges
5. Provide actionable guidance based on the user's current progress
6. Encourage continued learning and engagement
7. If you don't have enough information, ask clarifying questions
"""

		return prompt

	def process_message(self, user: str, message: str, conversation_history: list) -> str:
		"""Process a user message through the LangGraph workflow.

		Args:
		        user: User email
		        message: User's message
		        conversation_history: List of previous messages

		Returns:
		        AI response text
		"""
		logger.info(f"LangGraph: Processing message from {user}")

		# Convert conversation history to LangChain messages
		messages = []
		for msg in conversation_history:
			if msg["role"] == "user":
				messages.append(HumanMessage(content=msg["content"]))
			elif msg["role"] == "assistant":
				messages.append(AIMessage(content=msg["content"]))

		# Add current message
		messages.append(HumanMessage(content=message))

		# Initialize state
		initial_state = {
			"messages": messages,
			"user": user,
			"course_context": {},
			"knowledge_context": {},
			"next_action": "",
		}

		# Run workflow
		logger.info("LangGraph: Starting workflow execution")
		final_state = self.workflow.invoke(initial_state)
		logger.info("LangGraph: Workflow execution completed")

		# Extract response
		response_message = final_state["messages"][-1]
		return response_message.content


# Convenience function for backward compatibility
def create_langgraph_agent(model: str = "gpt-4o-mini") -> LangGraphChatAgent:
	"""Create a LangGraph chat agent.

	Args:
	        model: OpenAI model to use

	Returns:
	        LangGraph chat agent instance
	"""
	return LangGraphChatAgent(model=model)
