# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Regression tests for the problems found in the production audit of December 2026."""

from types import SimpleNamespace
from unittest import mock

import frappe
import requests
from frappe.tests import IntegrationTestCase, UnitTestCase

from routewise import install
from routewise.api import board, maps, setup, tech
from routewise.customers import notify
from routewise.roads import factory, geocode, pins
from routewise.roads.google import BASE as GOOGLE_BASE
from routewise.roads.google import GoogleRoutes
from routewise.roads.valhalla import Valhalla
from routewise.tests.helpers import SettingsGuard
from routewise.tests.test_customers_and_proof import SENDMAIL, CustomerCase


def fake_settings(**values):
	keys = values.pop("keys", {})
	base = {
		"request_timeout_sec": 5,
		"max_matrix_pairs": 0,
		"google_monthly_limit": 0,
		"google_draw_routes": 0,
	}
	return SimpleNamespace(**{**base, **values}, get_password=lambda f, raise_exception=False: keys.get(f))


class TestKeysStayWithTheirService(UnitTestCase):
	def test_google_never_uses_the_address_of_a_self_hosted_engine(self):
		s = fake_settings(
			road_engine="Google Maps", engine_url="http://valhalla:8002", keys={"google_api_key": "K"}
		)
		self.assertEqual(factory.get_engine(s).client.base, GOOGLE_BASE)

	def test_the_saved_key_goes_only_to_the_saved_address(self):
		s = fake_settings(engine_url="", keys={"google_api_key": "SAVED"})
		self.assertEqual(setup._saved_key(s, "Google Maps", ""), "SAVED")
		self.assertEqual(setup._saved_key(s, "Google Maps", "https://attacker.example"), "")

	def test_google_blocks_never_grow_past_googles_limit(self):
		s = fake_settings(max_matrix_pairs=2500)
		self.assertEqual(factory._limit(GoogleRoutes("K"), s).max_pairs, GoogleRoutes.max_pairs)
		self.assertEqual(factory._limit(Valhalla("http://v"), s).max_pairs, 2500)
		big = fake_settings(max_matrix_pairs=10000)
		self.assertEqual(factory._limit(Valhalla("http://v"), big).max_pairs, 10000)


class TestEngineAddress(SettingsGuard, IntegrationTestCase):
	def test_switching_engine_forgets_the_old_server_address(self):
		s = frappe.get_doc("RouteWise Settings")
		s.road_engine, s.engine_url = "Valhalla", "http://valhalla:8002"
		s.save()
		s.road_engine = "OpenRouteService"
		s.save()
		self.assertFalse(s.engine_url)

	def test_a_new_address_typed_with_the_switch_is_kept(self):
		s = frappe.get_doc("RouteWise Settings")
		s.road_engine, s.engine_url = "Valhalla", "http://valhalla:8002"
		s.save()
		s.road_engine, s.engine_url = "OSRM", "http://osrm:5000"
		s.save()
		self.assertEqual(s.engine_url, "http://osrm:5000")


class TestGeocoderOutage(SettingsGuard, IntegrationTestCase):
	def setUp(self):
		super().setUp()
		frappe.db.set_single_value("RouteWise Settings", "geocoder", "Photon")
		self.address = frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": "RW audit outage",
				"address_type": "Shipping",
				"address_line1": "1 Nowhere Lane",
				"city": "Testville",
				"country": frappe.db.get_value("Country", {}, "name"),
			}
		).insert(ignore_permissions=True)

	def test_an_outage_is_not_saved_as_not_found(self):
		down = mock.patch(
			"routewise.roads.geocode.requests.get", side_effect=requests.ConnectionError("down")
		)
		with down:
			self.assertFalse(pins.find_pin(self.address.name))
		self.assertIn(
			frappe.db.get_value("Address", self.address.name, "rw_pin_status"), (None, "", "Not set")
		)

	def test_an_outage_is_not_cached(self):
		with mock.patch("routewise.roads.geocode.requests.get", side_effect=requests.ConnectionError("down")):
			with self.assertRaises(geocode.GeocoderDown):
				geocode.search("1 Nowhere Lane Testville")
		found = [{"label": "1 Nowhere Lane", "lat": 1.0, "lng": 2.0}]
		with mock.patch.dict(geocode.PROVIDERS, {"photon": lambda *a: found, "nominatim": lambda *a: []}):
			self.assertEqual(geocode.search("1 Nowhere Lane Testville"), found)

	def test_an_error_answer_counts_as_no_answer(self):
		def error_dict(*args):
			return {"error": "rate limited"}["features"]  # what an error payload does to the parser

		with mock.patch.dict(
			geocode.PROVIDERS,
			{"photon": error_dict, "nominatim": lambda *a: [r["lat"] for r in {"error": "x"}]},
		):
			with self.assertRaises(geocode.GeocoderDown):
				geocode.search("2 Error Street Testville")


