# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Plan actions for the board: plan, re-plan, fill gaps, cancel, publish, unlock."""

import frappe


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
				doc.set(key, float(value))
	doc.save()
	return {"planning_style": doc.planning_style}
