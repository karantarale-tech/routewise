# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

from types import SimpleNamespace
from unittest import mock

import frappe
from frappe.tests import IntegrationTestCase, UnitTestCase

from routewise.roads import polyline
from routewise.roads.base import DailyLimitError, RoadError
from routewise.roads.google import BudgetError, GoogleRoutes, read_matrix, seconds
from routewise.roads.google_meter import Meter
from routewise.roads.google_traffic import GoogleTraffic
from routewise.roads.route_shapes import DictLegStore, LegShapes
from routewise.tests.helpers import H, SettingsGuard

A, B, C = (32.78, -96.80), (32.80, -96.82), (32.85, -96.75)


class Resp:
	def __init__(self, body, status=200):
		self.body, self.status_code = body, status
		self.text = str(body)

	def json(self):
		return self.body


class Session:
	"""Answers POSTs from a list, one per request, and remembers what was sent."""

	def __init__(self, *responses):
		self.responses, self.calls = list(responses), []

	def post(self, url, json=None, headers=None, timeout=None):
		self.calls.append((url, json, headers))
		r = self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]
		return r if isinstance(r, Resp) else Resp(r)


def element(i, j, seconds_=60, metres=900, **extra):
	e = {"duration": f"{seconds_}s", "distanceMeters": metres, "condition": "ROUTE_EXISTS", **extra}
	if i:
		e["originIndex"] = i  # Google leaves out zero values
	if j:
		e["destinationIndex"] = j
	return e


class TestGoogleMatrix(UnitTestCase):
	def engine(self, session, **kw):
		return GoogleRoutes("KEY", session=session, sleep=lambda s: None, **kw)

	def test_the_request_asks_for_the_cheapest_kind_of_answer(self):
		session = Session([element(0, 0)])
		self.engine(session).matrix([A], [B], "car")
		url, body, headers = session.calls[0]
		self.assertTrue(url.endswith("/distanceMatrix/v2:computeRouteMatrix"))
		self.assertEqual(
			body["routingPreference"], "TRAFFIC_UNAWARE"
		)  # the cheapest tier, and no double traffic
		self.assertEqual(
			body["origins"][0]["waypoint"]["location"]["latLng"], {"latitude": 32.78, "longitude": -96.8}
		)
		self.assertEqual(headers["X-Goog-Api-Key"], "KEY")
		self.assertIn("duration", headers["X-Goog-FieldMask"])

	def test_pairs_arrive_in_any_order_and_zero_indexes_are_missing(self):
		rows = [element(1, 1, 120, 2000), element(0, 0, 0, 0), element(0, 1, 60, 900), element(1, 0, 70, 950)]
		sec, met = read_matrix(rows, 2, 2)
		self.assertEqual(sec, [[0.0, 60.0], [70.0, 120.0]])
		self.assertEqual(met, [[0, 900], [950, 2000]])

	def test_no_road_and_failed_pairs_stay_none(self):
		rows = [
			element(0, 0),
			{"originIndex": 0, "destinationIndex": 1, "condition": "ROUTE_NOT_FOUND"},
			element(1, 0, status={"code": 3}),
		]
		sec, _ = read_matrix(rows, 2, 2)
		self.assertEqual(sec[0][1], None)
		self.assertEqual(sec[1][0], None)
		self.assertEqual(sec[1][1], None)  # never answered

	def test_durations_are_read_from_google_text(self):
		self.assertEqual((seconds("1234s"), seconds("12.5s"), seconds(None)), (1234.0, 12.5, 0.0))

	def test_a_busy_minute_is_retried_after_a_pause(self):
		pauses = []
		session = Session(
			Resp({"error": {"status": "RESOURCE_EXHAUSTED", "message": "slow down"}}, 429), [element(0, 0)]
		)
		engine = GoogleRoutes("KEY", session=session, sleep=pauses.append)
		engine.matrix([A], [B], "car")
		self.assertEqual(pauses, [5])
		self.assertEqual(len(session.calls), 2)

	def test_a_refused_key_gets_a_plain_message(self):
		body = {
			"error": {
				"code": 403,
				"status": "PERMISSION_DENIED",
				"message": "Routes API has not been used in project 1 before",
			}
		}
		with self.assertRaises(RoadError) as ctx:
			self.engine(Session(Resp(body, 403))).matrix([A], [B], "car")
		message = str(ctx.exception)
		self.assertIn("Routes API has not been used", message)
		self.assertIn("billing", message)

	def test_a_daily_quota_stops_retries(self):
		body = [{"error": {"status": "RESOURCE_EXHAUSTED", "message": "Quota exceeded for requests per day"}}]
		session = Session(Resp(body, 429))
		with self.assertRaises(DailyLimitError):
			GoogleRoutes("KEY", session=session, sleep=lambda s: None).matrix([A], [B], "car")

	def test_a_missing_key_is_reported_before_any_request(self):
		session = Session([])
		with self.assertRaises(RoadError):
			GoogleRoutes("", session=session).matrix([A], [B], "car")
		self.assertEqual(session.calls, [])

	def test_the_monthly_limit_stops_the_request_before_it_is_sent(self):
		class Full:
			def take(self, n):
				raise BudgetError("used up")

		session = Session([element(0, 0)])
		with self.assertRaises(BudgetError):
			GoogleRoutes("KEY", session=session, meter=Full()).matrix([A], [B], "car")
		self.assertEqual(session.calls, [])

	def test_every_element_is_counted(self):
		taken = []
		session = Session([element(0, 0)])
		GoogleRoutes("KEY", session=session, meter=SimpleNamespace(take=taken.append)).matrix(
			[A, B], [A, B, C], "car"
		)
		self.assertEqual(taken, [6])  # 2 origins x 3 destinations


