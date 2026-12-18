# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Planning must never lose work: started jobs, other depots' plans, stuck runs, cancelled jobs."""

import json
from unittest import mock

import frappe
from frappe.utils import add_to_date, getdate

from routewise.planning import edit, jobs, save, week_job
from routewise.planning.collect import collect
from routewise.planning.collect_week import collect_week
from routewise.planning.edit import EditError
from routewise.planning.model import NotPlanned, Stop
from routewise.planning.session import PlanState
from routewise.roads import factory
from routewise.tests.test_plan_flow import CENTER, DAY, PlanFlowCase
from routewise.tests.test_week_flow import WeekCase


def no_rollback():
	"""The failure paths roll back. In a test that would also remove the fixtures, which are not committed."""
	return mock.patch.object(frappe.db, "rollback")


class SafetyCase(PlanFlowCase):
	def holder(self, plan, job):
		for tech in ("Test Ann", "Test Bob"):
			if job in self.job_ids_of(plan, tech):
				return tech
		return None

	def other_tech(self, tech):
		return "Test Bob" if tech == "Test Ann" else "Test Ann"


class TestOtherPlans(SafetyCase):
	def other_depot_plan(self):
		pin = self.address("Test depot B", 0.05, 0.05)
		self.ensure(
			"Depot",
			{"depot_name": "Test Depot B", "address": pin, "latitude": CENTER[0], "longitude": CENTER[1]},
		)
		return frappe.get_doc({"doctype": "Route Plan", "plan_date": DAY, "depot": "Test Depot B"}).insert()

	def test_a_job_without_depot_on_another_depots_plan_is_not_taken(self):
		other = self.other_depot_plan()
		job = self.job("Test site X", 0.005, 0.005, ["Test roof"], depot=None)
		frappe.db.set_value("Service Job", job, {"route_plan": other.name, "status": "Planned"})
		got = collect(self.new_plan(), factory.settings())
		self.assertNotIn(job, {j.id for j in got.problem.jobs})

	def test_plan_week_does_not_take_another_depots_job_either(self):
		other = self.other_depot_plan()
		job = self.job("Test site X", 0.005, 0.005, ["Test roof"], depot=None)
		frappe.db.set_value("Service Job", job, {"route_plan": other.name, "status": "Planned"})
		got = collect_week("Test Depot", [DAY], factory.settings())
		self.assertNotIn(job, {j.id for j in got.problem.jobs})

	def test_a_job_on_a_deleted_plan_is_planned_again(self):
		job = self.job("Test site X", 0.005, 0.005, ["Test roof"], depot=None)
		frappe.db.set_value("Service Job", job, {"route_plan": "RP-2031-03-03-99", "status": "Planned"})
		got = collect(self.new_plan(), factory.settings())
		self.assertIn(job, {j.id for j in got.problem.jobs})


class TestStartedJobs(SafetyCase):
	def test_a_started_job_stays_with_its_technician_who_is_off_today(self):
		plan = self.run_plan(self.new_plan())
		job = self.jobs[0]
		tech = self.holder(plan, job)
		frappe.db.set_value("Service Job", job, "status", "In progress")
		for row in plan.technicians:
			row.include = 0 if row.technician == tech else 1
		plan.save()
		plan = self.run_plan(plan)
		self.assertEqual(
			frappe.db.get_value("Service Job", job, ["status", "technician", "route_plan"]),
			("In progress", tech, plan.name),
		)
		self.assertNotIn(job, self.job_ids_of(plan, self.other_tech(tech)))
		self.assertIn((job, "ALREADY_STARTED"), {(r.service_job, r.reason) for r in plan.not_planned})

	def test_a_finished_job_that_is_not_planned_is_not_reopened(self):
		plan = self.run_plan(self.new_plan())
		job = self.jobs[0]
		tech = self.holder(plan, job)
		frappe.db.set_value("Service Job", job, "status", "Done")
		save._update_jobs(plan, {}, [NotPlanned(job, "DOES_NOT_FIT")], set())
		self.assertEqual(
			frappe.db.get_value("Service Job", job, ["status", "technician", "route_plan"]),
			("Done", tech, plan.name),
		)

	def test_saving_never_gives_a_started_job_to_another_technician(self):
		plan = self.run_plan(self.new_plan())
		job = self.jobs[0]
		tech = self.holder(plan, job)
		frappe.db.set_value("Service Job", job, "status", "On the way")
		stop = Stop("job", job, start=9 * 3600, finish=10 * 3600)
		save._update_jobs(plan, {job: (self.other_tech(tech), stop)}, [], set())
		self.assertEqual(
			frappe.db.get_value("Service Job", job, ["status", "technician"]), ("On the way", tech)
		)


