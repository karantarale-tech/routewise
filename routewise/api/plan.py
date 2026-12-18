# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Plan actions for the board: plan, re-plan, fill gaps, cancel, publish, unlock."""

import frappe

from routewise.planning import compare, jobs, week_job
from routewise.routewise.doctype.route_plan.route_plan import open_plan


def _plan(name, ptype="write"):
	frappe.has_permission("Route Plan", ptype, name, throw=True)
	return frappe.get_doc("Route Plan", name)


@frappe.whitelist(methods=["POST"])
def run(plan: str, mode: str = "full"):
	return _plan(plan).plan_day(mode)


@frappe.whitelist(methods=["POST"])
def cancel(plan: str):
	return _plan(plan).cancel_plan()


@frappe.whitelist(methods=["POST"])
def publish(plan: str):
	return _plan(plan).publish()


@frappe.whitelist(methods=["POST"])
def unlock_all(plan: str):
	return _plan(plan).unlock_all()


@frappe.whitelist(methods=["POST"])
def set_style(plan: str, style: str, weights: dict | None = None):
	"""Change the planning style for this plan only. Custom takes the five sliders."""
	doc = _plan(plan)
	doc.planning_style = style
	if style == "Custom" and weights:
		for key, value in frappe.parse_json(weights).items():
			if key in ("w_driving", "w_important", "w_overtime", "w_even", "w_preferred"):
				doc.set(key, _weight(key, value))
	doc.save()
	return {"planning_style": doc.planning_style}


def _weight(key, value):
	try:
		return float(value)
	except (TypeError, ValueError):
		frappe.throw(
			frappe._("The weight {0} must be a number, not {1}.").format(key, value),
			title=frappe._("Invalid weight"),
		)


@frappe.whitelist(methods=["POST"])
def run_days(depot: str, dates: list):
	"""Plan every listed day that has no plan yet (or a draft or failed one). Days run one after another."""
	frappe.has_permission("Route Plan", "create", throw=True)
	dates = frappe.parse_json(dates) if isinstance(dates, str) else dates
	if not isinstance(dates, list):
		frappe.throw(frappe._("Dates must be a list."))
	started = []
	for day in [d for d in dates if isinstance(d, str)][:31]:
		name = open_plan(day, depot)
		if frappe.db.get_value("Route Plan", name, "status") in ("Draft", "Failed"):
			jobs.enqueue_plan(name, "full")
			started.append(name)
	return started


@frappe.whitelist(methods=["POST"])
def redraw_roads(plan: str):
	"""Fetch road shapes again for a plan whose roads were estimated. Keeps the order of every route."""
	_plan(plan)
	frappe.enqueue(
		"routewise.planning.jobs.redraw_roads",
		queue="short",
		timeout=900,
		plan_name=plan,
		job_id=f"rw_redraw::{plan}",
		deduplicate=True,
	)
	return {"started": True}


@frappe.whitelist(methods=["POST"])
def compare_plans(plan: str):
	"""Solve the day in every planning style. The result arrives as a `routewise_alternatives` event."""
	_plan(plan)
	compare.enqueue_compare(plan)
	return {"started": True}


@frappe.whitelist(methods=["GET"])
def alternatives(plan: str):
	"""The last comparison for this plan (kept one hour), or null."""
	_plan(plan, "read")
	return compare.get_summary(plan)


@frappe.whitelist(methods=["POST"])
def plan_week(depot: str, start: str, days: int = 3):
	"""Plan `days` days from `start` in one solve. Jobs that do not fit one day move to a later day."""
	frappe.has_permission("Route Plan", "create", throw=True)
	if not frappe.db.exists("Depot", depot):
		frappe.throw(frappe._("Depot not found."))
	week_job.enqueue_week(depot, frappe.utils.getdate(start), days)
	return {"started": True}
