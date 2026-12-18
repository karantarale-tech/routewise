# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Typical traffic: ask the provider for slow-downs and store them in RouteWise Settings."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import frappe
from frappe import _
from frappe.utils import add_days, get_system_timezone, now_datetime, nowdate

from routewise.permissions import require_manager
from routewise.planning.traffic import merge_periods, time_steps
from routewise.planning.units import hms, to_sec
from routewise.roads.base import RoadError
from routewise.roads.google_meter import Meter
from routewise.roads.google_traffic import GoogleTraffic
from routewise.roads.here_traffic import SAMPLE_POINTS, HereTraffic

MODES = ("Off", "Manual", "HERE typical traffic", "Google typical traffic")
PROVIDER_MODES = MODES[2:]
TYPICAL_WEEKDAY = 1  # Tuesday: a normal working day


@frappe.whitelist(methods=["POST"])
def update_traffic(key: str = ""):
	"""Fill the slow-down table for the whole working day from the chosen provider (HERE or Google)."""
	require_manager()
	return refresh(key)


@frappe.whitelist(methods=["POST"])
def save_traffic(
	mode: str, step: str = "60", weekdays_only: int = 1, key: str = "", periods: list | None = None
):
	"""Save the traffic choice from the setup page. Manual mode also takes its rows."""
	require_manager()
	if mode not in MODES:
		frappe.throw(_("Pick Off, Manual, HERE typical traffic or Google typical traffic."))
	s = frappe.get_doc("RouteWise Settings")
	s.traffic_mode, s.traffic_step_min, s.traffic_weekdays_only = mode, str(step), int(weekdays_only)
	if key:
		s.set("google_api_key" if mode == "Google typical traffic" else "traffic_api_key", key)
	if mode == "Manual" and periods is not None:
		s.set("traffic_periods", [])
		for p in frappe.parse_json(periods):
			if not all(p.get(k) not in (None, "") for k in ("from", "to", "factor")):
				frappe.throw(
					_("Each traffic period needs a start time, an end time and a factor."),
					title=_("Incomplete traffic period"),
				)
			s.append(
				"traffic_periods",
				{"start_time": p["from"], "end_time": p["to"], "factor": p["factor"], "source": "Manual"},
			)
	s.save()
	return {"ok": True}


def provider_for(s, key=""):
	"""The traffic provider chosen in Settings, with the key typed now or the one saved."""
	timeout = s.request_timeout_sec or 30
	if s.traffic_mode == "Google typical traffic":
		key = key or s.get_password("google_api_key", raise_exception=False) or ""
		return (
			GoogleTraffic(key, None, timeout, meter=Meter(s.google_monthly_limit)),
			"google_api_key",
			key,
		)
	key = key or s.get_password("traffic_api_key", raise_exception=False) or ""
	return HereTraffic(key, timeout=timeout), "traffic_api_key", key


def refresh(key=""):
	"""Ask the provider for typical traffic across the whole working day and replace the table with the answer.

	The day is cut into steps (30, 60 or 120 minutes), so every time of the day has a slow-down."""
	s = frappe.get_doc("RouteWise Settings")
	if s.traffic_mode not in PROVIDER_MODES:
		return {"ok": False, "message": _("Pick HERE or Google typical traffic first.")}
	periods = day_periods(s)
	provider, key_field, key = provider_for(s, key)
	try:
		factors = provider.factors(sample_points(), periods, typical_day_at())
	except RoadError as err:
		return {"ok": False, "message": str(err)}
	s.set("traffic_periods", [])
	for start, end, factor in merge_periods(periods, factors):
		s.append(
			"traffic_periods",
			{
				"start_time": hms(start),
				"end_time": hms(end),
				"factor": factor,
				"source": s.traffic_mode.split()[0],
			},
		)
	s.traffic_updated_on = now_datetime()
	if key and key != s.get_password(key_field, raise_exception=False):
		s.set(key_field, key)
	s.save(ignore_permissions=True)
	return {
		"ok": True,
		"requests": provider.requests_for(periods),
		"periods": [
			{"from": hms(to_sec(r.start_time)), "to": hms(to_sec(r.end_time)), "factor": r.factor}
			for r in s.traffic_periods
		],
	}


def day_periods(s):
	"""The hours to cover: from an hour before the working day starts to three hours after it ends."""
	step = int(s.traffic_step_min or 60) * 60
	start = max(4 * 3600, to_sec(s.work_start, 8 * 3600) - 3600)
	end = min(23 * 3600, to_sec(s.work_end, 17 * 3600) + 3 * 3600)
	return time_steps(start // step * step, end, step)


def refresh_monthly():
	"""Scheduler: keep HERE slow-downs fresh. Traffic patterns change slowly, so once a month is enough."""
	s = frappe.get_cached_doc("RouteWise Settings")
	if s.traffic_mode in PROVIDER_MODES:
		key_field = "google_api_key" if s.traffic_mode == "Google typical traffic" else "traffic_api_key"
		if s.get_password(key_field, raise_exception=False):
			refresh()


def sample_points():
	"""Depots first, then pinned addresses of open jobs, up to the sample size."""
	points = []
	for lat, lng in frappe.get_all("Depot", ["latitude", "longitude"], as_list=True):
		if lat and lng:
			points.append((float(lat), float(lng)))
	jobs = frappe.get_all(
		"Service Job", {"status": "Open", "address": ["is", "set"]}, pluck="address", limit=60
	)
	for lat, lng in frappe.get_all(
		"Address",
		{"name": ["in", jobs or [""]], "rw_latitude": ["!=", 0]},
		["rw_latitude", "rw_longitude"],
		as_list=True,
	):
		points.append((float(lat), float(lng)))
	spread = []
	for p in points:
		if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 0.01 for q in spread):  # about 1 km apart
			spread.append(p)
	return spread[:SAMPLE_POINTS]


def typical_day_at():
	"""Function: seconds from midnight -> ISO time with offset, on the next typical weekday."""
	zone = ZoneInfo(get_system_timezone())
	day = datetime.fromisoformat(add_days(nowdate(), 1))
	while day.weekday() != TYPICAL_WEEKDAY:
		day += timedelta(days=1)

	def at(sec):
		return (day + timedelta(seconds=sec)).replace(tzinfo=zone).isoformat()

	return at
