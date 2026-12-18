# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Make a new site ready for the RouteWise tests. CI sites never run the setup wizard."""

import frappe


def before_tests():
	"""An Address needs a default Address Template, which the setup wizard makes."""
	if frappe.db.exists("Address Template", {"is_default": 1}):
		return
	country = frappe.db.get_default("country") or "United States"
	if frappe.db.exists("Address Template", country):
		doc = frappe.get_doc("Address Template", country)
		doc.is_default = 1
		doc.save(ignore_permissions=True)
	else:
		frappe.get_doc({"doctype": "Address Template", "country": country, "is_default": 1}).insert(
			ignore_permissions=True
		)
	frappe.db.commit()  # nosemgrep -- test setup: the record must outlive each test's rollback
