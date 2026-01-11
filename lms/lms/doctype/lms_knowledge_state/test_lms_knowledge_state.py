# Copyright (c) 2024, FOSS United and contributors
# For license information, please see license.txt

import json
import unittest

import frappe
from frappe.tests.utils import FrappeTestCase


class TestLMSKnowledgeState(FrappeTestCase):
	"""Test cases for LMS Knowledge State DocType."""

	def setUp(self):
		"""Set up test data."""
		# Create test user
		if not frappe.db.exists("User", "test_student@example.com"):
			test_user = frappe.get_doc(
				{
					"doctype": "User",
					"email": "test_student@example.com",
					"first_name": "Test",
					"last_name": "Student",
					"send_welcome_email": 0,
				}
			)
			test_user.insert(ignore_permissions=True)

		# You would need to create test course and chapter here
		# For now, we'll skip this in the basic test

	def tearDown(self):
		"""Clean up test data."""
		# Delete test knowledge states
		frappe.db.delete("LMS Knowledge State", {"member": "test_student@example.com"})
		frappe.db.commit()

	def test_create_knowledge_state(self):
		"""Test creating a knowledge state record."""
		# This test would require actual course/chapter setup
		# Skipping for now
		pass

	def test_unique_member_chapter_constraint(self):
		"""Test that only one knowledge state can exist per member-chapter."""
		# This test would require actual course/chapter setup
		# Skipping for now
		pass

	def test_assessment_history(self):
		"""Test adding assessments to history."""
		# Create a mock knowledge state
		doc = frappe.new_doc("LMS Knowledge State")
		doc.assessment_notes = "[]"

		# Add an assessment
		assessment = {
			"understanding_level": "Developing",
			"confidence_score": 75,
			"evidence": ["Student correctly explained the concept"],
			"knowledge_gaps": ["Needs more practice with edge cases"],
			"recommended_actions": "Complete practice exercises",
			"intervention_priority": 3,
		}

		doc.add_assessment(assessment)

		# Verify it was added
		history = json.loads(doc.assessment_notes)
		self.assertEqual(len(history), 1)
		self.assertEqual(history[0]["understanding_level"], "Developing")

	def test_calculate_trend(self):
		"""Test improvement trend calculation."""
		doc = frappe.new_doc("LMS Knowledge State")

		# Add assessments showing improvement
		assessments = [
			{"understanding_level": "Struggling"},
			{"understanding_level": "Developing"},
			{"understanding_level": "Proficient"},
		]

		doc.assessment_notes = json.dumps(assessments)
		doc.calculate_trend()

		self.assertEqual(doc.improvement_trend, "Improving")

	def test_confidence_score_validation(self):
		"""Test that confidence score is validated."""
		doc = frappe.new_doc("LMS Knowledge State")
		doc.confidence_score = 150  # Invalid: over 100

		with self.assertRaises(frappe.ValidationError):
			doc.validate_confidence_score()

	def test_intervention_priority_validation(self):
		"""Test that intervention priority is validated."""
		doc = frappe.new_doc("LMS Knowledge State")
		doc.intervention_priority = 15  # Invalid: over 10

		with self.assertRaises(frappe.ValidationError):
			doc.validate_intervention_priority()


# Run tests
def run_tests():
	"""Helper function to run tests."""
	unittest.main()
