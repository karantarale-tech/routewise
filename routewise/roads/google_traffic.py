# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Typical traffic from the Google Routes API, by sampling.

Like the HERE provider, it asks for a small matrix at each time of day. With a traffic-aware request, Google
answers with both the time with traffic (duration) and the time without it (staticDuration), so one request per
period is enough. The ratio is the slow-down."""

from routewise.roads.base import RoadError
from routewise.roads.google import MATRIX_PATH, GoogleClient, _matrix_point, seconds

SAMPLE_POINTS = 5  # 5 x 5 = 25 elements per request
FIELDS = "originIndex,destinationIndex,duration,staticDuration,status,condition"


class GoogleTraffic:
	def __init__(self, api_key, base=None, timeout=30, session=None, meter=None, sleep=None):
		kwargs = {"sleep": sleep} if sleep else {}
		self.client = GoogleClient(api_key, base, timeout, session, meter, **kwargs)

	@staticmethod
	def requests_for(periods):
		return len(periods)

	def factors(self, points, periods, at):
		"""One slow-down factor per period. at(sec) -> ISO 8601 time with offset, on a future typical day."""
		points = list(points)[:SAMPLE_POINTS]
		if len(points) < 2:
			raise RoadError("Add at least two depots or jobs with a map pin before asking Google.")
		out = []
		for start, end in periods:
			rows = self._ask(points, at((start + end) // 2))
			pairs = [
				(seconds(e.get("duration")), seconds(e.get("staticDuration")))
				for e in rows
				if e.get("condition", "ROUTE_EXISTS") == "ROUTE_EXISTS"
				and not (e.get("status") or {}).get("code")
			]
			pairs = [(busy, free) for busy, free in pairs if free > 0]
			out.append(round(sum(b for b, _ in pairs) / sum(f for _, f in pairs), 2) if pairs else 1.0)
		return out

	def check(self):
		self._ask([(32.78, -96.80), (32.80, -96.82)], None)

	def _ask(self, points, depart):
		body = {
			"origins": [_matrix_point(p) for p in points],
			"destinations": [_matrix_point(p) for p in points],
			"travelMode": "DRIVE",
			"routingPreference": "TRAFFIC_AWARE",
		}
		if depart:
			body["departureTime"] = depart
		rows = self.client.post(MATRIX_PATH, body, FIELDS, len(points) ** 2)
		return rows if isinstance(rows, list) else []
