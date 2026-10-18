# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

from types import SimpleNamespace
from unittest import mock

import frappe
from frappe.tests import IntegrationTestCase, UnitTestCase

from routewise.planning.collect import traffic_profile
from routewise.planning.rules import blocking, check_route
from routewise.planning.timing import time_route
from routewise.planning.traffic import TrafficProfile
from routewise.planning.units import to_sec
from routewise.roads.base import DailyLimitError, RoadError
from routewise.roads.here_traffic import HereTraffic
from routewise.tests.helpers import H, SettingsGuard, job, plan, tech
from routewise.tests.test_solver import LINE

MORNING = TrafficProfile.build([(8 * H, 9 * H, 2.0)])


class TestProfile(UnitTestCase):
	def test_factor_by_clock(self):
		self.assertEqual(MORNING.factor_at(7 * H), 1.0)
		self.assertEqual(MORNING.factor_at(8 * H + 1), 2.0)
		self.assertEqual(MORNING.factor_at(9 * H), 1.0)  # the end is free again

	def test_a_drive_before_the_peak_is_not_slowed(self):
		self.assertEqual(MORNING.drive(6 * H, 1800), 1800)

	def test_a_drive_inside_the_peak_takes_the_factor(self):
		self.assertEqual(MORNING.drive(8 * H, 600), 1200)

	def test_a_drive_that_enters_the_peak_is_slowed_only_for_the_part_inside(self):
		# 30 min free-flow before 8:00, then 30 min of free-flow work at double cost = 60 min
		self.assertEqual(MORNING.drive(7 * H + 1800, 3600), 1800 + 3600)

	def test_a_drive_that_leaves_the_peak_speeds_up_again(self):
		# 8:30 to 9:00 holds 15 min of free flow. The other 15 min run at normal speed.
		self.assertEqual(MORNING.drive(8 * H + 1800, 1800), 1800 + 900)

	def test_average_over_the_working_day(self):
		self.assertAlmostEqual(MORNING.average(8 * H, 17 * H), (2 * H + 8 * H) / (9 * H))
		self.assertEqual(MORNING.average(10 * H, 17 * H), 1.0)

	def test_bad_rows_are_skipped_and_factors_are_kept_in_range(self):
		p = TrafficProfile.build(
			[(None, 5, 1.2), (9 * H, 8 * H, 1.5), (1, 2, 0), (1 * H, 2 * H, 9), (3 * H, 4 * H, 0.5)]
		)
		self.assertEqual(p.periods, ((1 * H, 2 * H, 3.0), (3 * H, 4 * H, 1.0)))

	def test_an_empty_profile_changes_nothing(self):
		self.assertEqual(TrafficProfile.build([]).drive(8 * H, 777), 777)


class TestPlanningWithTraffic(UnitTestCase):
	def run_plan(self, traffic, jobs=None, techs=None):
		jobs = jobs or [job(f"J{i}", i, duration=30 * 60) for i in range(1, 5)]
		return plan(LINE, techs or [tech("A")], jobs, traffic=traffic)

	def test_rush_hour_makes_the_same_route_take_longer(self):
		_, free = self.run_plan(None)
		busy_problem, _ = self.run_plan(MORNING)
		order = free.routes[0].job_ids
		again = time_route(busy_problem, busy_problem.techs[0], order)
		self.assertGreater(again.drive, free.routes[0].drive)

	def test_saved_routes_pass_the_rules_with_traffic_and_without_repair(self):
		techs = [tech("A"), tech("B", loc=2)]
		jobs = [job(f"J{i}", i % 5 + 1, duration=45 * 60) for i in range(10)]
		with mock.patch("routewise.planning.solver.repair", side_effect=lambda problem, sol: sol):
			problem, sol = self.run_plan(
				TrafficProfile.build([(8 * H, 10 * H, 1.5), (16 * H, 18 * H, 1.6)]), jobs, techs
			)
		for route in sol.routes:
			self.assertEqual(blocking(check_route(problem, route)), [])

	def test_a_time_window_in_the_peak_sees_the_slow_drive(self):
		# 5 units away = 5 min free flow, 10 min in the peak. The job window opens at 8:07.
		problem, _ = self.run_plan(MORNING, [job("W", 5, window=(8 * H + 7 * 60, 9 * H))])
		route = time_route(problem, problem.techs[0], ["W"])
		self.assertEqual(route.stops[1].arrive, 8 * H + 5 * 60 * 2)


