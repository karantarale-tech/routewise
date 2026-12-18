# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Address search for the setup page and forms. Called only from our server, never the browser."""

import frappe
import requests

from routewise.roads.factory import settings
from routewise.roads.openrouteservice import GEOCODE_BASE

PHOTON = "https://photon.komoot.io"
NOMINATIM = "https://nominatim.openstreetmap.org"
AGENT = {"User-Agent": "RouteWise/1.0 (ERPNext routing app)"}
TTL = 7 * 24 * 3600
FAILURES = (requests.RequestException, KeyError, IndexError, ValueError, TypeError)


class GeocoderDown(Exception):
	"""No address search service answered. Not the same as "this address does not exist"."""


def search(query, limit=5, country=None, typing=False):
	"""Return [{label, lat, lng}]. Answers are cached for 7 days. Raises GeocoderDown when no service answered."""
	query = (query or "").strip()
	if len(query) < 3:
		return []
	s = settings()
	country = country or s.country_code
	source = f"{s.geocoder or 'Automatic'}:{s.geocoder_url_override or ''}"
	key = f"rw:geocode:{source}:{query.lower()}:{country or ''}:{limit}"
	hit = frappe.cache.get_value(key)
	if hit is not None:
		return hit
	results = _search_with_fallback(query, limit, country, s, typing)
	frappe.cache.set_value(key, results, expires_in_sec=TTL)
	return results


def first_pin(query):
	found = search(query, 1)
	return found[0] if found else None


def _search_with_fallback(query, limit, country, s, typing=False):
	names = _providers(s)
	if typing and not s.geocoder_url_override:
		# The public Nominatim server does not allow search-as-you-type: keep it for one-off lookups
		names = [n for n in names if n != "nominatim"] or ["photon"]
	for name in names:
		try:
			return PROVIDERS[name](query, limit, country, s)
		except FAILURES:
			# an error answer (a dict, or HTML) is as useless as no answer: try the next service
			continue
	raise GeocoderDown("No address search service answered.")


def _providers(s):
	choice = s.geocoder or "Automatic"
	if choice == "Automatic":
		has_key = (
			bool(s.get_password("ors_api_key", raise_exception=False)) and s.road_engine == "OpenRouteService"
		)
		return ["ors", "photon", "nominatim"] if has_key else ["photon", "nominatim"]
	return [{"OpenRouteService": "ors", "Photon": "photon", "Nominatim": "nominatim"}[choice], "nominatim"]


def _photon(query, limit, country, s):
	base = (s.geocoder_url_override or PHOTON).rstrip("/")
	data = requests.get(f"{base}/api/", params={"q": query, "limit": limit}, headers=AGENT, timeout=10).json()
	out = []
	for f in data["features"]:
		if country and f["properties"].get("countrycode", country).upper() != country.upper():
			continue
		lng, lat = f["geometry"]["coordinates"]
		out.append({"label": _photon_label(f["properties"]), "lat": lat, "lng": lng})
	return out


def _photon_label(p):
	parts = [
		p.get("name"),
		p.get("street"),
		p.get("city") or p.get("county"),
		p.get("postcode"),
		p.get("country"),
	]
	return ", ".join(x for x in parts if x)


def _nominatim(query, limit, country, s):
	base = (s.geocoder_url_override or NOMINATIM).rstrip("/")
	params = {"q": query, "format": "jsonv2", "limit": limit}
	if country:
		params["countrycodes"] = country.lower()
	rows = requests.get(f"{base}/search", params=params, headers=AGENT, timeout=10).json()
	return [{"label": r["display_name"], "lat": float(r["lat"]), "lng": float(r["lon"])} for r in rows]


def _ors(query, limit, country, s):
	key = s.get_password("ors_api_key")
	params = {"api_key": key, "text": query, "size": limit}
	if country:
		params["boundary.country"] = country.upper()
	data = requests.get(f"{GEOCODE_BASE}/search", params=params, timeout=10).json()
	return [
		{
			"label": f["properties"]["label"],
			"lat": f["geometry"]["coordinates"][1],
			"lng": f["geometry"]["coordinates"][0],
		}
		for f in data["features"]
	]


PROVIDERS = {"photon": _photon, "nominatim": _nominatim, "ors": _ors}