class TestGoogleRoutes(UnitTestCase):
	def google_line(self, points):
		return {"polyline": {"encodedPolyline": polyline.encode(points, 5)}}  # Google uses 5 digits

	def test_a_route_line_is_converted_to_the_six_digits_RouteWise_uses(self):
		leg = {**self.google_line([A, B]), "duration": "300s", "distanceMeters": 4200}
		session = Session({"routes": [{"legs": [leg]}]})
		[out] = GoogleRoutes("KEY", session=session).route([A, B], "car")
		for got, want in zip(polyline.decode(out.shape), [A, B], strict=True):
			self.assertAlmostEqual(got[0], want[0], places=4)
			self.assertAlmostEqual(got[1], want[1], places=4)
		self.assertEqual((out.sec, out.metres), (300, 4200))
		self.assertEqual(session.calls[0][1]["routingPreference"], "TRAFFIC_UNAWARE")

	def test_a_long_route_is_cut_so_each_request_stays_in_the_cheap_tier(self):
		points = [(32.0 + i * 0.01, -96.0) for i in range(25)]

		class Cut(Session):
			def post(self, url, json=None, headers=None, timeout=None):
				n = len(json.get("intermediates", [])) + 2
				self.calls.append((url, json, headers))
				return Resp({"routes": [{"legs": [{"duration": "60s", "distanceMeters": 500}] * (n - 1)}]})

		session = Cut()
		legs = GoogleRoutes("KEY", session=session).route(points, "car")
		self.assertEqual(len(legs), 24)
		self.assertEqual(len(session.calls), 3)
		self.assertLessEqual(max(len(c[1].get("intermediates", [])) for c in session.calls), 10)

	def test_no_road_is_an_error_not_an_empty_route(self):
		with self.assertRaises(RoadError):
			GoogleRoutes("KEY", session=Session({})).route([A, B], "car")

	def test_straight_lines_are_used_when_route_lines_are_not_drawn(self):
		engine = GoogleRoutes("KEY", session=Session({}))  # draws_routes is off by default
		self.assertFalse(engine.draws_routes)
		from routewise.roads.estimate import Estimator

		legs, flags = LegShapes(engine, "google:car:1", Estimator(), DictLegStore()).legs([A, B, C], "car")
		self.assertEqual(len(legs), 2)
		self.assertEqual(flags, [False, False])  # by design, not a failure
		self.assertEqual(engine.client.http.calls if hasattr(engine.client.http, "calls") else [], [])

	def test_google_lines_are_asked_for_when_the_setting_is_on(self):
		leg = {**self.google_line([A, B]), "duration": "60s", "distanceMeters": 100}
		session = Session({"routes": [{"legs": [leg]}]})
		engine = GoogleRoutes("KEY", session=session, draw_routes=True)
		from routewise.roads.estimate import Estimator

		LegShapes(engine, "google:car:1", Estimator(), DictLegStore()).legs([A, B], "car")
		self.assertEqual(len(session.calls), 1)