class TestHere(UnitTestCase):
	def session(self, bodies, status=200):
		calls = []

		class Resp:
			def __init__(self, body):
				self.status_code, self._b, self.text = status, body, str(body)

			def json(self):
				return self._b

		class Session:
			def post(self, url, params=None, json=None, **kw):
				calls.append((params, json))
				return Resp(bodies.pop(0))

		return Session(), calls

	def matrix(self, times, errors=None):
		return {
			"matrix": {
				"numOrigins": 2,
				"numDestinations": 2,
				"travelTimes": times,
				"errorCodes": errors or [0] * len(times),
			}
		}

	POINTS = ((32.78, -96.80), (32.90, -96.90))

	def test_the_factor_is_the_ratio_of_traffic_to_free_flow(self):
		session, calls = self.session(
			[self.matrix([0, 600, 600, 0]), self.matrix([0, 780, 780, 0]), self.matrix([0, 900, 900, 0])]
		)
		out = HereTraffic("key", session=session).factors(
			self.POINTS, [(7 * H, 9 * H), (16 * H, 18 * H)], lambda s: f"T{s}"
		)
		self.assertEqual(out, [1.3, 1.5])
		self.assertEqual(calls[0][1]["departureTime"], "any")  # the free-flow baseline comes first
		self.assertEqual(calls[1][1]["departureTime"], f"T{8 * H}")  # middle of the period
		self.assertEqual(calls[0][0]["apiKey"], "key")
		self.assertEqual(len(calls), 3)  # one baseline plus one per period

	def test_pairs_with_an_error_code_are_ignored(self):
		session, _ = self.session(
			[self.matrix([0, 600, 600, 0]), self.matrix([0, 9999, 780, 0], errors=[0, 1, 0, 0])]
		)
		out = HereTraffic("key", session=session).factors(self.POINTS, [(7 * H, 9 * H)], lambda s: "T")
		self.assertEqual(out, [1.3])  # only the good pair (780 / 600) counts

	def test_errors_are_plain_road_errors(self):
		for status, text in ((401, "key"), (403, "key"), (500, "HERE error")):
			session, _ = self.session([{}], status)
			with self.assertRaises(RoadError) as ctx:
				HereTraffic("k", session=session).factors(self.POINTS, [(0, 1)], lambda s: "T")
			self.assertIn(text, str(ctx.exception))
		session, _ = self.session([{}], 429)
		with self.assertRaises(DailyLimitError):
			HereTraffic("k", session=session).check()

	def test_it_needs_a_key_and_two_points(self):
		with self.assertRaises(RoadError):
			HereTraffic("").factors(self.POINTS, [(0, 1)], lambda s: "T")
		with self.assertRaises(RoadError):
			HereTraffic("k").factors(list(self.POINTS[:1]), [(0, 1)], lambda s: "T")


class TestSettingsToProfile(UnitTestCase):
	def settings(self, mode="Manual", weekdays=True, rows=((7, 9, 1.3), (16, 18, 1.4))):
		periods = [
			SimpleNamespace(start_time=f"{a:02d}:00:00", end_time=f"{b:02d}:00:00", factor=f)
			for a, b, f in rows
		]
		return SimpleNamespace(
			get=lambda k, d=None: {
				"traffic_mode": mode,
				"traffic_weekdays_only": weekdays,
				"traffic_periods": periods,
			}.get(k, d)
		)

	def test_manual_rows_become_a_profile(self):
		p = traffic_profile(self.settings(), "2026-10-20")  # a Tuesday
		self.assertEqual(p.periods, ((7 * H, 9 * H, 1.3), (16 * H, 18 * H, 1.4)))

	def test_off_and_weekends_give_none(self):
		self.assertIsNone(traffic_profile(self.settings(mode="Off"), "2026-10-20"))
		self.assertIsNone(traffic_profile(self.settings(), "2026-10-24"))  # a Saturday
		self.assertIsNotNone(traffic_profile(self.settings(weekdays=False), "2026-10-24"))

	def test_no_rows_give_none(self):
		self.assertIsNone(traffic_profile(self.settings(rows=()), "2026-10-20"))


