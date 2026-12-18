# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""The automatic plan for tomorrow. Runs from the scheduler every 15 minutes."""

import frappe
from erpnext.setup.doctype.holiday_list.holiday_list import is_holiday
from frappe.utils import add_days, getdate, now_datetime, nowdate, time_diff_in_seconds

from routewise.planning import jobs
from routewise.planning.units import to_sec

RETRY_FAILED_SEC = 3600  # a failed automatic plan is tried again after this long


def auto_plan_tomorrow():
	"""Make tomorrow's plan once the set time has passed. Needs 'Plan tomorrow automatically' on."""
	jobs.recover_stuck_plans()
	frappe.db.commit()  # nosemgrep -- background job: saves progress before long work
	s = frappe.get_cached_doc("RouteWise Settings")
	if not (s.setup_complete and s.auto_plan):
		return
	now = now_datetime()
	if now.hour * 3600 + now.minute * 60 < to_sec(s.auto_plan_time, 19 * 3600):
		return
	day = add_days(nowdate(), 1)
	for depot in frappe.get_all("Depot", pluck="name"):
		# One depot's failure must not stop the others.
		frappe.db.savepoint("rw_auto_plan")
		try:
			if not _skip(depot, s, day):
				_plan(depot, s, day)
		except Exception:
			frappe.db.rollback(save_point="rw_auto_plan")
			frappe.log_error(title=f"RouteWise auto-plan for {depot} failed")
		frappe.db.commit()  # nosemgrep -- background job: saves progress before long work


def _skip(depot, s, day):
	"""Skip holidays, and plans someone already worked on.

	Opening a day on the board makes an empty Draft plan: that one is still planned. So is a Failed
	plan without routes, once an hour."""
	holidays = frappe.db.get_value("Depot", depot, "holiday_list") or s.default_holiday_list
	if holidays and is_holiday(holidays, getdate(day)):
		return True
	plan = frappe.db.get_value(
		"Route Plan",
		{"plan_date": day, "depot": depot},
		["name", "status", "planning_started_on"],
		as_dict=True,
	)
	if not plan:
		return False
	if plan.status not in ("Draft", "Failed") or frappe.db.exists(
		"Technician Route", {"route_plan": plan.name}
	):
		return True
	return plan.status == "Failed" and _tried_lately(plan)


def _tried_lately(plan):
	if not plan.planning_started_on:
		return False
	return time_diff_in_seconds(now_datetime(), plan.planning_started_on) < RETRY_FAILED_SEC


def _plan(depot, s, day):
	"""Queue the plan run. It publishes only when it succeeds."""
	name = frappe.db.get_value("Route Plan", {"plan_date": day, "depot": depot})
	if not name:
		doc = {"doctype": "Route Plan", "plan_date": day, "depot": depot, "company": s.company}
		name = frappe.get_doc(doc).insert(ignore_permissions=True).name
	jobs.enqueue_plan(name, "full", auto_publish=bool(s.auto_publish))
