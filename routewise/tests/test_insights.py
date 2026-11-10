# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

from datetime import datetime

import frappe
from frappe.tests import UnitTestCase

from routewise.api import insights, tech
from routewise.tests.test_plan_flow import DAY
from routewise.tests.test_technician_and_setup import ANN, TechnicianCase


def route(name, technician, day="2031-03-03", **kw):
	values = {"drive_min": 60, "drive_km": 40.0, "work_min": 240, "overtime_min": 0, **kw}
	return frappe._dict(name=name, technician=technician, plan_date=day, **values)


def stop(parent, arrive, status="", actual=None):
	return frappe._dict(parent=parent, arrive=arrive, done_status=status, actual_arrive=actual)


class TestSummarise(UnitTestCase):
	def setUp(self):
		routes = [route("r1", "Ann"), route("r2", "Bob", drive_min=30, overtime_min=20)]
		stops = [
			stop("r1", "09:00:00", "Done", datetime(2031, 3, 3, 9, 10)),
			stop("r1", "11:00:00", "Done", datetime(2031, 3, 3, 11, 40)),
			stop("r1", "13:00:00", "Could not do", datetime(2031, 3, 3, 13, 0)),
			stop("r2", "09:00:00"),
		]
		self.out = insights.summarise(routes, stops)

	def test_totals_count_jobs_and_driving(self):
		totals = self.out["totals"]
		self.assertEqual((totals["jobs"], totals["done"], totals["failed"], totals["open"]), (4, 2, 1, 1))
		self.assertEqual((totals["drive_min"], totals["overtime_min"], totals["routes"]), (90, 20, 2))
		self.assertEqual(totals["completion_pct"], 50)

	def test_on_time_allows_a_short_delay_and_ignores_unvisited_stops(self):
		self.assertEqual(self.out["totals"]["timed"], 3)
		self.assertEqual(self.out["totals"]["on_time_pct"], 67)

	def test_rows_per_technician_and_day(self):
		by_tech = {r["technician"]: r for r in self.out["technicians"]}
		self.assertEqual((by_tech["Ann"]["jobs"], by_tech["Bob"]["jobs"]), (3, 1))
		self.assertIsNone(by_tech["Bob"]["on_time_pct"])
		self.assertEqual([d["date"] for d in self.out["days"]], ["2031-03-03"])

	def test_nothing_to_measure_gives_no_percentages(self):
		totals = insights.summarise([], [])["totals"]
		self.assertEqual((totals["jobs"], totals["completion_pct"], totals["on_time_pct"]), (0, None, None))


class TestInsightsApi(TechnicianCase):
	def test_summary_reads_published_routes_of_the_range(self):
		self.as_user(ANN)
		mine = tech.get_my_route(DAY)
		first = next(s for s in mine["stops"] if s["type"] == "Job")
		tech.update_stop_status(mine["name"], first["seq"], "Done")
		frappe.set_user("Administrator")
		out = insights.summary(DAY, DAY, "Test Depot")
		self.assertEqual((out["totals"]["jobs"], out["totals"]["done"]), (len(self.jobs), 1))
		self.assertEqual(insights.summary(DAY, DAY, "No such depot")["totals"]["jobs"], 0)

	def test_a_technician_cannot_read_insights(self):
		self.as_user(ANN)
		with self.assertRaises(frappe.PermissionError):
			insights.summary(DAY, DAY)

	def test_a_long_range_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			insights.summary("2030-01-01", DAY)
