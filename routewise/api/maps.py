# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Google map tiles: counting, and the map settings the pages need.

Google's terms do not allow caching or proxying tiles, so the browser loads them straight from Google. The browser
counts the tile requests and reports them here. When the monthly limit is reached, every page goes back to the free
OpenFreeMap. The count is rough on purpose: it counts every tile the map asked for, even ones the browser cache
could answer, so it errs on the side of stopping early."""

import frappe
from frappe.rate_limiter import rate_limit
from frappe.utils import nowdate

from routewise.permissions import check_app_permission

KEEP_SECONDS = 45 * 24 * 3600
MAX_REPORT = 5000  # one report cannot claim more than a very busy minute


def _key():
	return f"rw:google:tiles:{nowdate()[:7]}"


def used():
	# A plain Redis counter, so that two browsers that report at the same time both count
	key = frappe.cache.make_key(_key())  # make_key adds the site prefix
	return int(frappe.cache.get(key) or 0)  # nosemgrep -- the key is site-scoped


def settings_limit():
	return int(frappe.db.get_single_value("RouteWise Settings", "google_tiles_monthly_limit") or 0)


def exhausted():
	limit = settings_limit()
	return bool(limit) and used() >= limit


def _require_app_user():
	"""The map is for RouteWise staff and technicians, not for every logged-in portal user."""
	if not check_app_permission():
		frappe.throw(frappe._("Only RouteWise users can use the map."), frappe.PermissionError)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=120, seconds=60)
def report_tiles(count: int):
	"""The browser says how many Google tiles it loaded. Returns the month's total and whether to keep going."""
	_require_app_user()
	n = max(0, min(int(count), MAX_REPORT))
	total = used()
	if n:
		key = frappe.cache.make_key(_key())
		total = frappe.cache.incrby(key, n)
		frappe.cache.expire(key, KEEP_SECONDS)
	limit = settings_limit()
	return {"used": total, "limit": limit, "allowed": not (limit and total >= limit)}


def map_config(settings=None):
	"""What a page needs to draw its base map. Google is used only if it is set up and not out of tiles."""
	s = settings or frappe.get_cached_doc("RouteWise Settings")
	osm = {
		"light": s.tile_style_url_override
		or f"https://tiles.openfreemap.org/styles/{(s.map_style or 'Positron').lower()}",
		"dark": s.tile_style_url_override
		or f"https://tiles.openfreemap.org/styles/{(s.dark_map_style or 'Dark').lower()}",
	}
	if s.map_provider != "Google Maps" or not s.google_maps_browser_key:
		return {**osm, "google": None, "notice": ""}
	if s.google_maps_browser_key == (s.get_password("google_api_key", raise_exception=False) or ""):
		# Never send the server key to a browser, even if it was saved here before the check existed.
		return {
			**osm,
			"google": None,
			"notice": "The Google map key is the same as the server key, so it was not used. Enter a separate key for the map.",
		}
	if exhausted():
		return {
			**osm,
			"google": None,
			"notice": "The monthly Google map limit is reached. The free map is shown.",
		}
	return {
		**osm,
		"google": {
			"key": s.google_maps_browser_key,
			"mapType": s.google_map_type or "roadmap",
			"language": (frappe.local.lang or "en").replace("_", "-"),
			"region": (s.country_code or "US").upper(),
			"logo": s.google_logo_url or "",
		},
		"notice": "",
	}


@frappe.whitelist(methods=["GET"])
def get_map_config():
	"""The same map settings, for the setup page after it saved a change."""
	_require_app_user()
	return map_config()
