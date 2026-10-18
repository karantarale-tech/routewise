# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Last check on a solved plan: no route may break a hard rule once it is re-timed.

The solver and the timing code can disagree by a few minutes (for example about where a break falls).
When a route breaks a hard rule, the job that causes it is taken out and placed somewhere else if it fits."""

from routewise.planning.insert import fill_gaps
from routewise.planning.model import NotPlanned, Solution
from routewise.planning.rules import blocking, check_route
from routewise.planning.timing import time_route


def repair(problem, solution):
	locked = {j.id for j in problem.jobs if j.locked_to}
	routes, dropped = [], []
	for route in solution.routes:
		tech, order = problem.tech(route.tech_id), list(route.job_ids)
		timed = time_route(problem, tech, order, locked)
		while True:
			victim = _victim(blocking(check_route(problem, timed)), order, locked)
			if victim is None:
				break
			order.remove(victim)
			dropped.append(victim)
			timed = time_route(problem, tech, order, locked)
		routes.append(timed)
	if not dropped:
		return solution
	left = [NotPlanned(j, "DOES_NOT_FIT", "Did not fit once breaks and travel were counted") for j in dropped]
	return fill_gaps(problem, Solution(routes, [*solution.not_planned, *left], solution.objective))


def _victim(violations, order, locked):
	"""The job to take out: the one that misses its window, else the last job of an over-long day."""
	if not violations:
		return None
	free = [j for j in order if j not in locked]
	for v in violations:
		if v.job_id and v.job_id in free:
			return v.job_id
	return free[-1] if free else None
