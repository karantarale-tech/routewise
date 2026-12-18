# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Visit updates for customers: scheduled, on the way, done. Email always, a text message when it is set up.

A message problem must never block the dispatcher or the technician, so every send is guarded."""

import frappe
from frappe import _
from frappe.utils import getdate

from routewise.customers import tracking

JOB_FIELDS = ("name", "customer", "contact_email", "contact_phone", "job_date", "company", "notified_window")


def route_published(route):
	"""Tell each customer on the route when to expect the visit. A second publish only tells those whose time changed."""
	s = _settings()
	if not s:
		return
	for stop in route.stops:
		if stop.service_job and not stop.done_status:
			_guard(_scheduled, stop, s)


def on_the_way(job_name):
	s = _settings()
	if s:
		_guard(_send, _job(job_name), "on_the_way", s)


def job_done(job_name):
	s = _settings()
	if s and s.notify_done:
		_guard(_send, _job(job_name), "done", s)


def send_sms(phone, text):
	"""Runs in a worker: the gateway call can be slow.

	The public send_sms allows only System Managers and the roles in SMS Settings. This message is sent by RouteWise
	itself after a permitted action of a dispatcher or technician, so it skips that per-user check."""
	from frappe.core.doctype.sms_settings.sms_settings import _send_sms as gateway

	gateway([phone], text, success_msg=False)


def _scheduled(stop, s):
	job = _job(stop.service_job)
	window = tracking.window_times(stop, s)
	stamp = f"{job.job_date} {window[0]}"
	if job.notified_window == stamp:
		return
	kind = "rescheduled" if job.notified_window else "scheduled"
	_send(job, kind, s, window)
	frappe.db.set_value("Service Job", job.name, "notified_window", stamp, update_modified=False)


def _send(job, kind, s, window=None):
	text = _text(job, kind, s, window)
	link = tracking.tracking_url(job.name)
	email = job.contact_email or frappe.db.get_value("Customer", job.customer, "email_id")
	if email:
		frappe.sendmail(
			recipients=[email],
			subject=text,
			message=f"<p>{frappe.utils.escape_html(text)}</p><p><a href='{link}'>{_('Follow your visit')}</a></p>",
			reference_doctype="Service Job",
			reference_name=job.name,
		)
	if s.notify_sms and job.contact_phone and _sms_ready():
		frappe.enqueue(
			"routewise.customers.notify.send_sms",
			queue="short",
			enqueue_after_commit=True,
			phone=job.contact_phone,
			text=f"{text} {link}",
		)


def _text(job, kind, s, window):
	who = job.company or s.company or _("Your service team")
	day = getdate(job.job_date).strftime("%A %d %B")
	if kind == "scheduled":
		return _("{0}: your visit is on {1}, between {2} and {3}.").format(who, day, *window)
	if kind == "rescheduled":
		return _("{0}: your visit has a new time. {1}, between {2} and {3}.").format(who, day, *window)
	if kind == "on_the_way":
		return _("{0}: your technician is on the way.").format(who)
	return _("{0}: your visit is complete. Thank you.").format(who)


def _job(name):
	return frappe.db.get_value("Service Job", name, JOB_FIELDS, as_dict=True)


def _settings():
	s = frappe.get_cached_doc("RouteWise Settings")
	return s if s.notify_customers else None


def _sms_ready():
	return bool(frappe.db.get_single_value("SMS Settings", "sms_gateway_url"))


def _guard(fn, *args):
	try:
		fn(*args)
	except Exception:
		frappe.log_error(title="RouteWise: customer message failed")
