# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

from unittest import mock

import frappe

from routewise.api import geo, setup, tech
from routewise.planning import edit
from routewise.tests.test_plan_flow import DAY, PlanFlowCase

ANN, BOB, DISPATCHER = "rwtest.ann@example.com", "rwtest.bob@example.com", "rwtest.dispatcher@example.com"


def make_user(email, role, user_type="Website User"):
	if frappe.db.exists("User", email):
		return
	frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": email.split("@")[0],
			"send_welcome_email": 0,
			"user_type": user_type,
			"roles": [{"role": role}],
		}
	).insert(ignore_permissions=True)


class TechnicianCase(PlanFlowCase):
	"""A published plan where Ann and Bob each have their own login."""

	def setUp(self):
		super().setUp()
		make_user(ANN, "RouteWise Technician")
		make_user(BOB, "RouteWise Technician")
		for tech_name, email in (("Test Ann", ANN), ("Test Bob", BOB)):
			frappe.get_doc("Technician", tech_name).update({"user": email}).save()
		self.plan = self.run_plan(self.new_plan())
		with mock.patch("routewise.planning.notify.frappe.sendmail"):
			self.plan.publish()
		self.addCleanup(frappe.set_user, "Administrator")

	def as_user(self, email):
		frappe.set_user(email)

	def route_names(self):
		return {
			t: self.route_of(self.plan, t)[0] for t in ("Test Ann", "Test Bob") if self.route_of(self.plan, t)
		}


class TestTechnicianApi(TechnicianCase):
	def test_technician_gets_own_published_route(self):
		self.as_user(ANN)
		route = tech.get_my_route(DAY)
		self.assertEqual(route["technician"], "Test Ann")
		self.assertTrue(route["stops"][1]["job"]["customer_name"] is not None)

	def test_without_a_date_the_next_route_is_returned(self):
		self.as_user(ANN)
		self.assertEqual(tech.get_my_route()["date"], DAY)

	def test_status_update_is_saved_and_repeatable(self):
		self.as_user(ANN)
		route = tech.get_my_route(DAY)
		stop = next(s for s in route["stops"] if s["type"] == "Job")
		first = tech.update_stop_status(route["name"], stop["seq"], "Done", note="all good")
		again = tech.update_stop_status(route["name"], stop["seq"], "Done")
		self.assertEqual((first["ok"], again.get("repeat")), (True, True))
		self.assertEqual(frappe.db.get_value("Service Job", stop["job_id"], "status"), "Done")

	def test_cannot_update_someone_elses_route(self):
		bob_route = self.route_names()["Test Bob"]
		self.as_user(ANN)
		with self.assertRaises(frappe.PermissionError):
			tech.update_stop_status(bob_route, 2, "Done")

	def test_unpublished_route_is_hidden(self):
		frappe.db.set_value("Technician Route", self.route_names()["Test Ann"], "status", "Planned")
		self.as_user(ANN)
		self.assertIsNone(tech.get_my_route(DAY))


class TestTechnicianPermissions(TechnicianCase):
	def test_list_shows_only_own_routes(self):
		self.as_user(ANN)
		rows = frappe.get_list("Technician Route", fields=["technician"], limit=50)
		self.assertEqual({r.technician for r in rows}, {"Test Ann"})

	def test_cannot_read_other_route_or_job(self):
		bob_job = self.job_ids_of(self.plan, "Test Bob")[0]
		self.as_user(ANN)
		self.assertFalse(frappe.has_permission("Technician Route", "read", self.route_names()["Test Bob"]))
		self.assertFalse(frappe.has_permission("Service Job", "read", bob_job))

	def test_can_read_own_job_but_not_write_it(self):
		ann_job = self.job_ids_of(self.plan, "Test Ann")[0]
		self.as_user(ANN)
		self.assertTrue(frappe.has_permission("Service Job", "read", ann_job))
		self.assertFalse(frappe.has_permission("Service Job", "write", ann_job))


