# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Typical traffic from the HERE Matrix Routing API (free plan, API key).

RouteWise does not ask HERE for the whole matrix. A matrix of 60 locations would use thousands of the free
transactions. It asks for a small sample of pairs at each time of day, and keeps one number: how much slower
the drive is than at free flow. The road engine you chose still gives the real roads."""

import requests

from routewise.roads.base import DailyLimitError, RoadError

URL = "https://matrix.router.hereapi.com/v8/matrix"
SAMPLE_POINTS = 5  # 5 x 5 = 25 transactions per request


class HereTraffic:
	def __init__(self, api_key, timeout=30, session=None):
		self.key = api_key
		self.timeout = timeout
		self.http = session or requests

	def factors(self, points, periods, at):
		"""One slow-down factor per period.

		points: [(lat, lng)] to sample. periods: [(start_sec, end_sec)]. at(sec) -> ISO 8601 time with offset,
		for a typical working day in the future. Returns [float] (1.0 = free flow)."""
		if not self.key:
			raise RoadError("Enter the HERE API key.")
		points = list(points)[:SAMPLE_POINTS]
		if len(points) < 2:
			raise RoadError("Add at least two depots or jobs with a map pin before asking HERE.")
		free = self._times(points, "any")
		base = sum(free)
		if base <= 0:
			raise RoadError("HERE found no roads between the sample locations.")
		out = []
		for start, end in periods:
			busy = self._times(points, at((start + end) // 2))
			pairs = [(b, f) for b, f in zip(busy, free, strict=True) if f > 0 and b is not None]
			out.append(round(sum(b for b, _ in pairs) / sum(f for _, f in pairs), 2) if pairs else 1.0)
		return out

	@staticmethod
	def requests_for(periods):
		return len(periods) + 1  # one free-flow baseline, then one request per period

	def check(self):
		self._times([(32.78, -96.80), (32.80, -96.82)], "any")

	def _times(self, points, depart):
		body = {
			"origins": _locs(points),
			"destinations": _locs(points),
			"regionDefinition": {"type": "autoCircle", "margin": 10000},
			"transportMode": "car",
			"departureTime": depart,
			"matrixAttributes": ["travelTimes"],
		}
		try:
			resp = self.http.post(
				URL, params={"async": "false", "apiKey": self.key}, json=body, timeout=self.timeout
			)
		except requests.RequestException as err:
			# the key is in the address, and a connection error repeats the address: name the error only
			raise RoadError(f"HERE unreachable ({type(err).__name__}).") from err
		if resp.status_code in (401, 403):
			raise RoadError("HERE refused the API key. Check the key and that Matrix Routing is on for it.")
		if resp.status_code == 429:
			raise DailyLimitError(
				"HERE limit reached. Try again later, or check your plan on platform.here.com."
			)
		if resp.status_code != 200:
			raise RoadError(f"HERE error {resp.status_code}: {resp.text[:200]}")
		matrix = resp.json().get("matrix") or {}
		times, errors = matrix.get("travelTimes") or [], matrix.get("errorCodes") or []
		return [None if (errors and errors[i]) else t for i, t in enumerate(times)]


def _locs(points):
	return [{"lat": lat, "lng": lng} for lat, lng in points]