class TestStuckPlanning(SafetyCase):
	def stick(self, plan, before, minutes_ago=10):
		values = {
			"status": "Planning",
			"status_before_planning": before,
			"planning_started_on": add_to_date(None, minutes=-minutes_ago),
			"planning_job": f"rw_plan::{plan.name}",
		}
		frappe.db.set_value("Route Plan", plan.name, values)

	def status(self, plan):
		return frappe.db.get_value("Route Plan", plan.name, "status")

	def test_a_stuck_plan_goes_back_to_its_last_good_status(self):
		plan = self.run_plan(self.new_plan())
		self.stick(plan, "Planned")
		self.assertTrue(jobs.recover_if_stuck(plan.name))
		self.assertEqual(self.status(plan), "Planned")
		self.assertTrue(frappe.db.get_value("Route Plan", plan.name, "last_error"))

	def test_a_stuck_plan_that_was_never_planned_becomes_failed(self):
		plan = self.new_plan()
		self.stick(plan, "Draft")
		jobs.recover_stuck_plans()
		self.assertEqual(self.status(plan), "Failed")

	def test_a_run_that_just_started_is_not_stuck(self):
		plan = self.new_plan()
		jobs.claim(plan.name, f"rw_plan::{plan.name}")
		self.assertFalse(jobs.is_stuck(plan.name))

	def test_a_run_older_than_any_timeout_is_stuck(self):
		plan = self.new_plan()
		self.stick(plan, "Draft", minutes_ago=24 * 60)
		with mock.patch.object(jobs, "is_job_enqueued", return_value=True):  # the queue lost track of it
			self.assertTrue(jobs.is_stuck(plan.name))

	def test_cancel_frees_a_plan_that_no_run_works_on(self):
		plan = self.run_plan(self.new_plan())
		self.stick(plan, "Planned")
		plan.reload().cancel_plan()
		self.assertEqual(self.status(plan), "Planned")

	def test_plan_day_starts_again_on_a_stuck_plan(self):
		plan = self.new_plan()
		self.stick(plan, "Draft")
		plan.reload().plan_day("full")
		row = frappe.db.get_value("Route Plan", plan.name, ["status", "planning_started_on"], as_dict=True)
		self.assertEqual(row.status, "Planning")
		self.assertFalse(jobs.is_stuck(plan.name))


class TestFailedRuns(SafetyCase):
	def test_a_failed_replan_keeps_the_plan_published(self):
		plan = self.run_plan(self.new_plan())
		plan.publish()
		jobs.claim(plan.name, f"rw_plan::{plan.name}")
		with no_rollback(), mock.patch.object(jobs, "collect", side_effect=RuntimeError("boom")):
			jobs.plan_day(plan.name, "replan")
		row = frappe.db.get_value("Route Plan", plan.name, ["status", "last_error"], as_dict=True)
		self.assertEqual((row.status, row.last_error), ("Published", "boom"))

	def test_a_failed_first_plan_is_failed(self):
		plan = self.new_plan()
		jobs.claim(plan.name, f"rw_plan::{plan.name}")
		with no_rollback(), mock.patch.object(jobs, "collect", side_effect=RuntimeError("boom")):
			jobs.plan_day(plan.name)
		self.assertEqual(frappe.db.get_value("Route Plan", plan.name, "status"), "Failed")

	def test_road_lines_failing_after_the_save_keep_the_plan(self):
		with no_rollback(), mock.patch.object(jobs.shapes, "draw_routes", side_effect=RuntimeError("down")):
			plan = self.run_plan(self.new_plan())
		self.assertEqual((plan.status, plan.road_source), ("Planned", "Partly estimated"))
		self.assertEqual(plan.jobs_planned, 4)

	def test_redraw_failure_is_reported(self):
		plan = self.run_plan(self.new_plan())
		with no_rollback(), mock.patch.object(jobs.shapes, "draw_routes", side_effect=RuntimeError("down")):
			jobs.redraw_roads(plan.name)
		self.assertIn("down", frappe.db.get_value("Route Plan", plan.name, "last_error"))


