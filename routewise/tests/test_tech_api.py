# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe

from routewise.api import tech
from routewise.tests.test_plan_flow import DAY
from routewise.tests.test_technician_and_setup import ANN, TechnicianCase


class TestStopByJob(TechnicianCase):
	"""The app sends the job with each queued update: dispatch may have renamed the route and renumbered the stops."""

	def own_stop(self):
		self.as_user(ANN)
		route = tech.get_my_route(DAY)
		return route["name"], next(s for s in route["stops"] if s["type"] == "Job")

	def test_a_stale_route_and_seq_still_reach_the_jobs_stop(self):
		_route, stop = self.own_stop()
		result = tech.update_stop_status("Old route name", 999, "Arrived", job=stop["job_id"])
		self.assertTrue(result["ok"])
		after = next(s for s in tech.get_my_route(DAY)["stops"] if s["job_id"] == stop["job_id"])
		self.assertEqual(after["done_status"], "Arrived")

	def test_running_late_by_job(self):
		_route, stop = self.own_stop()
		tech.running_late(minutes=30, job=stop["job_id"])
		after = next(s for s in tech.get_my_route(DAY)["stops"] if s["job_id"] == stop["job_id"])
		self.assertEqual(after["late_min"], 30)

	def test_route_and_seq_still_work_without_a_job(self):
		route, stop = self.own_stop()
		self.assertTrue(tech.update_stop_status(route, stop["seq"], "On the way")["ok"])

	def test_a_job_on_someone_elses_route_is_not_found(self):
		bob_route = self.route_names()["Test Bob"]
		bob_job = next(
			s.service_job for s in frappe.get_doc("Technician Route", bob_route).stops if s.service_job
		)
		self.as_user(ANN)
		with self.assertRaises(frappe.DoesNotExistError):
			tech.update_stop_status(status="Done", job=bob_job)
		self.assertNotEqual(frappe.db.get_value("Service Job", bob_job, "status"), "Done")

	def test_a_job_on_an_unpublished_route_is_not_found(self):
		_route, stop = self.own_stop()
		frappe.db.set_value("Technician Route", self.route_names()["Test Ann"], "status", "Planned")
		with self.assertRaises(frappe.DoesNotExistError):
			tech.update_stop_status(status="Done", job=stop["job_id"])
