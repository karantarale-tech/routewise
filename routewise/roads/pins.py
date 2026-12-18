# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Keep the map pins of RouteWise addresses up to date. A pin set by hand is 'Manual' and never overwritten.

Only addresses that RouteWise uses (jobs, depots, technician homes) are looked up. Other ERPNext addresses,
such as a customer's billing address, are left alone and never sent to a search service."""

import frappe

from routewise.roads import geocode

USED_BY = (("Service Job", "address"), ("Depot", "address"), ("Technician", "home_address"))
LINES = ("address_line1", "address_line2", "city", "state", "pincode", "country")


def on_address_validate(doc, method=None):
	if not _setup_done():
		return
	if _pin_edited_by_hand(doc):
		doc.rw_pin_status = "Manual"
	elif (
		doc.rw_pin_status != "Manual"
		and not doc.is_new()
		and _lines_changed(doc)
		and used_by_routewise(doc.name)
	):
		doc.rw_latitude = doc.rw_longitude = None
		doc.rw_pin_status = "Not set"
		queue_lookup(doc.name)


def used_by_routewise(address):
	return any(frappe.db.exists(doctype, {field: address}) for doctype, field in USED_BY)


def queue_lookup(address):
	"""Look the pin up in the background. One job per address at a time."""
	frappe.enqueue(
		"routewise.roads.pins.find_pin",
		address=address,
		queue="short",
		enqueue_after_commit=True,
		job_id=f"rw_pin::{address}",
		deduplicate=True,
	)


def find_pin(address):
	"""Look the pin up and save it. Returns False when no search service answered."""
	doc = frappe.get_doc("Address", address)
	try:
		found = geocode.first_pin(address_text(doc))
	except geocode.GeocoderDown:
		return False  # stays "Not set", so the next scheduled run tries again
	values = {"rw_pin_status": "Not found"}
	if found:
		values = {"rw_latitude": found["lat"], "rw_longitude": found["lng"], "rw_pin_status": "Found"}
	frappe.db.set_value("Address", address, values, update_modified=False)
	return True


def find_missing_pins(limit=20):
	"""Scheduled. Look up addresses of open jobs that have no pin yet, in small batches."""
	if not _setup_done():
		return
	waiting = frappe.get_all(
		"Service Job",
		{"status": "Open", "latitude": 0, "address": ["is", "set"]},
		pluck="address",
		limit=limit * 3,
	)
	todo = [
		a
		for a in dict.fromkeys(waiting)
		if frappe.db.get_value("Address", a, "rw_pin_status") in ("Not set", None, "")
	]
	for name in todo[:limit]:
		if not find_pin(name):
			break  # the services are down: the other addresses would only wait for the same timeouts
		frappe.db.commit()  # nosemgrep -- background job: saves progress before long work


def address_text(doc):
	return ", ".join(str(doc.get(f)) for f in LINES if doc.get(f))


def _pin_edited_by_hand(doc):
	changed = doc.has_value_changed("rw_latitude") or doc.has_value_changed("rw_longitude")
	return bool(changed and doc.rw_latitude and doc.rw_longitude and not doc.flags.from_geocoder)


def _lines_changed(doc):
	return any(doc.has_value_changed(f) for f in LINES)


def _setup_done():
	return bool(frappe.db.get_single_value("RouteWise Settings", "setup_complete"))