class TestStaffPermissions(TechnicianCase):
	"""Dispatchers and managers must keep full access once the technician rules exist."""

	def test_dispatcher_can_read_write_and_create_jobs_with_a_document_check(self):
		make_user(DISPATCHER, "RouteWise Dispatcher", "System User")
		job = frappe.get_doc("Service Job", self.jobs[0])
		self.as_user(DISPATCHER)
		self.assertTrue(frappe.has_permission("Service Job", "read", job))
		self.assertTrue(frappe.has_permission("Service Job", "write", job))
		self.assertTrue(
			frappe.has_permission(
				"Service Job", "create", frappe.get_doc({"doctype": "Service Job", "address": job.address})
			)
		)

	def test_dispatcher_can_open_a_route_and_a_plan(self):
		make_user(DISPATCHER, "RouteWise Dispatcher", "System User")
		self.as_user(DISPATCHER)
		self.assertTrue(frappe.has_permission("Technician Route", "read", self.route_names()["Test Ann"]))
		self.assertTrue(frappe.has_permission("Route Plan", "write", self.plan.name))


class TestPublishAndPins(TechnicianCase):
	def test_publish_emails_each_technician_once(self):
		self.plan.db_set("status", "Planned")
		frappe.db.set_value("Technician Route", {"route_plan": self.plan.name}, "status", "Planned")
		with mock.patch("routewise.planning.notify.frappe.sendmail") as send:
			self.plan.reload().publish()
		recipients = sorted(call.kwargs["recipients"][0] for call in send.call_args_list)
		self.assertEqual(recipients, sorted([ANN, BOB][: len(recipients)]))
		self.assertTrue(recipients)

	def test_mail_failure_does_not_block_publish(self):
		self.plan.db_set("status", "Planned")
		frappe.db.set_value("Technician Route", {"route_plan": self.plan.name}, "status", "Planned")
		with mock.patch(
			"routewise.planning.notify.frappe.sendmail", side_effect=Exception("no mail account")
		):
			self.plan.reload().publish()
		self.assertEqual(frappe.db.get_value("Route Plan", self.plan.name, "status"), "Published")

	def test_setting_a_pin_updates_waiting_jobs(self):
		job = frappe.get_doc("Service Job", self.jobs[0])
		job.db_set({"latitude": 0, "longitude": 0})
		geo.set_pin("Address", job.address, 51.6, -0.2)
		self.assertEqual(
			frappe.db.get_value("Address", job.address, ["rw_latitude", "rw_pin_status"]), (51.6, "Manual")
		)
		self.assertEqual(frappe.db.get_value("Service Job", job.name, "latitude"), 51.6)

	def test_invalid_pin_is_rejected(self):
		address = frappe.db.get_value("Service Job", self.jobs[0], "address")
		with self.assertRaises(frappe.ValidationError):
			geo.set_pin("Address", address, 123, 0)

	def test_technician_user_change_updates_route_owner(self):
		route = self.route_names()["Test Ann"]
		frappe.get_doc("Technician", "Test Ann").update({"user": BOB}).save()
		self.assertEqual(frappe.db.get_value("Technician Route", route, "user"), BOB)


class TestSetupAccess(PlanFlowCase):
	def setUp(self):
		super().setUp()
		make_user(DISPATCHER, "RouteWise Dispatcher", "System User")
		self.addCleanup(frappe.set_user, "Administrator")

	def test_only_a_manager_can_open_setup(self):
		frappe.set_user(DISPATCHER)
		with self.assertRaises(frappe.PermissionError):
			setup.get_state()
		frappe.set_user("Administrator")
		self.assertIn("settings", setup.get_state())

	def test_settings_defaults_are_declared_and_stored(self):
		meta = frappe.get_meta("RouteWise Settings")
		self.assertEqual(meta.get_field("road_engine").default, "Estimates only")
		self.assertEqual(meta.get_field("break_minutes").default, "30")
		doc = frappe.get_doc("RouteWise Settings")
		# A Single only stores its defaults once saved; install and migrate must have done that.
		self.assertTrue(doc.road_engine and doc.planning_style and doc.break_minutes is not None)

	def test_only_known_settings_can_be_saved(self):
		frappe.db.set_single_value(
			"RouteWise Settings", "setup_complete", 0
		)  # do not depend on the site's state
		setup.save_settings(
			{"company": frappe.db.get_single_value("RouteWise Settings", "company"), "setup_complete": 1}
		)
		self.assertFalse(frappe.db.get_single_value("RouteWise Settings", "setup_complete"))


