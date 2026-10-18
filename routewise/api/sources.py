# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Make Service Jobs from other documents. Today: Sales Orders, one job per item line."""

import frappe
from frappe import _


@frappe.whitelist(methods=["POST"])
def create_jobs_from_sales_order(sales_order: str):
	"""One Service Job per item line, dated by the line's delivery date. Safe to run twice."""
	frappe.has_permission("Sales Order", "read", sales_order, throw=True)
	frappe.has_permission("Service Job", "create", throw=True)
	so = frappe.get_doc("Sales Order", sales_order)
	if so.docstatus != 1:
		frappe.throw(_("Submit the Sales Order first."))
	settings = frappe.get_cached_doc("RouteWise Settings")
	done = set(
		frappe.get_all(
			"Service Job", {"source_doctype": "Sales Order", "source_name": so.name}, pluck="source_row"
		)
	)
	created, skipped = [], []
	for row in so.items:
		reason = _why_not(so, row, done)
		if reason:
			skipped.append({"item": row.item_name or row.item_code, "reason": reason})
		else:
			created.append(_make_job(so, row, settings).name)
	return {"created": created, "skipped": skipped}


def job_values(so, row, settings):
	"""The Service Job fields for one Sales Order line. A pure function, so it is easy to test."""
	phone = so.get("contact_phone") or (so.get("contact_mobile") or "").split("\n")[0]
	return {
		"doctype": "Service Job",
		"customer": so.customer,
		"company": so.company,
		"address": so.get("shipping_address_name") or so.get("customer_address"),
		"job_date": row.get("delivery_date") or so.get("delivery_date"),
		"job_type": settings.get("default_job_type") or None,
		"depot": settings.get("default_depot") or None,
		"description": _description(so, row),
		"contact_phone": phone or None,
		"source_doctype": "Sales Order",
		"source_name": so.name,
		"source_row": row.name,
	}


def _why_not(so, row, done):
	if row.name in done or row.get("rw_service_job"):
		return _("A job already exists for this line.")
	if not (so.get("shipping_address_name") or so.get("customer_address")):
		return _("The Sales Order has no address.")
	if not (row.get("delivery_date") or so.get("delivery_date")):
		return _("The line has no delivery date.")
	return None


def _make_job(so, row, settings):
	job = frappe.get_doc(job_values(so, row, settings)).insert()
	frappe.db.set_value("Sales Order Item", row.name, "rw_service_job", job.name, update_modified=False)
	return job


def _description(so, row):
	qty = f"{row.qty:g} {row.uom}" if row.get("uom") else f"{row.qty:g}"
	return f"{row.item_name or row.item_code}: {qty} ({so.name})"
