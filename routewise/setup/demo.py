# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Sample data so a new site can plan a day in one click. Everything is named 'Demo ...'."""

import random

import frappe
from frappe.utils import add_days, getdate, nowdate

from routewise.roads import factory
from routewise.roads.base import RoadError

CENTERS = {  # capital-city centres, used when the country is known
	"US": (32.7767, -96.7970),
	"GB": (51.5074, -0.1278),
	"IN": (28.6139, 77.2090),
	"DE": (52.5200, 13.4050),
	"FR": (48.8566, 2.3522),
	"CA": (51.0447, -114.0719),
	"AU": (-35.2809, 149.1300),
	"AE": (25.2000, 55.3000),
	"ES": (40.4168, -3.7038),
	"NL": (52.3676, 4.9041),
	"IT": (41.9028, 12.4964),
	"ZA": (-26.2041, 28.0473),
}
SKILLS = {"Demo HVAC": 90, "Demo Plumbing": 60, "Demo Electrical": 75, "Demo Appliance": 45}
TECHS = ["Anna", "Ben", "Chloe", "Dev", "Elena", "Femi", "Gus", "Hana"]
FIRST_NAMES = [
	"Harbor",
	"Maple",
	"Oak",
	"Summit",
	"River",
	"Cedar",
	"Pine",
	"Lake",
	"Hill",
	"Park",
	"Bridge",
	"Garden",
]


def load(job_count=32):
	if frappe.db.get_single_value("RouteWise Settings", "demo_data_loaded"):
		return {"already": True}
	s = frappe.get_doc("RouteWise Settings")
	rng = random.Random(7)
	lat, lng = CENTERS.get((s.country_code or "").upper(), CENTERS["GB"])
	for name in SKILLS:
		_insert("Service Skill", {"skill_name": name})
	for name in ("Demo Van", "Demo Truck"):
		_insert("Vehicle Type", {"vehicle_type_name": name, "road_profile": "Car"})
	for name, minutes in SKILLS.items():
		_insert(
			"Service Job Type",
			{
				"job_type_name": name + " visit",
				"default_duration_min": minutes,
				"skills": [{"skill": name}],
			},
		)
	depot = _depot(s, lat, lng)
	techs = _technicians(depot, rng, lat, lng)
	jobs = _jobs(s, rng, lat, lng, job_count, depot)
	frappe.db.set_single_value("RouteWise Settings", "demo_data_loaded", 1)
	return {"depot": depot, "technicians": len(techs), "jobs": jobs, "date": str(_next_day())}


def remove():
	frappe.flags.in_demo_removal = True
	for name in frappe.get_all("Route Plan", {"depot": "Demo Depot"}, pluck="name"):
		frappe.delete_doc("Route Plan", name, force=True, ignore_permissions=True)
	for dt, filters in _removal_targets():
		for name in frappe.get_all(dt, filters, pluck="name"):
			frappe.delete_doc(dt, name, force=True, ignore_permissions=True)
	frappe.db.set_single_value("RouteWise Settings", "demo_data_loaded", 0)


def _removal_targets():
	return [
		("Service Job", {"description": ["like", "[Demo]%"]}),
		("Technician", {"technician_name": ["like", "Demo %"]}),
		("Depot", {"depot_name": ["like", "Demo %"]}),
		("Service Job Type", {"job_type_name": ["like", "Demo %"]}),
		("Service Skill", {"skill_name": ["like", "Demo %"]}),
		("Vehicle Type", {"vehicle_type_name": ["like", "Demo %"]}),
		("Address", {"address_title": ["like", "Demo %"]}),
		("Customer", {"customer_name": ["like", "Demo Customer %"]}),
	]


def _depot(s, lat, lng):
	address = _address("Demo Depot address", lat, lng)
	_insert(
		"Depot",
		{
			"depot_name": "Demo Depot",
			"company": s.company,
			"address": address,
			"latitude": lat,
			"longitude": lng,
		},
	)
	frappe.db.set_single_value("RouteWise Settings", "default_depot", "Demo Depot")
	return "Demo Depot"


