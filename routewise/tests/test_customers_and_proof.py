# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import base64
from datetime import datetime
from unittest import mock

import frappe
from frappe.tests import UnitTestCase

from routewise.api import board, tech
from routewise.customers import tracking
from routewise.tests.helpers import SettingsGuard
from routewise.tests.test_plan_flow import DAY
from routewise.tests.test_technician_and_setup import ANN, TechnicianCase
from routewise.www import track

SENDMAIL = "routewise.customers.notify.frappe.sendmail"
# The smallest valid PNG: one transparent pixel
PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="


class TestArrivalWindow(UnitTestCase):
	def test_window_starts_on_the_quarter_hour_before_the_arrival(self):
		self.assertEqual(tracking.eta_window(10 * 3600 + 7 * 60), (10 * 3600, 11 * 3600))

	def test_running_late_moves_the_window(self):
		start, end = tracking.eta_window(10 * 3600, late_min=30, width_min=120)
		self.assertEqual((start, end), (10 * 3600 + 1800, 12 * 3600 + 1800))

	def test_clock_follows_the_time_format(self):
		self.assertEqual(tracking.clock(14 * 3600 + 1800), "14:30")
		self.assertEqual(tracking.clock(14 * 3600 + 1800, "12 h"), "2:30 PM")
		self.assertEqual(tracking.clock(0, "12 h"), "12:00 AM")


class TestTapTime(UnitTestCase):
	def test_the_apps_utc_time_becomes_site_time(self):
		with mock.patch("routewise.api.tech.get_system_timezone", return_value="America/Chicago"):
			self.assertEqual(tech._site_time("2026-11-10T20:00:00.000Z"), datetime(2026, 11, 10, 14, 0))
			self.assertEqual(tech._site_time("2026-11-10 20:00:00"), datetime(2026, 11, 10, 14, 0))

	def test_a_clock_that_is_far_off_is_not_used(self):
		self.assertLess(
			abs((tech._when("2001-01-01T00:00:00Z") - frappe.utils.now_datetime()).total_seconds()), 5
		)
		self.assertLess(abs((tech._when("not a time") - frappe.utils.now_datetime()).total_seconds()), 5)


class CustomerCase(SettingsGuard, TechnicianCase):
	"""A published plan with customer updates on. Every job has a contact email."""

	def setUp(self):
		super().setUp()
		settings = frappe.get_doc("RouteWise Settings")
		settings.update(
			{
				"notify_customers": 1,
				"notify_done": 1,
				"notify_sms": 0,
				"eta_window_min": 60,
				"time_format": "24 h",
			}
		)
		settings.save()
		for i, job in enumerate(self.jobs):
			frappe.db.set_value("Service Job", job, "contact_email", f"rwtest.customer{i}@example.com")

	def republish(self):
		frappe.db.set_value("Technician Route", {"route_plan": self.plan.name}, "changed_after_publish", 1)
		with mock.patch(SENDMAIL) as send:
			self.plan.reload().publish()
		return [
			c.kwargs["recipients"][0] for c in send.call_args_list if "customer" in c.kwargs["recipients"][0]
		]

	def first_stop(self):
		self.as_user(ANN)
		route = tech.get_my_route(DAY)
		return route["name"], next(s for s in route["stops"] if s["type"] == "Job")


class TestCustomerMessages(CustomerCase):
	def test_publish_tells_each_customer_once(self):
		first = self.republish()
		self.assertEqual(len(first), len(self.jobs))
		self.assertEqual(self.republish(), [])

	def test_a_new_time_is_sent_again(self):
		self.republish()
		frappe.db.set_value("Service Job", self.jobs[0], "notified_window", f"{DAY} 03:00")
		self.assertEqual(self.republish(), ["rwtest.customer0@example.com"])

	def test_on_the_way_and_done_send_a_message_with_the_tracking_link(self):
		route, stop = self.first_stop()
		with mock.patch(SENDMAIL) as send:
			tech.update_stop_status(route, stop["seq"], "On the way")
			tech.update_stop_status(route, stop["seq"], "Done")
		self.assertEqual(send.call_count, 2)
		token = frappe.db.get_value("Service Job", stop["job_id"], "tracking_token")
		self.assertIn(f"/track/{token}", send.call_args_list[0].kwargs["message"])

	def test_a_mail_problem_does_not_block_the_technician(self):
		route, stop = self.first_stop()
		with mock.patch(SENDMAIL, side_effect=Exception("no mail account")):
			result = tech.update_stop_status(route, stop["seq"], "On the way")
		self.assertTrue(result["ok"])

	def test_nothing_is_sent_when_updates_are_off(self):
		frappe.get_doc("RouteWise Settings").update({"notify_customers": 0}).save()
		self.assertEqual(self.republish(), [])

	def test_republish_keeps_the_status_of_a_finished_job(self):
		route, stop = self.first_stop()
		tech.update_stop_status(route, stop["seq"], "Done")
		frappe.set_user("Administrator")
		self.republish()
		self.assertEqual(frappe.db.get_value("Service Job", stop["job_id"], "status"), "Done")


