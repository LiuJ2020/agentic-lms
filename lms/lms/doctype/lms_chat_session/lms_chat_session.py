# Copyright (c) 2025, Frappe and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class LMSChatSession(Document):
	"""DocType for storing chat sessions."""

	def before_save(self):
		"""Update modified_at timestamp before saving."""
		self.modified_at = frappe.utils.now()

	def validate(self):
		"""Validate the chat session."""
		# Auto-generate title from first message if not set
		if not self.title:
			self.title = "New Chat"
