# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Data for the Dispatch board. One call returns everything the screen draws."""

import frappe
from frappe.utils import add_days, getdate, nowdate

from routewise.api.tech import position_key
from routewise.customers import tracking
from routewise.planning import jobs
from routewise.planning.collect import traffic_profile
from routewise.planning.units import to_sec
from routewise.routewise.doctype.route_plan import route_plan


def _attribution():
	"""Google asks for its name next to its route lines on a map that is not a Google map."""
	s = frappe.get_cached_doc("RouteWise Settings")
	return "Route lines © Google" if s.road_engine == "Google Maps" and s.google_draw_routes else ""


def _traffic(doc):
	"""Slow-down periods used on this plan's day, as [start_sec, end_sec, factor]. Empty when traffic is off."""
	profile = traffic_profile(frappe.get_cached_doc("RouteWise Settings"), doc.plan_date)
	return profile.as_rows() if profile else []


@frappe.whitelist(methods=["GET"])
def get_board(plan: str):
	"""Plan, routes with stops and road shapes, technicians and the not-planned list."""
	frappe.has_permission("Route Plan", "read", plan, throw=True)
	if jobs.is_stuck(plan):
		# A run whose worker died must not hold the plan until the next cron tick. This is a GET, which saves
		# nothing, so a short job frees it. The board polls while it plans and shows the result.
		frappe.enqueue(  # nosemgrep -- queues a Redis job only, no database write
			"routewise.planning.jobs.recover_if_stuck",
			plan_name=plan,
			queue="short",
			job_id=f"rw_recover::{plan}",
			deduplicate=True,
		)
	doc = frappe.get_doc("Route Plan", plan)
	return {
		"plan": _plan(doc),
		"routes": [_route(frappe.get_doc("Technician Route", n)) for n in _route_names(plan)],
		"not_planned": [_not_planned(r) for r in doc.not_planned],
		"technicians": _technicians(doc),
		"jobs": _jobs(doc, plan),
		"traffic": _traffic(doc),
		"attribution": _attribution(),
	}


@frappe.whitelist(methods=["POST"])
def tracking_link(job: str):
	"""The customer's tracking page for a job, for a dispatcher to send by hand."""
	frappe.has_permission("Service Job", "read", job, throw=True)
	return tracking.tracking_url(job)


@frappe.whitelist(methods=["GET"])
def depots():
	frappe.has_permission("Depot", "read", throw=True)
	return frappe.get_list("Depot", fields=["name", "latitude", "longitude"], order_by="name")


@frappe.whitelist(methods=["POST"])
def open_plan(date: str, depot: str):
	"""Find or create the plan for a day and depot."""
	frappe.has_permission("Route Plan", "create", throw=True)
	return route_plan.open_plan(date, depot)


@frappe.whitelist(methods=["GET"])
def day_strip(start: str | None = None, days: int = 14, depot: str | None = None):
	"""Per day: job hours vs technician hours, so overloaded days stand out. A few grouped queries, not one per day."""
	frappe.has_permission("Route Plan", "read", throw=True)
	first = getdate(start or nowdate())
	last = add_days(first, min(int(days), 62) - 1)
	span = ["between", [first, last]]
	where = {"job_date": span, "status": ["not in", ["Cancelled", "Done", "Could not do"]]}
	by_depot = {"depot": depot} if depot else {}
	jobs = {
		r.job_date: r
		for r in frappe.get_all(
			"Service Job",
			{**where, **by_depot},
			["job_date", {"COUNT": "name", "as": "jobs"}, {"SUM": "duration_min", "as": "minutes"}],
			group_by="job_date",
		)
	}
	plans = {
		p.plan_date: {"name": p.name, "status": p.status}
		for p in frappe.get_all(
			"Route Plan", {"plan_date": span, **by_depot}, ["plan_date", "name", "status"]
		)
	}
	techs = frappe.db.count("Technician", {"active": 1, **by_depot})
	hours = _day_hours()
	off = _holidays(depot, first, last)
	out = []
	for i in range((getdate(last) - first).days + 1):
		day = add_days(first, i)
		j = jobs.get(day)
		out.append(
			{
				"date": str(day),
				"jobs": j.jobs if j else 0,
				"job_hours": round((j.minutes or 0) / 60, 1) if j else 0,
				"capacity_hours": 0 if day in off else round(techs * hours, 1),
				"holiday": day in off,
				"plan": plans.get(day),
			}
		)
	return out


def _day_hours():
	s = frappe.get_cached_doc("RouteWise Settings")
	return (to_sec(s.work_end, 17 * 3600) - to_sec(s.work_start, 8 * 3600)) / 3600 - (
		s.break_minutes or 0
	) / 60