class TestGoogleTraffic(UnitTestCase):
	def rows(self, busy, free, n=2):
		return [
			{
				"originIndex": i,
				"destinationIndex": j,
				"duration": f"{busy}s",
				"staticDuration": f"{free}s",
				"condition": "ROUTE_EXISTS",
			}
			for i in range(n)
			for j in range(n)
			if i != j
		]

	def test_one_request_per_period_gives_the_slow_down(self):
		session = Session(self.rows(780, 600), self.rows(900, 600))
		out = GoogleTraffic("KEY", session=session).factors(
			[A, B], [(7 * H, 9 * H), (16 * H, 18 * H)], lambda s: f"T{s}"
		)
		self.assertEqual(out, [1.3, 1.5])
		self.assertEqual(len(session.calls), 2)  # no free-flow baseline needed: Google sends both times
		body = session.calls[0][1]
		self.assertEqual(body["routingPreference"], "TRAFFIC_AWARE")
		self.assertEqual(body["departureTime"], f"T{8 * H}")  # the middle of the period

	def test_pairs_without_a_road_are_ignored(self):
		rows = [
			*self.rows(780, 600),
			{"originIndex": 0, "destinationIndex": 0, "condition": "ROUTE_NOT_FOUND"},
		]
		self.assertEqual(
			GoogleTraffic("KEY", session=Session(rows)).factors([A, B], [(0, H)], lambda s: "T"), [1.3]
		)

	def test_it_needs_two_points(self):
		with self.assertRaises(RoadError):
			GoogleTraffic("KEY", session=Session([])).factors([A], [(0, H)], lambda s: "T")

	def test_the_number_of_requests_is_one_per_period(self):
		self.assertEqual(GoogleTraffic.requests_for([(0, 1), (1, 2), (2, 3)]), 3)

	def test_the_elements_are_counted_against_the_limit(self):
		taken = []
		GoogleTraffic(
			"KEY", session=Session(self.rows(600, 600)), meter=SimpleNamespace(take=taken.append)
		).factors([A, B, C], [(0, H)], lambda s: "T")
		self.assertEqual(taken, [9])  # 3 x 3


class TestGoogleSettings(SettingsGuard, IntegrationTestCase):
	def test_the_monthly_limit_is_enforced_and_counted(self):
		meter = Meter(10)
		frappe.cache.delete_value(meter.key())
		meter.take(6)
		self.assertEqual(meter.used(), 6)
		with self.assertRaises(BudgetError) as ctx:
			meter.take(6)
		self.assertIn("monthly Google limit", str(ctx.exception))
		self.assertEqual(meter.used(), 6)  # the refused request was not counted
		frappe.cache.delete_value(meter.key())

	def test_no_limit_means_no_stop(self):
		meter = Meter(0)
		frappe.cache.delete_value(meter.key())
		meter.take(10**6)
		frappe.cache.delete_value(meter.key())

	def test_the_factory_builds_google_from_settings(self):
		from routewise.roads import factory

		settings = SimpleNamespace(
			road_engine="Google Maps",
			engine_url="",
			request_timeout_sec=0,
			max_matrix_pairs=0,
			google_monthly_limit=500,
			google_draw_routes=0,
			road_data_version=3,
			get_password=lambda field, raise_exception=True: "KEY",
		)
		engine = factory.get_engine(settings)
		self.assertIsInstance(engine, GoogleRoutes)
		self.assertEqual(
			(engine.max_pairs, engine.draws_routes, engine.client.meter.limit), (625, False, 500)
		)
		self.assertEqual(factory.cache_prefix(engine, "car", settings), "google:car:3")
		settings.get_password = lambda field, raise_exception=True: ""
		with self.assertRaises(RoadError):
			factory.get_engine(settings)

	def test_lines_source_tells_straight_lines_by_design_from_a_failure(self):
		from routewise.roads import factory

		google, ors = GoogleRoutes("K"), mock.Mock(draws_routes=True)
		with mock.patch.object(factory, "get_engine", return_value=google):
			self.assertEqual(factory.lines_source(True), "Times only")
			self.assertEqual(factory.lines_source(False), "Partly estimated")
		with mock.patch.object(factory, "get_engine", return_value=ors):
			self.assertEqual(factory.lines_source(True), "Roads")

	def test_google_traffic_is_stored_with_google_as_the_source(self):
		from routewise.api import traffic

		s = frappe.get_doc("RouteWise Settings")
		s.traffic_mode, s.traffic_step_min = "Google typical traffic", "120"
		s.work_start, s.work_end = "08:00:00", "17:00:00"
		s.set("traffic_periods", [])
		s.save(ignore_permissions=True)
		with (
			mock.patch.object(
				traffic.GoogleTraffic, "factors", side_effect=lambda points, periods, at: [1.2] * len(periods)
			),
			mock.patch.object(traffic, "sample_points", return_value=[A, B]),
		):
			result = traffic.refresh()
		self.assertTrue(result["ok"])
		rows = frappe.get_doc("RouteWise Settings").traffic_periods
		self.assertEqual({r.source for r in rows}, {"Google"})
		self.assertEqual(result["requests"], 7)  # 06:00 to 20:00 in 120-minute steps, one request each
		self.assertEqual(len(rows), 1)  # every step has the same slow-down, so they are joined

	def test_the_setup_state_has_the_google_values_without_the_key(self):
		from routewise.api import setup

		state = setup.get_state()
		self.assertIn("google_key_hint", state["settings"])
		self.assertNotIn("google_api_key", state["settings"])
		self.assertEqual(set(state["google"]), {"used", "limit", "tiles_used", "tiles_limit"})
