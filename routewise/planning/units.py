# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Small conversions between Frappe values and the integer seconds the planner uses."""

from datetime import timedelta


def to_sec(value, default=0):
	"""Time field value (timedelta, 'HH:MM:SS' or None) -> seconds from midnight."""
	if value in (None, ""):
		return default
	if isinstance(value, timedelta):
		return int(value.total_seconds())
	if hasattr(value, "hour"):
		return value.hour * 3600 + value.minute * 60 + value.second
	h, m, *rest = str(value).split(":")
	return int(h) * 3600 + int(m) * 60 + int(float(rest[0]) if rest else 0)


def hms(seconds):
	seconds = max(0, int(seconds))
	return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def minutes(seconds):
	return round(seconds / 60)


def auto_time_limit(jobs, technicians):
	"""Seconds the solver may think. Bigger days need more, but nobody should wait more than two minutes."""
	return min(120, max(10, round(8 + 0.35 * jobs + 0.5 * technicians)))
