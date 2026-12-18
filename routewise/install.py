# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe

from routewise.permissions import DISPATCH_ROLES, ROLES, TECHNICIAN

# What staff need on ERPNext doctypes: fix pins on addresses, pick customers, read people and holidays.
ERPNEXT_ACCESS = {
	"Address": ("read", "write", "create"),
	"Customer": ("read",),
	"Sales Order": ("read",),
	"Holiday List": ("read",),
	"Employee": ("read",),
}


def after_install():
	create_roles()
	ensure_settings()
	ensure_permissions()
	ensure_indexes()


def before_uninstall():
	remove_permissions()


def ensure_permissions():
	"""Grant RouteWise staff the access they need on ERPNext doctypes.

	Runs at install only: an administrator who later takes a right away keeps it taken away after a migrate."""
	from frappe.permissions import add_permission, update_permission_property

	for doctype, rights in ERPNEXT_ACCESS.items():
		for role in DISPATCH_ROLES:
			add_permission(doctype, role, 0)
			for right in rights:
				update_permission_property(doctype, role, 0, right, 1)


def remove_permissions():
	"""Take the RouteWise roles out of the ERPNext doctypes.

	Granting a right made a custom copy of the standard rules. Where that copy is still unchanged, it goes too, so the
	doctype follows ERPNext's own rules again. A copy that an administrator changed stays as it is."""
	from frappe.permissions import reset_perms

	for doctype in ERPNEXT_ACCESS:
		frappe.db.delete("Custom DocPerm", {"parent": doctype, "role": ("in", ROLES)})
		if _rules("Custom DocPerm", doctype) == _rules("DocPerm", doctype):
			reset_perms(doctype)
		frappe.clear_cache(doctype=doctype)


def _rules(table, doctype):
	from frappe.permissions import rights

	columns = [r for r in rights if frappe.get_meta(table).has_field(r)]
	rows = frappe.get_all(
		table, filters={"parent": doctype}, fields=["role", "permlevel", "if_owner", *columns]
	)
	return sorted(tuple(row[c] or 0 for c in ("role", "permlevel", "if_owner", *columns)) for row in rows)


def ensure_settings():
	"""A Single DocType keeps no defaults until it is saved once. Save so every default is stored."""
	if frappe.db.get_singles_dict("RouteWise Settings").get("road_engine"):
		return
	settings = frappe.get_doc("RouteWise Settings")
	settings.company = settings.company or _default_company()
	settings.save(ignore_permissions=True)


def create_roles():
	for name in ROLES:
		if frappe.db.exists("Role", name):
			continue
		role = frappe.new_doc("Role")
		role.role_name = name
		role.desk_access = 0 if name == TECHNICIAN else 1
		role.insert(ignore_permissions=True)


def _default_company():
	return frappe.defaults.get_global_default("company") or frappe.db.get_value("Company", {}, "name")


INDEXES = {
	"Service Job": [
		["job_date", "status"],
		["route_plan"],
		["status"],
		["address"],
		["source_doctype", "source_name"],
	],
	"Technician Route": [["route_plan", "technician"], ["technician", "plan_date", "status"], ["user"]],
	"Technician Route Stop": [["service_job"]],
	"Route Plan Snapshot": [["route_plan", "creation"]],
	"Unavailability": [["technician", "from_datetime"]],
}


def ensure_indexes():
	"""Indexes live in code, so a migrate never loses them. One plan per depot and day is a real constraint."""
	for doctype, groups in INDEXES.items():
		for fields in groups:
			frappe.db.add_index(doctype, fields)
	frappe.db.add_unique("Route Plan", ["plan_date", "depot"])
