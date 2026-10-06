# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Data for the Dispatch board. One call returns everything the screen draws."""

import frappe
from frappe.utils import add_days, getdate, nowdate

from routewise.planning.units import to_sec


@frappe.whitelist(methods=["GET"])
def get_board(plan: str):
	"""Plan, routes with stops and road shapes, technicians and the not-planned list."""
	frappe.has_permission("Route Plan", "read", plan, throw=True)
	doc = frappe.get_doc("Route Plan", plan)
	return {
		"plan": _plan(doc),
		"routes": [_route(frappe.get_doc("Technician Route", n)) for n in _route_names(plan)],
		"not_planned": [_not_planned(r) for r in doc.not_planned],
		"technicians": _technicians(doc),
		"jobs": _jobs(doc, plan),
	}


@frappe.whitelist(methods=["GET"])
def depots():
	frappe.has_permission("Depot", "read", throw=True)
	return frappe.get_list("Depot", fields=["name", "latitude", "longitude"], order_by="name")


@frappe.whitelist(methods=["POST"])
def open_plan(date: str, depot: str):
	"""Find or create the plan for a day and depot."""
	frappe.has_permission("Route Plan", "create", throw=True)
	name = frappe.db.get_value("Route Plan", {"plan_date": date, "depot": depot})
	if name:
		return name
	try:
		return frappe.get_doc({"doctype": "Route Plan", "plan_date": date, "depot": depot}).insert().name
	except frappe.DuplicateEntryError, frappe.ValidationError:
		# Someone else opened the same day a moment ago.
		return frappe.db.get_value("Route Plan", {"plan_date": date, "depot": depot})


@frappe.whitelist(methods=["GET"])
def day_strip(start: str | None = None, days: int = 14, depot: str | None = None):
	"""Per day: job hours vs technician hours, so overloaded days stand out."""
	frappe.has_permission("Route Plan", "read", throw=True)
	start = getdate(start or nowdate())
	return [_day(add_days(start, i), depot) for i in range(int(days))]


def _day(day, depot):
	filters = {"job_date": day, "status": ["not in", ["Cancelled", "Done", "Could not do"]]}
	if depot:
		filters["depot"] = depot
	jobs = frappe.get_all("Service Job", filters, ["duration_min"])
	techs = frappe.get_all("Technician", {"active": 1, **({"depot": depot} if depot else {})}, ["name"])
	s = frappe.get_cached_doc("RouteWise Settings")
	hours = (to_sec(s.work_end, 17 * 3600) - to_sec(s.work_start, 8 * 3600)) / 3600 - (
		s.break_minutes or 0
	) / 60
	plan = frappe.db.get_value(
		"Route Plan",
		{"plan_date": day, **({"depot": depot} if depot else {})},
		["name", "status"],
		as_dict=True,
	)
	return {
		"date": str(day),
		"jobs": len(jobs),
		"job_hours": round(sum(j.duration_min or 0 for j in jobs) / 60, 1),
		"capacity_hours": round(len(techs) * hours, 1),
		"plan": plan,
	}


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
