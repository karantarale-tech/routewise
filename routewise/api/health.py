# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Setup health check: what is configured, and what will affect planning."""

import frappe
from frappe import _

from routewise.permissions import require_manager


@frappe.whitelist(methods=["GET"])
def health_check():
	require_manager()
	s = frappe.get_doc("RouteWise Settings")
	c = counts()
	return [
		_roads_check(s),
		_traffic_check(s),
		_email_check(s),
		_check(
			"depot",
			_("Depot with a map pin"),
			c["depots_pinned"] > 0,
			_("Add a depot and place it on the map."),
			"setup/depots",
		),
		_check(
			"skills",
			_("Skills and job types"),
			c["skills"] > 0 and c["job_types"] > 0,
			_("Add skills and job types, or pick an industry template."),
			"setup/skills",
		),
		_check(
			"techs",
			_("Technicians with a login"),
			c["technicians_with_user"] > 0,
			_("Add technicians and give them a login for the app."),
			"setup/technicians",
		),
		_check(
			"pins",
			_("Jobs have map pins"),
			c["jobs_without_pin"] == 0,
			_("{0} open jobs have no map pin.").format(c["jobs_without_pin"]),
			"/desk/service-job?latitude=0",
		),
		_check(
			"holidays",
			_("Holiday list"),
			bool(s.default_holiday_list),
			_("No holiday list: weekends and holidays will be planned."),
			"setup/hours",
		),
	]


def _roads_check(s):
	if s.road_engine == "Estimates only":
		return _check(
			"roads",
			_("Road service"),
			False,
			_("Travel times are estimates. Connect a road service for real roads."),
			"setup/roads",
		)
	failed = s.roads_checked_on and not s.roads_ok
	return _check(
		"roads",
		_("Road service"),
		not failed,
		_("The road service is not answering: {0}").format(s.roads_message or ""),
		"setup/roads",
	)


def _traffic_check(s):
	empty = s.traffic_mode != "Off" and not s.traffic_periods
	message = _("Traffic is on but no slow-downs are set. Add them, or update from the provider.")
	return _check("traffic", _("Traffic"), not empty, message, "setup/traffic")


def email_ready():
	"""Frappe sends nothing without a default outgoing Email Account."""
	return bool(frappe.db.exists("Email Account", {"enable_outgoing": 1, "default_outgoing": 1}))


def _email_check(s):
	who = _("Technicians and customers") if s.notify_customers else _("Technicians")
	message = _("No outgoing email account. {0} get no email from RouteWise.").format(who)
	return _check("email", _("Outgoing email"), email_ready(), message, "/desk/email-account")


def _check(id, label, ok, message, fix):
	return {
		"id": id,
		"label": label,
		"status": "ok" if ok else "warn",
		"message": "" if ok else message,
		"fix": fix,
	}


def counts():
	return {
		"depots": frappe.db.count("Depot"),
		"depots_pinned": frappe.db.count("Depot", {"latitude": ["!=", 0]}),
		"skills": frappe.db.count("Service Skill"),
		"job_types": frappe.db.count("Service Job Type"),
		"technicians": frappe.db.count("Technician"),
		"technicians_with_user": frappe.db.count("Technician", {"user": ["is", "set"]}),
		"jobs_open": frappe.db.count("Service Job", {"status": "Open"}),
		"jobs_without_pin": frappe.db.count("Service Job", {"status": "Open", "latitude": 0}),
	}
