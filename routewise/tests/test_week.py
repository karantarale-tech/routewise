# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

from frappe.tests import UnitTestCase

from routewise.planning import week
from routewise.planning.rules import blocking, check_route
from routewise.tests.helpers import H, job, plan, planned_ids, reasons, tech

LINE = [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0)]


def days_of(solution):
	return {j: r.day for r in solution.routes for j in r.job_ids}


def week_plan(jobs, days=3, techs=("A",), **kw):
	people = {d: [tech(t) for t in techs] for d in range(days)}
	return plan(LINE, week.week_techs(people), jobs, **kw)


def long_job(id, loc, **kw):
	return job(id, loc, duration=4 * H, days=(0, 1, 2), **kw)


class TestWeekSolve(UnitTestCase):
	def test_what_does_not_fit_today_goes_to_the_next_day(self):
		jobs = [long_job(f"J{i}", i) for i in range(1, 4)]
		_, sol = week_plan(jobs)
		self.assertEqual(planned_ids(sol), {"J1", "J2", "J3"})
		days = sorted(days_of(sol).values())
		self.assertEqual(days, [0, 0, 1])

	def test_urgent_jobs_keep_the_first_day(self):
		jobs = [long_job("U1", 1, priority=4), long_job("U2", 2, priority=4), long_job("L", 3, priority=1)]
		_, sol = week_plan(jobs)
		days = days_of(sol)
		self.assertEqual((days["U1"], days["U2"]), (0, 0))
		self.assertEqual(days["L"], 1)

	def test_a_job_never_goes_past_its_last_day(self):
		jobs = [long_job("A", 1), long_job("B", 2), job("C", 3, duration=4 * H, days=(0,))]
		_, sol = week_plan(jobs)
		self.assertEqual(days_of(sol).get("C"), 0)

	def test_a_job_never_goes_before_its_first_day(self):
		_, sol = week_plan([job("J", 1, days=(2,))])
		self.assertEqual(days_of(sol), {"J": 2})

	def test_nobody_on_the_allowed_days(self):
		_, sol = plan(LINE, week.week_techs({0: [tech("A")]}), [job("J", 1, days=(3, 4))])
		self.assertEqual(reasons(sol), {"J": "NOBODY_WORKING"})

	def test_one_day_gives_the_same_plan_as_before(self):
		jobs = [job(f"J{i}", i) for i in range(1, 6)]
		_, plain = plan(LINE, [tech("A")], jobs)
		_, weekly = plan(
			LINE, week.week_techs({0: [tech("A")]}), [job(f"J{i}", i, days=(0,)) for i in range(1, 6)]
		)
		self.assertEqual(planned_ids(plain), planned_ids(weekly))
		self.assertEqual(plain.routes[0].drive, weekly.routes[0].drive)

	def test_preferred_technician_is_the_person_not_the_day(self):
		_, sol = week_plan([job("J", 1, days=(0, 1), preferred="B")], days=2, techs=("A", "B"))
		route = next(r for r in sol.routes if r.job_ids)
		self.assertTrue(route.tech_id.startswith("B#"))


class TestWeekSplit(UnitTestCase):
	def solved(self):
		jobs = [long_job(f"J{i}", i) for i in range(1, 5)] + [job("X", 5, duration=12 * H, days=(0, 1))]
		return week_plan(jobs)

	def test_every_day_has_real_technician_ids_and_passes_the_rules(self):
		problem, sol = self.solved()
		parts = week.split(problem, sol, [0, 1, 2])
		for _day, (day_problem, day_sol) in parts.items():
			self.assertEqual([t.id for t in day_problem.techs], ["A"])
			for route in day_sol.routes:
				self.assertEqual(route.tech_id, "A")
				self.assertEqual(blocking(check_route(day_problem, route)), [])

	def test_every_job_is_on_exactly_one_day_or_listed_once(self):
		problem, sol = self.solved()
		parts = week.split(problem, sol, [0, 1, 2])
		seen = []
		for _, day_sol in parts.values():
			seen += [j for r in day_sol.routes for j in r.job_ids] + [n.job_id for n in day_sol.not_planned]
		self.assertEqual(sorted(seen), sorted(j.id for j in problem.jobs))

	def test_a_job_with_no_room_gets_the_horizon_reason(self):
		problem, sol = self.solved()
		parts = week.split(problem, sol, [0, 1, 2])
		listed = {n.job_id: n for _, s in parts.values() for n in s.not_planned}
		self.assertEqual(listed["X"].reason, "DOES_NOT_FIT_HORIZON")

	def test_a_single_day_keeps_the_plain_reason(self):
		problem, sol = plan(
			LINE, week.week_techs({0: [tech("A")]}), [job("X", 1, duration=12 * H, days=(0,))]
		)
		parts = week.split(problem, sol, [0])
		self.assertEqual(parts[0][1].not_planned[0].reason, "DOES_NOT_FIT")
