# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Compare plans: solve the day in every planning style, keep the results in the cache, apply one."""

from dataclasses import asdict

import frappe

from routewise.planning import alternatives
from routewise.planning.edit import EditError, apply_orders
from routewise.planning.session import PlanState

KEEP_SEC = 3600


def enqueue_compare(plan_name):
	"""Queue a comparison. One run per plan at a time. The plan itself is not touched."""
	job = frappe.enqueue(
		"routewise.planning.compare.compare_job",
		queue="long",
		timeout=1800,
		job_id=f"rw_compare::{plan_name}",
		deduplicate=True,
		enqueue_after_commit=True,
		plan_name=plan_name,
	)
	return getattr(job, "id", None)


def compare_job(plan_name):
	"""Runs in a worker."""
	try:
		summary = _solve_and_store(plan_name)
		_announce(plan_name, summary=summary)
	except Exception as err:
		frappe.log_error(title=f"RouteWise compare {plan_name} failed")
		_announce(plan_name, error=str(err)[:300])


def get_summary(plan_name):
	"""The last comparison for this plan, or None when it expired."""
	return frappe.cache.get_value(_key(plan_name, "list"))


def apply_candidate(plan_name, index, revision):
	data = frappe.cache.get_value(_key(plan_name, index))
	if not data:
		raise EditError("These plans have expired. Compare again.")
	if int(revision) != data["revision"]:
		raise EditError("The plan was changed by someone else. Compare again.")
	styles = " / ".join(data["styles"])
	return apply_orders(plan_name, revision, data["order"], data["not_planned"], f"Applied: {styles}")


def _solve_and_store(plan_name):
	state = PlanState(plan_name)
	state.problem.initial_routes = {}
	_announce(plan_name, phase="solve")
	found = alternatives.compare(state.problem, state.plannable, state.early)
	plan = state.plan
	rows = []
	for i, c in enumerate(found):
		stored = {
			"revision": plan.revision,
			"styles": c.styles,
			"order": c.order,
			"not_planned": [asdict(n) for n in c.solution.not_planned],
		}
		frappe.cache.set_value(_key(plan_name, i), stored, expires_in_sec=KEEP_SEC)
		rows.append({"index": i, "styles": c.styles, "kpis": c.kpis})
	summary = {"revision": plan.revision, "current": _current(plan), "candidates": rows}
	frappe.cache.set_value(_key(plan_name, "list"), summary, expires_in_sec=KEEP_SEC)
	return summary


def _current(plan):
	return {
		"planned": plan.jobs_planned or 0,
		"not_planned": plan.jobs_not_planned or 0,
		"drive_min": plan.drive_min or 0,
		"overtime_min": plan.overtime_min or 0,
	}


def _announce(plan_name, **data):
	frappe.publish_realtime(
		"routewise_alternatives", {"plan": plan_name, **data}, doctype="Route Plan", docname=plan_name
	)


def _key(plan_name, part):
	return f"rw:alt:{plan_name}:{part}"
