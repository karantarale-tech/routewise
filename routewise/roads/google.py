# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Google Maps Platform adapter (Routes API). Not free: a billing account is needed, and only a small monthly
amount is free. Two rules keep the cost and the terms in check:

- Road times are asked WITHOUT traffic. RouteWise adds its own traffic slow-downs, and this is the cheapest tier.
- Route lines are not drawn from Google by default. Google's terms want its logo next to its routes on a map
  that is not a Google map. The setting "Draw Google's route lines" turns them on and shows an attribution."""

import time

import requests

from routewise.roads import polyline
from routewise.roads.base import DailyLimitError, Leg, RoadEngine, RoadError
from routewise.roads.estimate import haversine_m

BASE = "https://routes.googleapis.com"
ROADS_BASE = "https://roads.googleapis.com"
MATRIX_PATH = "/distanceMatrix/v2:computeRouteMatrix"
ROUTES_PATH = "/directions/v2:computeRoutes"
MATRIX_FIELDS = "originIndex,destinationIndex,duration,distanceMeters,status,condition"
ROUTE_FIELDS = "routes.legs.distanceMeters,routes.legs.duration,routes.legs.polyline.encodedPolyline"
ATTEMPTS = 4
RETRY_STATUS = (429, 500, 502, 503, 504)
MAX_ELEMENTS = 625  # Google's limit for one matrix request
MAX_WAYPOINTS = 12  # origin + 10 stops + destination: more stops move the request to a dearer tier


class BudgetError(DailyLimitError):
	"""The monthly limit set in RouteWise Settings is used up. Asking again would only cost more."""


class GoogleClient:
	"""One place for keys, retries, quota and error messages. Used by the engine and by the traffic provider."""

	def __init__(self, api_key, base=None, timeout=30, session=None, meter=None, sleep=time.sleep):
		self.key = api_key
		self.base = (base or BASE).rstrip("/")
		self.timeout = timeout
		self.attempts = ATTEMPTS  # the setup page lowers it, so a test answers inside one web request
		self.http = session or requests
		self.meter = meter
		self._sleep = sleep

	def post(self, path, body, fields, elements=0):
		if not self.key:
			raise RoadError("Enter the Google API key.")
		if elements and self.meter:
			self.meter.take(elements)
		headers = {"X-Goog-Api-Key": self.key, "X-Goog-FieldMask": fields, "Content-Type": "application/json"}
		for attempt in range(self.attempts):
			try:
				resp = self.http.post(self.base + path, json=body, headers=headers, timeout=self.timeout)
			except requests.RequestException as err:
				if attempt == self.attempts - 1:
					raise RoadError(f"Google unreachable: {err}") from err
				self._sleep(5 * 2**attempt)
				continue
			if resp.status_code == 200:
				return resp.json()
			if resp.status_code in RETRY_STATUS and attempt < self.attempts - 1:
				self._sleep(5 * 2**attempt)
				continue
			raise _failure(resp)
		raise RoadError("Google did not answer")  # not reached; keeps the function total


class GoogleRoutes(RoadEngine):
	name = "google"
	max_pairs = MAX_ELEMENTS

	def __init__(
		self, api_key, base=None, timeout=30, session=None, meter=None, draw_routes=False, sleep=time.sleep
	):
		self.client = GoogleClient(api_key, base, timeout, session, meter, sleep)
		self.draws_routes = bool(draw_routes)
		self.http = session or requests
		self.timeout = timeout

	def matrix(self, sources, targets, profile):
		"""Travel times and distances. One element is one origin and one destination, and one element is billed."""
		body = {
			"origins": [_matrix_point(p) for p in sources],
			"destinations": [_matrix_point(p) for p in targets],
			"travelMode": "DRIVE",
			"routingPreference": "TRAFFIC_UNAWARE",  # the cheapest tier. RouteWise adds traffic itself.
		}
		rows = self.client.post(MATRIX_PATH, body, MATRIX_FIELDS, len(sources) * len(targets))
		return read_matrix(rows, len(sources), len(targets))

	def route(self, points, profile):
		"""One Leg per consecutive pair. Long routes are cut so each request stays in the cheapest tier."""
		legs = []
		for chunk in _windows(list(points)):
			legs.extend(self._route(chunk))
		return legs

	def snap(self, point, profile):
		"""Metres to the nearest road. Needs the Roads API to be switched on for the key."""
		url = f"{ROADS_BASE}/v1/nearestRoads"
		try:
			resp = self.http.get(
				url, params={"points": f"{point[0]},{point[1]}", "key": self.client.key}, timeout=self.timeout
			)
		except requests.RequestException as err:
			raise RoadError(
				f"Google unreachable ({type(err).__name__})."
			) from err  # the key is in the address
		if resp.status_code != 200:
			raise _failure(resp)
		found = resp.json().get("snappedPoints") or []
		if not found:
			return None
		loc = found[0]["location"]
		return int(haversine_m(point, (loc["latitude"], loc["longitude"])))

	def check(self):
		"""One element: the smallest request that proves the key, the API and billing work."""
		self.matrix([(32.78, -96.80)], [(32.80, -96.82)], "car")

	def _route(self, points):
		origin, *middle, destination = points
		body = {
			"origin": _route_point(origin),
			"destination": _route_point(destination),
			"travelMode": "DRIVE",
			"routingPreference": "TRAFFIC_UNAWARE",
			"polylineQuality": "HIGH_QUALITY",
			"polylineEncoding": "ENCODED_POLYLINE",
		}
		if middle:
			body["intermediates"] = [_route_point(p) for p in middle]
		routes = self.client.post(ROUTES_PATH, body, ROUTE_FIELDS).get("routes") or []
		if not routes:
			raise RoadError("Google found no road between these places.")
		return [_leg(g) for g in routes[0].get("legs", [])]


def read_matrix(rows, n, m):
	"""Google sends one object per pair, in any order, and leaves out zero values."""
	sec = [[None] * m for _ in range(n)]
	met = [[None] * m for _ in range(n)]
	for e in rows if isinstance(rows, list) else []:
		i, j = e.get("originIndex", 0), e.get("destinationIndex", 0)
		if e.get("condition", "ROUTE_EXISTS") != "ROUTE_EXISTS" or (e.get("status") or {}).get("code"):
			continue
		sec[i][j] = seconds(e.get("duration"))
		met[i][j] = int(e.get("distanceMeters", 0))
	return sec, met


def seconds(text):
	"""Google writes durations as "1234s" or "12.5s"."""
	return float(str(text or "0").rstrip("s"))


def _leg(leg):
	line = (leg.get("polyline") or {}).get("encodedPolyline", "")
	shape = polyline.encode(polyline.decode(line, 5), 6) if line else ""  # Google uses 5 digits, RouteWise 6
	return Leg(shape, int(seconds(leg.get("duration"))), int(leg.get("distanceMeters", 0)), [])


def _windows(points):
	"""Overlapping windows of at most MAX_WAYPOINTS points. The end of one is the start of the next."""
	if len(points) <= MAX_WAYPOINTS:
		return [points]
	out, i = [], 0
	while i < len(points) - 1:
		out.append(points[i : i + MAX_WAYPOINTS])
		i += MAX_WAYPOINTS - 1
	return out


def _location(p):
	return {"location": {"latLng": {"latitude": p[0], "longitude": p[1]}}}


_route_point = _location


def _matrix_point(p):
	return {"waypoint": _location(p)}


def _failure(resp):
	"""A plain message for what Google said, and the right kind of error for it."""
	try:
		data = resp.json()
		data = data[0] if isinstance(data, list) and data else data
		error = (data or {}).get("error") or {}
	except (ValueError, AttributeError):
		error = {}
	message = error.get("message") or getattr(resp, "text", "")[:160] or "no details"
	status = error.get("status", "")
	if resp.status_code == 429 or status == "RESOURCE_EXHAUSTED":
		if "day" in message.lower():
			return DailyLimitError(f"Google daily quota reached: {message}")
		return RoadError(
			f"Google quota reached: {message} Try again in a minute, or lower the number of requests in Google Cloud."
		)
	if resp.status_code in (400, 401, 403) and (
		"key" in message.lower() or status in ("PERMISSION_DENIED", "UNAUTHENTICATED")
	):
		return RoadError(
			f"Google refused the request ({message}). Check the API key, that the Routes API is switched on "
			"for it, and that billing is on for the Google Cloud project."
		)
	return RoadError(f"Google error {resp.status_code}: {message}")
