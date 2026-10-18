# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase

from routewise.api import maps
from routewise.tests.helpers import SettingsGuard


class TestGoogleTiles(SettingsGuard, IntegrationTestCase):
	def setUp(self):
		super().setUp()
		frappe.cache.delete_value(maps._key())
		self.addCleanup(lambda: frappe.cache.delete_value(maps._key()))
		self.addCleanup(frappe.set_user, frappe.session.user)

	def configure(self, provider="Google Maps", key="BROWSER-KEY", limit=100):
		s = frappe.get_doc("RouteWise Settings")
		s.map_provider, s.google_maps_browser_key, s.google_tiles_monthly_limit = provider, key, limit
		s.google_map_type, s.google_logo_url, s.tile_style_url_override = "satellite", "", ""
		s.save(ignore_permissions=True)
		return frappe.get_cached_doc("RouteWise Settings")

	def test_the_free_map_is_the_default(self):
		config = maps.map_config(self.configure(provider="OpenFreeMap"))
		self.assertIsNone(config["google"])
		self.assertTrue(config["light"].startswith("https://tiles.openfreemap.org/styles/"))
		self.assertEqual(config["notice"], "")

	def test_google_needs_a_key(self):
		self.assertIsNone(maps.map_config(self.configure(key=""))["google"])

	def test_google_is_used_when_it_is_set_up(self):
		google = maps.map_config(self.configure())["google"]
		self.assertEqual((google["key"], google["mapType"]), ("BROWSER-KEY", "satellite"))
		self.assertIn("-", google["language"] + "-")  # a language tag such as en or en-US

	def test_the_free_styles_are_still_given_as_a_fallback(self):
		config = maps.map_config(self.configure())
		self.assertIn("openfreemap", config["light"])
		self.assertIn("openfreemap", config["dark"])

	def test_tiles_are_counted_and_the_limit_stops_google(self):
		self.configure(limit=100)
		self.assertEqual(maps.report_tiles(60), {"used": 60, "limit": 100, "allowed": True})
		self.assertEqual(maps.report_tiles(40), {"used": 100, "limit": 100, "allowed": False})
		config = maps.map_config(self.configure(limit=100))
		self.assertIsNone(config["google"])  # back to the free map
		self.assertIn("limit", config["notice"])

	def test_no_limit_never_stops(self):
		self.configure(limit=0)
		self.assertTrue(maps.report_tiles(4000)["allowed"])
		self.assertIsNotNone(maps.map_config(self.configure(limit=0))["google"])

	def test_one_report_cannot_claim_a_huge_number(self):
		self.configure(limit=0)
		self.assertEqual(maps.report_tiles(10**9)["used"], maps.MAX_REPORT)
		self.assertEqual(maps.report_tiles(-5)["used"], maps.MAX_REPORT)  # negative counts as nothing

	def test_a_visitor_who_is_not_logged_in_cannot_report(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			maps.report_tiles(1)
		with self.assertRaises(frappe.PermissionError):
			maps.get_map_config()

	def test_the_server_key_is_never_sent_to_a_browser(self):
		from unittest import mock

		from frappe.model.document import Document

		real = Document.get_password

		def same_key(doc, fieldname="password", raise_exception=True):
			return "SERVER-KEY" if fieldname == "google_api_key" else real(doc, fieldname, raise_exception)

		s = self.configure(key="SERVER-KEY")
		with mock.patch.object(Document, "get_password", same_key):
			config = maps.map_config(s)
		self.assertIsNone(config["google"])
		self.assertIn("same as the server key", config["notice"])
		self.assertNotIn("SERVER-KEY", str(config))

	def test_saving_the_same_key_for_the_map_and_the_server_is_refused(self):
		from unittest import mock

		from frappe.model.document import Document

		real = Document.get_password

		def same_key(doc, fieldname="password", raise_exception=True):
			return "SERVER-KEY" if fieldname == "google_api_key" else real(doc, fieldname, raise_exception)

		s = frappe.get_doc("RouteWise Settings")
		s.google_maps_browser_key = "SERVER-KEY"
		with mock.patch.object(Document, "get_password", same_key), self.assertRaises(frappe.ValidationError):
			s.save(ignore_permissions=True)

	def test_the_setup_state_shows_the_tile_count(self):
		from routewise.api import setup

		self.configure(limit=100)
		maps.report_tiles(25)
		google = setup.get_state()["google"]
		self.assertEqual((google["tiles_used"], google["tiles_limit"]), (25, 100))
