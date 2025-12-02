"""LLM client for interacting with OpenAI API."""

import os
from pathlib import Path
from typing import List, Optional

import frappe
from openai import OpenAI


def load_env_file():
	"""Load environment variables from .env file in app directory."""
	env_file = Path(__file__).parent.parent.parent.parent / ".env"
	if env_file.exists():
		with open(env_file) as f:
			for line in f:
				line = line.strip()
				if line and not line.startswith("#") and "=" in line:
					key, value = line.split("=", 1)
					# Only set if not already in environment
					if key not in os.environ:
						os.environ[key] = value


class LLMClient:
	"""Client for interacting with LLM APIs (currently OpenAI)."""

	def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini"):
		"""Initialize the LLM client.

		Args:
		        api_key: OpenAI API key (if None, reads from config)
		        model: Model to use for completions
		"""
		self.api_key = api_key or self._get_api_key()
		self.model = model
		self.client = OpenAI(api_key=self.api_key)

	def _get_api_key(self) -> str:
		"""Get API key from site config or environment.

		Returns:
		        OpenAI API key

		Raises:
		        ValueError: If API key not found
		"""
		# Try site config first
		api_key = frappe.conf.get("openai_api_key")

		# Fall back to environment variable
		if not api_key:
			# Load .env file if it exists
			load_env_file()
			api_key = os.getenv("OPENAI_API_KEY")

		if not api_key:
			frappe.throw("OpenAI API key not configured. Please set openai_api_key in site config.")

		return api_key

	def chat_completion(
		self,
		messages: List[dict],
		temperature: float = 0.7,
		max_tokens: Optional[int] = None,
		**kwargs,
	) -> str:
		"""Generate a chat completion.

		Args:
		        messages: List of message dicts with 'role' and 'content'
		        temperature: Sampling temperature (0-2)
		        max_tokens: Maximum tokens in response
		        **kwargs: Additional parameters for the API

		Returns:
		        Generated response text

		Raises:
		        Exception: If API call fails
		"""
		try:
			response = self.client.chat.completions.create(
				model=self.model,
				messages=messages,
				temperature=temperature,
				max_tokens=max_tokens,
				**kwargs,
			)
			return response.choices[0].message.content
		except Exception as e:
			frappe.log_error(f"OpenAI API error: {str(e)}", "LLM Client Error")
			raise

	def chat_completion_stream(
		self,
		messages: List[dict],
		temperature: float = 0.7,
		max_tokens: Optional[int] = None,
		**kwargs,
	):
		"""Generate a streaming chat completion.

		Args:
		        messages: List of message dicts with 'role' and 'content'
		        temperature: Sampling temperature (0-2)
		        max_tokens: Maximum tokens in response
		        **kwargs: Additional parameters for the API

		Yields:
		        Response chunks as they arrive

		Raises:
		        Exception: If API call fails
		"""
		try:
			stream = self.client.chat.completions.create(
				model=self.model,
				messages=messages,
				temperature=temperature,
				max_tokens=max_tokens,
				stream=True,
				**kwargs,
			)

			for chunk in stream:
				if chunk.choices[0].delta.content:
					yield chunk.choices[0].delta.content
		except Exception as e:
			frappe.log_error(f"OpenAI API streaming error: {str(e)}", "LLM Client Error")
			raise
