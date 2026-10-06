# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""A tiny stand-in for Valhalla, for tests and demos without Docker.

It speaks the same JSON as the real service (/status, /sources_to_targets, /route, /locate) but
"roads" are simple L-shaped grid paths. Run:  python -m routewise.tests.fake_valhalla 8765
"""

import json
import math
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import pairwise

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
		self._send(
			{"version": "fake", "status": "ok"} if self.path == "/status" else {},
			200 if self.path == "/status" else 404,
		)

	def do_POST(self):
		body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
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
