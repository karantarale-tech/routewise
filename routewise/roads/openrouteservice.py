# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""OpenRouteService adapter (hosted with a free key, or self-hosted)."""

import requests

from routewise.roads.base import Leg, RoadEngine, RoadError
from routewise.roads.polyline import encode

PROFILES = {"car": "driving-car", "truck": "driving-hgv"}


class OpenRouteService(RoadEngine):
	name = "ors"
	max_pairs = 2500  # free plan allows more, but blocks stay fast and under limits

	def __init__(self, api_key="", base_url="https://api.openrouteservice.org", timeout=30, session=None):
		self.key = api_key
		self.base = base_url.rstrip("/")
		self.timeout = timeout
		self.http = session or requests

	def matrix(self, sources, targets, profile):
		locations = [_lnglat(p) for p in [*sources, *targets]]
		body = {
			"locations": locations,
			"sources": list(range(len(sources))),
			"destinations": list(range(len(sources), len(locations))),
			"metrics": ["duration", "distance"],
		}
		data = self._post(f"/v2/matrix/{PROFILES[profile]}", body)
		return data["durations"], data["distances"]

	def route(self, points, profile):
		# radiuses -1 = snap to the nearest road at any distance. The default of 350 m fails for pins set in a yard or a field.
		body = {
			"coordinates": [_lnglat(p) for p in points],
			"instructions": True,
			"radiuses": [-1] * len(points),
		}
		data = self._post(f"/v2/directions/{PROFILES[profile]}/geojson", body)
		feature = data["features"][0]
		coords = feature["geometry"]["coordinates"]
		marks = feature["properties"]["way_points"]
		return [self._leg(coords, marks, seg, k) for k, seg in enumerate(feature["properties"]["segments"])]

	def snap(self, point, profile):
		body = {"locations": [_lnglat(point)], "radius": 500}
		data = self._post(f"/v2/snap/{PROFILES[profile]}", body)
		found = data["locations"][0]
		return None if found is None else found.get("snapped_distance", 0)

	def check(self):
		if not self.key:
			raise RoadError("Add an OpenRouteService API key")
		self.matrix([(48.85, 2.35)], [(48.86, 2.36)], "car")

	def _leg(self, coords, marks, segment, k):
		pts = [(lat, lng) for lng, lat in coords[marks[k] : marks[k + 1] + 1]]
		steps = [
			{"text": s.get("instruction", ""), "metres": int(s["distance"]), "sec": int(s["duration"])}
			for s in segment.get("steps", [])
		]
		return Leg(encode(pts), int(segment["duration"]), int(segment["distance"]), steps)

	def _post(self, path, body):
		try:
			resp = self.http.post(
				self.base + path, json=body, timeout=self.timeout, headers={"Authorization": self.key}
			)
		except requests.RequestException as err:
			raise RoadError(f"OpenRouteService unreachable: {err}") from err
		if resp.status_code != 200:
			raise RoadError(f"OpenRouteService error {resp.status_code}: {resp.text[:200]}")
		return resp.json()


def _lnglat(p):
	return [p[1], p[0]]
