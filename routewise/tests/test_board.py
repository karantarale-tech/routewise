# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

from unittest import mock

import frappe

from routewise.api import board, plan
from routewise.tests.helpers import SettingsGuard
from routewise.tests.test_plan_flow import DAY, PlanFlowCase


class TestDayStrip(PlanFlowCase):
	def strip(self, start="2031-03-01", days=7):
		return {d["date"]: d for d in board.day_strip(start, days, "Test Depot")}

	def test_counts_jobs_and_hours_for_the_day(self):
		day = self.strip()[DAY]
		self.assertEqual(day["jobs"], 4)
		self.assertEqual(day["job_hours"], 4.0)  # four 60-minute jobs
		self.assertGreater(day["capacity_hours"], 0)
		self.assertIsNone(day["plan"])

	def test_days_without_jobs_are_listed_too(self):
		strip = self.strip()
		self.assertEqual(len(strip), 7)
		self.assertEqual(strip["2031-03-01"]["jobs"], 0)

	def test_shows_the_plan_state(self):
		self.run_plan(self.new_plan())
		self.assertEqual(self.strip()[DAY]["plan"]["status"], "Planned")

	def test_a_holiday_has_no_capacity_and_is_flagged(self):
		hl = frappe.get_doc(
			{
				"doctype": "Holiday List",
				"holiday_list_name": "Test strip list",
				"from_date": "2031-03-01",
				"to_date": "2031-03-31",
				"holidays": [{"holiday_date": DAY, "description": "Test"}],
			}
		).insert()
		frappe.db.set_value("Depot", "Test Depot", "holiday_list", hl.name)
		day = self.strip()[DAY]
		self.assertEqual((day["holiday"], day["capacity_hours"]), (True, 0))

	def test_uses_few_queries(self):
		before = frappe.db.sql("show session status like 'Questions'")[0][1]
		self.strip(days=28)
		used = int(frappe.db.sql("show session status like 'Questions'")[0][1]) - int(before)
		self.assertLess(used, 25, "the strip must not query once per day")


class TestPlanOtherDays(PlanFlowCase):
	def test_creates_and_starts_a_plan_for_each_open_day(self):
		with mock.patch("routewise.api.plan.jobs.enqueue_plan") as enqueue:
			started = plan.run_days("Test Depot", [DAY])
		self.assertEqual(len(started), 1)
		enqueue.assert_called_once_with(started[0], "full")
		self.assertEqual(frappe.db.get_value("Route Plan", started[0], "plan_date").isoformat(), DAY)

	def test_a_day_that_is_already_planned_is_left_alone(self):
		self.run_plan(self.new_plan())
		with mock.patch("routewise.api.plan.jobs.enqueue_plan") as enqueue:
			self.assertEqual(plan.run_days("Test Depot", [DAY]), [])
		enqueue.assert_not_called()

	def test_only_plain_dates_are_accepted(self):
		with mock.patch("routewise.api.plan.jobs.enqueue_plan") as enqueue:
			self.assertEqual(plan.run_days("Test Depot", [{"plan_date": ["!=", ""]}, 5]), [])
		enqueue.assert_not_called()

	def test_a_list_is_required(self):
		with self.assertRaises(frappe.exceptions.FrappeTypeError):
			plan.run_days("Test Depot", "2031-03-03,2031-03-04")


class TestBoardTraffic(SettingsGuard, PlanFlowCase):
	def set_traffic(self, mode):
		s = frappe.get_doc("RouteWise Settings")
		s.traffic_mode = mode
		s.traffic_weekdays_only = 0
		s.set("traffic_periods", [])
		s.append(
			"traffic_periods",
			{"start_time": "07:00:00", "end_time": "09:00:00", "factor": 1.3, "source": "Manual"},
		)
		s.save(ignore_permissions=True)

	def test_the_board_lists_the_rush_hours_when_traffic_is_on(self):
		self.set_traffic("Manual")
		plan_name = self.new_plan().name
		self.assertEqual(board.get_board(plan_name)["traffic"], [[7 * 3600, 9 * 3600, 1.3]])

	def test_the_board_has_none_when_traffic_is_off(self):
		self.set_traffic("Off")
		self.assertEqual(board.get_board(self.new_plan().name)["traffic"], [])

	def test_a_plan_made_with_traffic_has_longer_drives(self):
		self.set_traffic("Off")
		free = self.run_plan(self.new_plan())
		free_drive = free.drive_min
		frappe.delete_doc("Route Plan", free.name, force=True, ignore_permissions=True)
		s = frappe.get_doc("RouteWise Settings")
		s.traffic_mode = "Manual"
		s.set("traffic_periods", [])
		s.append(
			"traffic_periods",
			{"start_time": "00:00:00", "end_time": "23:59:00", "factor": 2.0, "source": "Manual"},
		)
		s.save(ignore_permissions=True)
		busy = self.run_plan(self.new_plan())
		self.assertGreater(busy.drive_min, free_drive)
