# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

from unittest import mock

import frappe
from frappe.utils import add_days, nowdate

from routewise.planning import auto, jobs
from routewise.planning.collect import Collector
from routewise.routewise.doctype.route_plan.route_plan import open_plan
from routewise.tests.test_plan_flow import DAY, PlanFlowCase


class TestLeave(PlanFlowCase):
	def collector(self, read_leave=True):
		settings = frappe.get_doc("RouteWise Settings")
		settings.read_hrms_leave = 1 if read_leave else 0
		plan = self.new_plan()
		return Collector(plan, settings), frappe.get_doc("Technician", "Test Ann")

	def with_leave(self, rows):
		return (
			mock.patch("routewise.planning.collect.frappe.db.exists", return_value=True),
			mock.patch("routewise.planning.collect.frappe.get_all", return_value=rows),
		)

	def test_full_day_leave_takes_the_technician_off(self):
		col, ann = self.collector()
		ann.employee = "EMP-1"
		exists, get_all = self.with_leave([frappe._dict(half_day=0, half_day_date=None)])
		with exists, get_all:
			start, end, _ = col._apply_unavailability(ann, 8 * 3600, 17 * 3600)
		self.assertLessEqual(end, start)

	def test_half_day_leave_shortens_the_day(self):
		col, ann = self.collector()
		ann.employee = "EMP-1"
		exists, get_all = self.with_leave([frappe._dict(half_day=1, half_day_date=DAY)])
		with exists, get_all:
			start, end, _ = col._apply_unavailability(ann, 8 * 3600, 17 * 3600)
		self.assertEqual((start, end), (8 * 3600, 12 * 3600 + 1800))

	def test_leave_is_ignored_when_the_setting_is_off(self):
		col, ann = self.collector(read_leave=False)
		ann.employee = "EMP-1"
		self.assertEqual(col._leave_blocks(ann, 8 * 3600, 17 * 3600), [])

	def test_unavailability_still_applies(self):
		col, ann = self.collector(read_leave=False)
		frappe.get_doc(
			{
				"doctype": "Unavailability",
				"technician": "Test Ann",
				"from_datetime": f"{DAY} 13:00:00",
				"to_datetime": f"{DAY} 20:00:00",
			}
		).insert()
		_, end, _ = col._apply_unavailability(ann, 8 * 3600, 17 * 3600)
		self.assertEqual(end, 13 * 3600)


def claim_instead(name, mode="full", auto_publish=False):
	"""Stands in for enqueue_plan: marks the plan as the real call does, without a worker."""
	jobs.claim(name, f"rw_plan::{name}")


