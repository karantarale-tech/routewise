# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Build road engine objects from RouteWise Settings."""

import frappe

from routewise.roads.base import RoadError
from routewise.roads.estimate import Estimator
from routewise.roads.google import GoogleRoutes
from routewise.roads.google_meter import Meter
from routewise.roads.openrouteservice import OpenRouteService
from routewise.roads.osrm import OSRM
from routewise.roads.valhalla import Valhalla


def settings():
	return frappe.get_cached_doc("RouteWise Settings")


def get_engine(s=None):
	"""Return the configured RoadEngine, or None for 'Estimates only'."""
	s = s or settings()
	timeout = s.request_timeout_sec or 30
	if s.road_engine == "OpenRouteService":
		key = s.get_password("ors_api_key", raise_exception=False) or ""
		url = s.engine_url or "https://api.openrouteservice.org"
		return _limit(OpenRouteService(key, url, timeout), s)
	if s.road_engine == "Valhalla":
		if not s.engine_url:
			raise RoadError("Enter the Valhalla URL in RouteWise Settings")
		return _limit(Valhalla(s.engine_url, timeout), s)
	if s.road_engine == "Google Maps":
		key = s.get_password("google_api_key", raise_exception=False) or ""
		if not key:
			raise RoadError("Enter the Google API key in RouteWise Settings")
		meter = Meter(s.google_monthly_limit)
		# Google has one fixed address: the address field belongs to the self-hosted engines, and the key must not go there
		engine = GoogleRoutes(key, None, timeout, meter=meter, draw_routes=bool(s.google_draw_routes))
		return _limit(engine, s)
	if s.road_engine == "OSRM":
		if not s.engine_url:
			raise RoadError("Enter the OSRM URL in RouteWise Settings")
		return _limit(OSRM(s.engine_url, timeout), s)
	return None


def lines_source(drew_all, s=None):
	"""road_source after route lines were drawn. Straight lines by design are 'Times only', not an error."""
	if not drew_all:
		return "Partly estimated"
	engine = get_engine(s)
	return "Times only" if engine is not None and not engine.draws_routes else "Roads"


def get_estimator(s=None):
	s = s or settings()
	return Estimator(s.average_speed_kmh or 40, s.road_factor or 1.3)


def cache_prefix(engine, profile, s=None):
	"""Key part for caches. Changing engine, profile or data version starts fresh."""
	s = s or settings()
	return f"{engine.name if engine else 'estimate'}:{profile}:{s.road_data_version or 1}"


def clear_road_times():
	"""Start with a clean road time cache: every saved time carries the data version, so a new version hides them."""
	s = frappe.get_doc("RouteWise Settings")
	version = int(s.road_data_version or 1) + 1
	frappe.db.set_single_value("RouteWise Settings", "road_data_version", str(version))
	frappe.clear_document_cache("RouteWise Settings", "RouteWise Settings")
	return version


def _limit(engine, s):
	"""A self-hosted server can allow bigger blocks. Google refuses a block over its own limit, so it can only go lower."""
	if s.max_matrix_pairs:
		bigger_ok = not isinstance(engine, GoogleRoutes)
		engine.max_pairs = s.max_matrix_pairs if bigger_ok else min(engine.max_pairs, s.max_matrix_pairs)
	return engine
