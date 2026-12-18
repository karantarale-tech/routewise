# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Endpoints for the guided setup page. Staff only (RouteWise Manager / System Manager)."""

import frappe
from frappe import _

from routewise.api import maps
from routewise.api.health import counts, email_ready
from routewise.permissions import require_manager
from routewise.roads import factory, geocode, status
from routewise.roads.base import RoadError
from routewise.roads.google import GoogleRoutes
from routewise.roads.google_meter import Meter
from routewise.roads.openrouteservice import OpenRouteService
from routewise.roads.osrm import OSRM
from routewise.roads.valhalla import Valhalla
from routewise.setup.places import CENTERS
from routewise.setup.templates import TEMPLATES

PASSWORDS = ("ors_api_key", "google_api_key")

EDITABLE = (
	"company",
	"default_depot",
	"default_job_type",
	"country_code",
	"units",
	"time_format",
	"road_engine",
	"ors_api_key",
	"engine_url",
	"google_api_key",
	"google_monthly_limit",
	"google_draw_routes",
	"map_provider",
	"google_map_type",
	"google_maps_browser_key",
	"google_tiles_monthly_limit",
	"google_logo_url",
	"max_matrix_pairs",
	"request_timeout_sec",
	"average_speed_kmh",
	"road_factor",
	"map_style",
	"dark_map_style",
	"tile_style_url_override",
	"geocoder",
	"work_start",
	"work_end",
	"break_minutes",
	"break_after",
	"break_before",
	"max_overtime_min",
	"default_holiday_list",
	"planning_style",
	"w_driving",
	"w_important",
	"w_overtime",
	"w_even",
	"w_preferred",
	"time_limit_sec",
	"traffic_mode",
	"traffic_step_min",
	"traffic_weekdays_only",
	"read_hrms_leave",
	"notify_customers",
	"eta_window_min",
	"notify_done",
	"notify_sms",
	"auto_plan",
	"auto_plan_time",
	"auto_publish",
)


@frappe.whitelist(methods=["GET"])
def get_state():
	require_manager()
	s = frappe.get_doc("RouteWise Settings")
	values = {k: s.get(k) for k in EDITABLE if k not in PASSWORDS}
	ors_key = s.get_password("ors_api_key", raise_exception=False) or ""
	here_key = s.get_password("traffic_api_key", raise_exception=False) or ""
	google_key = s.get_password("google_api_key", raise_exception=False) or ""
	values["ors_key_set"], values["ors_key_hint"] = bool(ors_key), _hint(ors_key)
	values["google_key_set"], values["google_key_hint"] = bool(google_key), _hint(google_key)
	values["traffic_key_set"], values["traffic_key_hint"] = bool(here_key), _hint(here_key)
	for k, v in values.items():
		values[k] = str(v) if hasattr(v, "total_seconds") else v
	return {
		"settings": values,
		"roads": {
			"engine": s.road_engine,
			"ok": bool(s.roads_ok),
			"message": s.roads_message or "",
			"checked_on": str(s.roads_checked_on or ""),
			"learned_on": str(s.estimate_learned_on or ""),
		},
		"google": {
			"used": Meter(0).used(),
			"limit": s.google_monthly_limit or 0,
			"tiles_used": maps.used(),
			"tiles_limit": s.google_tiles_monthly_limit or 0,
		},
		"traffic": {
			"updated_on": str(s.traffic_updated_on or ""),
			"periods": [
				{
					"from": str(r.start_time),
					"to": str(r.end_time),
					"factor": r.factor,
					"source": r.source or "Manual",
				}
				for r in s.traffic_periods
			],
		},
		"setup_complete": s.setup_complete,
		"setup_step": s.setup_step,
		"hrms_installed": "hrms" in frappe.get_installed_apps(),
		"email_ready": email_ready(),
		"templates": list(TEMPLATES),
		"counts": counts(),
		"companies": frappe.get_all("Company", pluck="name"),
		"holiday_lists": frappe.get_all("Holiday List", pluck="name"),
	}


