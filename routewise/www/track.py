# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Public page for a customer: when will the technician arrive? Opened with the secret link from a message."""

import frappe

from routewise.customers import tracking

no_cache = 1
sitemap = 0

# Page loads from one address in a minute. The page reloads once a minute, so a real visitor stays far below.
PER_MINUTE = 30


def get_context(context):
	frappe.local.response_headers.set("X-Robots-Tag", "noindex, nofollow")
	job = None if _too_many() else tracking.job_for_token(frappe.form_dict.get("token"))
	context.visit = tracking.visit(job) if job else None
	context.day = frappe.utils.format_date(context.visit.date, "EEEE d MMMM") if job else ""
	return context


def _too_many():
	"""Slow down an address that tries many links. It gets the 'not active' page, like any wrong link."""
	key = frappe.cache.make_key(f"rw:track:{frappe.local.request_ip}")
	count = frappe.cache.incr(key)
	if count == 1:
		frappe.cache.expire(key, 60)
	return count > PER_MINUTE