def _technicians(depot, rng, lat, lng):
	skills = list(SKILLS)
	made = []
	homes = _reachable_points(rng, (lat, lng), len(TECHS), (0.03, 0.04))
	for i, first in enumerate(TECHS):
		mine = (
			skills if i == 0 else rng.sample(skills, 2 if i % 2 else 3)
		)  # the truck technician can do every job type
		home = _address(f"Demo home {first}", *homes[i])
		doc = _insert(
			"Technician",
			{
				"technician_name": f"Demo {first}",
				"depot": depot,
				"skills": [{"skill": k} for k in mine],
				"start_from": "Home" if i % 3 == 0 else "Depot",
				"end_at": "Home" if i % 3 == 0 else "Depot",
				"home_address": home,
				"vehicle_type": "Demo Truck" if i == 0 else "Demo Van",
			},
		)
		made.append(doc)
	return made


def _jobs(s, rng, lat, lng, count, depot):
	day = _next_day()
	types = frappe.get_all(
		"Service Job Type", {"job_type_name": ["like", "Demo %"]}, ["name", "default_duration_min"]
	)
	group, territory = _customer_defaults()
	customers = [
		_insert(
			"Customer",
			{"customer_name": f"Demo Customer {k + 1}", "customer_group": group, "territory": territory},
		).name
		for k in range(12)
	]
	sites = _reachable_points(rng, (lat, lng), count, (0.04, 0.05))
	for n in range(len(sites)):
		jt = rng.choice(types)
		addr = _address(f"Demo site {n + 1}", *sites[n])
		window = rng.random() < 0.3
		start = rng.choice([8, 9, 10, 13, 14])
		frappe.get_doc(
			{
				"doctype": "Service Job",
				"customer": rng.choice(customers),
				"job_type": jt.name,
				"description": f"[Demo] {jt.name}",
				"address": addr,
				"job_date": day,
				"depot": depot,
				"company": s.company,
				"duration_min": jt.default_duration_min,
				"priority": rng.choices(["Low", "Normal", "High", "Urgent"], [2, 6, 3, 1])[0],
				"window_from": f"{start:02d}:00:00" if window else None,
				"window_to": f"{start + 3:02d}:00:00" if window else None,
				"vehicle_type": "Demo Truck" if n % 25 == 7 else None,
			}
		).insert(ignore_permissions=True)
	return len(sites)


def _reachable_points(rng, center, n, spread):
	"""n random points near `center` that the road service can route to. Without a service, any points."""
	engine = _engine()
	found = []
	for _ in range(4):
		batch = [
			(center[0] + rng.uniform(-spread[0], spread[0]), center[1] + rng.uniform(-spread[1], spread[1]))
			for _ in range(max(2 * n, 20))
		]
		if engine is None:
			return batch[:n]
		try:
			seconds, _metres = engine.matrix([center], batch, "car")
		except RoadError:
			return batch[:n]
		found += [point for point, sec in zip(batch, seconds[0], strict=True) if sec is not None]
		if len(found) >= n:
			break
	return found[:n]


def _engine():
	try:
		return factory.get_engine()
	except RoadError:
		return None


def _country_name():
	"""Country name for the code set in RouteWise Settings (the company's country if none)."""
	code = (frappe.db.get_single_value("RouteWise Settings", "country_code") or "").upper()
	name = frappe.db.get_value("Country", {"code": code.lower()}, "name") if code else None
	return (
		name
		or frappe.db.get_value("Company", frappe.defaults.get_global_default("company"), "country")
		or "United States"
	)


def _address(title, lat, lng):
	doc = frappe.get_doc(
		{
			"doctype": "Address",
			"address_title": title,
			"address_type": "Shipping",
			"address_line1": title,
			"city": "Demo City",
			"country": _country_name(),
			"rw_latitude": round(lat, 6),
			"rw_longitude": round(lng, 6),
			"rw_pin_status": "Manual",
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def _customer_defaults():
	group = frappe.db.get_single_value("Selling Settings", "customer_group") or frappe.db.get_value(
		"Customer Group", {"is_group": 0}
	)
	territory = frappe.db.get_single_value("Selling Settings", "territory") or frappe.db.get_value(
		"Territory", {"is_group": 0}
	)
	return group, territory


def _next_day():
	"""The next working day after today: tomorrow, or the coming Monday over a weekend."""
	day = getdate(add_days(nowdate(), 1))
	return add_days(day, 7 - day.weekday()) if day.weekday() >= 5 else day


def _insert(doctype, values):
	doc = frappe.get_doc({"doctype": doctype, **values})
	doc.insert(ignore_permissions=True)
	return doc