class TestAutoPlan(PlanFlowCase):
	def turn_on(self, time="00:00:00", publish=0):
		frappe.db.set_single_value(
			"RouteWise Settings",
			{
				"setup_complete": 1,
				"auto_plan": 1,
				"auto_plan_time": time,
				"default_holiday_list": "",
				"auto_publish": publish,
			},
		)  # no holiday list: the test must not depend on tomorrow being a working day
		frappe.cache.delete_value("document_cache::RouteWise Settings")
		frappe.clear_document_cache("RouteWise Settings", "RouteWise Settings")

	def tomorrow_plans(self):
		return frappe.get_all(
			"Route Plan", {"plan_date": add_days(nowdate(), 1), "depot": "Test Depot"}, pluck="name"
		)

	def test_plans_tomorrow_once_the_time_has_passed(self):
		self.turn_on()
		with mock.patch.object(auto.jobs, "enqueue_plan", side_effect=claim_instead) as enqueue:
			auto.auto_plan_tomorrow()
			auto.auto_plan_tomorrow()  # the second run must not make a second plan
		self.assertEqual(len(self.tomorrow_plans()), 1)
		ours = [c for c in enqueue.call_args_list if c.args[0] == self.tomorrow_plans()[0]]
		self.assertEqual(len(ours), 1)
		self.assertEqual(ours[0].args[1], "full")

	def test_waits_for_the_set_time(self):
		self.turn_on("23:59:59")
		with (
			mock.patch.object(auto.jobs, "enqueue_plan", side_effect=claim_instead),
			mock.patch(
				"routewise.planning.auto.now_datetime",
				return_value=frappe.utils.get_datetime(f"{nowdate()} 08:00:00"),
			),
		):
			auto.auto_plan_tomorrow()
		self.assertEqual(self.tomorrow_plans(), [])

	def test_does_nothing_when_switched_off(self):
		self.turn_on()
		frappe.db.set_single_value("RouteWise Settings", "auto_plan", 0)
		frappe.clear_document_cache("RouteWise Settings", "RouteWise Settings")
		with mock.patch.object(auto.jobs, "enqueue_plan", side_effect=claim_instead) as enqueue:
			auto.auto_plan_tomorrow()
		enqueue.assert_not_called()

	def test_skips_a_holiday(self):
		self.turn_on()
		holiday = frappe.get_doc(
			{
				"doctype": "Holiday List",
				"holiday_list_name": "RW test list",
				"from_date": nowdate(),
				"to_date": add_days(nowdate(), 5),
				"holidays": [{"holiday_date": add_days(nowdate(), 1), "description": "Test"}],
			}
		).insert()
		frappe.db.set_value("Depot", "Test Depot", "holiday_list", holiday.name)
		with mock.patch.object(auto.jobs, "enqueue_plan", side_effect=claim_instead):
			auto.auto_plan_tomorrow()
		self.assertEqual(self.tomorrow_plans(), [])

	def tomorrow_plan(self, status="Draft"):
		name = open_plan(add_days(nowdate(), 1), "Test Depot")
		frappe.db.set_value("Route Plan", name, "status", status)
		return name

	def enqueued_for(self, enqueue, name):
		return [c for c in enqueue.call_args_list if c.args[0] == name]

	def test_a_draft_plan_made_by_opening_the_day_is_still_planned(self):
		self.turn_on()
		name = self.tomorrow_plan()
		with mock.patch.object(auto.jobs, "enqueue_plan", side_effect=claim_instead) as enqueue:
			auto.auto_plan_tomorrow()
		self.assertEqual(len(self.enqueued_for(enqueue, name)), 1)

	def test_a_planned_day_is_left_alone(self):
		self.turn_on()
		name = self.tomorrow_plan("Planned")
		with mock.patch.object(auto.jobs, "enqueue_plan", side_effect=claim_instead) as enqueue:
			auto.auto_plan_tomorrow()
		self.assertEqual(self.enqueued_for(enqueue, name), [])

	def test_a_failed_plan_is_tried_again_after_an_hour(self):
		self.turn_on()
		name = self.tomorrow_plan("Failed")
		frappe.db.set_value(
			"Route Plan", name, "planning_started_on", frappe.utils.add_to_date(None, minutes=-10)
		)
		with mock.patch.object(auto.jobs, "enqueue_plan", side_effect=claim_instead) as enqueue:
			auto.auto_plan_tomorrow()
		self.assertEqual(self.enqueued_for(enqueue, name), [])
		frappe.db.set_value(
			"Route Plan", name, "planning_started_on", frappe.utils.add_to_date(None, hours=-2)
		)
		with mock.patch.object(auto.jobs, "enqueue_plan", side_effect=claim_instead) as enqueue:
			auto.auto_plan_tomorrow()
		self.assertEqual(len(self.enqueued_for(enqueue, name)), 1)

	def test_auto_publish_is_passed_to_the_run_not_done_before_it(self):
		self.turn_on(publish=1)
		with mock.patch.object(auto.jobs, "enqueue_plan", side_effect=claim_instead) as enqueue:
			auto.auto_plan_tomorrow()
		name = self.tomorrow_plans()[0]
		self.assertTrue(self.enqueued_for(enqueue, name)[0].kwargs["auto_publish"])
		self.assertEqual(frappe.db.get_value("Route Plan", name, "status"), "Planning")

	def test_one_depot_failing_does_not_stop_the_others(self):
		self.turn_on()
		depots = frappe.get_all("Depot", pluck="name")
		with (
			mock.patch.object(auto, "_skip", return_value=False),
			mock.patch.object(auto, "_plan", side_effect=RuntimeError("boom")) as plan,
			mock.patch.object(auto.frappe, "log_error") as log,
		):
			auto.auto_plan_tomorrow()
		self.assertEqual(plan.call_count, len(depots))
		self.assertEqual(log.call_count, len(depots))

	def test_the_run_publishes_when_asked_and_only_after_planning(self):
		plan = self.new_plan()
		jobs.claim(plan.name, f"rw_plan::{plan.name}")
		jobs.plan_day(plan.name, "full", auto_publish=True)
		self.assertEqual(frappe.db.get_value("Route Plan", plan.name, "status"), "Published")
