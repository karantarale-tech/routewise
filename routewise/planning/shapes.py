# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Draw road shapes for each leg of a saved plan."""

import json

import frappe

from routewise.roads import factory
from routewise.roads.route_shapes import LegShapes


def draw_routes(plan_name, only=None):
	"""Fill leg shapes on every route. Returns True if every leg came from real roads."""
	s = factory.settings()
	engine, est = factory.get_engine(s), factory.get_estimator(s)
	all_roads = engine is not None
	filters = {"route_plan": plan_name}
	if only is not None:
		filters["technician"] = ["in", list(only) or [""]]
	for name in frappe.get_all("Technician Route", filters, pluck="name"):
		route = frappe.get_doc("Technician Route", name)
		all_roads &= draw_route(route, engine, est, s)
	return all_roads


def draw_route(route, engine, est, s):
	"""Set leg_shape/leg_km/leg_drive_min on stops. Break stops share the previous place."""
	stops = [x for x in route.stops if x.stop_type != "Break"]
	points = [(x.latitude, x.longitude) for x in stops]
	if len(points) < 2:
		return True
	profile = route.profile or "car"
	legs, flags = LegShapes(engine, factory.cache_prefix(engine, profile, s), est).legs(points, profile)
	for stop, leg in zip(stops[1:], legs, strict=True):
		stop.leg_shape = leg.shape
		stop.leg_steps = json.dumps(leg.steps) if leg.steps else ""
		stop.leg_km = round(leg.metres / 1000, 1)
	route.save(ignore_permissions=True)
	return not any(flags)
