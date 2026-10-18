# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""A tiny stand-in for Valhalla, OSRM and the Google Routes API, for tests and demos without Docker.

It speaks the same JSON as the real services (Valhalla: /status, /sources_to_targets, /route, /locate.
OSRM: /table/v1, /route/v1, /nearest/v1. Google: /distanceMatrix/v2:computeRouteMatrix, /directions/v2:computeRoutes) but "roads" are simple L-shaped grid paths. Run:  python -m routewise.tests.fake_valhalla 8765
"""

import json
import math
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import pairwise
from urllib.parse import parse_qs, urlsplit

from routewise.roads.polyline import encode

SPEED_MS = 11.0  # about 40 km/h
GRID_FACTOR = 1.25  # extra distance because roads are not straight


def _metres(a, b):
	"""Manhattan-ish distance between two {lat, lon} dicts."""
	dlat = abs(a["lat"] - b["lat"]) * 111_320
	dlon = abs(a["lon"] - b["lon"]) * 111_320 * math.cos(math.radians(a["lat"]))
	return (dlat + dlon) * GRID_FACTOR / 1.4


def _path(a, b, steps=8):
	"""L-shaped path: north/south first, then east/west, with a few points on each arm."""
	corner = (b["lat"], a["lon"])
	pts = [(a["lat"] + (corner[0] - a["lat"]) * i / steps, a["lon"]) for i in range(steps + 1)]
	pts += [(corner[0], corner[1] + (b["lon"] - corner[1]) * i / steps) for i in range(1, steps + 1)]
	return pts


class Handler(BaseHTTPRequestHandler):
	def log_message(self, *args):
		pass

	def do_GET(self):
		url = urlsplit(self.path)
		parts = url.path.strip("/").split("/")
		if len(parts) == 4 and parts[1] == "v1":  # OSRM: /<service>/v1/<profile>/<lon,lat;lon,lat>
			points = [
				{"lat": float(c.split(",")[1]), "lon": float(c.split(",")[0])} for c in parts[3].split(";")
			]
			query = {k: v[0] for k, v in parse_qs(url.query).items()}
			service = {"table": self._osrm_table, "route": self._osrm_route, "nearest": self._osrm_nearest}
			if parts[0] in service:
				return self._send(service[parts[0]](points, query))
		self._send(
			{"version": "fake", "status": "ok"} if self.path == "/status" else {},
			200 if self.path == "/status" else 404,
		)

	def _google(self, path, body):
		"""Google Routes API. Traffic-aware requests get a slower 'duration' than 'staticDuration' at 08:00."""
		if "computeRouteMatrix" in path:

			def pts(items):
				return [
					{
						"lat": i["waypoint"]["location"]["latLng"]["latitude"],
						"lon": i["waypoint"]["location"]["latLng"]["longitude"],
					}
					for i in items
				]

			factor = 1.0
			if body.get("routingPreference") == "TRAFFIC_AWARE" and "T08:" in body.get("departureTime", ""):
				factor = 1.4
			rows = []
			for i, a in enumerate(pts(body["origins"])):
				for j, b in enumerate(pts(body["destinations"])):
					m = _metres(a, b)
					e = {
						"duration": f"{int(m / SPEED_MS * factor)}s",
						"distanceMeters": int(m),
						"condition": "ROUTE_EXISTS",
					}
					if factor != 1.0 or body.get("routingPreference") == "TRAFFIC_AWARE":
						e["staticDuration"] = f"{int(m / SPEED_MS)}s"
					if i:
						e["originIndex"] = i
					if j:
						e["destinationIndex"] = j
					rows.append(e)
			return rows

		def loc(w):
			return {"lat": w["location"]["latLng"]["latitude"], "lon": w["location"]["latLng"]["longitude"]}

		stops = [
			loc(body["origin"]),
			*[loc(m) for m in body.get("intermediates", [])],
			loc(body["destination"]),
		]
		legs = []
		for a, b in pairwise(stops):
			m = _metres(a, b)
			line = encode(_path(a, b), 5)  # Google uses 5 digits
			legs.append(
				{
					"duration": f"{int(m / SPEED_MS)}s",
					"distanceMeters": int(m),
					"polyline": {"encodedPolyline": line},
				}
			)
		return {"routes": [{"legs": legs}]}

	def _osrm_table(self, points, query):
		def pick(name):
			return [points[int(i)] for i in query[name].split(";")] if name in query else points

		sources, targets = pick("sources"), pick("destinations")
		metres = [[_metres(s, t) for t in targets] for s in sources]
		return {
			"code": "Ok",
			"durations": [[m / SPEED_MS for m in row] for row in metres],
			"distances": [[m for m in row] for row in metres],
		}

	def _osrm_route(self, points, query):
		legs = []
		for a, b in pairwise(points):
			m = _metres(a, b)
			path = _path(a, b)
			half = len(path) // 2
			maneuver = {"type": "turn", "modifier": "right", "location": [a["lon"], a["lat"]]}
			steps = [
				{
					"name": "Main Street",
					"distance": m / 2,
					"duration": m / 2 / SPEED_MS,
					"geometry": encode(path[: half + 1]),
					"maneuver": {**maneuver, "type": "depart", "bearing_after": 0},
				},
				{
					"name": "High Road",
					"distance": m / 2,
					"duration": m / 2 / SPEED_MS,
					"geometry": encode(path[half:]),
					"maneuver": maneuver,
				},
				{
					"name": "",
					"distance": 0,
					"duration": 0,
					"geometry": encode([path[-1], path[-1]]),
					"maneuver": {"type": "arrive"},
				},
			]
			legs.append({"distance": m, "duration": m / SPEED_MS, "steps": steps})
		return {"code": "Ok", "routes": [{"legs": legs}]}

	def _osrm_nearest(self, points, query):
		return {"code": "Ok", "waypoints": [{"distance": 12.0}]}

	def do_POST(self):
		body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
		if self.path.startswith("/distanceMatrix/v2") or self.path.startswith("/directions/v2"):
			return self._send(self._google(self.path, body))
		route = {"/sources_to_targets": self._matrix, "/route": self._route, "/locate": self._locate}.get(
			self.path
		)
		self._send(route(body) if route else {"error": "unknown"}, 200 if route else 404)

	def _matrix(self, body):
		rows = []
		for s in body["sources"]:
			row = []
			for t in body["targets"]:
				m = _metres(s, t)
				row.append({"time": int(m / SPEED_MS), "distance": round(m / 1000, 3)})
			rows.append(row)
		return {"sources_to_targets": rows}

	def _route(self, body):
		locs, legs = body["locations"], []
		for a, b in pairwise(locs):
			m = _metres(a, b)
			steps = [
				{
					"instruction": "Head north on Main Street",
					"length": round(m / 2000, 3),
					"time": int(m / 2 / SPEED_MS),
				},
				{
					"instruction": "Turn right onto High Road",
					"length": round(m / 2000, 3),
					"time": int(m / 2 / SPEED_MS),
				},
				{"instruction": "You have arrived", "length": 0, "time": 0},
			]
			legs.append(
				{
					"shape": encode(_path(a, b)),
					"summary": {"time": int(m / SPEED_MS), "length": round(m / 1000, 3)},
					"maneuvers": steps,
				}
			)
		return {"trip": {"legs": legs}}

	def _locate(self, body):
		return [{"edges": [{"distance": 12}]} for _ in body["locations"]]

	def _send(self, payload, status=200):
		data = json.dumps(payload).encode()
		self.send_response(status)
		self.send_header("Content-Type", "application/json")
		self.send_header("Content-Length", str(len(data)))
		self.end_headers()
		self.wfile.write(data)


if __name__ == "__main__":
	port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
	print(f"Fake Valhalla on http://127.0.0.1:{port}")
	ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
