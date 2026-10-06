# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Endpoints for the technician app. Every call is scoped to the caller's own route."""

import json

import frappe
from frappe import _
from frappe.utils import get_datetime, now_datetime, nowdate

STATUS_ORDER = ["On the way", "Arrived", "Done", "Could not do"]
JOB_STATUS = {
	"On the way": "On the way",
	"Arrived": "In progress",
	"Done": "Done",
	"Could not do": "Could not do",
}


def _me():
	tech = frappe.db.get_value("Technician", {"user": frappe.session.user, "active": 1})
	if not tech:
		frappe.throw(_("You are not set up as a technician."), frappe.PermissionError)
	return tech


@frappe.whitelist(methods=["GET"])
def get_my_route(date: str | None = None):
	"""A published route with job details. Without a date: today's, else the next one coming up."""
	tech = _me()
	filters = {"technician": tech, "status": ["!=", "Planned"]}
	if date:
		name = frappe.db.get_value("Technician Route", {**filters, "plan_date": date})
	else:
		name = frappe.db.get_value(
			"Technician Route", {**filters, "plan_date": [">=", nowdate()]}, order_by="plan_date asc"
		)
	if not name:
		return None
	route = frappe.get_doc("Technician Route", name)
	return {
		"name": route.name,
		"date": str(route.plan_date),
		"technician": route.technician,
		"color": route.color,
		"changed": bool(route.changed_after_publish) or not route.acknowledged_on,
		"acknowledged_on": route.acknowledged_on,
		"drive_min": route.drive_min,
		"drive_km": route.drive_km,
		"job_count": route.job_count,
		"stops": _stops(route),
		"load": [l.as_dict() for l in route.load],
	}


@frappe.whitelist(methods=["POST"])
def update_stop_status(route: str, seq: int, status: str, at: str | None = None, note: str = ""):
	"""Set a stop's status. Safe to call twice (the app may retry after losing signal)."""
	doc = _own_route(route)
	stop = next((s for s in doc.stops if s.seq == int(seq)), None)
	if not stop or not stop.service_job or status not in STATUS_ORDER:
		frappe.throw(_("Unknown stop or status."))
	when = get_datetime(at) if at else now_datetime()
	if stop.done_status == status:
		return {"ok": True, "repeat": True}
	_apply_status(stop, status, when, note)
	doc.save(ignore_permissions=True)
	frappe.db.set_value(
		"Service Job", stop.service_job, _job_values(status, when, note), update_modified=False
	)
	frappe.publish_realtime(
		"routewise_stop_status",
		{"route": doc.name, "seq": stop.seq, "job": stop.service_job, "status": status},
		doctype="Route Plan",
		docname=doc.route_plan,
		after_commit=True,
	)
	return {"ok": True}


@frappe.whitelist(methods=["POST"])
def running_late(route: str, seq: int, minutes: int):
	doc = _own_route(route)
	for s in doc.stops:
		if s.seq == int(seq):
			s.late_min = int(minutes)
	doc.save(ignore_permissions=True)
	frappe.publish_realtime(
		"routewise_stop_status",
		{"route": doc.name, "late": int(minutes)},
		doctype="Route Plan",
		docname=doc.route_plan,
		after_commit=True,
	)
	return {"ok": True}


@frappe.whitelist(methods=["POST"])
def acknowledge_route(route: str):
	doc = _own_route(route)
	doc.db_set("acknowledged_on", now_datetime())
	return {"ok": True}


def _own_route(name):
	doc = frappe.get_doc("Technician Route", name)
	if doc.user != frappe.session.user or doc.status == "Planned":
		frappe.throw(_("This is not your route."), frappe.PermissionError)
	return doc


def _apply_status(stop, status, when, note):
	stop.done_status = status
	stop.note = note or stop.note
	if status == "Arrived":
		stop.actual_arrive = when
	if status in ("Done", "Could not do"):
		stop.actual_finish = when
		stop.actual_arrive = stop.actual_arrive or when


def _job_values(status, when, note):
	values = {"status": JOB_STATUS[status]}
	if status == "Arrived":
		values["actual_start"] = when
	if status in ("Done", "Could not do"):
		values["actual_end"] = when
		values["notes"] = note
	return values


def _stop(s, jobs, customers, addresses):
	job = dict(jobs.get(s.service_job) or {})
	if job:
		job["customer_name"] = customers.get(job.get("customer"), "")
		job["address_text"] = addresses.get(job.get("address"), "")
		job["window_from"], job["window_to"] = (
			str(job.get("window_from") or ""),
			str(job.get("window_to") or ""),
		)
	return {
		"seq": s.seq,
		"type": s.stop_type,
		"job_id": s.service_job,
		"lat": s.latitude,
		"lng": s.longitude,
		"arrive": str(s.arrive),
		"finish": str(s.finish),
		"shape": s.leg_shape,
		"steps": json.loads(s.leg_steps or "[]"),
		"drive_min": s.leg_drive_min,
		"km": s.leg_km,
		"done_status": s.done_status,
		"late_min": s.late_min,
		"job": job,
	}


def _stops(route):
	"""All stops with job, customer and address details in three queries (this endpoint is polled)."""
	ids = [s.service_job for s in route.stops if s.service_job]
	rows = frappe.get_all(
		"Service Job",
		{"name": ["in", ids or [""]]},
		[
			"name",
			"customer",
			"description",
			"address",
			"contact_phone",
			"window_from",
			"window_to",
			"priority",
			"duration_min",
		],
	)
	jobs = {r.name: r for r in rows}
	cust = [r.customer for r in rows if r.customer]
	customers = {
		c.name: c.customer_name
		for c in frappe.get_all("Customer", {"name": ["in", cust or [""]]}, ["name", "customer_name"])
	}
	addrs = frappe.get_all(
		"Address",
		{"name": ["in", [r.address for r in rows if r.address] or [""]]},
		["name", "address_line1", "address_line2", "city", "pincode"],
	)
	addresses = {
		a.name: ", ".join(x for x in (a.address_line1, a.address_line2, a.city, a.pincode) if x)
		for a in addrs
	}
	return [_stop(s, jobs, customers, addresses) for s in route.stops]
