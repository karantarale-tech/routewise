# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Technicians see only their own published route and jobs. Everyone else uses DocType rules."""

import frappe

TECHNICIAN = "RouteWise Technician"
DISPATCH_ROLES = ("RouteWise Manager", "RouteWise Dispatcher")
ROLES = (*DISPATCH_ROLES, TECHNICIAN)
MANAGERS = ("System Manager", "RouteWise Manager")
STAFF = ("System Manager", *DISPATCH_ROLES)


def technician_route_conditions(user=None):
	user = user or frappe.session.user
	if is_staff(user):
		return ""
	return f"(`tabTechnician Route`.`user` = {frappe.db.escape(user)} and `tabTechnician Route`.`status` != 'Planned')"


def technician_route_has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if is_staff(user):
		return True
	return ptype == "read" and doc.user == user and doc.status != "Planned"


def service_job_conditions(user=None):
	user = user or frappe.session.user
	if is_staff(user) or TECHNICIAN not in frappe.get_roles(user):
		return ""
	return (
		"`tabService Job`.`name` in (select s.service_job from `tabTechnician Route Stop` s "
		"join `tabTechnician Route` r on r.name = s.parent "
		f"where r.user = {frappe.db.escape(user)} and r.status != 'Planned')"
	)


def service_job_has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	# A controller can only deny. Returning None would deny too, so say True for everyone but technicians.
	if is_staff(user) or TECHNICIAN not in frappe.get_roles(user):
		return True
	if ptype != "read":
		return False
	return bool(
		frappe.db.exists(
			"Technician Route Stop",
			{"service_job": doc.name, "parenttype": "Technician Route", "parent": ["in", _own_routes(user)]},
		)
	)


def _own_routes(user):
	return frappe.get_all("Technician Route", {"user": user, "status": ["!=", "Planned"]}, pluck="name") or [
		""
	]


def is_staff(user=None):
	user = user or frappe.session.user
	return user == "Administrator" or any(r in frappe.get_roles(user) for r in STAFF)


def is_manager(user=None):
	user = user or frappe.session.user
	return user == "Administrator" or any(r in frappe.get_roles(user) for r in MANAGERS)


def check_app_permission():
	"""Show the RouteWise app on the apps screen to staff and technicians."""
	return bool(is_staff() or TECHNICIAN in frappe.get_roles())


def require_manager():
	"""Setup and settings are for RouteWise Managers (and System Managers) only."""
	if not is_manager():
		frappe.throw(frappe._("Only a RouteWise Manager can change the setup."), frappe.PermissionError)
