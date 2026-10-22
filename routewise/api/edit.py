# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Endpoints for dispatcher edits. Thin: the rules live in routewise.planning.edit."""

import frappe

from routewise.planning import compare
from routewise.planning import edit as editor


def _announce(plan, result):
	"""Tell other open boards to reload."""
	if isinstance(result, dict) and result.get("ok"):
		data = {"plan": plan, "revision": result.get("revision"), "by": frappe.session.user}
		frappe.publish_realtime(
			"routewise_plan_updated", data, doctype="Route Plan", docname=plan, after_commit=True
		)
	return result


def _writable(plan):
	frappe.has_permission("Route Plan", "write", plan, throw=True)


@frappe.whitelist(methods=["POST"])
def move_jobs(
	plan: str, revision: int, jobs: list, to_technician: str, position: int = -1, force: bool = False
):
	_writable(plan)
	return _announce(
		plan, editor.move_jobs(plan, revision, _ids(jobs), to_technician, int(position), bool(force))
	)


@frappe.whitelist(methods=["POST"])
def remove_jobs(plan: str, revision: int, jobs: list):
	_writable(plan)
	return _announce(plan, editor.remove_jobs(plan, revision, _ids(jobs)))


@frappe.whitelist(methods=["POST"])
def set_locked(plan: str, revision: int, jobs: list, locked: bool = True):
	_writable(plan)
	return _announce(plan, editor.set_locked(plan, revision, _ids(jobs), bool(locked)))


@frappe.whitelist(methods=["GET"])
def best_position(plan: str, job: str, technician: str | None = None):
	"""Preview while dragging a job onto a route. Saves nothing."""
	frappe.has_permission("Route Plan", "read", plan, throw=True)
	return editor.best_position(plan, job, technician)


@frappe.whitelist(methods=["POST"])
def undo(plan: str, revision: int):
	_writable(plan)
	return _announce(plan, editor.undo(plan, revision))


@frappe.whitelist(methods=["POST"])
def redo(plan: str, revision: int):
	_writable(plan)
	return _announce(plan, editor.redo(plan, revision))


def _ids(jobs):
	"""Job names from the client. Only plain strings count: a dict here would act as a filter."""
	jobs = frappe.parse_json(jobs) if isinstance(jobs, str) else jobs
	if not isinstance(jobs, list):
		frappe.throw(frappe._("Jobs must be a list."))
	names = [j for j in jobs if isinstance(j, str)]
	return [n for n in names if frappe.db.exists("Service Job", n)]


@frappe.whitelist(methods=["POST"])
def apply_alternative(plan: str, index: int, revision: int):
	"""Use one of the plans from Compare plans. Undo works like any edit."""
	_writable(plan)
	return _announce(plan, compare.apply_candidate(plan, int(index), revision))
