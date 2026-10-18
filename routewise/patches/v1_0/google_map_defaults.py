# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""The Google map tile limit protects against a surprise bill, so it must start at its safe value, not at 0."""

import frappe


def execute():
	s = frappe.get_doc("RouteWise Settings")
	if not s.google_tiles_monthly_limit and s.map_provider != "Google Maps":
		frappe.db.set_single_value("RouteWise Settings", "google_tiles_monthly_limit", 90000)
