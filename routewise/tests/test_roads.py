# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

from itertools import pairwise

from frappe.tests import UnitTestCase

from routewise.roads import polyline
from routewise.roads.base import RoadEngine, RoadError
from routewise.roads.cache import DictStore
from routewise.roads.estimate import Estimator
from routewise.roads.matrix import MatrixBuilder
from routewise.roads.openrouteservice import OpenRouteService
from routewise.roads.osrm import OSRM
from routewise.roads.route_shapes import DictLegStore, LegShapes
from routewise.roads.valhalla import Valhalla

POINTS = [(48.85 + i * 0.01, 2.35 + i * 0.01) for i in range(7)]


class FakeEngine(RoadEngine):
	name = "fake"

	def __init__(self, max_pairs=2500, fail=False):
		self.max_pairs, self.fail, self.calls = max_pairs, fail, 0

	def matrix(self, sources, targets, profile):
		self.calls += 1
		if self.fail:
			raise RoadError("down")
		return (
			[[round(abs(a[0] - b[0]) * 1e4) for b in targets] for a in sources],
			[[round(abs(a[0] - b[0]) * 1e5) for b in targets] for a in sources],
		)


class FakeResponse:
	def __init__(self, payload, status=200):
		self.payload, self.status_code, self.text = payload, status, str(payload)

	def json(self):
		return self.payload


class FakeSession:
	def __init__(self, payload, status=200):
		self.payload, self.status, self.sent = payload, status, []

	def post(self, url, json=None, **kw):
		self.sent.append((url, json))
		return FakeResponse(self.payload, self.status)


class TestPolyline(UnitTestCase):
	def test_round_trip(self):
		pts = [(48.858844, 2.294351), (48.8606, 2.3376), (-33.8568, 151.2153)]
		out = polyline.decode(polyline.encode(pts))
		for a, b in zip(pts, out, strict=True):
			self.assertAlmostEqual(a[0], b[0], places=6)
			self.assertAlmostEqual(a[1], b[1], places=6)


class TestMatrixBuilder(UnitTestCase):
	def builder(self, engine, store=None):
		return MatrixBuilder(engine, "fake:car:1", Estimator(), store or DictStore())

	def test_second_build_uses_cache_only(self):
		engine, store = FakeEngine(), DictStore()
		first = self.builder(engine, store).build(POINTS, "car")
		calls = engine.calls
		second = self.builder(engine, store).build(POINTS, "car")
		self.assertEqual(engine.calls, calls)
		self.assertEqual(first.seconds, second.seconds)
		self.assertEqual(second.source, "Roads")

	def test_blocks_respect_max_pairs(self):
		engine = FakeEngine(max_pairs=9)  # 3 x 3 blocks
		self.builder(engine).build(POINTS, "car")
		self.assertGreater(engine.calls, 1)

	def test_engine_down_falls_back_to_estimates(self):
		result = self.builder(FakeEngine(fail=True)).build(POINTS, "car")
		self.assertEqual(result.source, "Partly estimated")
		self.assertGreater(result.seconds[0][6], 0)
		self.assertEqual(result.seconds[3][3], 0)

	def test_failed_pairs_are_not_cached(self):
		store = DictStore()
		self.builder(FakeEngine(fail=True), store).build(POINTS, "car")
		engine = FakeEngine()
		result = self.builder(engine, store).build(POINTS, "car")
		self.assertGreater(engine.calls, 0)
		self.assertEqual(result.source, "Roads")

	def test_no_road_becomes_unreachable(self):
		class Holes(FakeEngine):
			def matrix(self, s, t, p):
				sec, met = super().matrix(s, t, p)
				sec[0][1] = met[0][1] = None
				return sec, met

		result = self.builder(Holes()).build(POINTS[:3], "car")
		self.assertEqual(result.seconds[0][1], 10**6)


