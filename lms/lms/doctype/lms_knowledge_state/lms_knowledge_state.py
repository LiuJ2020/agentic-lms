# Copyright (c) 2024, FOSS United and contributors
# For license information, please see license.txt

import json
from datetime import datetime

import frappe
from frappe import _
from frappe.model.document import Document


class LMSKnowledgeState(Document):
	"""DocType for tracking student knowledge state per chapter."""

	def validate(self):
		"""Validate the knowledge state record."""
		self.validate_unique_member_chapter()
		self.validate_confidence_score()
		self.validate_intervention_priority()

	def validate_unique_member_chapter(self):
		"""Ensure only one knowledge state per member-chapter combination."""
		filters = {
			"member": self.member,
			"chapter": self.chapter,
			"name": ["!=", self.name] if self.name else ["!=", ""],
		}

		if frappe.db.exists("LMS Knowledge State", filters):
			frappe.throw(
				_("{0} already has a knowledge state record for chapter {1}").format(
					self.member_name or self.member, self.chapter_title or self.chapter
				)
			)

	def validate_confidence_score(self):
		"""Ensure confidence score is between 0 and 100."""
		if self.confidence_score is not None:
			if self.confidence_score < 0 or self.confidence_score > 100:
				frappe.throw(_("Confidence score must be between 0 and 100"))

	def validate_intervention_priority(self):
		"""Ensure intervention priority is between 0 and 10."""
		if self.intervention_priority is not None:
			if self.intervention_priority < 0 or self.intervention_priority > 10:
				frappe.throw(_("Intervention priority must be between 0 and 10"))

	def before_save(self):
		"""Update last_assessed timestamp before saving."""
		self.last_assessed = frappe.utils.now()

		# Auto-fetch course from chapter if not set
		if not self.course and self.chapter:
			chapter_doc = frappe.get_doc("Course Chapter", self.chapter)
			self.course = chapter_doc.course

	def add_assessment(self, assessment_data: dict):
		"""
		Append a new assessment to the assessment_notes history.

		Args:
		        assessment_data: Dictionary containing assessment details
		                {
		                    "understanding_level": str,
		                    "confidence_score": float,
		                    "evidence": list[str],
		                    "knowledge_gaps": list[str],
		                    "recommended_actions": str,
		                    "intervention_priority": int,
		                    "timestamp": str (ISO format)
		                }
		"""
		# Parse existing assessment notes
		try:
			assessment_history = json.loads(self.assessment_notes or "[]")
		except json.JSONDecodeError:
			assessment_history = []

		# Add timestamp if not present
		if "timestamp" not in assessment_data:
			assessment_data["timestamp"] = datetime.now().isoformat()

		# Append new assessment
		assessment_history.append(assessment_data)

		# Keep only last 20 assessments to prevent unbounded growth
		if len(assessment_history) > 20:
			assessment_history = assessment_history[-20:]

		# Save back as JSON
		self.assessment_notes = json.dumps(assessment_history, indent=2)

	def calculate_trend(self):
		"""
		Analyze historical assessments to determine improvement trend.

		Sets self.improvement_trend to: "Improving", "Stable", "Declining", or "Insufficient Data"
		"""
		try:
			assessment_history = json.loads(self.assessment_notes or "[]")
		except json.JSONDecodeError:
			self.improvement_trend = "Insufficient Data"
			return

		# Need at least 3 assessments to determine trend
		if len(assessment_history) < 3:
			self.improvement_trend = "Insufficient Data"
			return

		# Map understanding levels to numeric scores
		level_scores = {
			"Not Measured": 0,
			"Needs Intervention": 1,
			"Struggling": 2,
			"Developing": 3,
			"Proficient": 4,
			"Mastery": 5,
		}

		# Get last 5 assessments
		recent_assessments = assessment_history[-5:]
		scores = [
			level_scores.get(a.get("understanding_level", "Not Measured"), 0)
			for a in recent_assessments
		]

		# Calculate simple trend
		if len(scores) >= 3:
			# Compare first half average to second half average
			mid = len(scores) // 2
			first_half_avg = sum(scores[:mid]) / mid if mid > 0 else 0
			second_half_avg = sum(scores[mid:]) / (len(scores) - mid)

			diff = second_half_avg - first_half_avg

			if diff > 0.5:
				self.improvement_trend = "Improving"
			elif diff < -0.5:
				self.improvement_trend = "Declining"
			else:
				self.improvement_trend = "Stable"
		else:
			self.improvement_trend = "Insufficient Data"

	def get_assessment_history(self) -> list:
		"""
		Get parsed assessment history.

		Returns:
		        List of assessment dictionaries
		"""
		try:
			return json.loads(self.assessment_notes or "[]")
		except json.JSONDecodeError:
			return []

	def get_latest_assessment(self) -> dict:
		"""
		Get the most recent assessment.

		Returns:
		        Dictionary with latest assessment data, or None if no assessments
		"""
		history = self.get_assessment_history()
		return history[-1] if history else None

	def update_from_assessment(self, assessment: dict):
		"""
		Update knowledge state from an assessment result.

		Args:
		        assessment: Assessment dictionary with keys:
		                - understanding_level
		                - confidence_score
		                - evidence
		                - knowledge_gaps
		                - recommended_actions
		                - intervention_priority
		"""
		# Update main fields
		self.understanding_level = assessment.get("understanding_level", "Not Measured")
		self.confidence_score = assessment.get("confidence_score", 0)
		self.recommended_actions = assessment.get("recommended_actions", "")
		self.intervention_priority = assessment.get("intervention_priority", 0)

		# Increment assessment count
		self.assessment_count = (self.assessment_count or 0) + 1

		# Add to history
		self.add_assessment(assessment)

		# Calculate improvement trend
		self.calculate_trend()

		# Store conversation samples if provided
		if "conversation_sample" in assessment:
			self.conversation_samples = assessment["conversation_sample"]

	@staticmethod
	def get_or_create(member: str, chapter: str) -> "LMSKnowledgeState":
		"""
		Get existing knowledge state or create a new one.

		Args:
		        member: User email
		        chapter: Course Chapter name

		Returns:
		        LMSKnowledgeState document
		"""
		filters = {"member": member, "chapter": chapter}
		existing = frappe.db.exists("LMS Knowledge State", filters)

		if existing:
			return frappe.get_doc("LMS Knowledge State", existing)
		else:
			# Get chapter to auto-fetch course
			chapter_doc = frappe.get_doc("Course Chapter", chapter)

			doc = frappe.new_doc("LMS Knowledge State")
			doc.member = member
			doc.chapter = chapter
			doc.course = chapter_doc.course
			doc.understanding_level = "Not Measured"
			doc.assessment_count = 0
			return doc

	def on_update(self):
		"""Called after document is saved."""
		# Log significant changes
		if self.has_value_changed("understanding_level"):
			frappe.logger().info(
				f"Knowledge state updated for {self.member_name} in {self.chapter_title}: {self.understanding_level}"
			)


