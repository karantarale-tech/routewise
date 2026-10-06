# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe

ROLES = ("RouteWise Manager", "RouteWise Dispatcher", "RouteWise Technician")


STAFF = ("RouteWise Manager", "RouteWise Dispatcher")
# What staff need on ERPNext doctypes: fix pins on addresses, pick customers, read stock and people.
ERPNEXT_ACCESS = {
	"Address": ("read", "write", "create"),
	"Customer": ("read",),
	"Sales Order": ("read",),
	"Holiday List": ("read",),
	"Employee": ("read",),
	"Warehouse": ("read",),
	"Item": ("read",),
}


def after_install():
	create_roles()
	ensure_settings()
	ensure_permissions()


def ensure_permissions():
	"""Grant RouteWise staff the access they need on ERPNext doctypes. Safe to run again."""
	from frappe.permissions import add_permission, update_permission_property

	for doctype, rights in ERPNEXT_ACCESS.items():
		for role in STAFF:
			add_permission(doctype, role, 0)
			for right in rights:
				update_permission_property(doctype, role, 0, right, 1)


def ensure_settings():
	"""A Single DocType keeps no defaults until it is saved once. Save so every default is stored."""
	settings = frappe.get_doc("RouteWise Settings")
	if settings.road_engine:
		return
	settings.company = settings.company or _default_company()
	settings.save(ignore_permissions=True)


def create_roles():
	for name in ROLES:
		if frappe.db.exists("Role", name):
			continue
		role = frappe.new_doc("Role")
		role.role_name = name
		role.desk_access = 0 if name == "RouteWise Technician" else 1
		role.insert(ignore_permissions=True)


def _default_company():
	return frappe.defaults.get_global_default("company") or frappe.db.get_value("Company", {}, "name")


INDEXES = {
	"Service Job": [["job_date", "status"], ["route_plan"]],
	"Technician Route": [["route_plan", "technician"], ["technician", "plan_date", "status"]],
	"Route Plan Snapshot": [["route_plan", "creation"]],
	"Unavailability": [["technician", "from_datetime"]],
}


def ensure_indexes():
	"""Indexes live in code, so a migrate never loses them. One plan per depot and day is a real constraint."""
	for doctype, groups in INDEXES.items():
		for fields in groups:
			frappe.db.add_index(doctype, fields)
	frappe.db.add_unique("Route Plan", ["plan_date", "depot"])