class TestAdapters(UnitTestCase):
	def test_ors_matrix_request_and_parse(self):
		session = FakeSession({"durations": [[0, 60]], "distances": [[0, 900]]})
		ors = OpenRouteService("key", session=session)
		sec, met = ors.matrix([(1, 2)], [(3, 4)], "truck")
		self.assertEqual((sec, met), ([[0, 60]], [[0, 900]]))
		url, body = session.sent[0]
		self.assertTrue(url.endswith("/v2/matrix/driving-hgv"))
		self.assertEqual(body["locations"], [[2, 1], [4, 3]])
		self.assertEqual(body["destinations"], [1])

	def test_ors_route_splits_into_legs(self):
		coords = [[2.0, 1.0], [2.1, 1.1], [2.2, 1.2], [2.3, 1.3]]
		feature = {
			"geometry": {"coordinates": coords},
			"properties": {
				"way_points": [0, 2, 3],
				"segments": [
					{
						"duration": 100,
						"distance": 2000,
						"steps": [{"instruction": "Go", "distance": 2000, "duration": 100}],
					},
					{"duration": 50, "distance": 900, "steps": []},
				],
			},
		}
		legs = OpenRouteService("k", session=FakeSession({"features": [feature]})).route([(1, 2)] * 3, "car")
		self.assertEqual([l.sec for l in legs], [100, 50])
		self.assertEqual(len(polyline.decode(legs[0].shape)), 3)
		self.assertEqual(legs[0].steps[0]["text"], "Go")

	def test_ors_error_status_raises(self):
		ors = OpenRouteService("k", session=FakeSession({}, status=403))
		with self.assertRaises(RoadError):
			ors.matrix([(1, 2)], [(3, 4)], "car")

	def test_valhalla_matrix_and_no_road(self):
		cells = [[{"time": 10, "distance": 1.5}, {"time": None, "distance": None}]]
		val = Valhalla("http://v", session=FakeSession({"sources_to_targets": cells}))
		sec, met = val.matrix([(1, 2)], [(3, 4), (5, 6)], "car")
		self.assertEqual(sec, [[10, None]])
		self.assertEqual(met, [[1500, None]])

	def test_valhalla_route_legs(self):
		trip = {
			"trip": {
				"legs": [
					{
						"shape": polyline.encode([(1, 2), (1.1, 2.1)]),
						"summary": {"time": 30, "length": 1.2},
						"maneuvers": [{"instruction": "Turn", "length": 1.2, "time": 30}],
					}
				]
			}
		}
		legs = Valhalla("http://v", session=FakeSession(trip)).route([(1, 2), (1.1, 2.1)], "truck")
		self.assertEqual((legs[0].sec, legs[0].metres), (30, 1200))


class TestLegShapes(UnitTestCase):
	def test_cached_after_first_fetch_and_estimate_on_failure(self):
		class Eng(FakeEngine):
			def route(self, points, profile):
				self.calls += 1
				return [Estimator().leg(a, b) for a, b in pairwise(points)]

		engine, store = Eng(), DictLegStore()
		shapes = LegShapes(engine, "p", Estimator(), store)
		shapes.legs(POINTS[:3], "car")
		shapes.legs(POINTS[:3], "car")
		self.assertEqual(engine.calls, 1)

		class Down(FakeEngine):
			def route(self, points, profile):
				raise RoadError("down")

		legs, flags = LegShapes(Down(), "q", Estimator(), DictLegStore()).legs(POINTS[:3], "car")
		self.assertEqual(flags, [True, True])
		self.assertEqual(len(legs), 2)


class TestRouteFailures(UnitTestCase):
	def test_ors_directions_snap_without_a_distance_limit(self):
		feature = {
			"geometry": {"coordinates": [[2.0, 1.0], [2.1, 1.1]]},
			"properties": {"way_points": [0, 1], "segments": [{"duration": 5, "distance": 9, "steps": []}]},
		}
		session = FakeSession({"features": [feature]})
		OpenRouteService("k", session=session).route([(1, 2), (1.1, 2.1)], "car")
		self.assertEqual(session.sent[0][1]["radiuses"], [-1, -1])

	def test_one_bad_point_only_affects_its_own_legs(self):
		class Picky(FakeEngine):
			bad = (POINTS[2][0], POINTS[2][1])

			def route(self, points, profile):
				if any((p[0], p[1]) == self.bad for p in points):
					raise RoadError("no road near point")
				return [Estimator().leg(a, b) for a, b in pairwise(points)]

		legs, flags = LegShapes(Picky(), "z", Estimator(), DictLegStore()).legs(POINTS[:5], "car")
		self.assertEqual(flags, [False, True, True, False])
		self.assertEqual(len(legs), 4)


class SeqSession:
	"""Answers with a list of responses, one per call."""

	def __init__(self, *responses):
		self.responses, self.calls = list(responses), 0

	def post(self, url, json=None, **kw):
		self.calls += 1
		return self.responses.pop(0)