def _hint(secret):
	"""Show that a key is saved without showing it: eight dots and its last four characters."""
	return f"{'•' * 8}{secret[-4:]}" if len(secret) > 8 else ("•" * 8 if secret else "")


@frappe.whitelist(methods=["POST"])
def save_settings(values: dict, step: str | None = None):
	require_manager()
	s = frappe.get_doc("RouteWise Settings")
	for key, value in frappe.parse_json(values).items():
		if key in EDITABLE and not (key in PASSWORDS and not value):
			s.set(key, value)
	if step:
		s.setup_step = step
	s.save()
	return {"ok": True}


@frappe.whitelist(methods=["POST"])
def test_roads(road_engine: str, engine_url: str = "", api_key: str = "", points: list | None = None):
	"""Draw a real road route between two points. Uses the values from the form, not the saved ones."""
	require_manager()
	s = frappe.get_doc("RouteWise Settings")
	key = api_key or _saved_key(s, road_engine, engine_url)
	try:
		engine = _one_attempt(_engine(road_engine, engine_url, key, s))
		engine.check()
		a, b = _two_points(points)
		leg = engine.route([a, b], "car")[0]
	except (RoadError, KeyError, IndexError, ValueError) as err:
		message = str(err) or _("The road service did not answer.")
		_remember(s, road_engine, message=message)
		return {"ok": False, "message": message}
	_remember(s, road_engine)
	# Google's route line is not drawn from the setup page: its terms ask for attribution on non-Google maps
	shape = leg.shape if engine.draws_routes else ""
	return {"ok": True, "shape": shape, "minutes": round(leg.sec / 60), "km": round(leg.metres / 1000, 1)}


def _remember(settings, engine_name, message=""):
	"""A test of the saved road service is also its latest health check."""
	if engine_name == settings.road_engine:
		status.record(not message, message or "Test route found.")


@frappe.whitelist(methods=["POST"])
def clear_road_times():
	"""Forget every saved road time. Use it after the map data of your own road server changed."""
	require_manager()
	return {"version": factory.clear_road_times()}


@frappe.whitelist(methods=["GET"])
def search_address(q: str, limit: int = 5):
	frappe.has_permission("Depot", "read", throw=True)
	try:
		return geocode.search(q, int(limit), typing=True)
	except geocode.GeocoderDown:
		frappe.throw(
			_("The address search service did not answer. Try again, or enter the pin on the map."),
			title=_("Address search is not available"),
		)


@frappe.whitelist(methods=["POST"])
def apply_template(name: str):
	require_manager()
	if name not in TEMPLATES:
		frappe.throw(_("There is no starter template named {0}.").format(name), title=_("Unknown template"))
	template = TEMPLATES[name]
	for skill in template["skills"]:
		if not frappe.db.exists("Service Skill", skill):
			frappe.get_doc({"doctype": "Service Skill", "skill_name": skill}).insert()
	for title, minutes, skills in template["job_types"]:
		if not frappe.db.exists("Service Job Type", title):
			frappe.get_doc(
				{
					"doctype": "Service Job Type",
					"job_type_name": title,
					"default_duration_min": minutes,
					"skills": [{"skill": s} for s in skills],
				}
			).insert()
	return counts()


@frappe.whitelist(methods=["GET"])
def employees_to_import():
	"""Active employees that are not technicians yet."""
	require_manager()
	taken = set(frappe.get_all("Technician", pluck="employee"))
	rows = frappe.get_all("Employee", {"status": "Active"}, ["name", "employee_name", "user_id"], limit=200)
	return [r for r in rows if r.name not in taken]


