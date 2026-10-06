# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Build road engine objects from RouteWise Settings."""

import frappe

from routewise.roads.base import RoadError
from routewise.roads.estimate import Estimator
from routewise.roads.openrouteservice import OpenRouteService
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
	return None


def get_estimator(s=None):
	s = s or settings()
	return Estimator(s.average_speed_kmh or 40, s.road_factor or 1.3)


def cache_prefix(engine, profile, s=None):
	"""Key part for caches. Changing engine, profile or data version starts fresh."""
	s = s or settings()
	return f"{engine.name if engine else 'estimate'}:{profile}:{s.road_data_version or 1}"


def _limit(engine, s):
	if s.max_matrix_pairs:
		engine.max_pairs = s.max_matrix_pairs
	return engine
