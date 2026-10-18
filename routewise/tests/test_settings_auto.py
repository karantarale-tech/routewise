# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase, UnitTestCase
from frappe.utils import add_to_date, now_datetime

from routewise.api import setup, traffic
from routewise.planning.units import auto_time_limit
from routewise.roads import factory, status
from routewise.roads.estimate import haversine_m
from routewise.tests.helpers import SettingsGuard


class TestAutomaticValues(UnitTestCase):
	def test_solver_time_grows_with_the_day_but_has_limits(self):
		self.assertEqual(auto_time_limit(0, 0), 10)
		self.assertEqual(auto_time_limit(40, 20), 32)
		self.assertEqual(auto_time_limit(5000, 100), 120)

	def grid(self):
		pts = [(32.70 + i * 0.02, -96.90 + j * 0.02) for i in range(3) for j in range(3)]
		n = len(pts)
		metres = [[int(haversine_m(a, b) * 1.4) for b in pts] for a in pts]
		seconds = [[int(m / 10) for m in row] for row in metres]  # 10 m/s = 36 km/h
		return pts, seconds, metres, n

	def test_detour_and_speed_are_learned_from_real_answers(self):
		pts, seconds, metres, _ = self.grid()
		self.assertEqual(status.measure(pts, seconds, metres), (1.4, 36))

	def test_too_little_data_learns_nothing(self):
		pts, seconds, metres, _ = self.grid()
		self.assertIsNone(status.measure(pts[:3], [r[:3] for r in seconds[:3]], [r[:3] for r in metres[:3]]))

	def test_unreachable_pairs_are_ignored(self):
		pts, seconds, metres, n = self.grid()
		seconds = [[10**6 if (i + j) % 2 else seconds[i][j] for j in range(n)] for i in range(n)]
		self.assertEqual(status.measure(pts, seconds, metres), (1.4, 36))


class TestSettingsValues(SettingsGuard, IntegrationTestCase):
	def setUp(self):
		super().setUp()
		frappe.db.set_single_value(
			"RouteWise Settings", {"roads_checked_on": None, "estimate_learned_on": None}
		)

	def test_the_road_status_is_saved_and_not_rewritten_straight_away(self):
		status.record(False, "OpenRouteService daily limit reached.")
		first = frappe.db.get_single_value("RouteWise Settings", "roads_checked_on")
		self.assertFalse(frappe.db.get_single_value("RouteWise Settings", "roads_ok"))
		status.record(False, "OpenRouteService daily limit reached.")
		self.assertEqual(frappe.db.get_single_value("RouteWise Settings", "roads_checked_on"), first)
		status.record(True, "Road times received.")
		self.assertTrue(frappe.db.get_single_value("RouteWise Settings", "roads_ok"))

	def test_learned_estimates_are_kept_for_a_week(self):
		pts, seconds, metres = TestAutomaticValues.grid(self)[:3]
		status.learn_estimates(pts, seconds, metres)
		s = frappe.get_doc("RouteWise Settings")
		self.assertEqual((s.road_factor, s.average_speed_kmh), (1.4, 36))
		self.assertTrue(s.estimate_learned_on)
		status.learn_estimates(pts, [[v * 2 for v in r] for r in seconds], metres)  # would change the speed
		self.assertEqual(frappe.db.get_single_value("RouteWise Settings", "average_speed_kmh"), 36)
		frappe.db.set_single_value(
			"RouteWise Settings", "estimate_learned_on", add_to_date(now_datetime(), days=-8)
		)
		status.learn_estimates(pts, [[v * 2 for v in r] for r in seconds], metres)
		self.assertEqual(frappe.db.get_single_value("RouteWise Settings", "average_speed_kmh"), 18)

	def test_clearing_road_times_changes_the_cache_version(self):
		before = int(frappe.db.get_single_value("RouteWise Settings", "road_data_version") or 1)
		self.assertEqual(factory.clear_road_times(), before + 1)

	def test_the_setup_state_shows_what_is_saved_without_the_key(self):
		"""The key is faked on read. A test must never write a key: the demo site keeps its real ones in Settings."""
		from unittest import mock

		from frappe.model.document import Document

		real = Document.get_password

		def fake(doc, fieldname="password", raise_exception=True):
			if fieldname == "ors_api_key":
				return "abcdef1234567890"
			return real(doc, fieldname, raise_exception)

		with mock.patch.object(Document, "get_password", fake):
			state = setup.get_state()
		self.assertTrue(state["settings"]["ors_key_set"])
		self.assertEqual(state["settings"]["ors_key_hint"], "••••••••7890")
		self.assertNotIn("abcdef", str(state))
		self.assertNotIn("ors_api_key", state["settings"])
		self.assertNotIn("google_api_key", state["settings"])
		self.assertIn("ok", state["roads"])

	def test_manual_traffic_rows_are_saved_from_the_setup_page(self):
		traffic.save_traffic("Manual", "60", 1, "", [{"from": "07:00:00", "to": "09:00:00", "factor": 1.3}])
		state = setup.get_state()
		self.assertEqual(state["settings"]["traffic_mode"], "Manual")
		self.assertEqual(state["traffic"]["periods"][0]["factor"], 1.3)
		with self.assertRaises(frappe.ValidationError):
			traffic.save_traffic("Live", "60", 1)
