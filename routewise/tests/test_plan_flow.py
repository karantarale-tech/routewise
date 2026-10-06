# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

from unittest import mock

import frappe
from frappe.tests import IntegrationTestCase

from routewise.planning import edit, jobs
from routewise.planning.edit import EditError

DAY = "2031-03-03"  # a Monday, far from any real data
CENTER = (51.5074, -0.1278)


class PlanFlowCase(IntegrationTestCase):
	"""Shared fixtures: one depot, two technicians (only Ann has the 'gas' skill), four jobs."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		purge()

	@classmethod
	def tearDownClass(cls):
		purge()
		super().tearDownClass()

	def setUp(self):
		# The planning job commits (it must, in a worker). Tests must not keep that data.
		patcher = mock.patch.object(frappe.db, "commit")
		patcher.start()
		self.addCleanup(patcher.stop)
		self.addCleanup(frappe.db.rollback)
		self.make_fixtures()

	@classmethod
	def make_fixtures(cls):
		for skill in ("Test gas", "Test roof"):
			cls.ensure("Service Skill", {"skill_name": skill})
		pin = cls.address("Test depot", 0, 0)
		cls.ensure(
			"Depot",
			{"depot_name": "Test Depot", "address": pin, "latitude": CENTER[0], "longitude": CENTER[1]},
		)
		for name, skills in (("Test Ann", ["Test gas", "Test roof"]), ("Test Bob", ["Test roof"])):
			cls.ensure(
				"Technician",
				{"technician_name": name, "depot": "Test Depot", "skills": [{"skill": s} for s in skills]},
			)
		cls.jobs = [
			cls.job("Test site 1", 0.00, 0.00, ["Test roof"]),
			cls.job("Test site 2", 0.01, 0.01, ["Test roof"]),
			cls.job("Test site 3", -0.01, 0.01, ["Test gas"]),
			cls.job("Test site 4", 0.02, -0.01, ["Test roof"], priority="Urgent"),
		]

	@classmethod
	def ensure(cls, doctype, values):
		key = values.get("depot_name") or values.get("technician_name") or values.get("skill_name")
		if key and frappe.db.exists(doctype, key):
			return frappe.get_doc(doctype, key)
		return frappe.get_doc({"doctype": doctype, **values}).insert(ignore_permissions=True)

	@classmethod
	def address(cls, title, dlat, dlng):
		return (
			frappe.get_doc(
				{
					"doctype": "Address",
					"address_title": title,
					"address_type": "Shipping",
					"address_line1": title,
					"city": "Test",
					"country": "United Kingdom",
					"rw_latitude": CENTER[0] + dlat,
					"rw_longitude": CENTER[1] + dlng,
					"rw_pin_status": "Manual",
				}
			)
			.insert(ignore_permissions=True)
			.name
		)

	@classmethod
	def job(cls, title, dlat, dlng, skills, **kw):
		doc = frappe.get_doc(
			{
				"doctype": "Service Job",
				"address": cls.address(title, dlat, dlng),
				"job_date": DAY,
				"depot": "Test Depot",
				"duration_min": 60,
				"skills": [{"skill": s} for s in skills],
				"description": title,
				**kw,
			}
		).insert(ignore_permissions=True)
		return doc.name

	def new_plan(self):
		return frappe.get_doc(
			{"doctype": "Route Plan", "plan_date": DAY, "depot": "Test Depot", "time_limit_sec": 2}
		).insert()

	def run_plan(self, plan, mode="full"):
		jobs.run(plan.name, mode, jobs.Progress(plan.name))
		plan.reload()
		return plan

	def route_of(self, plan, tech):
		return frappe.get_all("Technician Route", {"route_plan": plan.name, "technician": tech}, pluck="name")

	def job_ids_of(self, plan, tech):
		names = self.route_of(plan, tech)
		if not names:
			return []
		route = frappe.get_doc("Technician Route", names[0])
		return [s.service_job for s in route.stops if s.stop_type == "Job"]


class TestPlanDay(PlanFlowCase):
	def test_plan_day_assigns_everything_and_respects_skills(self):
		plan = self.run_plan(self.new_plan())
		self.assertEqual(plan.status, "Planned")
		self.assertEqual((plan.jobs_planned, plan.jobs_not_planned), (4, 0))
		self.assertIn(self.jobs[2], self.job_ids_of(plan, "Test Ann"))  # only Ann has the gas skill
		self.assertEqual(frappe.db.get_value("Service Job", self.jobs[0], "status"), "Planned")
		self.assertTrue(frappe.db.count("Route Plan Snapshot", {"route_plan": plan.name}))

	def test_stops_have_ordered_times_and_road_legs(self):
		plan = self.run_plan(self.new_plan())
		route = frappe.get_doc("Technician Route", self.route_of(plan, "Test Ann")[0])
		times = [s.arrive for s in route.stops]
		self.assertEqual(times, sorted(times))
		self.assertTrue(all(s.leg_shape for s in route.stops[1:]))

	def test_one_plan_per_depot_and_day(self):
		self.new_plan()
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({"doctype": "Route Plan", "plan_date": DAY, "depot": "Test Depot"}).insert()

	def test_job_without_pin_is_reported(self):
		job = frappe.get_doc("Service Job", self.jobs[0])
		job.db_set({"latitude": 0, "longitude": 0})
		plan = self.run_plan(self.new_plan())
		self.assertEqual([r.reason for r in plan.not_planned], ["NO_PIN"])


class TestEditing(PlanFlowCase):
	def test_move_locks_job_and_bumps_revision(self):
		plan = self.run_plan(self.new_plan())
		job = self.jobs[3]
		target = "Test Bob" if job not in self.job_ids_of(plan, "Test Bob") else "Test Ann"
		result = edit.move_jobs(plan.name, plan.revision, [job], target)
		self.assertTrue(result["ok"])
		plan.reload()
		self.assertGreater(plan.revision, 1)
		self.assertIn(job, self.job_ids_of(plan, target))
		self.assertEqual(frappe.db.get_value("Service Job", job, ["locked", "technician"]), (1, target))

	def test_move_to_unskilled_technician_is_blocked(self):
		plan = self.run_plan(self.new_plan())
		result = edit.move_jobs(plan.name, plan.revision, [self.jobs[2]], "Test Bob")  # gas job -> Bob
		self.assertFalse(result["ok"])
		self.assertIn("SKILL_MISMATCH", {b["code"] for b in result["blocked"]})
		self.assertIn(self.jobs[2], self.job_ids_of(plan, "Test Ann"))

	def test_old_revision_is_refused(self):
		plan = self.run_plan(self.new_plan())
		with self.assertRaises(EditError):
			edit.set_locked(plan.name, plan.revision - 1, [self.jobs[0]], True)

	def test_undo_and_redo_restore_routes(self):
		plan = self.run_plan(self.new_plan())
		job = self.jobs[3]
		before = {t: self.job_ids_of(plan, t) for t in ("Test Ann", "Test Bob")}
		target = "Test Bob" if job in before["Test Ann"] else "Test Ann"
		edit.move_jobs(plan.name, plan.revision, [job], target)
		plan.reload()
		edit.undo(plan.name, plan.revision)
		self.assertEqual({t: self.job_ids_of(plan, t) for t in before}, before)
		plan.reload()
		edit.redo(plan.name, plan.revision)
		self.assertIn(job, self.job_ids_of(plan, target))

	def test_fill_gaps_keeps_existing_stops(self):
		plan = self.run_plan(self.new_plan())
		before = {t: self.job_ids_of(plan, t) for t in ("Test Ann", "Test Bob")}
		extra = self.job("Test site 5", 0.015, 0.0, ["Test roof"])
		plan = self.run_plan(plan, "fill")
		for tech, ids in before.items():
			self.assertTrue(set(ids) <= set(self.job_ids_of(plan, tech)))
		placed = self.job_ids_of(plan, "Test Ann") + self.job_ids_of(plan, "Test Bob")
		self.assertIn(extra, placed)


class TestPublish(PlanFlowCase):
	def test_publish_schedules_jobs_and_marks_routes(self):
		plan = self.run_plan(self.new_plan())
		plan.publish()
		plan.reload()
		self.assertEqual(plan.status, "Published")
		self.assertEqual(frappe.db.get_value("Service Job", self.jobs[0], "status"), "Scheduled")
		routes = frappe.get_all("Technician Route", {"route_plan": plan.name}, pluck="status")
		self.assertTrue(routes and set(routes) == {"Published"})

	def test_edit_after_publish_flags_route_as_changed(self):
		plan = self.run_plan(self.new_plan())
		plan.publish()
		plan.reload()
		job = self.jobs[3]
		target = "Test Bob" if job in self.job_ids_of(plan, "Test Ann") else "Test Ann"
		edit.move_jobs(plan.name, plan.revision, [job], target)
		flags = frappe.get_all(
			"Technician Route", {"route_plan": plan.name}, ["status", "changed_after_publish"]
		)
		self.assertTrue(all(f.status == "Published" for f in flags))
		self.assertTrue(any(f.changed_after_publish for f in flags))


def purge():
	"""Remove every record the tests create. Safe to run when nothing exists."""
	targets = [
		("Route Plan Snapshot", {"route_plan": ["like", "RP-2031-%"]}),
		("Technician Route", {"route_plan": ["like", "RP-2031-%"]}),
		("Route Plan", {"depot": "Test Depot"}),
		("Service Job", {"description": ["like", "Test site%"]}),
		("Technician", {"technician_name": ["like", "Test %"]}),
		("Depot", {"depot_name": "Test Depot"}),
		("Service Skill", {"skill_name": ["like", "Test %"]}),
		("Address", {"address_title": ["like", "Test %"]}),
	]
	for doctype, filters in targets:
		for name in frappe.get_all(doctype, filters, pluck="name"):
			frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
	frappe.db.commit()


class TestDeletePlan(PlanFlowCase):
	def test_deleting_a_plan_removes_its_routes_and_frees_its_jobs(self):
		plan = self.run_plan(self.new_plan())
		self.assertTrue(frappe.db.count("Technician Route", {"route_plan": plan.name}))
		frappe.delete_doc("Route Plan", plan.name)
		self.assertEqual(frappe.db.count("Technician Route", {"route_plan": plan.name}), 0)
		self.assertEqual(frappe.db.count("Route Plan Snapshot", {"route_plan": plan.name}), 0)
		self.assertEqual(
			frappe.db.get_value("Service Job", self.jobs[0], ["status", "route_plan"]), ("Open", None)
		)
