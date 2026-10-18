# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

from frappe.tests import UnitTestCase

from routewise.planning.model import BreakRule, Weights
from routewise.planning.rules import blocking, check_route
from routewise.tests.helpers import H, filter_jobs_for, job, plan, planned_ids, reasons, tech

LINE = [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0)]


class TestSolverBasics(UnitTestCase):
	def test_single_tech_plans_everything_in_order(self):
		jobs = [job(f"J{i}", i) for i in range(1, 6)]
		problem, sol = plan(LINE, [tech("A")], jobs)
		self.assertEqual(planned_ids(sol), {j.id for j in jobs})
		self.assertIn(sol.routes[0].job_ids, (["J1", "J2", "J3", "J4", "J5"], ["J5", "J4", "J3", "J2", "J1"]))
		self.assertEqual(blocking(check_route(problem, sol.routes[0])), [])

	def test_time_windows_force_order(self):
		jobs = [job("early", 3, window=(8 * H, 9 * H)), job("late", 1, window=(14 * H, 15 * H))]
		_, sol = plan(LINE, [tech("A")], jobs)
		self.assertEqual(sol.routes[0].job_ids, ["early", "late"])

	def test_missing_skill_is_reported(self):
		_, sol = plan(
			LINE, [tech("A", skills=["gas"])], [job("J", 1, skills=["roof"]), job("K", 2, skills=["gas"])]
		)
		self.assertEqual(reasons(sol), {"J": "NO_SKILL"})

	def test_break_is_taken_inside_its_range(self):
		rule = BreakRule(12 * H, 13 * H + 1800, 1800)
		jobs = [job(f"J{i}", i, duration=2 * H) for i in range(1, 4)]
		_, sol = plan(LINE, [tech("A", break_rule=rule)], jobs)
		breaks = [s for s in sol.routes[0].stops if s.kind == "break"]
		self.assertEqual(len(breaks), 1)
		self.assertTrue(rule.earliest <= breaks[0].start <= rule.latest)

	def test_window_outside_hours(self):
		_, sol = plan(LINE, [tech("A")], [job("J", 1, window=(20 * H, 21 * H))])
		self.assertEqual(reasons(sol), {"J": "OUTSIDE_HOURS"})

	def test_does_not_fit_one_day(self):
		_, sol = plan(LINE, [tech("A")], [job("J", 1, duration=12 * H)])
		self.assertEqual(reasons(sol), {"J": "DOES_NOT_FIT"})

	def test_unreachable_job_has_no_road(self):
		from routewise.planning.checks import UNREACHABLE

		pts = [*LINE, (50, 50)]
		problem, _ = plan(pts, [tech("A")], [])
		sec, _ = problem.matrices["car"]
		for i in range(6):
			sec[i][6] = sec[6][i] = UNREACHABLE
		_, dropped = filter_jobs_for(problem, [job("J", 6)])
		self.assertEqual(dropped[0].reason, "NO_ROAD")


class TestSolverPriorityAndWeights(UnitTestCase):
	def test_low_priority_dropped_before_urgent(self):
		# 10h of work in a 9h day with no overtime: one job must go.
		jobs = [job("low", 1, duration=5 * H, priority=1), job("urgent", 2, duration=5 * H, priority=4)]
		_, sol = plan(LINE, [tech("A", max_overtime=0)], jobs)
		self.assertEqual(planned_ids(sol), {"urgent"})

	def test_overtime_slider_trades_job_for_overtime(self):
		jobs = [job("a", 1, duration=4 * H), job("b", 2, duration=4 * H + 1800)]
		_, relaxed = plan(LINE, [tech("A", max_overtime=2 * H)], jobs, Weights(overtime=0))
		self.assertEqual(len(planned_ids(relaxed)), 2)

	def test_preferred_technician_wins_on_tie(self):
		jobs = [job("J", 2, preferred="B")]
		_, sol = plan(LINE, [tech("A", 2), tech("B", 2)], jobs, Weights(preferred=10))
		self.assertEqual({r.tech_id: r.job_ids for r in sol.routes}["B"], ["J"])

	def test_even_workload_spreads_jobs(self):
		jobs = [job(f"J{i}", 1, duration=H) for i in range(6)]
		_, sol = plan(LINE, [tech("A", 1), tech("B", 1)], jobs, Weights(even=10, driving=1))
		counts = sorted(len(r.job_ids) for r in sol.routes)
		self.assertEqual(counts, [3, 3])


