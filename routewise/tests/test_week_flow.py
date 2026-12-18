# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import add_days, getdate

from routewise.planning import week_job
from routewise.tests.test_plan_flow import DAY, PlanFlowCase


class WeekCase(PlanFlowCase):
	@classmethod
	def make_fixtures(cls):
		super().make_fixtures()
		last = add_days(DAY, 2)
		# 6 jobs of 4 hours cannot all happen on day 1 with two technicians.
		cls.heavy = [
			cls.job(f"Test site H{i}", 0.003 * i, 0.002 * i, ["Test roof"], duration_min=240, due_date=last)
			for i in range(1, 7)
		]

	def plan_week(self, days=3):
		start = getdate(DAY)
		self.limit_solver_time()
		claimed = week_job._claim_days("Test Depot", start, days)
		try:
			return week_job._run("Test Depot", start, days, claimed)
		finally:
			week_job._release_days(claimed, week_job._job_id("Test Depot", start))

	def limit_solver_time(self):
		"""A week run takes its time limit from the first day's plan, and the solver uses all of it.
		A plan that the run makes has no limit, which gives at least 10 seconds. These small days need 2."""
		name = frappe.db.get_value("Route Plan", {"plan_date": DAY, "depot": "Test Depot"})
		if name:
			frappe.db.set_value("Route Plan", name, "time_limit_sec", 2)
		else:
			self.new_plan()

	def plan_of(self, job_name):
		return frappe.db.get_value("Service Job", job_name, "route_plan")

	def date_of(self, job_name):
		plan = self.plan_of(job_name)
		return frappe.db.get_value("Route Plan", plan, "plan_date") if plan else None


class TestPlanWeek(WeekCase):
	def test_one_plan_per_day_is_made(self):
		plans = self.plan_week()
		dates = sorted(frappe.db.get_value("Route Plan", p, "plan_date").isoformat() for p in plans)
		self.assertEqual(dates, [DAY, add_days(DAY, 1), add_days(DAY, 2)])

	def test_every_job_is_planned_inside_its_dates(self):
		self.plan_week()
		last = getdate(add_days(DAY, 2))
		for name in [*self.jobs, *self.heavy]:
			planned = self.date_of(name)
			self.assertIsNotNone(planned, name)
			self.assertGreaterEqual(planned, getdate(DAY))
			self.assertLessEqual(planned, last)

	def test_what_does_not_fit_the_first_day_moves_on(self):
		self.plan_week()
		days = {self.date_of(n) for n in self.heavy}
		self.assertGreater(len(days), 1)

	def test_the_urgent_job_keeps_the_first_day(self):
		self.plan_week()
		self.assertEqual(self.date_of(self.jobs[3]), getdate(DAY))

	def test_a_moved_job_stays_on_its_day_when_that_day_is_planned_again(self):
		from routewise.planning import jobs

		self.plan_week()
		moved = next(n for n in self.heavy if self.date_of(n) != getdate(DAY))
		plan = self.plan_of(moved)
		jobs.run(plan, "replan", jobs.Progress(plan))
		self.assertEqual(self.plan_of(moved), plan)

	def test_planning_the_first_day_alone_does_not_pull_a_moved_job_back(self):
		from routewise.planning import jobs

		self.plan_week()
		moved = next(n for n in self.heavy if self.date_of(n) != getdate(DAY))
		first = frappe.db.get_value("Route Plan", {"plan_date": DAY, "depot": "Test Depot"})
		jobs.run(first, "replan", jobs.Progress(first))
		self.assertNotEqual(self.date_of(moved), getdate(DAY))

	def test_a_published_day_is_left_alone(self):
		first = self.run_plan(self.new_plan())
		frappe.db.set_value("Route Plan", first.name, "status", "Published")
		revision = frappe.db.get_value("Route Plan", first.name, "revision")
		on_first = {n for n in [*self.jobs, *self.heavy] if self.plan_of(n) == first.name}
		self.assertTrue(on_first)
		self.plan_week()
		self.assertEqual(frappe.db.get_value("Route Plan", first.name, "revision"), revision)
		self.assertEqual(frappe.db.get_value("Route Plan", first.name, "status"), "Published")
		for name in on_first:  # a published day keeps its jobs, and no other day takes them
			self.assertEqual(self.plan_of(name), first.name)

	def test_one_job_is_never_on_two_days(self):
		self.plan_week()
		routes = frappe.get_all(
			"Technician Route", {"plan_date": ["between", [DAY, add_days(DAY, 2)]]}, pluck="name"
		)
		seen = []
		for name in routes:
			doc = frappe.get_doc("Technician Route", name)
			seen += [s.service_job for s in doc.stops if s.stop_type == "Job"]
		self.assertEqual(len(seen), len(set(seen)))
