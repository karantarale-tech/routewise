# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""What the road service last did, and what it taught us about the roads. Shown on the setup page.

The numbers come from answers RouteWise already got for planning, so this costs no extra requests."""

from statistics import median

import frappe
from frappe.utils import add_to_date, now_datetime

from routewise.roads.estimate import haversine_m

RECHECK_AFTER_MIN = 10  # do not write the same answer again and again
RELEARN_AFTER_DAYS = 7


def record(ok, message=""):
	"""Remember whether the last road request worked. Written only when it changed or is a few minutes old."""
	now = now_datetime()
	last = frappe.db.get_value(  # nosemgrep -- dict of values is a supported form
		"RouteWise Settings", None, ["roads_ok", "roads_message", "roads_checked_on"], as_dict=True
	)
	message = (message or "")[:300]
	fresh = last.roads_checked_on and last.roads_checked_on > add_to_date(now, minutes=-RECHECK_AFTER_MIN)
	if bool(last.roads_ok) == bool(ok) and (last.roads_message or "") == message and fresh:
		return
	frappe.db.set_single_value(
		"RouteWise Settings", {"roads_ok": int(bool(ok)), "roads_message": message, "roads_checked_on": now}
	)


def learn_estimates(points, seconds, metres):
	"""From real road answers, work out how winding the roads are and how fast people drive.

	These two numbers are only used when roads are not available, so the fallback stays close to the truth."""
	last = frappe.db.get_single_value("RouteWise Settings", "estimate_learned_on")
	if last and last > add_to_date(now_datetime(), days=-RELEARN_AFTER_DAYS):
		return
	found = measure(points, seconds, metres)
	if not found:
		return
	factor, speed = found
	frappe.db.set_single_value(
		"RouteWise Settings",
		{"road_factor": factor, "average_speed_kmh": speed, "estimate_learned_on": now_datetime()},
	)


def measure(points, seconds, metres):
	"""(detour factor, speed in km/h) from a matrix of real answers, or None if there is too little to go on."""
	detours, speeds = [], []
	for i, a in enumerate(points):
		for j, b in enumerate(points):
			if i >= j or not seconds[i][j] or seconds[i][j] >= 10**5:
				continue
			straight = haversine_m(a, b)
			if straight < 800:
				continue
			detours.append(metres[i][j] / straight)
			speeds.append(metres[i][j] / seconds[i][j] * 3.6)
	if len(detours) < 6:
		return None
	return round(min(2.0, max(1.05, median(detours))), 2), round(min(90, max(15, median(speeds))))
