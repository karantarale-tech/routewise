# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Matrix size and solver time are automatic now. Old sites stored the former fixed defaults: reset them."""

import frappe


def execute():
	for field, old in (("max_matrix_pairs", 2500), ("time_limit_sec", 30)):
		if frappe.db.get_single_value("RouteWise Settings", field) == old:
			frappe.db.set_single_value("RouteWise Settings", field, 0)
