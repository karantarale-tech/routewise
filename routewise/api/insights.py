# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Insights: what was planned against what happened, for a range of days. Published routes only."""

from datetime import datetime, time, timedelta

import frappe
from frappe.utils import add_days, date_diff, getdate, nowdate

from routewise.planning.units import to_sec

MAX_DAYS = 92
GRACE_MIN = 15  # an arrival up to this long after the planned time is on time


@frappe.whitelist(methods=["GET"])
def summary(start: str | None = None, end: str | None = None, depot: str | None = None):
	"""Totals, one row per day and one row per technician."""
	frappe.has_permission("Route Plan", "read", throw=True)
	last = getdate(end or nowdate())
	first = getdate(start or add_days(last, -29))
	if not 0 <= date_diff(last, first) < MAX_DAYS:
		frappe.throw(frappe._("Pick a range of {0} days or less.").format(MAX_DAYS))
	routes = _routes(first, last, depot)
	stops = _stops([r.name for r in routes])
	return {"start": str(first), "end": str(last), **summarise(routes, stops)}


def summarise(routes, stops):
	"""Pure: routes are rows of Technician Route, stops are the job stops of those routes."""
	by_route = {r.name: r for r in routes}
	days, techs, total = {}, {}, Tally()
	for r in routes:
		for tally in (
			total,
			days.setdefault(str(r.plan_date), Tally()),
			techs.setdefault(r.technician, Tally()),
		):
			tally.add_route(r)
	for s in stops:
		r = by_route[s.parent]
		for tally in (total, days[str(r.plan_date)], techs[r.technician]):
			tally.add_stop(s, r.plan_date)
	return {
		"totals": total.as_dict(),
		"days": [{"date": d, **t.as_dict()} for d, t in sorted(days.items())],
		"technicians": [{"technician": n, **t.as_dict()} for n, t in sorted(techs.items())],
	}


class Tally:
	"""Running totals for one group (everything, a day, or a technician)."""

	def __init__(self):
		self.routes = self.jobs = self.done = self.failed = 0
		self.timed = self.on_time = 0
		self.drive_min = self.work_min = self.overtime_min = 0
		self.drive_km = 0.0

	def add_route(self, r):
		self.routes += 1
		self.drive_min += r.drive_min or 0
		self.work_min += r.work_min or 0
		self.overtime_min += r.overtime_min or 0
		self.drive_km += r.drive_km or 0

	def add_stop(self, s, day):
		self.jobs += 1
		self.done += s.done_status == "Done"
		self.failed += s.done_status == "Could not do"
		if s.actual_arrive:
			planned = datetime.combine(getdate(day), time()) + timedelta(seconds=to_sec(s.arrive))
			self.timed += 1
			self.on_time += s.actual_arrive <= planned + timedelta(minutes=GRACE_MIN)

	def as_dict(self):
		return {
			"routes": self.routes,
			"jobs": self.jobs,
			"done": self.done,
			"failed": self.failed,
			"open": self.jobs - self.done - self.failed,
			"completion_pct": _pct(self.done, self.jobs),
			"on_time_pct": _pct(self.on_time, self.timed),
			"timed": self.timed,
			"drive_min": self.drive_min,
			"drive_km": round(self.drive_km, 1),
			"work_min": self.work_min,
			"overtime_min": self.overtime_min,
			"jobs_per_route": round(self.jobs / self.routes, 1) if self.routes else 0,
			"drive_min_per_job": round(self.drive_min / self.jobs) if self.jobs else 0,
		}


def _pct(part, whole):
	"""None when there is nothing to measure, so the screen can show a dash and not a false 0 %."""
	return round(100 * part / whole) if whole else None


def _routes(first, last, depot):
	filters = {"plan_date": ["between", [first, last]], "status": ["!=", "Planned"]}
	if depot:
		plans = frappe.get_all(
			"Route Plan", {"depot": depot, "plan_date": ["between", [first, last]]}, pluck="name"
		)
		filters["route_plan"] = ["in", plans or [""]]
	fields = ["name", "technician", "plan_date", "drive_min", "drive_km", "work_min", "overtime_min"]
	return frappe.get_all("Technician Route", filters, fields)


def _stops(route_names):
	return frappe.get_all(
		"Technician Route Stop",
		{"parenttype": "Technician Route", "parent": ["in", route_names or [""]], "stop_type": "Job"},
		["parent", "arrive", "done_status", "actual_arrive"],
	)