class TestInsertAndLocks(UnitTestCase):
	def test_dropped_job_gets_hint_when_it_fits_elsewhere(self):
		# Two 5h jobs and a 2h job for one tech with 9h day: the cheapest drop leaves a fit for none.
		jobs = [job("a", 1, duration=5 * H, priority=4), job("b", 2, duration=5 * H, priority=4)]
		_, sol = plan(LINE, [tech("A", max_overtime=0)], jobs)
		self.assertEqual(len(sol.not_planned), 1)
		self.assertEqual(sol.not_planned[0].reason, "DOES_NOT_FIT")

	def test_fill_gaps_keeps_existing_stops(self):
		from routewise.planning.insert import fill_gaps

		problem, sol = plan(LINE, [tech("A")], [job("a", 1), job("b", 2)])
		before = sol.routes[0].job_ids
		extra = job("c", 3)
		problem.jobs.append(extra)
		extra.allowed = ["A"]
		sol.not_planned = [
			__import__("routewise.planning.model", fromlist=["NotPlanned"]).NotPlanned("c", "DOES_NOT_FIT")
		]
		filled = fill_gaps(problem, sol)
		after = filled.routes[0].job_ids
		self.assertEqual([j for j in after if j != "c"], before)
		self.assertIn("c", after)

	def test_locked_job_stays_with_its_technician(self):
		jobs = [job("J", 2, locked_to="B")]
		_, sol = plan(LINE, [tech("A", 2), tech("B", 5)], jobs)
		self.assertEqual({r.tech_id: r.job_ids for r in sol.routes}["B"], ["J"])

	def test_truck_job_goes_only_to_truck_technician(self):
		jobs = [job("big", 2, vehicle_type="truck")]
		_, sol = plan(
			LINE,
			[tech("car", 2, vehicle_type="van"), tech("tr", 3, vehicle_type="truck", profile="truck")],
			jobs,
		)
		self.assertEqual({r.tech_id: r.job_ids for r in sol.routes}["tr"], ["big"])


class TestRepair(UnitTestCase):
	"""A saved route must never break a hard rule, even if the solver and the timing code disagree."""

	def problem(self, jobs, techs):
		from routewise.planning.model import Problem
		from routewise.tests.helpers import matrices

		problem = Problem(techs, jobs, matrices(LINE), Weights())
		from routewise.planning.checks import filter_jobs

		filter_jobs(problem)
		return problem

	def test_a_missed_window_is_removed_and_reported(self):
		from routewise.planning.model import Solution
		from routewise.planning.repair import repair
		from routewise.planning.timing import time_route

		early = job("early", 1, duration=2 * H, window=(8 * H, 9 * H))
		late = job("late", 2, duration=H, window=(9 * H, 9 * H + 600))  # cannot start in time after "early"
		problem = self.problem([early, late], [tech("A")])
		bad = Solution([time_route(problem, problem.techs[0], ["early", "late"])], [])
		fixed = repair(problem, bad)
		self.assertEqual(blocking(check_route(problem, fixed.routes[0])), [])
		self.assertEqual(planned_ids(fixed), {"early"})
		self.assertEqual([n.job_id for n in fixed.not_planned], ["late"])

	def test_the_dropped_job_goes_to_another_technician_if_it_fits(self):
		from routewise.planning.model import Solution
		from routewise.planning.repair import repair
		from routewise.planning.timing import time_route

		early = job("early", 1, duration=2 * H, window=(8 * H, 9 * H))
		late = job("late", 2, duration=H, window=(9 * H, 9 * H + 600))
		problem = self.problem([early, late], [tech("A"), tech("B")])
		bad = Solution(
			[
				time_route(problem, problem.techs[0], ["early", "late"]),
				time_route(problem, problem.techs[1], []),
			],
			[],
		)
		fixed = repair(problem, bad)
		self.assertEqual(planned_ids(fixed), {"early", "late"})
		self.assertEqual(fixed.not_planned, [])

	def test_a_good_solution_is_untouched(self):
		from routewise.planning.model import Solution
		from routewise.planning.repair import repair
		from routewise.planning.timing import time_route

		problem = self.problem([job("a", 1), job("b", 2)], [tech("A")])
		good = Solution([time_route(problem, problem.techs[0], ["a", "b"])], [])
		self.assertIs(repair(problem, good), good)

	def test_a_break_is_taken_while_waiting_for_a_window(self):
		"""The solver gets this break for free. The timing code must not add 30 minutes."""
		from routewise.planning.timing import time_route

		rule = BreakRule(12 * H, 13 * H + 1800, 1800)
		windowed = job("w", 1, duration=H, window=(13 * H, 14 * H))
		problem = self.problem([windowed], [tech("A", break_rule=rule)])
		route = time_route(problem, problem.techs[0], ["w"])
		stop = next(s for s in route.stops if s.kind == "job")
		self.assertEqual(stop.start, 13 * H)  # on time, not 13:30
		self.assertEqual(len([s for s in route.stops if s.kind == "break"]), 1)


class TestSolverMatchesTiming(UnitTestCase):
	"""Without the repair step, solved routes must already pass the rules after re-timing."""

	def scenario(self, seed):
		import random

		rng = random.Random(seed)
		rule = BreakRule(12 * H, 13 * H + 1800, 1800)
		techs = [tech(f"T{i}", rng.choice([0, 1, 2]), break_rule=rule, max_overtime=H) for i in range(3)]
		jobs = []
		for k in range(14):
			window = None
			if rng.random() < 0.35:
				start = rng.choice([8, 9, 10, 11, 13, 14])
				window = (start * H, (start + 3) * H + 1800)
			jobs.append(
				job(
					f"J{k}",
					rng.randint(1, 5),
					duration=rng.choice([45, 60, 90, 120, 180]) * 60,
					window=window,
				)
			)
		return techs, jobs

	def test_no_route_breaks_a_rule_when_retimed(self):
		from unittest import mock

		bad = []
		for seed in range(6):
			techs, jobs = self.scenario(seed)
			with mock.patch("routewise.planning.solver.repair", side_effect=lambda problem, sol: sol):
				problem, sol = plan(LINE, techs, jobs, limit=1)
			for route in sol.routes:
				bad += [(seed, route.tech_id, v.code) for v in blocking(check_route(problem, route))]
		self.assertEqual(bad, [])
