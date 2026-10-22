# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Plan several days in one solve (Plan week). Runs in a worker."""

import frappe
from frappe.utils import add_days

from routewise.planning import checks, shapes, week
from routewise.planning import solver as solver_mod
from routewise.planning.collect_week import collect_week
from routewise.planning.save import save_solution
from routewise.planning.session import fetch_matrices
from routewise.roads import factory

MAX_DAYS = 7


def enqueue_week(depot, start, days):
	"""Queue one solve for `days` days from `start`. One run per depot and start day at a time."""
	days = max(2, min(int(days), MAX_DAYS))
	job = frappe.enqueue(
		"routewise.planning.week_job.plan_week",
		queue="long",
		timeout=3600,
		job_id=f"rw_week::{depot}::{start}",
		deduplicate=True,
		enqueue_after_commit=True,
		depot=depot,
		start=str(start),
		days=days,
	)
	return getattr(job, "id", None)


def plan_week(depot, start, days):
	frappe.flags.in_routewise_plan = True
	try:
		plans = _run(depot, start, days)
		_send(depot, start, status="Planned", plans=plans)
	except Exception as err:
		frappe.db.rollback()
		frappe.log_error(title=f"RouteWise week plan for {depot} failed")
		_send(depot, start, status="Failed", error=str(err)[:300])


def _run(depot, start, days):
	s = factory.settings()
	dates = [add_days(start, i) for i in range(days)]
	_send(depot, start, phase="collect", pct=5)
	got = collect_week(depot, dates, s)
	if not got.problem:
		frappe.throw(frappe._("Nobody works on these days."))
	_send(depot, start, phase="roads", pct=20)
	road_source = fetch_matrices(got, s)
	_send(depot, start, phase="solve", pct=40)
	solution = _solve(got.problem, lambda info: _send(depot, start, phase="solve", pct=60, **info))
	parts = week.split(got.problem, solution, got.offsets)
	_send(depot, start, phase="save", pct=85)
	plans = _save_days(got, parts, depot, road_source)
	_release_jobs(parts, set(plans.values()))
	frappe.db.commit()
	_send(depot, start, phase="draw", pct=92)
	_draw(plans)
	return list(plans.values())


def _solve(problem, progress):
	plannable, early = checks.filter_jobs(problem)
	solution = solver_mod.solve(problem, plannable, progress)
	solution.not_planned = early + solution.not_planned
	return solution


def _save_days(got, parts, depot, road_source):
	"""One Route Plan per day, made when missing. Returns {offset: plan name}."""
	plans = {}
	for offset in got.offsets:
		plan = _plan_doc(got, offset, depot)
		day_problem, day_solution = parts[offset]
		save_solution(plan, got.day(offset, day_problem), day_solution, road_source, "Plan week")
		plans[offset] = plan.name
	return plans


def _plan_doc(got, offset, depot):
	if got.plans[offset]:
		return frappe.get_doc("Route Plan", got.plans[offset])
	doc = {"doctype": "Route Plan", "plan_date": got.dates[offset], "depot": depot}
	return frappe.get_doc(doc).insert(ignore_permissions=True)


def _release_jobs(parts, names):
	"""A job that no route holds must not still point to one of these plans."""
	placed = {j for _, sol in parts.values() for r in sol.routes for j in r.job_ids}
	free = {"status": "Open", "technician": None, "route_plan": None, "planned_start": None}
	free["planned_end"] = None
	for _, sol in parts.values():
		for n in sol.not_planned:
			if n.job_id not in placed and frappe.db.get_value("Service Job", n.job_id, "route_plan") in names:
				frappe.db.set_value("Service Job", n.job_id, free, update_modified=False)


def _draw(plans):
	for name in plans.values():
		if not shapes.draw_routes(name):
			frappe.db.set_value("Route Plan", name, "road_source", "Partly estimated")
	frappe.db.commit()


def _send(depot, start, **data):
	frappe.publish_realtime("routewise_week", {"depot": depot, "start": str(start), **data})