class TestMapIsForRouteWiseUsers(IntegrationTestCase):
	def test_a_portal_user_cannot_use_the_map(self):
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": "rw.audit.portal@example.com",
				"first_name": "Portal",
				"user_type": "Website User",
				"send_welcome_email": 0,
			}
		).insert(ignore_permissions=True)
		self.addCleanup(frappe.set_user, frappe.session.user)
		frappe.set_user(user.name)
		with self.assertRaises(frappe.PermissionError):
			maps.report_tiles(5000)
		with self.assertRaises(frappe.PermissionError):
			maps.get_map_config()


class TestTrackingLink(UnitTestCase):
	def test_the_link_is_made_with_a_post_so_its_token_is_saved(self):
		methods = frappe.allowed_http_methods_for_whitelisted_func.get(board.tracking_link)
		self.assertEqual(tuple(methods or ()), ("POST",))


class TestCustomerSms(UnitTestCase):
	def test_sms_goes_through_the_gateway_without_the_per_user_check(self):
		with (
			mock.patch("frappe.core.doctype.sms_settings.sms_settings._send_sms") as gateway,
			mock.patch("frappe.core.doctype.sms_settings.sms_settings.check_sms_permission") as check,
		):
			notify.send_sms("+15550100", "On the way")
		gateway.assert_called_once()
		check.assert_not_called()


class TestStopsOnlyMoveForward(CustomerCase):
	def test_a_finished_stop_cannot_go_back_and_the_customer_gets_one_message(self):
		route, stop = self.first_stop()
		with mock.patch(SENDMAIL) as send:
			tech.update_stop_status(route, stop["seq"], "On the way")
			tech.update_stop_status(route, stop["seq"], "Done", note="Fixed the pump")
			again = tech.update_stop_status(route, stop["seq"], "On the way")
		self.assertTrue(again.get("ignored"))
		on_the_way = [c for c in send.call_args_list if "customer" in c.kwargs["recipients"][0]]
		self.assertEqual(len(on_the_way), 2)  # one "on the way", one "done"
		self.assertEqual(frappe.db.get_value("Service Job", stop["job_id"], "status"), "Done")

	def test_done_without_a_note_keeps_the_jobs_notes(self):
		route, stop = self.first_stop()
		frappe.db.set_value("Service Job", stop["job_id"], "notes", "Gate code 1234")
		with mock.patch(SENDMAIL):
			tech.update_stop_status(route, stop["seq"], "Done")
		self.assertEqual(frappe.db.get_value("Service Job", stop["job_id"], "notes"), "Gate code 1234")


class TestUninstall(IntegrationTestCase):
	def test_uninstall_takes_the_routewise_roles_out_of_erpnext(self):
		install.ensure_permissions()
		install.remove_permissions()
		left = frappe.get_all(
			"Custom DocPerm",
			filters={"parent": ("in", list(install.ERPNEXT_ACCESS)), "role": ("in", install.ROLES)},
		)
		self.assertEqual(left, [])

	def test_an_unchanged_copy_of_the_standard_rules_is_removed(self):
		install.ensure_permissions()
		install.remove_permissions()
		self.assertFalse(frappe.db.exists("Custom DocPerm", {"parent": "Holiday List"}))
