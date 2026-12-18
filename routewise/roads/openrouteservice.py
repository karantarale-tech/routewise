# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""OpenRouteService adapter (hosted with a free key, or self-hosted)."""

import time

import requests

from routewise.roads.base import DailyLimitError, Leg, RoadEngine, RoadError
from routewise.roads.polyline import encode

PROFILES = {"car": "driving-car", "truck": "driving-hgv"}
RETRY_STATUS = (429, 502, 503, 504)
ATTEMPTS = 4


# HeiGIT moved the public API to api.heigit.org. The old host answers 410 Gone since 2026-11-24.
API_BASE = "https://api.heigit.org/openrouteservice"
GEOCODE_BASE = "https://api.heigit.org/pelias/v1"
OLD_HOSTS = ("https://api.openrouteservice.org", "http://api.openrouteservice.org")


def public_base(url):
	"""The address to call: the public API for an empty or old address, else your own server."""
	url = (url or "").strip().rstrip("/")
	return API_BASE if not url or url in OLD_HOSTS else url


class OpenRouteService(RoadEngine):
	name = "ors"
	max_pairs = 2500  # free plan allows more, but blocks stay fast and under limits

	def __init__(
		self,
		api_key="",
		base_url=API_BASE,
		timeout=30,
		session=None,
		sleep=time.sleep,
	):
		self.key = api_key
		self.base = public_base(base_url)
		self.timeout = timeout
		self.attempts = ATTEMPTS  # the setup page lowers it, so a test answers inside one web request
		self.http = session or requests
		self._sleep = sleep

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
		"""POST with a retry. The free plan limits requests per minute, so a 429 usually clears after a pause."""
		for attempt in range(self.attempts):
			try:
				resp = self.http.post(
					self.base + path, json=body, timeout=self.timeout, headers={"Authorization": self.key}
				)
			except requests.RequestException as err:
				if attempt == self.attempts - 1:
					raise RoadError(f"OpenRouteService unreachable: {err}") from err
				self._sleep(_pause(None, attempt))
				continue
			if resp.status_code == 200:
				return resp.json()
			if _daily_limit(resp):
				raise DailyLimitError(
					"OpenRouteService daily limit reached. Try again tomorrow or use your own Valhalla or OSRM server."
				)
			if resp.status_code in RETRY_STATUS and attempt < self.attempts - 1:
				self._sleep(_pause(resp, attempt))
				continue
			if resp.status_code in (401, 403):
				raise RoadError(
					f"OpenRouteService refused the API key ({_reason(resp)}). The key may be wrong, switched off "
					"or over its limit. Check it on openrouteservice.org, or use your own Valhalla or OSRM server."
				)
			raise RoadError(f"OpenRouteService error {resp.status_code}: {_reason(resp)}")
		raise RoadError("OpenRouteService did not answer")  # not reached; keeps the function total


def _reason(resp):
	"""The service's own words for what went wrong, without the JSON around them."""
	try:
		error = resp.json().get("error")
		text = error.get("message") if isinstance(error, dict) else error
	except (ValueError, AttributeError):
		text = None
	return str(text or getattr(resp, "text", "") or "no details")[:160]


def _daily_limit(resp):
	text = (getattr(resp, "text", "") or "").lower()
	return resp.status_code in (403, 429) and ("quota" in text or "daily" in text)


def _pause(resp, attempt):
	"""Seconds to wait: the server's Retry-After if it sent one, else 5, 10, 20 s."""
	header = getattr(resp, "headers", {}).get("Retry-After") if resp is not None else None
	try:
		return min(30, max(1, int(header)))
	except (TypeError, ValueError):
		return 5 * 2**attempt


def _lnglat(p):
	return [p[1], p[0]]
