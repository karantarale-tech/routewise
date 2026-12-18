# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Write a Solution to the database: routes, stops, plan totals, job fields, undo snapshot."""

import json
from datetime import datetime, time, timedelta

import frappe
from frappe.utils import getdate

from routewise.planning.collect import STARTED
from routewise.planning.colors import color_for
from routewise.planning.units import hms, minutes

KEEP_SNAPSHOTS = 50  # per plan: undo goes back this many steps


def save_solution(
	plan, collected, solution, road_source, action="Plan", only=None, summary="", snapshot=True
):
	"""Save routes. `only` = technician ids to rewrite; other routes stay as they are."""
	problem = collected.problem
	published = _published_techs(plan.name)
	progress = _progress(plan.name)
	_delete_routes(plan.name, only)
	order = sorted(t.id for t in problem.techs)
	changed = {}
	for route in solution.routes:
		if route.job_ids and (only is None or route.tech_id in only):
			_route_doc(plan, collected, route, order.index(route.tech_id), published, progress)
			for stop in route.stops:
				if stop.kind == "job":
					changed[stop.job_id] = (route.tech_id, stop)
	_update_jobs(plan, changed, solution.not_planned + collected.early, published)
	_update_plan(plan, collected, solution, road_source)
	return create_snapshot(plan, action, summary) if snapshot else None


def create_snapshot(plan, action, summary=""):
	routes = {}
	for name in frappe.get_all("Technician Route", {"route_plan": plan.name}, pluck="name"):
		r = frappe.get_doc("Technician Route", name)
		routes[r.technician] = [[s.service_job, int(s.locked or 0)] for s in r.stops if s.stop_type == "Job"]
	reasons = [[r.service_job, r.reason, r.detail or ""] for r in plan.not_planned]
	snap = frappe.get_doc(
		{
			"doctype": "Route Plan Snapshot",
			"route_plan": plan.name,
			"revision": plan.revision,
			"action": action,
			"summary": summary or _summary(plan),
			"data": json.dumps({"routes": routes, "not_planned": reasons}),
		}
	)
	snap.insert(ignore_permissions=True)
	_move_cursor(plan, snap)
	_prune_snapshots(plan.name)
	return snap


def _prune_snapshots(plan_name):
	"""Keep the newest snapshots only. Each holds every route, so an old busy plan would grow without end."""
	old = frappe.get_all(
		"Route Plan Snapshot",
		{"route_plan": plan_name},
		pluck="name",
		order_by="creation desc",
		limit_start=KEEP_SNAPSHOTS,
		limit_page_length=1000,
	)
	for name in old:
		frappe.delete_doc("Route Plan Snapshot", name, force=True, ignore_permissions=True)


def _route_doc(plan, collected, route, index, published, progress):
	problem = collected.problem
	tech = frappe.get_cached_doc("Technician", route.tech_id)
	doc = frappe.new_doc("Technician Route")
	doc.update(
		{
			"route_plan": plan.name,
			"plan_date": plan.plan_date,
			"technician": tech.name,
			"user": tech.user,
			"color": color_for(index, tech.color),
			"profile": problem.tech(route.tech_id).profile,
			"start_time": hms(route.stops[0].start),
			"end_time": hms(route.stops[-1].arrive),
			"shift_end": hms(problem.tech(route.tech_id).shift_end),
			"job_count": len(route.job_ids),
			"drive_min": minutes(route.drive),
			"drive_km": round(route.metres / 1000, 1),
			"work_min": minutes(route.work),
			"overtime_min": minutes(route.overtime),
			"status": "Published" if route.tech_id in published else "Planned",
			"changed_after_publish": 1 if route.tech_id in published else 0,
		}
	)
	for i, stop in enumerate(route.stops):
		doc.append("stops", {**_stop_row(i, stop, collected.points), **progress.get(stop.job_id, {})})
	return doc.insert(ignore_permissions=True)


def _stop_row(i, stop, points):
	lat, lng = points[stop.loc] if stop.loc >= 0 else (None, None)
	return {
		"seq": i + 1,
		"stop_type": stop.kind.title(),
		"service_job": stop.job_id or None,
		"latitude": lat,
		"longitude": lng,
		"arrive": hms(stop.arrive),
		"start": hms(stop.start),
		"finish": hms(stop.finish),
		"wait_min": minutes(stop.wait),
		"leg_drive_min": minutes(stop.drive),
		"leg_km": round(stop.metres / 1000, 1),
		"locked": 1 if stop.locked else 0,
		"warnings": ", ".join(stop.warnings),
	}


PROGRESS_FIELDS = ("done_status", "actual_arrive", "actual_finish", "late_min", "note")