class TestOrsRetry(UnitTestCase):
	def ors(self, *responses):
		self.slept = []
		return OpenRouteService("k", session=SeqSession(*responses), sleep=self.slept.append)

	def test_rate_limit_is_retried_then_succeeds(self):
		ors = self.ors(FakeResponse({}, 429), FakeResponse({"durations": [[0]], "distances": [[0]]}))
		self.assertEqual(ors.matrix([(1, 2)], [(1, 2)], "car")[0], [[0]])
		self.assertEqual(len(self.slept), 1)

	def test_daily_quota_is_not_retried(self):
		resp = FakeResponse({}, 429)
		resp.text = '{"error":"Quota exceeded for the day"}'
		ors = self.ors(resp)
		with self.assertRaises(RoadError) as ctx:
			ors.matrix([(1, 2)], [(1, 2)], "car")
		self.assertIn("daily limit", str(ctx.exception))
		self.assertEqual(self.slept, [])

	def test_gives_up_after_the_attempts(self):
		ors = self.ors(*[FakeResponse({}, 503) for _ in range(4)])
		with self.assertRaises(RoadError):
			ors.matrix([(1, 2)], [(1, 2)], "car")
		self.assertEqual(len(self.slept), 3)

	def test_a_client_error_is_not_retried(self):
		ors = self.ors(FakeResponse({}, 404))
		with self.assertRaises(RoadError):
			ors.matrix([(1, 2)], [(1, 2)], "car")
		self.assertEqual(self.slept, [])


class TestDailyLimit(UnitTestCase):
	def test_a_daily_limit_gives_one_message_and_no_leg_by_leg_calls(self):
		from routewise.roads.base import DailyLimitError

		class Over(FakeEngine):
			def route(self, points, profile):
				self.calls += 1
				raise DailyLimitError("daily limit")

		engine = Over()
		legs, flags = LegShapes(engine, "d", Estimator(), DictLegStore()).legs(POINTS[:5], "car")
		self.assertEqual(engine.calls, 1)  # not one call per leg
		self.assertEqual(flags, [True] * 4)
		self.assertEqual(len(legs), 4)

	def test_ors_raises_the_daily_limit_error(self):
		from routewise.roads.base import DailyLimitError

		resp = FakeResponse({}, 429)
		resp.text = "Quota exceeded"
		ors = OpenRouteService("k", session=SeqSession(resp), sleep=lambda s: None)
		with self.assertRaises(DailyLimitError):
			ors.matrix([(1, 2)], [(1, 2)], "car")


class OsrmSession:
	"""Answers OSRM GET requests with canned JSON and remembers what was asked."""

	def __init__(self, payload, status=200):
		self.payload, self.status, self.sent = payload, status, []

	def get(self, url, params=None, **kw):
		self.sent.append((url, params))
		return FakeResponse(self.payload, self.status)


