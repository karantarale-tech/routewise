# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""OSRM adapter (self-hosted, no limits).

One OSRM server serves one profile, the one it was built with. Cars and trucks use the same server.
OSRM answers GET requests only, and it takes coordinates as lon,lat."""

import requests

from routewise.roads import polyline
from routewise.roads.base import Leg, RoadEngine, RoadError

PROFILE = "driving"  # the name in the URL is ignored by osrm-routed
DIRECTIONS = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]


class OSRM(RoadEngine):
	name = "osrm"
	max_pairs = 2500  # 50 sources + 50 targets = 100 coordinates, the default --max-table-size

	def __init__(self, base_url, timeout=30, session=None, max_pairs=None):
		self.base = base_url.rstrip("/")
		self.timeout = timeout
		self.http = session or requests
		if max_pairs:
			self.max_pairs = max_pairs

	def matrix(self, sources, targets, profile):
		n = len(sources)
		params = {
			"sources": ";".join(str(i) for i in range(n)),
			"destinations": ";".join(str(n + j) for j in range(len(targets))),
			"annotations": "duration,distance",
		}
		data = self._get("table", _coords([*sources, *targets]), params)
		sec = [[None if v is None else v for v in row] for row in data["durations"]]
		met = [[None if v is None else int(v) for v in row] for row in data["distances"]]
		return sec, met

	def route(self, points, profile):
		params = {"overview": "false", "steps": "true", "geometries": "polyline6"}
		data = self._get("route", _coords(points), params)
		return [self._leg(leg, points[i], points[i + 1]) for i, leg in enumerate(data["routes"][0]["legs"])]

	def snap(self, point, profile):
		data = self._get("nearest", _coords([point]), {"number": 1}, ok=("Ok", "NoSegment"))
		waypoints = data.get("waypoints") or []
		return int(waypoints[0]["distance"]) if waypoints else None

	def check(self):
		self._get("nearest", _coords([(0.0, 0.0)]), {"number": 1}, ok=("Ok", "NoSegment"))

	def _leg(self, leg, start, end):
		steps = [
			{"text": _text(s), "metres": int(s["distance"]), "sec": int(s["duration"])} for s in leg["steps"]
		]
		return Leg(_shape(leg["steps"], start, end), int(leg["duration"]), int(leg["distance"]), steps)

	def _get(self, service, coords, params, ok=("Ok",)):
		url = f"{self.base}/{service}/v1/{PROFILE}/{coords}"
		try:
			resp = self.http.get(url, params=params, timeout=self.timeout)
		except requests.RequestException as err:
			raise RoadError(f"OSRM unreachable: {err}") from err
		try:
			data = resp.json()
		except ValueError as err:
			raise RoadError(f"OSRM error {resp.status_code}: {resp.text[:200]}") from err
		code = data.get("code")
		if code in ok:
			return data
		if code == "TooBig":
			raise RoadError(
				"OSRM refused the request as too big. Raise --max-table-size or lower the matrix size."
			)
		raise RoadError(f"OSRM error {resp.status_code}: {code} {data.get('message', '')}".strip())


def _coords(points):
	return ";".join(f"{lng:.6f},{lat:.6f}" for lat, lng in points)


def _shape(steps, start, end):
	"""One polyline for the leg: the step lines joined without repeating the shared points."""
	line = []
	for step in steps:
		for point in polyline.decode(step.get("geometry") or ""):
			if not line or point != line[-1]:
				line.append(point)
	return polyline.encode(line if len(line) >= 2 else [start, end])


def _text(step):
	m = step["maneuver"]
	kind, side = m.get("type", ""), m.get("modifier", "")
	road = step.get("name") or "the road"
	if kind == "depart":
		return f"Head {_heading(m.get('bearing_after'))} on {road}"
	if kind == "arrive":
		return "Arrive at the destination"
	if kind in ("roundabout", "rotary"):
		return f"At the roundabout, take exit {m.get('exit', 1)} onto {road}"
	if kind in ("turn", "end of road", "fork", "off ramp", "on ramp", "merge") and side:
		verb = {"fork": "Keep", "merge": "Merge"}.get(kind, "Turn")
		return f"{verb} {side} onto {road}"
	return f"Continue on {road}"


def _heading(bearing):
	if bearing is None:
		return "forward"
	return DIRECTIONS[round(bearing / 45) % 8]
