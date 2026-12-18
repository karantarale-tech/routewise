# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Background jobs: plan a day, re-plan, fill gaps, and the nightly auto-plan."""

import frappe
from frappe.utils import now_datetime, time_diff_in_seconds
from frappe.utils.background_jobs import is_job_enqueued

from routewise.planning import checks, insert, shapes
from routewise.planning import solver as solver_mod
from routewise.planning.collect import collect
from routewise.planning.model import NotPlanned, Solution
from routewise.planning.save import save_solution
from routewise.planning.session import fetch_matrices
from routewise.planning.timing import time_route
from routewise.roads import factory

MODES = ("full", "replan", "fill")
PLAN_TIMEOUT = 1800
# A plan run is queued only after the request commits, so a new claim has no job for a moment.
GRACE_SEC = 120
# Longer than any run (Plan week has 3600 s). A run that old was killed, even if the queue still lists it.
STALE_SEC = 3600 + GRACE_SEC
KEEP_STATUS = ("Planned", "Published")


def enqueue_plan(plan_name, mode="full", auto_publish=False):
	"""Queue a plan run. One run per plan at a time. `auto_publish` publishes the plan when the run succeeds."""
	job_id = f"rw_plan::{plan_name}"
	claim(plan_name, job_id)
	frappe.cache.delete_value(f"rw:cancel:{plan_name}")
	job = frappe.enqueue(
		"routewise.planning.jobs.plan_day",
		queue="long",
		timeout=PLAN_TIMEOUT,
		job_id=job_id,
		deduplicate=True,
		enqueue_after_commit=True,
		plan_name=plan_name,
		mode=mode,
		auto_publish=auto_publish,
	)
	return getattr(job, "id", None)


def cancel_plan(plan_name):
	"""Ask the run to stop. When no run is alive, the plan leaves 'Planning' now."""
	frappe.cache.set_value(f"rw:cancel:{plan_name}", 1, expires_in_sec=600)
	if frappe.db.get_value("Route Plan", plan_name, "status") == "Planning" and not _job_alive(plan_name):
		release(plan_name, "Planning was cancelled.")


def claim(plan_name, job_id):
	"""Mark the plan as being calculated. Keep the status to go back to if the run stops."""
	before = frappe.db.get_value("Route Plan", plan_name, "status")
	values = {
		"status": "Planning",
		"status_before_planning": before if before != "Planning" else "Failed",
		"planning_started_on": now_datetime(),
		"planning_job": job_id,
	}
	frappe.db.set_value("Route Plan", plan_name, values, update_modified=False)


def release(plan_name, error="", fallback="Failed"):
	"""End a run that did not finish. A planned or published plan goes back to that status; others get `fallback`."""
	before = frappe.db.get_value("Route Plan", plan_name, "status_before_planning")
	status = before if before in KEEP_STATUS else fallback or before or "Draft"
	values = {"status": status, "status_before_planning": ""}
	if error:
		values["last_error"] = str(error)[:500]
	frappe.db.set_value("Route Plan", plan_name, values)


def recover_if_stuck(plan_name):
	"""Free a plan that says 'Planning' while no run works on it (worker killed or restarted). Returns True if freed."""
	if not is_stuck(plan_name):
		return False
	release(plan_name, "The planning run stopped before it finished. Please plan again.")
	return True


def recover_stuck_plans():
	"""Free every stuck plan. Runs from the scheduler with the auto-plan."""
	for name in frappe.get_all("Route Plan", {"status": "Planning"}, pluck="name"):
		recover_if_stuck(name)


def is_stuck(plan_name):
	row = frappe.db.get_value("Route Plan", plan_name, ["status", "planning_started_on"], as_dict=True)
	if not row or row.status != "Planning":
		return False
	if not row.planning_started_on:
		return True  # claimed before this field existed
	age = time_diff_in_seconds(now_datetime(), row.planning_started_on)
	if age < GRACE_SEC:
		return False
	return age > STALE_SEC or not _job_alive(plan_name)


def _job_alive(plan_name):
	job_id = frappe.db.get_value("Route Plan", plan_name, "planning_job") or f"rw_plan::{plan_name}"
	return is_job_enqueued(job_id)


def plan_day(plan_name, mode="full", auto_publish=False):
	"""Collect, check, fetch roads, solve, save and draw. Runs in a worker."""
	try:
		run(plan_name, mode, Progress(plan_name))
	except Exception as err:
		frappe.db.rollback()
		frappe.log_error(title=f"RouteWise plan {plan_name} failed")
		release(plan_name, err)
		frappe.db.commit()
		Progress(plan_name).done("Failed")
		return
	if auto_publish:
		_publish(plan_name)


def _publish(plan_name):
	"""Publish after an automatic plan. A failure is logged and leaves the plan planned."""
	try:
		frappe.get_doc("Route Plan", plan_name).publish()
		frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		frappe.log_error(title=f"RouteWise auto-publish of {plan_name} failed")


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
	# If the run stops from here on, the plan goes back to the saved status, not to Failed.
	final = {"status": plan.status, "status_before_planning": ""}
	frappe.db.set_value(
		"Route Plan",
		plan_name,
		{"status": "Planning", "status_before_planning": plan.status},
		update_modified=False,
	)
	frappe.db.commit()  # nosemgrep -- background job: saves progress before long work
	progress.step("draw", 92)
	if not _draw(plan_name):
		final["road_source"] = "Partly estimated"
	frappe.db.set_value("Route Plan", plan_name, final)
	frappe.db.commit()  # nosemgrep -- background job: saves progress before long work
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


def _draw(plan_name):
	"""Draw the road lines. The plan is already saved, so a failure here only means estimated lines."""
	try:
		return shapes.draw_routes(plan_name)
	except Exception:
		frappe.db.rollback()
		frappe.log_error(title=f"RouteWise road lines for {plan_name} failed")
		return False


def redraw_roads(plan_name):
	"""Draw the road shapes again, without planning. Used after the road service was down or over its limit."""
	try:
		source = factory.lines_source(shapes.draw_routes(plan_name))
	except Exception as err:
		frappe.db.rollback()
		frappe.log_error(title=f"RouteWise road lines for {plan_name} failed")
		frappe.db.set_value("Route Plan", plan_name, "last_error", f"Could not draw the roads: {err}"[:500])
		frappe.db.commit()
		Progress(plan_name).done("Failed")
		return
	frappe.db.set_value("Route Plan", plan_name, "road_source", source)
	frappe.db.commit()  # nosemgrep -- background job: saves progress before long work
	Progress(plan_name).done("Planned")