class TestOsrm(UnitTestCase):
	def test_matrix_asks_with_lon_lat_and_index_lists(self):
		session = OsrmSession({"code": "Ok", "durations": [[0, 60.4]], "distances": [[0, 900.7]]})
		sec, met = OSRM("http://osrm:5000/", session=session).matrix([(48.85, 2.35)], [(48.86, 2.36)], "car")
		url, params = session.sent[0]
		self.assertEqual(url, "http://osrm:5000/table/v1/driving/2.350000,48.850000;2.360000,48.860000")
		self.assertEqual((params["sources"], params["destinations"]), ("0", "1"))
		self.assertEqual(sec, [[0, 60.4]])
		self.assertEqual(met, [[0, 900]])

	def test_unreachable_pairs_stay_none(self):
		session = OsrmSession({"code": "Ok", "durations": [[None]], "distances": [[None]]})
		sec, met = OSRM("http://osrm", session=session).matrix([(1, 2)], [(3, 4)], "truck")
		self.assertEqual((sec, met), ([[None]], [[None]]))

	def test_route_joins_step_lines_into_one_shape_per_leg(self):
		a, b, c = (48.85, 2.35), (48.86, 2.35), (48.86, 2.36)
		steps = [
			{
				"name": "Main St",
				"distance": 1100,
				"duration": 100,
				"geometry": polyline.encode([a, b]),
				"maneuver": {"type": "depart", "bearing_after": 0},
			},
			{
				"name": "High Rd",
				"distance": 700,
				"duration": 60,
				"geometry": polyline.encode([b, c]),
				"maneuver": {"type": "turn", "modifier": "right"},
			},
			{
				"name": "",
				"distance": 0,
				"duration": 0,
				"geometry": polyline.encode([c, c]),
				"maneuver": {"type": "arrive"},
			},
		]
		session = OsrmSession(
			{"code": "Ok", "routes": [{"legs": [{"distance": 1800, "duration": 160, "steps": steps}]}]}
		)
		[leg] = OSRM("http://osrm", session=session).route([a, c], "car")
		self.assertEqual(polyline.decode(leg.shape), [a, b, c])  # b is not repeated
		self.assertEqual((leg.sec, leg.metres), (160, 1800))
		self.assertEqual(
			[s["text"] for s in leg.steps],
			["Head north on Main St", "Turn right onto High Rd", "Arrive at the destination"],
		)

	def test_snap_gives_the_distance_or_none(self):
		near = OSRM("http://osrm", session=OsrmSession({"code": "Ok", "waypoints": [{"distance": 41.6}]}))
		self.assertEqual(near.snap((1, 2), "car"), 41)
		none = OSRM("http://osrm", session=OsrmSession({"code": "NoSegment", "message": "x"}, 400))
		self.assertIsNone(none.snap((1, 2), "car"))

	def test_check_accepts_a_server_that_answers_and_rejects_one_that_does_not(self):
		OSRM("http://osrm", session=OsrmSession({"code": "NoSegment"}, 400)).check()
		with self.assertRaises(RoadError):
			OSRM("http://osrm", session=OsrmSession({"code": "InvalidQuery", "message": "bad"}, 400)).check()

	def test_errors_are_plain_road_errors(self):
		import requests

		class Down:
			def get(self, *a, **k):
				raise requests.ConnectionError("refused")

		with self.assertRaises(RoadError) as ctx:
			OSRM("http://osrm", session=Down()).matrix([(1, 2)], [(3, 4)], "car")
		self.assertIn("unreachable", str(ctx.exception))
		too_big = OSRM("http://osrm", session=OsrmSession({"code": "TooBig"}, 400))
		with self.assertRaises(RoadError) as ctx:
			too_big.matrix([(1, 2)], [(3, 4)], "car")
		self.assertIn("max-table-size", str(ctx.exception))

	def test_it_works_through_the_matrix_builder(self):
		class Table(OsrmSession):
			def get(self, url, params=None, **kw):
				n = len(params["sources"].split(";"))
				m = len(params["destinations"].split(";"))
				self.sent.append((url, params))
				return FakeResponse(
					{"code": "Ok", "durations": [[30.0] * m] * n, "distances": [[500.0] * m] * n}
				)

		result = MatrixBuilder(
			OSRM("http://osrm", session=Table({})), "osrm:car:1", Estimator(), DictStore()
		).build(POINTS, "car")
		self.assertEqual(result.source, "Roads")
		self.assertEqual(result.seconds[0][1], 30)


class TestFactory(UnitTestCase):
	def settings(self, **kw):
		from types import SimpleNamespace

		base = {
			"road_engine": "OSRM",
			"engine_url": "http://osrm:5000",
			"request_timeout_sec": 0,
			"max_matrix_pairs": 0,
		}
		return SimpleNamespace(**{**base, **kw})

	def test_osrm_is_built_from_settings(self):
		from routewise.roads import factory

		engine = factory.get_engine(self.settings(max_matrix_pairs=400))
		self.assertIsInstance(engine, OSRM)
		self.assertEqual((engine.base, engine.max_pairs), ("http://osrm:5000", 400))
		self.assertEqual(
			factory.cache_prefix(engine, "car", self.settings(road_data_version=2)), "osrm:car:2"
		)

	def test_osrm_needs_a_url(self):
		from routewise.roads import factory

		with self.assertRaises(RoadError):
			factory.get_engine(self.settings(engine_url=""))


class TestOrsMessages(UnitTestCase):
	def ors(self, payload, status):
		resp = FakeResponse(payload, status)
		resp.text = str(payload)
		return OpenRouteService("k", session=SeqSession(resp), sleep=lambda s: None)

	def test_a_refused_key_gets_a_plain_message(self):
		with self.assertRaises(RoadError) as ctx:
			self.ors({"error": "Access to this API has been disallowed"}, 403).matrix(
				[(1, 2)], [(1, 2)], "car"
			)
		message = str(ctx.exception)
		self.assertIn("refused the API key", message)
		self.assertIn("Access to this API has been disallowed", message)
		self.assertNotIn("{", message)

	def test_other_errors_show_the_service_message(self):
		with self.assertRaises(RoadError) as ctx:
			self.ors({"error": {"code": 2010, "message": "Could not find routable point"}}, 404).matrix(
				[(1, 2)], [(1, 2)], "car"
			)
		self.assertIn("Could not find routable point", str(ctx.exception))
