# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Public page for a customer: when will the technician arrive? Opened with the secret link from a message."""

import frappe

from routewise.customers import tracking

no_cache = 1
sitemap = 0


def get_context(context):
	frappe.local.response_headers.set("X-Robots-Tag", "noindex, nofollow")
	job = tracking.job_for_token(frappe.form_dict.get("token"))
	context.visit = tracking.visit(job) if job else None
	context.day = frappe.utils.format_date(context.visit.date, "EEEE d MMMM") if job else ""
	return context
