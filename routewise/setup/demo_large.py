# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Large US demo data: 3 depots, 20 technicians, 15 working days of jobs that fill each technician's day.

Run on a test site:  bench --site <site> execute routewise.setup.demo_large.run
Remove it again:     bench --site <site> execute routewise.setup.demo_large.remove
"""

import json
import random
import sys
import traceback
from datetime import date

import frappe

from routewise.planning import jobs as planning
from routewise.setup import us_data as us
from routewise.setup.demo import _next_day
from routewise.setup.demo_build import (
	Registry,
	company,
	day_type,
	depots,
	holiday_list,
	sites,
	skills_and_types,
	tech_logins,
	technicians,
	unavailability,
	working_days,
)
from routewise.setup.templates import TEMPLATES

HEAVY = {1, 6, 11, 16, 19}  # technicians who get the most work on busy days (overtime)
SHORT_DAY = {3: 480, 9: 480}  # technicians with their own hours: working minutes
PRIORITY = (["Low"] * 15) + (["Normal"] * 60) + (["High"] * 20) + (["Urgent"] * 5)
COMPANY_HOLIDAYS = {
	date(2026, 11, 3): "Election Day (company holiday)",
	date(2026, 11, 11): "Veterans Day",
	date(2026, 11, 26): "Thanksgiving",
	date(2026, 11, 27): "Day after Thanksgiving",
	date(2026, 12, 25): "Christmas Day",
}


def run(days=15, plan_days=12, publish_days=5):
	"""Everything in one go. Errors are printed (bench execute hides them)."""
	try:
		frappe.set_user("Administrator")
		print(load(days), flush=True)
		print(plan_all(plan_days, publish_days), flush=True)
	except Exception:
		traceback.print_exc(file=sys.stdout)
		frappe.db.rollback()


def load(days=15):
	rng = random.Random(2026)
	_remove_small_demo()
	reg = Registry()
	co = company()
	day_list = working_days(_next_day(), days, set(COMPANY_HOLIDAYS))
	holidays = holiday_list(reg, "2026-10-01", "2026-12-31", COMPANY_HOLIDAYS)
	skills_and_types(reg)
	depot_rows = depots(reg, co, holidays, rng)
	techs = technicians(reg, depot_rows, rng)
	tech_logins(techs)
	pool = sites(reg, depot_rows, rng)
	gone = unavailability(reg, techs, day_list)
	reg.save()
	count = make_jobs(reg, co, techs, pool, day_list, gone, rng)
	_settings(co, holidays, depot_rows[0]["name"])
	reg.save()
	return {
		"days": [str(d) for d in day_list],
		"technicians": len(techs),
		"jobs": count,
		"depots": len(depot_rows),
	}


def make_jobs(reg, co, techs, pool, day_list, gone, rng):
	"""For each technician and day, add jobs of their trade until the day is full."""
	by_trade = {t: v["job_types"] for t, v in TEMPLATES.items()}
	total = 0
	for di, day in enumerate(day_list):
		busy = day_type(di) == "busy"
		for t in techs:
			share = gone.get((t["name"], day), 1.0)
			if share == 0:
				continue
			span = SHORT_DAY.get(t["index"], 510)
			factor = (
				(1.28 if t["index"] in HEAVY else 1.10 + rng.random() * 0.05)
				if busy
				else 0.92 + rng.random() * 0.05
			)
			target, minutes = span * 0.80 * factor * share, 0
			while minutes < target:
				title, base, _skills = rng.choice(by_trade[t["trade"]])
				minutes += _make_job(reg, co, t, pool, day, title, base, techs, rng)
				total += 1
		if di % 3 == 2:
			frappe.db.commit()
	return total


def _make_job(reg, co, tech, pool, day, title, base, techs, rng):
	site = rng.choice(pool[tech["depot"]])
	duration = max(30, base + rng.choice((-10, -5, 0, 0, 5, 10, 15)))
	priority = rng.choice(PRIORITY)
	values = {
		"doctype": "Service Job",
		"customer": site["customer"],
		"address": site["address"],
		"job_type": title,
		"company": co,
		"description": f"{title}: {rng.choice(us.ISSUES[title])}",
		"job_date": day,
		"depot": tech["depot"],
		"duration_min": duration,
		"priority": priority,
		"contact_phone": site["phone"],
	}
	if rng.random() < 0.22:  # a customer appointment window
		hour = rng.choice((8, 9, 10, 11, 13, 14))
		values.update({"window_from": f"{hour:02d}:00:00", "window_to": f"{hour + 3:02d}:30:00"})
	if priority in ("High", "Urgent") and rng.random() < 0.5:
		values["due_date"] = day
	if rng.random() < 0.08:
		values["preferred_technician"] = rng.choice(
			[x["name"] for x in techs if x["depot"] == tech["depot"] and x["trade"] == tech["trade"]]
		)
	doc = frappe.get_doc(values).insert(ignore_permissions=True)
	reg.add("Service Job", doc.name)
	return duration


def plan_all(plan_days=12, publish_days=5, limit=20):
	"""Plan every depot for the first `plan_days` days and publish the first `publish_days`. The rest stay open."""
	reg = json.loads(frappe.db.get_single_value("RouteWise Settings", "demo_registry") or "{}")
	day_list = sorted(
		set(frappe.get_all("Service Job", {"name": ["in", reg.get("Service Job", [""])]}, pluck="job_date"))
	)
	made = []
	for di, day in enumerate(day_list[:plan_days]):
		for depot in reg.get("Depot", []):
			plan = frappe.get_doc(
				{"doctype": "Route Plan", "plan_date": day, "depot": depot, "time_limit_sec": limit}
			).insert()
			frappe.db.commit()
			planning.plan_day(plan.name, "full")
			plan.reload()
			print(
				f"day {di + 1} {day} {depot}: {plan.status} {plan.jobs_planned}/{plan.jobs_total} {plan.road_source}",
				flush=True,
			)
			made.append((di, plan.name))
	for di, name in made:
		if di < publish_days and frappe.db.get_value("Route Plan", name, "status") == "Planned":
			frappe.get_doc("Route Plan", name).publish()
	frappe.db.commit()
	return {"plans": len(made), "published_days": publish_days}


def _settings(co, holidays, default_depot):
	frappe.db.set_single_value(
		"RouteWise Settings",
		{
			"company": co,
			"country_code": "US",
			"units": "mi",
			"time_format": "12 h",
			"default_holiday_list": holidays,
			"default_depot": default_depot,
			"default_job_type": "Maintenance visit",
			"setup_complete": 1,
			"demo_data_loaded": 1,
			"planning_style": "Balanced",
			"time_limit_sec": 20,
			"auto_plan": 0,
		},
	)


def _remove_small_demo():
	from routewise.setup import demo

	if frappe.db.get_single_value("RouteWise Settings", "demo_data_loaded"):
		demo.remove()
	for name in frappe.get_all("Route Plan", {"depot": "Demo Depot"}, pluck="name"):
		frappe.delete_doc("Route Plan", name, force=True, ignore_permissions=True)


ORDER = [
	"Route Plan",
	"Service Job",
	"Unavailability",
	"Technician",
	"Depot",
	"Address",
	"Customer",
	"Service Job Type",
	"Service Skill",
	"Vehicle Type",
	"Holiday List",
]


def remove():
	"""Delete everything this generator made, in a safe order."""
	frappe.set_user("Administrator")
	reg = json.loads(frappe.db.get_single_value("RouteWise Settings", "demo_registry") or "{}")
	for plan in frappe.get_all("Route Plan", {"depot": ["in", reg.get("Depot", [""])]}, pluck="name"):
		frappe.delete_doc("Route Plan", plan, force=True, ignore_permissions=True)
	for doctype in ORDER[1:]:
		for name in reg.get(doctype, []):
			if frappe.db.exists(doctype, name):
				frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
	frappe.db.set_single_value("RouteWise Settings", {"demo_registry": "", "demo_data_loaded": 0})
	frappe.db.commit()
	return "removed"
