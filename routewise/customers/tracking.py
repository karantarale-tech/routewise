# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""What a customer may know about a visit: its state and an arrival window. Used by the messages and the tracking page."""

import frappe
from frappe.utils import add_days, get_url, getdate, nowdate

from routewise.planning.units import to_sec

QUARTER = 15 * 60
KEEP_DAYS = 7  # a tracking link stops working this long after the visit
STEPS = ("Scheduled", "On the way", "In progress", "Done")


def eta_window(arrive_sec, late_min=0, width_min=60):
	"""Arrival window in seconds from midnight. It starts on a quarter hour, at or before the planned arrival."""
	start = (arrive_sec + (late_min or 0) * 60) // QUARTER * QUARTER
	return start, start + (width_min or 60) * 60


def clock(seconds, time_format="24 h"):
	"""'14:30' or '2:30 PM'."""
	hour, minute = seconds // 3600 % 24, seconds % 3600 // 60
	if time_format == "24 h":
		return f"{hour:02d}:{minute:02d}"
	return f"{hour % 12 or 12}:{minute:02d} {'AM' if hour < 12 else 'PM'}"


def token_for(job_name):
	"""The job's secret for its tracking link. Made on first use."""
	token = frappe.db.get_value("Service Job", job_name, "tracking_token")
	if not token:
		token = frappe.generate_hash(length=32)
		frappe.db.set_value("Service Job", job_name, "tracking_token", token, update_modified=False)
	return token


def tracking_url(job_name):
	return f"{get_url()}/track/{token_for(job_name)}"


def job_for_token(token):
	"""The job behind a tracking link, or None when the link is unknown or too old."""
	if not isinstance(token, str) or len(token) != 32:
		return None
	job = frappe.db.get_value(
		"Service Job",
		{"tracking_token": token},
		["name", "status", "job_date", "technician", "route_plan", "company"],
		as_dict=True,
	)
	if not job or getdate(job.job_date) < getdate(add_days(nowdate(), -KEEP_DAYS)):
		return None
	return job


def visit(job, settings=None):
	"""The customer's view of a visit. No address, no other customers, first name of the technician only."""
	s = settings or frappe.get_cached_doc("RouteWise Settings")
	stop = _published_stop(job)
	out = {
		"status": job.status,
		# Without a published stop there is no time to show yet, so there are no progress steps either.
		"step": STEPS.index(job.status) if job.status in STEPS and (stop or job.status == "Done") else -1,
		"steps": STEPS,
		"date": getdate(job.job_date),
		"company": job.company or s.company or "",
		"technician": _first_name(job.technician) if stop else "",
		"window": "",
		"stops_before": None,
	}
	if stop and job.status in ("Scheduled", "On the way"):
		out["window"] = " - ".join(window_times(stop, s))
		out["stops_before"] = stop.before
	return frappe._dict(out)


def window_times(stop, settings):
	"""('10:00', '11:00'): the arrival window of a stop as the customer reads it."""
	start, end = eta_window(to_sec(stop.arrive), stop.late_min, settings.eta_window_min)
	return clock(start, settings.time_format), clock(end, settings.time_format)


def _published_stop(job):
	"""The job's stop on a published route, with the number of open visits before it."""
	if not job.route_plan:
		return None
	routes = frappe.get_all(
		"Technician Route", {"route_plan": job.route_plan, "status": ["!=", "Planned"]}, pluck="name"
	)
	if not routes:
		return None
	stop = frappe.db.get_value(
		"Technician Route Stop",
		{"parenttype": "Technician Route", "parent": ["in", routes], "service_job": job.name},
		["parent", "seq", "arrive", "late_min"],
		as_dict=True,
	)
	if not stop:
		return None
	stop.before = frappe.db.count(
		"Technician Route Stop",
		{
			"parenttype": "Technician Route",
			"parent": stop.parent,
			"stop_type": "Job",
			"seq": ["<", stop.seq],
			"done_status": ["not in", ["Done", "Could not do"]],
		},
	)
	return stop


def _first_name(technician):
	return (technician or "").split(" ")[0]
