# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Master data for the large US demo: registry, company, holidays, skills and job types."""

import json
from datetime import timedelta

import frappe
from frappe.utils import getdate

from routewise.setup import us_data as us
from routewise.setup.templates import TEMPLATES


class Registry:
	"""Names of everything created, kept in RouteWise Settings so 'remove' deletes exactly these."""

	def __init__(self):
		self.items = {}

	def add(self, doctype, name):
		self.items.setdefault(doctype, []).append(name)
		return name

	def save(self):
		frappe.db.set_single_value("RouteWise Settings", "demo_registry", json.dumps(self.items))
		frappe.db.commit()


def company():
	"""A US company in USD. Created once and kept (it is a real master, not demo data)."""
	name = "UnifyXperts USA"
	if frappe.db.exists("Company", name):
		return name
	try:
		frappe.get_doc(
			{
				"doctype": "Company",
				"company_name": name,
				"abbr": "UXU",
				"default_currency": "USD",
				"country": us.COUNTRY,
				"create_chart_of_accounts_based_on": "Standard Template",
				"chart_of_accounts": "Standard",
			}
		).insert(ignore_permissions=True)
		return name
	except Exception:
		frappe.log_error(title="RouteWise demo: could not create the US company")
		return frappe.db.get_value("Company", {}, "name")


def working_days(start, count, holidays):
	"""The next `count` weekdays from `start` that are not in `holidays`."""
	day, out = getdate(start), []
	while len(out) < count:
		if day.weekday() < 5 and day not in holidays:
			out.append(day)
		day += timedelta(days=1)
	return out


def holiday_list(reg, first, last, extra):
	"""Saturdays, Sundays and the company holidays in `extra` {date: description}."""
	name = "RouteWise US 2026"
	if frappe.db.exists("Holiday List", name):
		frappe.delete_doc("Holiday List", name, force=True, ignore_permissions=True)
	rows, day = [], getdate(first)
	while day <= getdate(last):
		if day.weekday() >= 5:
			rows.append({"holiday_date": day, "description": day.strftime("%A"), "weekly_off": 1})
		elif day in extra:
			rows.append({"holiday_date": day, "description": extra[day]})
		day += timedelta(days=1)
	doc = frappe.get_doc(
		{
			"doctype": "Holiday List",
			"holiday_list_name": name,
			"from_date": first,
			"to_date": last,
			"holidays": rows,
		}
	)
	doc.insert(ignore_permissions=True)
	return reg.add("Holiday List", doc.name)


def skills_and_types(reg):
	"""All six trades: skills, job types, and the two vehicle types."""
	for vt in ("Service Van", "Box Truck"):
		if not frappe.db.exists("Vehicle Type", vt):
			frappe.get_doc(
				{"doctype": "Vehicle Type", "vehicle_type_name": vt, "road_profile": "Car"}
			).insert(ignore_permissions=True)
			reg.add("Vehicle Type", vt)
	for t in TEMPLATES.values():
		for skill in t["skills"]:
			if not frappe.db.exists("Service Skill", skill):
				frappe.get_doc({"doctype": "Service Skill", "skill_name": skill}).insert(
					ignore_permissions=True
				)
				reg.add("Service Skill", skill)
		for title, minutes, skills in t["job_types"]:
			if frappe.db.exists("Service Job Type", title):
				continue
			frappe.get_doc(
				{
					"doctype": "Service Job Type",
					"job_type_name": title,
					"default_duration_min": minutes,
					"vehicle_type": "Box Truck" if title in us.TRUCK_JOBS else None,
					"skills": [{"skill": s} for s in skills],
				}
			).insert(ignore_permissions=True)
			reg.add("Service Job Type", title)