class TestWholeDay(UnitTestCase):
	def test_steps_cover_the_range_without_gaps(self):
		from routewise.planning.traffic import time_steps

		self.assertEqual(time_steps(7 * H, 10 * H, H), [(7 * H, 8 * H), (8 * H, 9 * H), (9 * H, 10 * H)])
		self.assertEqual(
			time_steps(7 * H, 9 * H + 1800, H)[-1], (9 * H, 9 * H + 1800)
		)  # the last step is cut short

	def test_neighbours_with_the_same_slow_down_are_joined(self):
		from routewise.planning.traffic import merge_periods

		periods = [(7 * H, 8 * H), (8 * H, 9 * H), (9 * H, 10 * H), (10 * H, 11 * H)]
		merged = merge_periods(periods, [1.30, 1.32, 1.00, 1.01])
		self.assertEqual([(a, b) for a, b, _ in merged], [(7 * H, 9 * H), (9 * H, 11 * H)])
		self.assertEqual(merged[0][2], 1.31)

	def test_a_real_change_stays_a_separate_row(self):
		from routewise.planning.traffic import merge_periods

		self.assertEqual(len(merge_periods([(0, H), (H, 2 * H)], [1.0, 1.4])), 2)

	def test_a_gap_between_periods_is_not_joined(self):
		from routewise.planning.traffic import merge_periods

		self.assertEqual(len(merge_periods([(0, H), (2 * H, 3 * H)], [1.2, 1.2])), 2)


class TestRefresh(SettingsGuard, IntegrationTestCase):
	def setUp(self):
		super().setUp()
		s = frappe.get_doc("RouteWise Settings")
		s.traffic_mode = "HERE typical traffic"
		s.traffic_step_min = "60"
		s.work_start, s.work_end = "08:00:00", "17:00:00"
		s.set("traffic_periods", [])
		s.save(ignore_permissions=True)

	def refresh_with(self, answer):
		from routewise.api import traffic

		with (
			mock.patch.object(traffic.HereTraffic, "factors", side_effect=answer) as factors,
			mock.patch.object(traffic, "sample_points", return_value=[(1, 2), (3, 4)]),
		):
			return traffic.refresh(), factors

	def test_the_whole_working_day_gets_a_slow_down(self):
		# 07:00 to 20:00 is 13 one-hour steps. Rush hours are slower, the rest is free flow.
		slow = {7: 1.3, 8: 1.3, 16: 1.4, 17: 1.4}
		result, factors = self.refresh_with(
			lambda points, periods, at: [slow.get(a // H, 1.0) for a, _ in periods]
		)
		self.assertTrue(result["ok"])
		self.assertEqual(result["requests"], 14)
		self.assertEqual(len(factors.call_args.args[1]), 13)
		s = frappe.get_doc("RouteWise Settings")
		rows = [
			(to_sec(r.start_time) // H, to_sec(r.end_time) // H, r.factor, r.source)
			for r in s.traffic_periods
		]
		self.assertEqual(
			rows, [(7, 9, 1.3, "HERE"), (9, 16, 1.0, "HERE"), (16, 18, 1.4, "HERE"), (18, 20, 1.0, "HERE")]
		)
		self.assertTrue(s.traffic_updated_on)

	def test_a_smaller_step_asks_more_often(self):
		s = frappe.get_doc("RouteWise Settings")
		s.traffic_step_min = "30"
		s.save(ignore_permissions=True)
		result, _ = self.refresh_with(lambda points, periods, at: [1.0] * len(periods))
		self.assertEqual(result["requests"], 27)

	def test_a_provider_error_changes_nothing(self):
		s = frappe.get_doc("RouteWise Settings")
		s.append(
			"traffic_periods",
			{"start_time": "07:00:00", "end_time": "09:00:00", "factor": 1.2, "source": "Manual"},
		)
		s.save(ignore_permissions=True)
		result, _ = self.refresh_with(RoadError("HERE refused the API key."))
		self.assertFalse(result["ok"])
		self.assertIn("refused", result["message"])
		self.assertEqual([r.factor for r in frappe.get_doc("RouteWise Settings").traffic_periods], [1.2])
