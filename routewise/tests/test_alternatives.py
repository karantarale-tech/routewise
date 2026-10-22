# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

from frappe.tests import UnitTestCase

from routewise.planning import alternatives
from routewise.planning.checks import filter_jobs
from routewise.planning.model import Problem
from routewise.planning.rules import blocking, check_route
from routewise.tests.helpers import H, job, matrices, tech

POINTS = [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0), (0, 4), (5, 4)]


def day(limit=2):
	techs = [tech("A", 0), tech("B", 5)]
	jobs = [
		job("J1", 1, priority=1),
		job("J2", 2, priority=4, duration=3 * H),
		job("J3", 3, priority=3, duration=3 * H),
		job("J4", 4, priority=2),
		job("J5", 6, priority=2, duration=2 * H),
		job("J6", 7, priority=1, duration=2 * H),
	]
	problem = Problem(techs, jobs, matrices(POINTS), time_limit=limit)
	plannable, early = filter_jobs(problem)
	return problem, plannable, early


class TestCompare(UnitTestCase):
	def test_every_candidate_passes_the_rules(self):
		problem, plannable, early = day()
		found = alternatives.compare(problem, plannable, early, workers=1)
		self.assertTrue(found)
		for candidate in found:
			for route in candidate.solution.routes:
				self.assertEqual(blocking(check_route(problem, route)), [])

	def test_every_style_is_in_exactly_one_candidate(self):
		problem, plannable, early = day()
		found = alternatives.compare(problem, plannable, early, workers=1)
		styles = sorted(s for c in found for s in c.styles)
		self.assertEqual(styles, sorted(alternatives.STYLES))

	def test_same_routes_are_merged(self):
		problem, plannable, early = day()
		found = alternatives.compare(problem, plannable, early, styles=("Balanced", "Balanced"), workers=1)
		self.assertEqual(len(found), 1)
		self.assertEqual(found[0].styles, ["Balanced", "Balanced"])

	def test_parallel_and_sequential_cover_the_same_jobs(self):
		problem, plannable, early = day()
		one = alternatives.compare(problem, plannable, early, workers=1)
		two = alternatives.compare(problem, plannable, early, workers=2)
		planned = lambda found: {j for c in found for ids in c.order.values() for j in ids}  # noqa: E731
		self.assertEqual(planned(one), planned(two))

	def test_kpis_count_the_routes(self):
		problem, plannable, early = day()
		candidate = alternatives.compare(problem, plannable, early, styles=("Balanced",), workers=1)[0]
		k = candidate.kpis
		self.assertEqual(k["planned"] + k["not_planned"], len(problem.jobs))
		self.assertEqual(k["planned"], sum(len(ids) for ids in candidate.order.values()))
		self.assertGreaterEqual(k["spread_min"], 0)

	def test_important_jobs_first_keeps_at_least_as_many_important_jobs(self):
		# One short day for two technicians: not everything fits, so priorities decide.
		problem, plannable, early = day()
		for t in problem.techs:
			t.shift_end = 8 * H + 5 * H
			t.max_overtime = 0
		found = alternatives.compare(problem, plannable, early, workers=1)
		by_style = {s: c.kpis for c in found for s in c.styles}
		self.assertGreaterEqual(
			by_style["Important jobs first"]["high_priority"], by_style["Least driving"]["high_priority"]
		)
