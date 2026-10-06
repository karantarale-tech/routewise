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
