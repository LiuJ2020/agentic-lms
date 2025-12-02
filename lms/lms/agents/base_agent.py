"""Base agent class for extensible AI agent system."""

from abc import ABC, abstractmethod
from typing import Any


class BaseAgent(ABC):
	"""Abstract base class for all LMS AI agents.

	This provides the foundation for an extensible agent system where
	different agents can provide specialized context (course content,
	student knowledge state, etc.) to enhance the chatbot responses.
	"""

	def __init__(self, name: str):
		"""Initialize the agent.

		Args:
		        name: Unique identifier for this agent
		"""
		self.name = name

	@abstractmethod
	def get_context(self, user: str, session_data: dict) -> dict:
		"""Get context information relevant to this agent.

		This method should be implemented by each agent to provide
		specialized context that can be used to enhance LLM responses.

		Args:
		        user: Email/username of the current user
		        session_data: Dictionary containing session information

		Returns:
		        Dictionary with context information
		"""
		pass

	@abstractmethod
	def process(self, message: str, context: dict) -> str:
		"""Process a message with the given context.

		Args:
		        message: User's message
		        context: Context from get_context and other agents

		Returns:
		        Processed response or empty string if no processing needed
		"""
		pass

	def format_response(self, response: str, metadata: dict = None) -> dict:
		"""Format the agent's response.

		Args:
		        response: The response text
		        metadata: Optional metadata to include

		Returns:
		        Formatted response dictionary
		"""
		return {"content": response, "metadata": metadata or {}, "agent": self.name}


class AgentRegistry:
	"""Registry for managing multiple agents."""

	def __init__(self):
		"""Initialize the agent registry."""
		self.agents = {}

	def register(self, agent: BaseAgent):
		"""Register an agent.

		Args:
		        agent: Agent instance to register
		"""
		self.agents[agent.name] = agent

	def unregister(self, name: str):
		"""Unregister an agent by name.

		Args:
		        name: Name of agent to unregister
		"""
		if name in self.agents:
			del self.agents[name]

	def get(self, name: str) -> BaseAgent:
		"""Get an agent by name.

		Args:
		        name: Name of agent to retrieve

		Returns:
		        Agent instance or None
		"""
		return self.agents.get(name)

	def has(self, name: str) -> bool:
		"""Check if an agent is registered.

		Args:
		        name: Name of agent to check

		Returns:
		        True if agent is registered
		"""
		return name in self.agents

	def get_all_contexts(self, user: str, session_data: dict) -> list:
		"""Get context from all registered agents.

		Args:
		        user: Email/username of the current user
		        session_data: Dictionary containing session information

		Returns:
		        List of context dictionaries from all agents
		"""
		contexts = []
		for agent in self.agents.values():
			try:
				context = agent.get_context(user, session_data)
				if context:
					contexts.append(context)
			except Exception as e:
				# Log error but continue with other agents
				import frappe

				frappe.log_error(f"Error getting context from agent {agent.name}: {str(e)}")
		return contexts
