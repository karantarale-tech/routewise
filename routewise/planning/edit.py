# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Dispatcher edits: move, remove, lock, undo, redo. One path for map, list and timeline drags.

Flow for every edit: re-time the affected routes, check the rules, save, lock, snapshot,
then (in the caller) draw the changed legs.
"""

import json

import frappe

from routewise.permissions import is_manager
from routewise.planning import shapes
from routewise.planning.collect import STARTED
from routewise.planning.insert import Inserter
from routewise.planning.model import NotPlanned, Solution
from routewise.planning.rules import BLOCKING, check_route
from routewise.planning.save import save_solution
from routewise.planning.session import PlanState
from routewise.planning.timing import time_route


class EditError(frappe.ValidationError):
	pass


def move_jobs(plan_name, revision, jobs, to_technician, position=-1, force=False):
	"""Move jobs to a technician. position -1 = best place. Returns the edit result."""
	state = _open(plan_name, revision)
	editor = Editor(state)
	for job_id in jobs:
		editor.remove(job_id)
	for job_id in jobs:
		editor.place(job_id, to_technician, position)
	return editor.commit(
		f"Moved {len(jobs)} job(s) to {to_technician}", force, locked=jobs, target=to_technician
	)


def remove_jobs(plan_name, revision, jobs):
	state = _open(plan_name, revision)
	editor = Editor(state)
	for job_id in jobs:
		editor.remove(job_id, to_not_planned=True)
	return editor.commit(f"Removed {len(jobs)} job(s)", force=True, unlock=jobs)


def set_locked(plan_name, revision, jobs, locked):
	"""Lock jobs where they are, or unlock them. The stops and the undo snapshot show the change."""
	state = _open(plan_name, revision)
	editor = Editor(state)
	if not locked:
		return editor.commit("Unlocked", True, unlock=jobs)
	holder = {job: tech for tech, order in state.orders.items() for job in order}
	for job_id in jobs:
		editor.job(job_id).locked_to = holder.get(job_id, "")
	return editor.commit("Locked", True, locked=jobs)


def apply_orders(plan_name, revision, orders, not_planned, summary):
	"""Replace the routes with a stored plan (Compare plans). Same rules, undo and locks as any edit."""
	state = _open(plan_name, revision)
	editor = Editor(state)
	for tech in state.problem.techs:
		state.orders[tech.id] = state.known(orders.get(tech.id, []))
	editor.removed = [NotPlanned(**n) for n in not_planned]
	return editor.commit(summary, force=False)


def best_position(plan_name, job_id, technician=None):
	"""Preview for a drag: where would this job fit best? No changes are saved."""
	state = PlanState(plan_name)
	for order in state.orders.values():
		if job_id in order:
			order.remove(job_id)
	inserter = Inserter(
		state.problem, [time_route(state.problem, t, state.orders[t.id]) for t in state.problem.techs]
	)
	job = Editor(state).job(job_id)
	ins, blocked = inserter.best(job, [technician] if technician else None)
	if not ins:
		return {"ok": False, "blocked": blocked}
	return {
		"ok": True,
		"technician": ins.tech_id,
		"position": ins.position,
		"extra_min": round(ins.extra_drive / 60),
	}


def undo(plan_name, revision):
	return _step(plan_name, revision, -1)


def redo(plan_name, revision):
	return _step(plan_name, revision, +1)


class Editor:
	def __init__(self, state):
		self.state = state
		self.p = state.problem
		self.removed = []
		self.before = {t: list(o) for t, o in state.orders.items()}

	def job(self, job_id):
		"""The job in the Problem. A cancelled or finished-elsewhere job is not there and cannot be edited."""
		if job_id not in {j.id for j in self.p.jobs}:
			raise EditError(f"Job {job_id} can no longer be planned. Reload the plan.")
		return self.p.job(job_id)

	def remove(self, job_id, to_not_planned=False):
		for order in self.state.orders.values():
			if job_id in order:
				order.remove(job_id)
		if to_not_planned:
			self.removed.append(NotPlanned(job_id, "UNASSIGNED", "Removed by dispatcher"))

	def place(self, job_id, tech_id, position):
		job = self.job(job_id)
		job.allowed = None  # the rules check skills, hours and windows on commit
		order = self.state.orders[tech_id]
		if position < 0:
			routes = [time_route(self.p, t, self.state.orders[t.id]) for t in self.p.techs]
			ins, _ = Inserter(self.p, routes).best(job, [tech_id])
			position = ins.position if ins else len(order)
		order.insert(min(position, len(order)), job_id)

	def commit(self, summary, force, locked=(), target=None, unlock=()):
		"""`target` = the technician the `locked` jobs are locked to. None = each keeps its own (set by the caller)."""
		for job_id in locked:
			if target:
				self.job(job_id).locked_to = target
		for job_id in unlock:
			if job_id in {j.id for j in self.p.jobs}:
				self.p.job(job_id).locked_to = ""
		started = started_and_moved(self.before, self.state.orders)
		if started:
			return {"ok": False, "blocked": started}
		stored = {j.id: j.locked_to for j in self.p.jobs}
		routes = self._time_all(stored, unlock)
		blocked = self._blocked(routes, locked)
		if blocked and not (force and is_manager()):
			return {"ok": False, "blocked": blocked}
		if blocked:
			self._log_override(blocked)
		self._save_locks(locked, unlock, target)
		return self._save(routes, summary, self._touched(routes, locked, unlock))

	def _time_all(self, locked_to, unlock=()):
		# The database still holds the old lock flags here: they are written after the rules pass.
		locked = ({j for j, t in locked_to.items() if t} | set(self._db_locked())) - set(unlock)
		return [time_route(self.p, t, self.state.orders[t.id], locked) for t in self.p.techs]

	def _db_locked(self):
		return frappe.get_all("Service Job", {"route_plan": self.state.plan.name, "locked": 1}, pluck="name")

	def _blocked(self, routes, jobs):
		out = []
		for route in routes:
			for v in check_route(self.p, route):
				if v.severity == BLOCKING:
					out.append(
						{"code": v.code, "job": v.job_id, "technician": route.tech_id, "detail": v.detail}
					)
		return out

	def _save_locks(self, locked, unlock, target):
		for job_id in locked:
			frappe.db.set_value("Service Job", job_id, "locked", 1, update_modified=False)
		for job_id in unlock:
			frappe.db.set_value("Service Job", job_id, "locked", 0, update_modified=False)

	def _touched(self, routes, locked, unlock):
		"""Technicians whose route changed, or that hold a job whose lock changed."""
		touched = {t for t, order in self.state.orders.items() if order != self.before[t]}
		flipped = set(locked) | set(unlock)
		return touched | {t for t, order in self.state.orders.items() if flipped & set(order)}

	def _save(self, routes, summary, touched):
		state = self.state
		moved = {j.job_id for j in self.removed}
		placed = {j for o in state.orders.values() for j in o}
		keep = [n for n in state.known_not_planned(exclude=placed)]
		dropped = self.removed + [n for n in keep if n.job_id not in moved]
		solution = Solution(routes, dropped)
		before = (state.plan.drive_min or 0, state.plan.overtime_min or 0)
		changed = touched
		plan = state.plan
		save_solution(plan, state.got, solution, state.road_source, "Edit", only=changed, summary=summary)
		shapes.draw_routes(plan.name, only=changed)
		plan.reload()
		after = (plan.drive_min, plan.overtime_min)
		return {
			"ok": True,
			"revision": plan.revision,
			"delta_drive_min": after[0] - before[0],
			"changed": sorted(changed),
		}

	def _log_override(self, blocked):
		codes = ", ".join(sorted({b["code"] for b in blocked}))
		self.state.plan.add_comment("Comment", f"Dispatcher override of: {codes}")


def started_and_moved(before, after):
	"""Jobs a technician already started or finished that an edit would take away from that technician.

	No role can force this: the work happened, and the record must stay with the person who did it."""
	home = {job: tech for tech, order in before.items() for job in order}
	now = {job: tech for tech, order in after.items() for job in order}
	started = frappe.get_all(
		"Service Job", {"name": ["in", list(home) or [""]], "status": ["in", list(STARTED)]}, pluck="name"
	)
	return [
		{"code": "ALREADY_STARTED", "job": job, "technician": home[job], "detail": ""}
		for job in started
		if now.get(job) != home[job]
	]


def _open(plan_name, revision):
	# Lock the plan row: two dispatchers editing at once are handled one after the other.
	current = frappe.db.get_value(
		"Route Plan", plan_name, ["revision", "status"], as_dict=True, for_update=True
	)
	if current.status == "Planning":
		raise EditError("The plan is being calculated. Please wait.")
	if revision is not None and int(revision) != current.revision:
		raise EditError("The plan was changed by someone else. Reload and try again.")
	return PlanState(plan_name)


def _step(plan_name, revision, direction):
	state = _open(plan_name, revision)
	plan = state.plan
	snaps = frappe.get_all(
		"Route Plan Snapshot", {"route_plan": plan_name}, ["name", "creation"], order_by="creation asc"
	)
	names = [s.name for s in snaps]
	if plan.snapshot_cursor not in names:
		return {"ok": False, "blocked": [{"code": "NOTHING_TO_UNDO"}]}
	target = names.index(plan.snapshot_cursor) + direction
	if not 0 <= target < len(names):
		return {"ok": False, "blocked": [{"code": "NOTHING_TO_UNDO" if direction < 0 else "NOTHING_TO_REDO"}]}
	return _restore(state, names[target])


def _restore(state, snap_name):
	raw = json.loads(frappe.db.get_value("Route Plan Snapshot", snap_name, "data"))
	data = raw.get("routes", raw)  # older snapshots hold only the routes
	reasons = {j: (r, d) for j, r, d in raw.get("not_planned", [])}
	locked = {j for rows in data.values() for j, lk in rows if lk}
	before = {t: list(order) for t, order in state.orders.items()}
	for t in state.problem.techs:
		state.orders[t.id] = state.known(j for j, _ in data.get(t.id, []))
	started = started_and_moved(before, state.orders)
	if started:
		return {"ok": False, "blocked": started}
	for job in state.problem.jobs:
		job.locked_to = next((t for t, rows in data.items() if [job.id, 1] in rows), "")
	placed = {j for o in state.orders.values() for j in o}
	routes = [time_route(state.problem, t, state.orders[t.id], locked) for t in state.problem.techs]
	for job in state.problem.jobs:
		frappe.db.set_value(
			"Service Job", job.id, "locked", 1 if job.id in locked else 0, update_modified=False
		)
	left = [
		NotPlanned(j.id, *reasons.get(j.id, ("UNASSIGNED", "Not on any route")))
		for j in state.problem.jobs
		if j.id not in placed
	]
	plan = state.plan
	save_solution(plan, state.got, Solution(routes, left), state.road_source, "Undo", snapshot=False)
	shapes.draw_routes(plan.name)
	frappe.db.set_value("Route Plan", plan.name, "snapshot_cursor", snap_name, update_modified=False)
	plan.reload()
	return {"ok": True, "revision": plan.revision, "changed": sorted(state.orders)}
