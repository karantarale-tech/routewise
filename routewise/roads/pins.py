# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Keep Address map pins up to date. A pin set by hand is 'Manual' and never overwritten."""

import frappe

from routewise.roads import geocode

LINES = ("address_line1", "address_line2", "city", "state", "pincode", "country")


def on_address_validate(doc, method=None):
	if not _setup_done():
		return
	if _pin_edited_by_hand(doc):
		doc.rw_pin_status = "Manual"
	elif doc.rw_pin_status != "Manual" and _lines_changed(doc):
		doc.rw_latitude = doc.rw_longitude = None
		doc.rw_pin_status = "Not set"
		frappe.enqueue(
			"routewise.roads.pins.find_pin",
			address=doc.name,
			queue="short",
			enqueue_after_commit=True,
			job_id=f"rw_pin::{doc.name}",
			deduplicate=True,
		)


def find_pin(address):
	doc = frappe.get_doc("Address", address)
	found = geocode.first_pin(address_text(doc))
	values = {"rw_pin_status": "Not found"}
	if found:
		values = {"rw_latitude": found["lat"], "rw_longitude": found["lng"], "rw_pin_status": "Found"}
	frappe.db.set_value("Address", address, values, update_modified=False)


def find_missing_pins(limit=20):
	"""Scheduled. Small batches keep us inside public service limits."""
	if not _setup_done():
		return
	rows = frappe.get_all("Address", filters={"rw_pin_status": "Not set"}, pluck="name", limit=limit)
	for name in rows:
		find_pin(name)
		frappe.db.commit()


def address_text(doc):
	return ", ".join(str(doc.get(f)) for f in LINES if doc.get(f))


def _pin_edited_by_hand(doc):
	changed = doc.has_value_changed("rw_latitude") or doc.has_value_changed("rw_longitude")
	return bool(changed and doc.rw_latitude and doc.rw_longitude and not doc.flags.from_geocoder)


def _lines_changed(doc):
	return doc.is_new() or any(doc.has_value_changed(f) for f in LINES)


def _setup_done():
	return bool(frappe.db.get_single_value("RouteWise Settings", "setup_complete"))
