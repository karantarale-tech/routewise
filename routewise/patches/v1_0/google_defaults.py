# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Frappe does not give a new field its default on a Single that was saved before the field existed.

The Google monthly limit protects against a surprise bill, so it must start at its safe value, not at 0 (no limit)."""

import frappe


def execute():
	s = frappe.get_doc("RouteWise Settings")
	in_use = s.road_engine == "Google Maps" or s.traffic_mode == "Google typical traffic"
	if not s.google_monthly_limit and not in_use:
		frappe.db.set_single_value("RouteWise Settings", "google_monthly_limit", 9000)