class TestEditKeepsProgress(TechnicianCase):
	"""A dispatcher edit must never erase what a technician already recorded."""

	def worked_stop(self):
		self.as_user(ANN)
		route = tech.get_my_route(DAY)
		stop = next(s for s in route["stops"] if s["type"] == "Job")
		tech.update_stop_status(route["name"], stop["seq"], "Arrived")
		tech.update_stop_status(route["name"], stop["seq"], "Done", note="finished")
		frappe.set_user("Administrator")
		return route["name"], stop["job_id"]

	def test_edit_keeps_done_status_on_stop_and_job(self):
		_route, done_job = self.worked_stop()
		other = self.job_ids_of(self.plan, "Test Bob")[0]
		result = edit.move_jobs(self.plan.name, self.plan.reload().revision, [other], "Test Ann")
		self.assertTrue(result["ok"], result)
		stops = frappe.get_all(
			"Technician Route Stop",
			{"service_job": done_job, "parenttype": "Technician Route"},
			["done_status", "note", "actual_finish"],
		)
		self.assertEqual(
			[(s.done_status, s.note, bool(s.actual_finish)) for s in stops], [("Done", "finished", True)]
		)
		self.assertEqual(frappe.db.get_value("Service Job", done_job, "status"), "Done")

	def test_a_finished_job_cannot_be_moved_away_even_by_force(self):
		_route, done_job = self.worked_stop()
		moved = edit.move_jobs(self.plan.name, self.plan.reload().revision, [done_job], "Test Bob", -1, True)
		self.assertEqual(moved["blocked"][0]["code"], "ALREADY_STARTED")
		self.assertIn(done_job, self.job_ids_of(self.plan, "Test Ann"))

	def test_replan_keeps_a_finished_job_with_its_technician(self):
		_, done_job = self.worked_stop()
		self.run_plan(self.plan, "replan")
		self.assertEqual(
			frappe.db.get_value("Service Job", done_job, ["status", "technician"]), ("Done", "Test Ann")
		)


class TestPinLookups(PlanFlowCase):
	"""Only addresses RouteWise uses are looked up. Other ERPNext addresses are never sent to a search service."""

	def test_a_billing_address_is_never_looked_up(self):
		frappe.db.set_single_value("RouteWise Settings", "setup_complete", 1)
		addr = frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": "Test billing",
				"address_type": "Billing",
				"address_line1": "1 Test Way",
				"city": "Test",
				"country": "United States",
				"rw_pin_status": "Found",
				"rw_latitude": 1,
				"rw_longitude": 1,
			}
		).insert()
		with mock.patch("routewise.roads.pins.frappe.enqueue") as enqueue:
			addr.address_line1 = "2 Test Way"
			addr.save()
		enqueue.assert_not_called()

	def test_an_address_used_by_a_job_is_looked_up_when_it_changes(self):
		frappe.db.set_single_value("RouteWise Settings", "setup_complete", 1)
		job = frappe.get_doc("Service Job", self.jobs[0])
		addr = frappe.get_doc("Address", job.address)
		with mock.patch("routewise.roads.pins.frappe.enqueue") as enqueue:
			addr.rw_pin_status = "Found"
			addr.address_line1 = "99 Changed St"
			addr.save()
		enqueue.assert_called_once()

	def test_a_job_with_an_address_without_a_pin_queues_a_lookup(self):
		frappe.db.set_single_value("RouteWise Settings", "setup_complete", 1)
		addr = frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": "Test nopin",
				"address_type": "Shipping",
				"address_line1": "5 Test Way",
				"city": "Test",
				"country": "United States",
			}
		).insert()
		with mock.patch("routewise.roads.pins.frappe.enqueue") as enqueue:
			frappe.get_doc(
				{
					"doctype": "Service Job",
					"address": addr.name,
					"job_date": DAY,
					"depot": "Test Depot",
					"description": "Test site pin",
				}
			).insert()
		enqueue.assert_called_once()
