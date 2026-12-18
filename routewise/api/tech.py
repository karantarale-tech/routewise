# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Endpoints for the technician app. Every call is scoped to the caller's own route."""

import json
from datetime import UTC
from zoneinfo import ZoneInfo

import frappe
from frappe import _
from frappe.utils import add_to_date, cint, flt, get_datetime, get_system_timezone, now_datetime, nowdate

from routewise import proof
from routewise.customers import notify as customer

LATE_CHOICES_MAX = 240
POSITION_TTL = 900  # a position older than 15 minutes is not shown
STATUS_ORDER = ["On the way", "Arrived", "Done", "Could not do"]
FINAL = ("Done", "Could not do")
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
	}


@frappe.whitelist(methods=["POST"])
def update_stop_status(
	route: str | None = None,
	seq: int | None = None,
	status: str = "",
	at: str | None = None,
	note: str = "",
	job: str | None = None,
):
	"""Set a stop's status. Safe to call twice (the app may retry after losing signal)."""
	doc, stop = _own_stop(route, seq, job)
	if status not in STATUS_ORDER:
		frappe.throw(_("Unknown stop or status."))
	when = _when(at)
	if stop.done_status == status:
		return {"ok": True, "repeat": True}
	if not _moves_forward(stop.done_status, status):
		# A stop never goes back, so a customer gets each message once and a finished job stays finished
		return {"ok": True, "ignored": True, "status": stop.done_status}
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
	if status == "On the way":
		customer.on_the_way(stop.service_job)
	elif status == "Done":
		customer.job_done(stop.service_job)
	return {"ok": True}


@frappe.whitelist(methods=["POST"])
def add_proof(
	route: str | None = None,
	seq: int | None = None,
	kind: str = "",
	data: str = "",
	key: str = "",
	signed_by: str = "",
	job: str | None = None,
):
	"""Attach a photo or the customer's signature to the stop's job. Safe to call twice with the same key."""
	_doc, stop = _own_stop(route, seq, job)
	return proof.save(stop.service_job, kind, data, key, signed_by)


@frappe.whitelist(methods=["POST"])
def report_position(route: str, lat: float, lng: float):
	"""Where the technician is now. Kept for 15 minutes in the cache only: there is no location history."""
	doc = _own_route(route)
	lat, lng = flt(lat), flt(lng)
	if not (-90 <= lat <= 90 and -180 <= lng <= 180) or str(doc.plan_date) != nowdate():
		return {"ok": False}
	position = {"lat": round(lat, 5), "lng": round(lng, 5), "at": str(now_datetime())}
	frappe.cache.set_value(position_key(doc.name), position, expires_in_sec=POSITION_TTL)
	frappe.publish_realtime(
		"routewise_position",
		{"route": doc.name, "technician": doc.technician, **position},
		doctype="Route Plan",
		docname=doc.route_plan,
	)
	return {"ok": True}


def position_key(route_name):
	return f"rw:pos:{route_name}"


@frappe.whitelist(methods=["POST"])
def running_late(route: str | None = None, seq: int | None = None, minutes: int = 0, job: str | None = None):
	doc, stop = _own_stop(route, seq, job)
	minutes = max(0, min(cint(minutes), LATE_CHOICES_MAX))
	stop.late_min = minutes
	doc.save(ignore_permissions=True)
	frappe.publish_realtime(
		"routewise_stop_status",
		{"route": doc.name, "late": minutes},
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


def _own_stop(route, seq, job=None):
	"""The caller's route and the job stop to change.

	With a job, the stop is found on the caller's published route for the job's day. An update can wait
	offline while dispatch edits the route, which gives it a new name and new stop numbers."""
	if not job:
		doc = _own_route(route)
		return doc, _job_stop(doc, seq)
	day = frappe.db.get_value("Service Job", job, "job_date")
	parents = frappe.get_all(
		"Technician Route Stop", {"parenttype": "Technician Route", "service_job": job}, pluck="parent"
	)
	name = (
		day
		and parents
		and frappe.db.get_value(
			"Technician Route",
			{
				"name": ["in", parents],
				"user": frappe.session.user,
				"status": ["!=", "Planned"],
				"plan_date": day,
			},
			order_by="modified desc",
		)
	)
	if not name:
		frappe.throw(_("This job is no longer on your route."), frappe.DoesNotExistError)
	doc = _own_route(name)
	return doc, next(s for s in doc.stops if s.service_job == job)


def _job_stop(doc, seq):
	stop = next((s for s in doc.stops if s.seq == cint(seq) and s.service_job), None)
	if not stop:
		frappe.throw(_("Unknown stop."))
	return stop


def _when(at):
	"""The time the technician tapped the button. The app sends it because an update can wait offline.

	A clock that is wrong by more than a day is not trusted."""
	now = now_datetime()
	try:
		when = _site_time(at) if at else now
	except (ValueError, TypeError):
		return now
	return when if add_to_date(now, days=-1) <= when <= add_to_date(now, minutes=5) else now


def _site_time(at):
	"""The app sends UTC. Frappe stores times in the site's time zone, without a zone."""
	when = get_datetime(at)
	if when.tzinfo is None:
		when = when.replace(tzinfo=UTC)
	return when.astimezone(ZoneInfo(get_system_timezone())).replace(tzinfo=None)


def _moves_forward(current, new):
	if not current:
		return True
	if current in FINAL:
		return False
	return STATUS_ORDER.index(new) > STATUS_ORDER.index(current)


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
		if note:
			values["notes"] = note
	return values


def _stop(s, jobs, customers, addresses, proofs):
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
		"proof": proofs.get(s.service_job) or {"photos": 0, "signed": False},
		"job": job,
	}


def _stops(route):
	"""All stops with job, customer, address and proof details in four queries (this endpoint is polled)."""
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
	proofs = proof.counts(ids)
	return [_stop(s, jobs, customers, addresses, proofs) for s in route.stops]
