# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Valhalla adapter (self-hosted, no limits). Costing: auto for cars, truck for trucks."""

import requests

from routewise.roads.base import Leg, RoadEngine, RoadError

COSTING = {"car": "auto", "truck": "truck"}


class Valhalla(RoadEngine):
	name = "valhalla"
	max_pairs = 2500  # Valhalla default max_matrix_location_pairs

	def __init__(self, base_url, timeout=30, session=None, max_pairs=None):
		self.base = base_url.rstrip("/")
		self.timeout = timeout
		self.http = session or requests
		if max_pairs:
			self.max_pairs = max_pairs

	def matrix(self, sources, targets, profile):
		body = {"sources": _locs(sources), "targets": _locs(targets), "costing": COSTING[profile]}
		rows = self._post("/sources_to_targets", body)["sources_to_targets"]
		sec = [[c.get("time") for c in row] for row in rows]
		met = [
			[None if c.get("distance") is None else int(c["distance"] * 1000) for c in row] for row in rows
		]
		return sec, met

	def route(self, points, profile):
		body = {
			"locations": [{**loc, "type": "break"} for loc in _locs(points)],
			"costing": COSTING[profile],
			"directions_options": {"units": "kilometers"},
		}
		trip = self._post("/route", body)["trip"]
		return [self._leg(leg) for leg in trip["legs"]]

	def snap(self, point, profile):
		body = {"locations": _locs([point]), "costing": COSTING[profile], "verbose": True}
		edges = self._post("/locate", body)[0].get("edges") or []
		if not edges:
			return None
		return min(int(e.get("distance", 0)) for e in edges)

	def check(self):
		try:
			resp = self.http.get(self.base + "/status", timeout=self.timeout)
		except requests.RequestException as err:
			raise RoadError(f"Valhalla unreachable: {err}") from err
		if resp.status_code != 200:
			raise RoadError(f"Valhalla error {resp.status_code}")

	def _leg(self, leg):
		steps = [
			{
				"text": m.get("instruction", ""),
				"metres": int(m.get("length", 0) * 1000),
				"sec": int(m.get("time", 0)),
			}
			for m in leg.get("maneuvers", [])
		]
		summary = leg["summary"]
		return Leg(leg["shape"], int(summary["time"]), int(summary["length"] * 1000), steps)

	def _post(self, path, body):
		try:
			resp = self.http.post(self.base + path, json=body, timeout=self.timeout)
		except requests.RequestException as err:
			raise RoadError(f"Valhalla unreachable: {err}") from err
		if resp.status_code != 200:
			raise RoadError(f"Valhalla error {resp.status_code}: {resp.text[:200]}")
		return resp.json()


def _locs(points):
	return [{"lat": p[0], "lon": p[1]} for p in points]