class TestCancelledJobs(SafetyCase):
	def test_cancelling_a_planned_job_takes_it_off_its_route(self):
		plan = self.run_plan(self.new_plan())
		job = self.jobs[0]
		tech = self.holder(plan, job)
		doc = frappe.get_doc("Service Job", job)
		doc.status = "Cancelled"
		doc.save()
		self.assertNotIn(job, self.job_ids_of(plan, tech))
		self.assertEqual(frappe.db.get_value("Service Job", job, ["route_plan", "technician"]), (None, None))
		self.assertGreater(frappe.db.get_value("Route Plan", plan.name, "revision"), plan.revision)

	def test_cancelling_a_job_takes_it_off_a_published_route_and_marks_the_route_changed(self):
		plan = self.run_plan(self.new_plan())
		plan.publish()
		job = self.jobs[0]
		tech = self.holder(plan, job)
		doc = frappe.get_doc("Service Job", job)
		doc.status = "Cancelled"
		doc.save()
		self.assertNotIn(job, self.job_ids_of(plan, tech))
		changed = frappe.db.get_value(
			"Technician Route", {"route_plan": plan.name, "technician": tech}, "changed_after_publish"
		)
		self.assertTrue(changed)

	def test_edits_still_work_when_a_cancelled_job_is_left_on_a_route(self):
		plan = self.run_plan(self.new_plan())
		gone = self.jobs[0]
		frappe.db.set_value("Service Job", gone, "status", "Cancelled")  # no hook: as if cancelled elsewhere
		job = self.jobs[3]
		target = self.other_tech(self.holder(plan, job))
		self.assertTrue(edit.move_jobs(plan.name, plan.revision, [job], target)["ok"])
		plan.reload()
		self.assertTrue(edit.set_locked(plan.name, plan.revision, [job], False)["ok"])
		plan.reload()
		self.assertTrue(edit.undo(plan.name, plan.revision)["ok"])
		self.assertTrue(edit.best_position(plan.name, job)["ok"])

	def test_editing_a_cancelled_job_is_refused_clearly(self):
		plan = self.run_plan(self.new_plan())
		frappe.db.set_value("Service Job", self.jobs[0], "status", "Cancelled")
		with self.assertRaises(EditError):
			edit.move_jobs(plan.name, plan.revision, [self.jobs[0]], "Test Ann")


class TestLocks(SafetyCase):
	def latest_snapshot(self, plan):
		name = frappe.get_all(
			"Route Plan Snapshot", {"route_plan": plan.name}, pluck="name", order_by="creation desc", limit=1
		)[0]
		return json.loads(frappe.db.get_value("Route Plan Snapshot", name, "data"))["routes"]

	def stop_locked(self, plan, job):
		return frappe.db.get_value(
			"Technician Route Stop", {"service_job": job, "parenttype": "Technician Route"}, "locked"
		)

	def test_lock_and_unlock_show_on_the_stop_and_in_the_snapshot(self):
		plan = self.run_plan(self.new_plan())
		job = self.jobs[0]
		tech = self.holder(plan, job)
		edit.set_locked(plan.name, plan.revision, [job], True)
		plan.reload()
		self.assertEqual(self.stop_locked(plan, job), 1)
		self.assertIn([job, 1], self.latest_snapshot(plan)[tech])
		edit.set_locked(plan.name, plan.revision, [job], False)
		self.assertEqual(self.stop_locked(plan, job), 0)
		self.assertIn([job, 0], self.latest_snapshot(plan)[tech])
		self.assertEqual(frappe.db.get_value("Service Job", job, "locked"), 0)