def _progress(plan_name):
	"""What technicians already recorded on each stop, by job. Rewriting a route must not lose it."""
	routes = frappe.get_all("Technician Route", {"route_plan": plan_name}, pluck="name")
	rows = frappe.get_all(
		"Technician Route Stop",
		{"parenttype": "Technician Route", "service_job": ["is", "set"], "parent": ["in", routes or [""]]},
		["service_job", *PROGRESS_FIELDS],
	)
	return {r.service_job: {f: r[f] for f in PROGRESS_FIELDS if r[f]} for r in rows}


def _published_techs(plan_name):
	return set(
		frappe.get_all(
			"Technician Route", {"route_plan": plan_name, "status": "Published"}, pluck="technician"
		)
	)


def _delete_routes(plan_name, only=None):
	filters = {"route_plan": plan_name}
	if only is not None:
		filters["technician"] = ["in", list(only) or [""]]
	for name in frappe.get_all("Technician Route", filters, pluck="name"):
		frappe.delete_doc("Technician Route", name, force=True, ignore_permissions=True)


def _update_jobs(plan, planned, not_planned, published):
	"""Write the plan to the jobs. A started or finished job keeps its status and technician: the work happened."""
	day = datetime.combine(getdate(plan.plan_date), time())
	ids = list(planned) + [n.job_id for n in not_planned]
	started = set(
		frappe.get_all(
			"Service Job", {"name": ["in", ids or [""]], "status": ["in", list(STARTED)]}, pluck="name"
		)
	)
	for job_id, (tech_id, stop) in planned.items():
		values = {
			"route_plan": plan.name,
			"planned_start": day + _td(stop.start),
			"planned_end": day + _td(stop.finish),
		}
		if job_id not in started:
			values["technician"] = tech_id
			values["status"] = "Scheduled" if tech_id in published else "Planned"
		frappe.db.set_value("Service Job", job_id, values, update_modified=False)
	for n in not_planned:
		if n.job_id in started:
			continue
		if frappe.db.get_value("Service Job", n.job_id, "route_plan") == plan.name:
			values = {
				"status": "Open",
				"technician": None,
				"route_plan": None,
				"planned_start": None,
				"planned_end": None,
			}
			frappe.db.set_value("Service Job", n.job_id, values, update_modified=False)


def _update_plan(plan, collected, solution, road_source):
	routes = [r for r in solution.routes if r.job_ids]
	planned = {j for r in routes for j in r.job_ids}
	plan.set("not_planned", [])
	for n in solution.not_planned + collected.early:
		plan.append(
			"not_planned",
			{
				"service_job": n.job_id,
				"reason": n.reason,
				"detail": n.detail,
				"hint_technician": n.hint_tech or None,
				"hint_position": n.hint_position,
				"hint_extra_min": minutes(n.hint_extra),
			},
		)
	for row in plan.technicians:
		row.note = collected.notes.get(row.technician, row.note)
	total = len(collected.problem.jobs) + len(collected.early)
	hours = sum(t.shift_end - t.shift_start for t in collected.problem.techs) or 1
	plan.update(
		{
			"status": "Published" if plan.status == "Published" else "Planned",
			"revision": (plan.revision or 0) + 1,
			"road_source": road_source,
			"last_error": "",
			"jobs_total": total,
			"jobs_planned": len(planned),
			"jobs_not_planned": total - len(planned),
			"drive_min": minutes(sum(r.drive for r in routes)),
			"drive_km": round(sum(r.metres for r in routes) / 1000, 1),
			"overtime_min": minutes(sum(r.overtime for r in routes)),
			"utilization_pct": round(100 * sum(r.work + r.drive for r in routes) / hours, 1),
		}
	)
	plan.save(ignore_permissions=True)


def _summary(plan):
	return f"{plan.jobs_planned}/{plan.jobs_total} planned, {plan.drive_min} min driving"


def _td(seconds):
	return timedelta(seconds=seconds)


def _move_cursor(plan, snap):
	"""A new edit drops any 'redo' snapshots after the cursor, then becomes the cursor."""
	if plan.snapshot_cursor and frappe.db.exists("Route Plan Snapshot", plan.snapshot_cursor):
		created = frappe.db.get_value("Route Plan Snapshot", plan.snapshot_cursor, "creation")
		stale = frappe.get_all(
			"Route Plan Snapshot",
			{"route_plan": plan.name, "creation": [">", created], "name": ["!=", snap.name]},
			pluck="name",
		)
		for name in stale:
			frappe.delete_doc("Route Plan Snapshot", name, force=True, ignore_permissions=True)
	frappe.db.set_value("Route Plan", plan.name, "snapshot_cursor", snap.name, update_modified=False)
	plan.snapshot_cursor = snap.name
