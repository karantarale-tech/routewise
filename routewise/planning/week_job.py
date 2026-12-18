# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Plan several days in one solve (Plan week). Runs in a worker."""

import frappe
from frappe.utils import add_days

from routewise.planning import checks, jobs, shapes, week
from routewise.planning import solver as solver_mod
from routewise.planning.collect import STARTED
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
		job_id=_job_id(depot, start),
		deduplicate=True,
		enqueue_after_commit=True,
		depot=depot,
		start=str(start),
		days=days,
	)
	return getattr(job, "id", None)


def _job_id(depot, start):
	return f"rw_week::{depot}::{start}"


def plan_week(depot, start, days):
	claimed = _claim_days(depot, start, days)
	try:
		plans = _run(depot, start, days, claimed)
		_send(depot, start, status="Planned", plans=plans)
	except Exception as err:
		frappe.db.rollback()
		frappe.log_error(title=f"RouteWise week plan for {depot} failed")
		_send(depot, start, status="Failed", error=str(err)[:300])
	finally:
		_release_days(claimed, _job_id(depot, start))


def _claim_days(depot, start, days):
	"""Mark the saved plans of these days 'Planning', so nobody edits or publishes them during the run.

	Published days and days another run is planning are not claimed. Returns {plan name: revision}."""
	claimed = {}
	for i in range(days):
		name = frappe.db.get_value("Route Plan", {"plan_date": add_days(start, i), "depot": depot})
		if not name:
			continue
		jobs.recover_if_stuck(name)
		row = frappe.db.get_value("Route Plan", name, ["status", "revision"], as_dict=True, for_update=True)
		if row.status in ("Published", "Planning"):
			continue
		jobs.claim(name, _job_id(depot, start))
		claimed[name] = row.revision or 0
	frappe.db.commit()  # nosemgrep -- background job: saves progress before long work
	return claimed


def _release_days(claimed, job_id):
	"""A claimed day that was not saved goes back to the status it had."""
	for name in claimed:
		row = frappe.db.get_value("Route Plan", name, ["status", "planning_job"], as_dict=True)
		if row and row.status == "Planning" and row.planning_job == job_id:
			jobs.release(name, fallback=None)
	frappe.db.commit()  # nosemgrep -- background job: saves progress before long work


def _run(depot, start, days, claimed):
	s = factory.settings()
	dates = [add_days(start, i) for i in range(days)]
	_send(depot, start, phase="collect", pct=5)
	got = collect_week(depot, dates, s, claimed)
	if not got.problem:
		frappe.throw(frappe._("Nobody works on these days."))
	_send(depot, start, phase="roads", pct=20)
	road_source = fetch_matrices(got, s)
	_send(depot, start, phase="solve", pct=40)
	solution = _solve(got.problem, lambda info: _send(depot, start, phase="solve", pct=60, **info))
	parts = week.split(got.problem, solution, got.offsets)
	_send(depot, start, phase="save", pct=85)
	plans = _save_days(got, parts, depot, road_source, claimed, _job_id(depot, start))
	_release_jobs(parts, set(plans.values()))
	frappe.db.commit()  # nosemgrep -- background job: saves progress before long work
	_send(depot, start, phase="draw", pct=92)
	_draw(plans)
	return list(plans.values())


def _solve(problem, progress):
	plannable, early = checks.filter_jobs(problem)
	solution = solver_mod.solve(problem, plannable, progress)
	solution.not_planned = early + solution.not_planned
	return solution


def _save_days(got, parts, depot, road_source, claimed, job_id):
	"""One Route Plan per day, made when missing. Returns {offset: plan name}.

	A day that changed hands during the run (cancelled, planned again, published, opened) is skipped."""
	plans = {}
	for offset in got.offsets:
		plan = _plan_doc(got, offset, depot, claimed, job_id)
		if plan is None:
			continue
		day_problem, day_solution = parts[offset]
		save_solution(plan, got.day(offset, day_problem), day_solution, road_source, "Plan week")
		plans[offset] = plan.name
	return plans


def _plan_doc(got, offset, depot, claimed, job_id):
	name = got.plans[offset]
	if name:
		row = frappe.db.get_value(
			"Route Plan", name, ["status", "revision", "planning_job"], as_dict=True, for_update=True
		)
		mine = row and row.status == "Planning" and row.planning_job == job_id
		if not (mine and (row.revision or 0) == claimed.get(name)):
			return None
		return frappe.get_doc("Route Plan", name)
	doc = {"doctype": "Route Plan", "plan_date": got.dates[offset], "depot": depot}
	if frappe.db.exists("Route Plan", {"plan_date": doc["plan_date"], "depot": depot}):
		return None  # someone opened the day while the run worked
	return frappe.get_doc(doc).insert(ignore_permissions=True)


def _release_jobs(parts, names):
	"""A job that no route holds must not still point to one of these plans."""
	placed = {j for _, sol in parts.values() for r in sol.routes for j in r.job_ids}
	free = {"status": "Open", "technician": None, "route_plan": None, "planned_start": None}
	free["planned_end"] = None
	for _, sol in parts.values():
		for n in sol.not_planned:
			if n.job_id in placed:
				continue
			row = frappe.db.get_value("Service Job", n.job_id, ["route_plan", "status"], as_dict=True)
			if row.route_plan in names and row.status not in STARTED:
				frappe.db.set_value("Service Job", n.job_id, free, update_modified=False)


def _draw(plans):
	for name in plans.values():
		if not shapes.draw_routes(name):
			frappe.db.set_value("Route Plan", name, "road_source", "Partly estimated")
	frappe.db.commit()  # nosemgrep -- background job: saves progress before long work


def _send(depot, start, **data):
	# Only the person who started the week plan sees its progress
	frappe.publish_realtime(
		"routewise_week", {"depot": depot, "start": str(start), **data}, user=frappe.session.user
	)
