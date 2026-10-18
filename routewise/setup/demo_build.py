# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Builders for the large US demo data. Each function creates one kind of record."""

from datetime import date

import frappe

from routewise.setup import us_data as us
from routewise.setup.demo import _customer_defaults, _reachable_points
from routewise.setup.demo_masters import (
	Registry,
	company,
	holiday_list,
	skills_and_types,
	working_days,
)
from routewise.setup.templates import TEMPLATES

TRADE_PICK = {"HVAC": "HVAC", "Plumbing": "Plumbing", "Electrical": "Electrical"}


def address(title, lat, lng, town, line, customer=None):
	city, zip_code = town
	doc = frappe.get_doc(
		{
			"doctype": "Address",
			"address_title": title,
			"address_type": "Shipping",
			"address_line1": line,
			"city": city,
			"state": us.STATE,
			"pincode": zip_code,
			"country": us.COUNTRY,
			"rw_latitude": round(lat, 6),
			"rw_longitude": round(lng, 6),
			"rw_pin_status": "Found",
			"links": [{"link_doctype": "Customer", "link_name": customer}] if customer else [],
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def depots(reg, co, holidays, rng):
	made = []
	for d in us.DEPOTS:
		addr = address(d["name"], d["lat"], d["lng"], (d["city"], d["zip"]), d["address"])
		reg.add("Address", addr)
		frappe.get_doc(
			{
				"doctype": "Depot",
				"depot_name": d["name"],
				"company": co,
				"address": addr,
				"latitude": d["lat"],
				"longitude": d["lng"],
				"pin_status": "Manual",
				"holiday_list": holidays,
			}
		).insert(ignore_permissions=True)
		made.append({**d, "doc": reg.add("Depot", d["name"])})
	return made


def technicians(reg, depot_rows, rng):
	"""20 technicians: each has a main trade and one extra skill. Some drive a box truck."""
	names = [f"{f} {l}" for f in us.FIRST for l in us.LAST]
	rng.shuffle(names)
	hours = {3: ("07:00:00", "15:30:00"), 9: ("10:00:00", "18:30:00")}
	out, n = [], 0
	for d in depot_rows:
		homes = _reachable_points(rng, (d["lat"], d["lng"]), len(d["trades"]), (0.03, 0.04))
		seen = set()
		for i, trade in enumerate(d["trades"]):
			truck = trade in TRADE_PICK and trade not in seen
			seen.add(trade)
			extra = rng.choice([s for t, v in TEMPLATES.items() if t != trade for s in v["skills"]])
			values = {
				"doctype": "Technician",
				"technician_name": names[n],
				"depot": d["name"],
				"active": 1,
				"skills": [{"skill": s} for s in [*TEMPLATES[trade]["skills"], extra]],
				"vehicle_type": "Box Truck" if truck else "Service Van",
			}
			if n % 5 == 4:  # a few start and end the day at home
				home = address(
					f"Home of {names[n]}",
					*homes[i],
					rng.choice(d["towns"]),
					f"{rng.randint(100, 9800)} {rng.choice(us.STREETS)}",
				)
				reg.add("Address", home)
				values.update({"start_from": "Home", "end_at": "Home", "home_address": home})
			if n in hours:
				values.update(
					{
						"custom_hours": 1,
						"work_start": hours[n][0],
						"work_end": hours[n][1],
						"break_minutes": 30,
						"break_after": "12:00:00",
						"break_before": "14:00:00",
						"max_overtime_min": 60,
					}
				)
			if n == 14:
				values["max_jobs_per_day"] = 6
			doc = frappe.get_doc(values).insert(ignore_permissions=True)
			out.append(
				{"name": reg.add("Technician", doc.name), "depot": d["name"], "trade": trade, "index": n}
			)
			n += 1
	return out


def tech_logins(techs, count=3):
	"""Give the first technicians a login for the phone app."""
	for i, t in enumerate(techs[:count], start=1):
		email = f"rw.tech{i}@test16.local"
		if not frappe.db.exists("User", email):
			frappe.get_doc(
				{
					"doctype": "User",
					"email": email,
					"first_name": t["name"].split()[0],
					"last_name": t["name"].split()[-1],
					"send_welcome_email": 0,
					"new_password": "Rw-test16-Pass!1",
					"user_type": "Website User",
					"roles": [{"role": "RouteWise Technician"}],
				}
			).insert(ignore_permissions=True)
		frappe.db.set_value("Technician", t["name"], "user", email)


def sites(reg, depot_rows, rng, per_depot=(70, 70, 60)):
	"""Customers with a reachable address near each depot. Jobs repeat at these sites, as in real life."""
	group, territory = _customer_defaults()
	pool = {}
	for d, count in zip(depot_rows, per_depot, strict=True):
		points = _reachable_points(rng, (d["lat"], d["lng"]), count, (0.045, 0.055))
		pool[d["name"]] = []
		for lat, lng in points:
			business = rng.random() < 0.3
			label = rng.choice(us.BUSINESS) if business else f"{rng.choice(us.LAST)} Residence"
			cust = frappe.get_doc(
				{
					"doctype": "Customer",
					"customer_name": f"{label} #{len(reg.items.get('Customer', [])) + 1}",
					"customer_type": "Company" if business else "Individual",
					"customer_group": group,
					"territory": territory,
				}
			).insert(ignore_permissions=True)
			reg.add("Customer", cust.name)
			addr = address(
				label,
				lat,
				lng,
				rng.choice(d["towns"]),
				f"{rng.randint(100, 9800)} {rng.choice(us.STREETS)}",
				cust.name,
			)
			reg.add("Address", addr)
			phone = f"(214) 555-{rng.randint(100, 199):04d}"
			pool[d["name"]].append({"customer": cust.name, "address": addr, "phone": phone})
	return pool


def unavailability(reg, techs, days):
	"""Leave, training and a part day, on fixed technicians and days."""
	plan = [
		(2, 3, "00:00:00", "23:59:00", "Leave"),
		(5, 5, "13:00:00", "23:59:00", "Leave"),
		(10, 7, "00:00:00", "23:59:00", "Leave"),
		(10, 8, "00:00:00", "23:59:00", "Leave"),
		(15, 2, "00:00:00", "12:00:00", "Training"),
		(18, 10, "00:00:00", "23:59:00", "Leave"),
	]
	gone = {}
	for ti, di, a, b, why in plan:
		day = days[di]
		doc = frappe.get_doc(
			{
				"doctype": "Unavailability",
				"technician": techs[ti]["name"],
				"reason": why,
				"from_datetime": f"{day} {a}",
				"to_datetime": f"{day} {b}",
			}
		).insert(ignore_permissions=True)
		reg.add("Unavailability", doc.name)
		start = int(a[:2]) * 60
		gone[(techs[ti]["name"], day)] = (
			0.0
			if a == "00:00:00" and b.startswith("23")
			else (1 - (int(b[:2]) * 60 - start) / 540 if why == "Training" else 0.5)
		)
	return gone


def day_type(index):
	"""Every third day is overloaded, so some technicians work overtime."""
	return "busy" if index % 3 == 2 else "normal"


def date_str(d):
	return d.isoformat() if isinstance(d, date) else str(d)