def _holidays(depot, first, last):
	"""Dates in the range that are holidays for this depot (or the default list)."""
	lst = (
		frappe.db.get_value("Depot", depot, "holiday_list") if depot else None
	) or frappe.db.get_single_value("RouteWise Settings", "default_holiday_list")
	if not lst:
		return set()
	rows = frappe.get_all(
		"Holiday", {"parent": lst, "holiday_date": ["between", [first, last]]}, pluck="holiday_date"
	)
	return {getdate(d) for d in rows}


def _plan(doc):
	keys = (
		"name",
		"plan_date",
		"depot",
		"status",
		"revision",
		"road_source",
		"last_error",
		"planning_style",
		"jobs_total",
		"jobs_planned",
		"jobs_not_planned",
		"drive_min",
		"drive_km",
		"overtime_min",
		"utilization_pct",
		"w_driving",
		"w_important",
		"w_overtime",
		"w_even",
		"w_preferred",
	)
	depot = frappe.get_cached_doc("Depot", doc.depot)
	out = {k: doc.get(k) for k in keys}
	out["depot_point"] = [depot.latitude, depot.longitude]
	return out


def _route(doc):
	stops = [_stop(s) for s in doc.stops]
	return {
		"name": doc.name,
		"technician": doc.technician,
		"color": doc.color,
		"status": doc.status,
		"changed_after_publish": doc.changed_after_publish,
		"drive_min": doc.drive_min,
		"drive_km": doc.drive_km,
		"overtime_min": doc.overtime_min,
		"job_count": doc.job_count,
		"start_time": str(doc.start_time),
		"end_time": str(doc.end_time),
		"shift_end": str(doc.shift_end or ""),
		"stops": stops,
		"position": frappe.cache.get_value(position_key(doc.name)),
	}


def _stop(s):
	return {
		"seq": s.seq,
		"type": s.stop_type,
		"job": s.service_job,
		"lat": s.latitude,
		"lng": s.longitude,
		"arrive": str(s.arrive),
		"start": str(s.start),
		"finish": str(s.finish),
		"wait_min": s.wait_min,
		"drive_min": s.leg_drive_min,
		"km": s.leg_km,
		"shape": s.leg_shape,
		"locked": s.locked,
		"warnings": s.warnings,
		"done_status": s.done_status,
		"late_min": s.late_min,
	}


def _not_planned(r):
	return {
		"job": r.service_job,
		"reason": r.reason,
		"detail": r.detail,
		"hint_technician": r.hint_technician,
		"hint_position": r.hint_position,
		"hint_extra_min": r.hint_extra_min,
	}


def _technicians(doc):
	rows = frappe.get_all(
		"Technician",
		{"depot": doc.depot, "active": 1},
		[
			"name",
			"technician_name",
			"color",
			"user",
			"vehicle_type",
			"start_from",
			"home_latitude",
			"home_longitude",
		],
	)
	notes = {r.technician: r.note for r in doc.technicians}
	skills = _group("Technician Skill", "parent", [r["name"] for r in rows], "skill")
	for r in rows:
		r["note"] = notes.get(r["name"])
		r["skills"] = skills.get(r["name"], [])
	return rows


def _jobs(doc, plan):
	"""Light job info for popups and cards: this depot's jobs for the day, in three queries."""
	rows = frappe.get_all(
		"Service Job",
		{"job_date": doc.plan_date, "status": ["!=", "Cancelled"]},
		[
			"name",
			"customer",
			"job_type",
			"priority",
			"status",
			"duration_min",
			"window_from",
			"window_to",
			"latitude",
			"longitude",
			"address",
			"contact_phone",
			"locked",
			"technician",
			"description",
			"depot",
		],
	)
	rows = [r for r in rows if r.depot in (doc.depot, None, "")]
	names = {
		c.name: c.customer_name
		for c in frappe.get_all(
			"Customer",
			{"name": ["in", [r.customer for r in rows if r.customer] or [""]]},
			["name", "customer_name"],
		)
	}
	skills = _group("Service Job Skill", "parent", [r["name"] for r in rows], "skill")
	for r in rows:
		r["window_from"], r["window_to"] = str(r.window_from or ""), str(r.window_to or "")
		r["customer_name"] = names.get(r.customer, "")
		r["skills"] = skills.get(r["name"], [])
	return rows


def _group(doctype, key, values, field):
	"""{parent: [field, ...]} for many parents in one query."""
	out = {}
	for row in frappe.get_all(doctype, {key: ["in", values or [""]]}, [key, field], order_by="idx"):
		out.setdefault(row[key], []).append(row[field])
	return out


def _route_names(plan):
	return frappe.get_all("Technician Route", {"route_plan": plan}, pluck="name", order_by="technician")
