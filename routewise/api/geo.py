# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Read and set map pins on Address, Depot and Technician. Used by the pin page and Desk buttons."""

import frappe
from frappe import _

from routewise.roads import pins

FIELDS = {
	"Address": ("rw_latitude", "rw_longitude", "rw_pin_status"),
	"Depot": ("latitude", "longitude", "pin_status"),
	"Technician": ("home_latitude", "home_longitude", None),
}


def _target(doctype, name):
	"""Service Jobs use their address' pin."""
	if doctype == "Service Job":
		doctype, name = "Address", frappe.db.get_value("Service Job", name, "address")
	if doctype not in FIELDS or not name:
		frappe.throw(_("Pins can be set on Address, Depot and Technician only."))
	return doctype, name


@frappe.whitelist(methods=["GET"])
def get_pin(doctype: str, name: str):
	doctype, name = _target(doctype, name)
	frappe.has_permission(doctype, "read", name, throw=True)
	lat_f, lng_f, status_f = FIELDS[doctype]
	row = frappe.db.get_value(doctype, name, [lat_f, lng_f, *([status_f] if status_f else [])], as_dict=True)
	label = pins.address_text(frappe.get_doc("Address", name)) if doctype == "Address" else name
	return {
		"doctype": doctype,
		"name": name,
		"label": label,
		"lat": row[lat_f] or None,
		"lng": row[lng_f] or None,
		"status": row.get(status_f) if status_f else "",
	}


@frappe.whitelist(methods=["POST"])
def set_pin(doctype: str, name: str, lat: float, lng: float):
	doctype, name = _target(doctype, name)
	frappe.has_permission(doctype, "write", name, throw=True)
	if not (-90 <= lat <= 90 and -180 <= lng <= 180):
		frappe.throw(_("That is not a valid position."))
	lat_f, lng_f, status_f = FIELDS[doctype]
	values = {lat_f: round(lat, 6), lng_f: round(lng, 6)}
	if status_f:
		values[status_f] = "Manual"
	frappe.db.set_value(doctype, name, values)
	if doctype == "Address":  # jobs that were waiting for a pin
		frappe.db.set_value(
			"Service Job",
			{"address": name, "latitude": 0},
			{"latitude": lat, "longitude": lng},
			update_modified=False,
		)
	return {"ok": True}


@frappe.whitelist(methods=["POST"])
def find_pin_now(address: str):
	"""Look up the pin for an address right now (the Desk 'Find pin' button)."""
	frappe.has_permission("Address", "write", address, throw=True)
	pins.find_pin(address)
	return get_pin("Address", address)
