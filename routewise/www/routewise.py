# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Entry page for the RouteWise app (setup, dispatch, technician). The built index.html is routewise.html."""

import frappe
from frappe.utils import get_system_timezone

no_cache = 1
sitemap = 0

STAFF = ("System Manager", "RouteWise Manager", "RouteWise Dispatcher")


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/routewise"
		raise frappe.Redirect
	frappe.local.response_headers.set("X-Robots-Tag", "noindex, nofollow")
	csrf_token = frappe.sessions.get_csrf_token()
	frappe.db.commit()  # nosemgrep
	context.boot = get_boot()
	context.boot.csrf_token = csrf_token
	return context


@frappe.whitelist(methods=["POST"], allow_guest=True)
def get_context_for_dev():
	if not frappe.conf.developer_mode:
		frappe.throw(frappe._("This method is only meant for developer mode"))
	return get_boot()


def get_boot():
	roles = frappe.get_roles()
	s = frappe.get_cached_doc("RouteWise Settings")
	return frappe._dict(
		{
			"site_name": frappe.local.site,
			"user": frappe.session.user,
			"user_fullname": frappe.utils.get_fullname(),
			"roles": roles,
			"is_staff": any(r in roles for r in STAFF),
			"is_manager": any(r in roles for r in ("System Manager", "RouteWise Manager")),
			"is_technician": "RouteWise Technician" in roles,
			"setup_complete": bool(s.setup_complete),
			"default_depot": s.default_depot,
			"map": {
				"light": s.tile_style_url_override
				or f"https://tiles.openfreemap.org/styles/{(s.map_style or 'Positron').lower()}",
				"dark": s.tile_style_url_override
				or f"https://tiles.openfreemap.org/styles/{(s.dark_map_style or 'Dark').lower()}",
			},
			"units": s.units or "km",
			"time_format": s.time_format or "24 h",
			"socketio_port": frappe.conf.socketio_port or 9000,
			"system_timezone": get_system_timezone(),
		}
	)
