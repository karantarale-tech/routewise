# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Plan several days in one solve. Pure Python: no Frappe imports.

The solver sees one vehicle per technician per working day ("technician-day"). Every technician-day
has its own unique id, so rules, timing and repair work unchanged. After the solve, `split` turns
the result back into one problem and one solution per day, with the real technician ids."""

from dataclasses import replace

from routewise.planning.model import NotPlanned, Solution

HORIZON_CODE = "DOES_NOT_FIT_HORIZON"
HORIZON_DETAIL = "No room before the due date"


def day_id(person, day):
	return f"{person}#{day}"


def week_techs(by_day):
	"""`by_day` = {day offset: [Technician]} -> technician-days with unique ids."""
	return [
		replace(t, id=day_id(t.id, day), day=day, person=t.id)
		for day, techs in sorted(by_day.items())
		for t in techs
	]


def lift_orders(orders, day):
	"""Real technician ids -> technician-day ids, for locks and warm starts of one day."""
	return {day_id(person, day): list(ids) for person, ids in orders.items()}


def split(problem, solution, offsets):
	"""{day: (Problem, Solution)} with real technician ids. Offsets are the days that have a plan."""
	people = {t.id: t.person for t in problem.techs}
	placed = {d: [] for d in offsets}
	for route in solution.routes:
		placed[route.day] += route.job_ids
	left = {d: [] for d in offsets}
	for n in solution.not_planned:
		home = _home_day(problem, n.job_id, offsets)
		left[home].append(_lower(n, people, problem, home, len(offsets) > 1))
	out = {}
	for d in offsets:
		techs = [replace(t, id=t.person) for t in problem.techs if t.day == d]
		routes = [replace(r, tech_id=people[r.tech_id]) for r in solution.routes if r.day == d]
		ids = set(placed[d]) | {n.job_id for n in left[d]}
		jobs = [_for_day(j, people, problem, d) for j in problem.jobs if j.id in ids]
		out[d] = (replace(problem, techs=techs, jobs=jobs), Solution(routes, left[d], solution.objective))
	return out


def _for_day(job, people, problem, day):
	"""A copy of the job whose technician ids are the real ones, for this day's technicians only."""
	on_day = [t for t in (job.allowed or []) if problem.tech(t).day == day]
	locked = job.locked_to if job.locked_to and problem.tech(job.locked_to).day == day else ""
	return replace(
		job,
		allowed=None if job.allowed is None else [people[t] for t in on_day],
		locked_to=people.get(locked, ""),
	)


def _home_day(problem, job_id, offsets):
	"""The plan that lists a job it could not place: the first plan the job could be on."""
	job = problem.job(job_id)
	first = job.days[0] if job.days else offsets[0]
	return next((d for d in offsets if d >= first), offsets[-1])


def _lower(n, people, problem, home, several_days):
	"""A reason for the plan of day `home`: the hint points to a real technician, and only on that day."""
	code, detail = n.reason, n.detail
	if several_days and code == "DOES_NOT_FIT":
		code, detail = HORIZON_CODE, HORIZON_DETAIL
	if n.hint_tech and problem.tech(n.hint_tech).day == home:
		return replace(n, reason=code, detail=detail, hint_tech=people[n.hint_tech])
	return NotPlanned(n.job_id, code, detail)