# Helper functions for external use


@frappe.whitelist()
def create_or_update_knowledge_state(
	member: str, chapter: str, assessment: dict
) -> dict:
	"""
	Create or update a knowledge state from an assessment.

	Args:
	        member: User email
	        chapter: Course Chapter name
	        assessment: Assessment dictionary

	Returns:
	        Updated knowledge state as dict
	"""
	# Verify permissions
	if member != frappe.session.user and not frappe.has_role(["Moderator", "System Manager"]):
		frappe.throw(_("You don't have permission to update this knowledge state"))

	# Get or create document
	doc = LMSKnowledgeState.get_or_create(member, chapter)

	# Update from assessment
	doc.update_from_assessment(assessment)

	# Save
	doc.save()
	frappe.db.commit()

	return doc.as_dict()


@frappe.whitelist()
def get_knowledge_states_for_member(member: str = None) -> list:
	"""
	Get all knowledge states for a member.

	Args:
	        member: User email (defaults to current user)

	Returns:
	        List of knowledge state dictionaries
	"""
	if not member:
		member = frappe.session.user

	# Verify permissions
	if member != frappe.session.user and not frappe.has_role(["Moderator", "System Manager"]):
		frappe.throw(_("You don't have permission to view this data"))

	states = frappe.get_all(
		"LMS Knowledge State",
		filters={"member": member},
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

	return states