class TestTrackingPage(CustomerCase):
	def visit(self, job):
		return tracking.visit(tracking.job_for_token(tracking.token_for(job)))

	def test_a_scheduled_visit_shows_a_window_and_a_first_name(self):
		_route, stop = self.first_stop()
		visit = self.visit(stop["job_id"])
		self.assertEqual((visit.status, visit.step, visit.technician), ("Scheduled", 0, "Test"))
		self.assertRegex(visit.window, r"^\d\d:\d\d - \d\d:\d\d$")

	def test_an_unpublished_visit_shows_no_time(self):
		_route, stop = self.first_stop()
		frappe.db.set_value("Technician Route", {"route_plan": self.plan.name}, "status", "Planned")
		visit = self.visit(stop["job_id"])
		self.assertEqual((visit.window, visit.technician), ("", ""))

	def test_unknown_and_old_links_show_nothing(self):
		_route, stop = self.first_stop()
		token = tracking.token_for(stop["job_id"])
		self.assertIsNone(tracking.job_for_token("x" * 32))
		self.assertIsNone(tracking.job_for_token({"like": "%"}))
		frappe.db.set_value("Service Job", stop["job_id"], "job_date", "2020-01-01")
		self.assertIsNone(tracking.job_for_token(token))

	def test_the_page_opens_for_a_guest(self):
		_route, stop = self.first_stop()
		token = tracking.token_for(stop["job_id"])
		frappe.set_user("Guest")
		frappe.form_dict.token = token
		self.addCleanup(frappe.form_dict.pop, "token", None)
		context = track.get_context(frappe._dict())
		self.assertEqual(context.visit.status, "Scheduled")


class TestProofOfService(TechnicianCase):
	def setUp(self):
		super().setUp()
		self.addCleanup(self.remove_files)

	def remove_files(self):
		frappe.set_user("Administrator")
		for name in frappe.get_all("File", {"file_name": ["like", "%-rwtest%"]}, pluck="name"):
			frappe.delete_doc("File", name, force=True)

	def own_stop(self):
		self.as_user(ANN)
		route = tech.get_my_route(DAY)
		return route["name"], next(s for s in route["stops"] if s["type"] == "Job")

	def test_a_photo_is_attached_once_even_when_sent_twice(self):
		route, stop = self.own_stop()
		first = tech.add_proof(route, stop["seq"], "photo", PNG, "rwtest01")
		again = tech.add_proof(route, stop["seq"], "photo", PNG, "rwtest01")
		self.assertEqual((first.get("repeat"), again.get("repeat")), (None, True))
		after = next(s for s in tech.get_my_route(DAY)["stops"] if s["seq"] == stop["seq"])
		self.assertEqual(after["proof"], {"photos": 1, "signed": False})

	def test_a_signature_is_stored_on_the_job_with_the_name(self):
		route, stop = self.own_stop()
		tech.add_proof(route, stop["seq"], "signature", PNG, "rwtest02", signed_by="Pat Lee")
		job = frappe.db.get_value("Service Job", stop["job_id"], ["signature", "signed_by"], as_dict=True)
		self.assertTrue(job.signature.startswith("/private/files/"))
		self.assertEqual(job.signed_by, "Pat Lee")

	def test_only_pictures_are_accepted(self):
		route, stop = self.own_stop()
		text = base64.b64encode(b"<script>alert(1)</script>").decode()
		with self.assertRaises(frappe.ValidationError):
			tech.add_proof(route, stop["seq"], "photo", text, "rwtest03")
		with self.assertRaises(frappe.ValidationError):
			tech.add_proof(route, stop["seq"], "photo", PNG, "../../x")

	def test_cannot_add_proof_to_someone_elses_route(self):
		bob_route = self.route_names()["Test Bob"]
		self.as_user(ANN)
		with self.assertRaises(frappe.PermissionError):
			tech.add_proof(bob_route, 2, "photo", PNG, "rwtest04")


class TestLivePosition(TechnicianCase):
	def test_todays_position_reaches_the_board(self):
		self.as_user(ANN)
		route = tech.get_my_route(DAY)["name"]
		self.addCleanup(frappe.cache.delete_value, tech.position_key(route))
		with mock.patch("routewise.api.tech.nowdate", return_value=DAY):
			self.assertTrue(tech.report_position(route, 51.5, -0.12)["ok"])
		frappe.set_user("Administrator")
		routes = board.get_board(self.plan.name)["routes"]
		position = next(r["position"] for r in routes if r["name"] == route)
		self.assertEqual((position["lat"], position["lng"]), (51.5, -0.12))

	def test_a_position_for_another_day_or_off_the_map_is_ignored(self):
		self.as_user(ANN)
		route = tech.get_my_route(DAY)["name"]
		self.assertFalse(tech.report_position(route, 51.5, -0.12)["ok"])
		with mock.patch("routewise.api.tech.nowdate", return_value=DAY):
			self.assertFalse(tech.report_position(route, 951.5, -0.12)["ok"])
