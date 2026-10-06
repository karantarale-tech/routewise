# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""The automatic plan for tomorrow. Runs from the scheduler every 15 minutes."""

import frappe
from erpnext.setup.doctype.holiday_list.holiday_list import is_holiday
from frappe.utils import add_days, getdate, now_datetime, nowdate

from routewise.planning import jobs
from routewise.planning.units import to_sec


def auto_plan_tomorrow():
	"""Make tomorrow's plan once the set time has passed. Needs 'Plan tomorrow automatically' on."""
	s = frappe.get_cached_doc("RouteWise Settings")
	if not (s.setup_complete and s.auto_plan):
		return
	now = now_datetime()
	if now.hour * 3600 + now.minute * 60 < to_sec(s.auto_plan_time, 19 * 3600):
		return
	day = add_days(nowdate(), 1)
	for depot in frappe.get_all("Depot", pluck="name"):
		if _skip(depot, s, day):
			continue
		_plan(depot, s, day)


def _skip(depot, s, day):
	"""Skip days that are holidays, and depots that already have a plan for the day."""
	holidays = frappe.db.get_value("Depot", depot, "holiday_list") or s.default_holiday_list
	if holidays and is_holiday(holidays, getdate(day)):
		return True
	return bool(frappe.db.exists("Route Plan", {"plan_date": day, "depot": depot}))


def _plan(depot, s, day):
	plan = frappe.get_doc({"doctype": "Route Plan", "plan_date": day, "depot": depot, "company": s.company})
	plan.insert(ignore_permissions=True)
	frappe.db.commit()
	jobs.plan_day(plan.name, "full")
	if s.auto_publish:
		frappe.get_doc("Route Plan", plan.name).publish()
		frappe.db.commit()
