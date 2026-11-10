# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Background jobs: plan a day, re-plan, fill gaps, and the nightly auto-plan."""

import frappe

from routewise.planning import checks, insert, shapes
from routewise.planning import solver as solver_mod
from routewise.planning.collect import collect
from routewise.planning.model import NotPlanned, Solution
from routewise.planning.save import save_solution
from routewise.planning.session import fetch_matrices
from routewise.planning.timing import time_route
from routewise.roads import factory

MODES = ("full", "replan", "fill")


def enqueue_plan(plan_name, mode="full"):
	"""Queue a plan run. One run per plan at a time."""
	frappe.db.set_value("Route Plan", plan_name, "status", "Planning", update_modified=False)
	frappe.cache.delete_value(f"rw:cancel:{plan_name}")
	job = frappe.enqueue(
		"routewise.planning.jobs.plan_day",
		queue="long",
		timeout=1800,
		job_id=f"rw_plan::{plan_name}",
		deduplicate=True,
		enqueue_after_commit=True,
		plan_name=plan_name,
		mode=mode,
	)
	return getattr(job, "id", None)


def cancel_plan(plan_name):
	frappe.cache.set_value(f"rw:cancel:{plan_name}", 1, expires_in_sec=600)


def plan_day(plan_name, mode="full"):
	"""Collect, check, fetch roads, solve, save and draw. Runs in a worker."""
	frappe.flags.in_routewise_plan = True
	try:
		with_progress = Progress(plan_name)
		run(plan_name, mode, with_progress)
	except Exception as err:
		frappe.db.rollback()
		frappe.log_error(title=f"RouteWise plan {plan_name} failed")
		frappe.db.set_value("Route Plan", plan_name, {"status": "Failed", "last_error": str(err)[:500]})
		frappe.db.commit()
		Progress(plan_name).done("Failed")


def run(plan_name, mode, progress):
	plan = frappe.get_doc("Route Plan", plan_name)
	s = factory.settings()
	progress.step("collect", 5)
	got = collect(plan, s)
	progress.step("roads", 20)
	road_source = fetch_matrices(got, s)
	progress.step("solve", 40)
	solution = solve_mode(mode, got.problem, progress, plan_name)
	progress.step("save", 85)
	action = {"full": "Plan", "replan": "Re-plan", "fill": "Fill gaps"}[mode]
	before = (plan.drive_min or 0, plan.jobs_planned or 0)
	save_solution(plan, got, solution, road_source, action)
	# The routes are saved, but the run still writes the road lines. Until then nobody may edit or publish.
	final = {"status": plan.status}
	frappe.db.set_value("Route Plan", plan_name, "status", "Planning", update_modified=False)
	frappe.db.commit()
	progress.step("draw", 92)
	if not shapes.draw_routes(plan_name):
		final["road_source"] = "Partly estimated"
	frappe.db.set_value("Route Plan", plan_name, final)
	frappe.db.commit()
	progress.done("Planned", {"before": before})


def solve_mode(mode, problem, progress, plan_name):
	plannable, early = checks.filter_jobs(problem)
	if mode == "fill":
		return _fill(problem, plannable, early)
	if mode == "full":
		problem.initial_routes = {}

	def cancelled():
		return bool(frappe.cache.get_value(f"rw:cancel:{plan_name}"))

	solution = solver_mod.solve(problem, plannable, progress.solver, cancelled)
	solution.not_planned = early + solution.not_planned
	return solution


def _fill(problem, plannable, early):
	locked = {j.id for j in problem.jobs if j.locked_to}
	current = [time_route(problem, t, problem.initial_routes.get(t.id, []), locked) for t in problem.techs]
	placed = {j for r in current for j in r.job_ids}
	left = [NotPlanned(j.id, "DOES_NOT_FIT") for j in plannable if j.id not in placed]
	filled = insert.fill_gaps(problem, Solution(current, left))
	filled.not_planned = early + filled.not_planned
	return filled


class Progress:
	"""Realtime events for the board. Throttling happens in the solver callback."""

	def __init__(self, plan_name):
		self.plan = plan_name

	def step(self, phase, pct):
		self._send("routewise_progress", {"plan": self.plan, "phase": phase, "pct": pct})

	def solver(self, info):
		self._send("routewise_progress", {"plan": self.plan, "phase": "solve", "pct": 60, **info})

	def done(self, status, extra=None):
		self._send("routewise_done", {"plan": self.plan, "status": status, **(extra or {})})

	def _send(self, event, data):
		frappe.publish_realtime(event, data, doctype="Route Plan", docname=self.plan)


def redraw_roads(plan_name):
	"""Draw the road shapes again, without planning. Used after the road service was down or over its limit."""
	frappe.db.set_value(
		"Route Plan",
		plan_name,
		"road_source",
		factory.lines_source(shapes.draw_routes(plan_name)),
	)
	frappe.db.commit()
	Progress(plan_name).done("Planned")