@frappe.whitelist(methods=["POST"])
def create_technicians(rows: list):
	"""Create technicians from the wizard grid. Each row: name, depot, skills, user, employee, vehicle_type, start_from."""
	require_manager()
	made = []
	for r in frappe.parse_json(rows):
		r["user"] = r.get("user") or _invite(r)
		doc = frappe.get_doc(
			{
				"doctype": "Technician",
				"technician_name": r["name"],
				"depot": r["depot"],
				"employee": r.get("employee"),
				"user": r.get("user") or None,
				"vehicle_type": r.get("vehicle_type") or None,
				"start_from": r.get("start_from", "Depot"),
				"end_at": r.get("start_from", "Depot"),
				"home_address": r.get("home_address"),
				"skills": [{"skill": s} for s in r.get("skills", [])],
			}
		).insert()
		made.append(doc.name)
	return made


def _invite(row):
	"""Create the technician's login (and email an invitation) when an email was given."""
	email = (row.get("email") or "").strip().lower()
	if not email:
		return None
	if frappe.db.exists("User", email):
		return email
	first, _sep, last = row["name"].partition(" ")
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": first,
			"last_name": last or None,
			"send_welcome_email": 1,
			"user_type": "Website User",
			"roles": [{"role": "RouteWise Technician"}],
		}
	)
	user.insert(ignore_permissions=True)
	return user.name


@frappe.whitelist(methods=["POST"])
def save_depot(name: str, lat: float, lng: float, address_text: str = ""):
	"""Create the depot with its address and pin. The wizard calls this once per depot."""
	require_manager()
	company = frappe.db.get_single_value("RouteWise Settings", "company")
	address = frappe.get_doc(
		{
			"doctype": "Address",
			"address_title": name,
			"address_type": "Shipping",
			"address_line1": address_text or name,
			"city": "-",
			"country": frappe.db.get_value("Company", company, "country") if company else None,
			"rw_latitude": lat,
			"rw_longitude": lng,
			"rw_pin_status": "Manual",
		}
	).insert()
	depot = frappe.get_doc(
		{
			"doctype": "Depot",
			"depot_name": name,
			"company": company,
			"address": address.name,
			"latitude": lat,
			"longitude": lng,
			"pin_status": "Manual",
		}
	).insert()
	return depot.name


@frappe.whitelist(methods=["POST"])
def complete():
	require_manager()
	frappe.db.set_single_value("RouteWise Settings", "setup_complete", 1)
	return {"ok": True}


def _one_attempt(engine):
	"""A test from the setup page tries once: retries with pauses would outlast the web request."""
	client = getattr(engine, "client", engine)
	if hasattr(client, "attempts"):
		client.attempts = 1
	return engine


def _saved_key(settings, road_engine, engine_url):
	"""The saved key goes only to the saved address, so a typed address can never receive it."""
	if (engine_url or "").strip() not in ("", settings.engine_url or ""):
		return ""
	saved = "google_api_key" if road_engine == "Google Maps" else "ors_api_key"
	return settings.get_password(saved, raise_exception=False) or ""


def _engine(name, url, key, settings=None):
	if name == "OpenRouteService":
		return OpenRouteService(key, url or "https://api.openrouteservice.org", timeout=15)
	if name == "Valhalla":
		if not url:
			raise RoadError(_("Enter the Valhalla URL."))
		return Valhalla(url, timeout=15)
	if name == "Google Maps":
		if not key:
			raise RoadError(_("Enter the Google API key."))
		limit = settings.google_monthly_limit if settings else 0
		draw = bool(settings.google_draw_routes) if settings else False
		return GoogleRoutes(key, None, timeout=15, meter=Meter(limit), draw_routes=draw)
	if name == "OSRM":
		if not url:
			raise RoadError(_("Enter the OSRM URL."))
		return OSRM(url, timeout=15)
	raise RoadError(_("Pick a road service to test."))


def _two_points(points):
	if points and len(points) >= 2:
		return tuple(points[0]), tuple(points[1])
	depot = frappe.db.get_value("Depot", {"latitude": ["!=", 0]}, ["latitude", "longitude"])
	lat, lng = depot or CENTERS.get(
		(frappe.db.get_single_value("RouteWise Settings", "country_code") or "GB").upper(), CENTERS["GB"]
	)
	return (lat, lng), (lat + 0.02, lng + 0.03)
