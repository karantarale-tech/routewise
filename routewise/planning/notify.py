# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Email a technician when their route is published or changed."""

import frappe
from frappe import _
from frappe.utils import get_url, getdate

PRINT_FORMAT = "Technician Route Sheet"


def route_published(route, changed=False):
	"""Queue the email. `changed`: the technician already had this route. A mail problem must never block publishing."""
	if not route.user or not frappe.db.get_value("User", route.user, "enabled"):
		return
	day = getdate(route.plan_date).strftime("%A %d %B")
	subject = (
		_("Your route for {0} was updated").format(day) if changed else _("Your route for {0}").format(day)
	)
	try:
		frappe.sendmail(
			recipients=[route.user],
			subject=subject,
			message=_body(route, day, changed),
			attachments=_sheet(route),
			reference_doctype="Technician Route",
			reference_name=route.name,
		)
	except Exception:
		frappe.log_error(title="RouteWise: route email failed")


def _body(route, day, changed):
	what = _("has changed") if changed else _("is ready")
	link = f"{get_url()}/routewise/tech"
	return (
		f"<p>{_('Your route for {0} {1}.').format(day, what)}</p>"
		f"<p>{route.job_count} {_('jobs')}, {route.drive_min} {_('minutes of driving')}.</p>"
		f"<p><a href='{link}'>{_('Open your route in the app')}</a></p>"
	)


def _sheet(route):
	"""The printable route as a PDF. If PDF rendering is not available, send the mail without it."""
	try:
		return [frappe.attach_print("Technician Route", route.name, print_format=PRINT_FORMAT)]
	except Exception:
		return []
