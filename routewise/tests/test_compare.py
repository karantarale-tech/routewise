# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe

from routewise.planning import compare
from routewise.planning.edit import EditError
from routewise.tests.test_plan_flow import PlanFlowCase


class TestComparePlans(PlanFlowCase):
	def compared(self):
		plan = self.run_plan(self.new_plan())
		return plan, compare._solve_and_store(plan.name)

	def test_comparison_lists_candidates_with_numbers(self):
		plan, summary = self.compared()
		self.assertEqual(summary["revision"], plan.revision)
		self.assertTrue(summary["candidates"])
		self.assertEqual(compare.get_summary(plan.name), summary)
		first = summary["candidates"][0]["kpis"]
		self.assertEqual(first["planned"] + first["not_planned"], 4)

	def test_comparing_does_not_change_the_plan(self):
		plan, _ = self.compared()
		before = (plan.revision, self.job_ids_of(plan, "Test Ann"), self.job_ids_of(plan, "Test Bob"))
		plan.reload()
		after = (plan.revision, self.job_ids_of(plan, "Test Ann"), self.job_ids_of(plan, "Test Bob"))
		self.assertEqual(before, after)

	def test_applying_a_candidate_gives_its_routes(self):
		plan, summary = self.compared()
		chosen = summary["candidates"][-1]["index"]
		order = frappe.cache.get_value(compare._key(plan.name, chosen))["order"]
		result = compare.apply_candidate(plan.name, chosen, plan.revision)
		self.assertTrue(result["ok"], result)
		plan.reload()
		self.assertEqual(plan.revision, summary["revision"] + 1)
		for tech in ("Test Ann", "Test Bob"):
			self.assertEqual(self.job_ids_of(plan, tech), order.get(tech, []))

	def test_applying_can_be_undone(self):
		from routewise.planning import edit

		plan, summary = self.compared()
		before = {t: self.job_ids_of(plan, t) for t in ("Test Ann", "Test Bob")}
		compare.apply_candidate(plan.name, summary["candidates"][-1]["index"], plan.revision)
		plan.reload()
		edit.undo(plan.name, plan.revision)
		plan.reload()
		self.assertEqual({t: self.job_ids_of(plan, t) for t in before}, before)

	def test_a_changed_plan_is_refused(self):
		plan, _ = self.compared()
		compare.apply_candidate(plan.name, 0, plan.revision)
		plan.reload()
		with self.assertRaises(EditError):
			compare.apply_candidate(plan.name, 0, plan.revision)

	def test_an_expired_comparison_is_refused(self):
		plan, _ = self.compared()
		with self.assertRaises(EditError):
			compare.apply_candidate(plan.name, 99, plan.revision)