class TestPublishAndDelete(SafetyCase):
	def test_publish_bumps_the_revision_so_old_edits_are_refused(self):
		plan = self.run_plan(self.new_plan())
		before = plan.revision
		plan.publish()
		self.assertEqual(frappe.db.get_value("Route Plan", plan.name, "revision"), before + 1)
		with self.assertRaises(EditError):
			edit.set_locked(plan.name, before, [self.jobs[0]], True)

	def test_deleting_a_plan_keeps_finished_work_with_its_technician(self):
		plan = self.run_plan(self.new_plan())
		job = self.jobs[0]
		tech = self.holder(plan, job)
		frappe.db.set_value("Service Job", job, "status", "Done")
		frappe.delete_doc("Route Plan", plan.name)
		self.assertEqual(
			frappe.db.get_value("Service Job", job, ["status", "technician", "route_plan"]),
			("Done", tech, None),
		)


class TestSmallFixes(SafetyCase):
	def test_a_hint_at_the_first_position_is_kept(self):
		plan = self.run_plan(self.new_plan())
		plan.append(
			"not_planned", {"service_job": self.jobs[0], "reason": "DOES_NOT_FIT", "hint_position": 0}
		)
		plan.save()
		hints = {n.job_id: n.hint_position for n in PlanState(plan.name).known_not_planned()}
		self.assertEqual(hints[self.jobs[0]], 0)

	def test_old_snapshots_are_pruned(self):
		plan = self.run_plan(self.new_plan())
		with mock.patch.object(save, "KEEP_SNAPSHOTS", 2):
			for _ in range(3):
				last = save.create_snapshot(plan, "Edit")
		names = frappe.get_all("Route Plan Snapshot", {"route_plan": plan.name}, pluck="name")
		self.assertEqual(len(names), 2)
		self.assertIn(last.name, names)


class TestWeekLock(WeekCase):
	def test_a_day_another_run_is_planning_is_left_alone(self):
		plan = self.new_plan()
		jobs.claim(plan.name, f"rw_plan::{plan.name}")
		self.plan_week()
		row = frappe.db.get_value(
			"Route Plan", plan.name, ["status", "revision", "planning_job"], as_dict=True
		)
		self.assertEqual((row.status, row.revision or 0), ("Planning", 0))
		self.assertEqual(row.planning_job, f"rw_plan::{plan.name}")

	def test_a_day_changed_during_the_run_is_not_overwritten(self):
		plan = self.run_plan(self.new_plan())
		start = getdate(DAY)
		claimed = week_job._claim_days("Test Depot", start, 2)
		self.assertIn(plan.name, claimed)
		# While the run works, someone frees the day and plans it again.
		jobs.release(plan.name)
		changed = plan.revision + 5
		frappe.db.set_value("Route Plan", plan.name, "revision", changed)
		week_job._run("Test Depot", start, 2, claimed)
		self.assertEqual(frappe.db.get_value("Route Plan", plan.name, "revision"), changed)

	def test_a_failed_week_gives_the_days_back(self):
		plan = self.new_plan()
		with no_rollback(), mock.patch.object(week_job, "collect_week", side_effect=RuntimeError("boom")):
			week_job.plan_week("Test Depot", DAY, 2)
		self.assertEqual(frappe.db.get_value("Route Plan", plan.name, "status"), "Draft")

	def test_a_started_job_is_not_reopened_by_plan_week(self):
		plan = self.run_plan(self.new_plan())
		job = self.jobs[0]
		tech = frappe.db.get_value("Service Job", job, "technician")
		frappe.db.set_value("Service Job", job, "status", "In progress")
		for row in plan.technicians:
			row.include = 0 if row.technician == tech else 1
		plan.save()
		self.plan_week(days=2)
		self.assertEqual(
			frappe.db.get_value("Service Job", job, ["status", "technician", "route_plan"]),
			("In progress", tech, plan.name),
		)
