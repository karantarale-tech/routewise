# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Cheapest insertion of one job into existing routes.

Used for three things: telling the dispatcher why a job was dropped, the 'Fill gaps'
mode, and the live preview while a job is dragged onto a route.
"""

from dataclasses import dataclass

from routewise.planning.model import NotPlanned, Solution
from routewise.planning.rules import PLAIN, blocking, check_route
from routewise.planning.timing import time_route


@dataclass
class Insertion:
	tech_id: str
	position: int  # 0 = first job on the route
	extra_drive: int  # seconds
	route: object
	blocked_by: list


class Inserter:
	def __init__(self, problem, routes):
		self.p = problem
		self.orders = {r.tech_id: list(r.job_ids) for r in routes}
		self.locked = {j.id for j in problem.jobs if j.locked_to}
		self.base = {r.tech_id: r.drive for r in routes}

	def best(self, job, tech_ids=None):
		"""Return (best feasible Insertion or None, list of blocking codes seen)."""
		best, seen = None, []
		for tech_id in tech_ids or job.allowed or []:
			ins = self._best_on(job, tech_id)
			if ins and not ins.blocked_by:
				best = min(best, ins, key=lambda i: i.extra_drive) if best else ins
			elif ins:
				seen += ins.blocked_by
		return best, sorted(set(seen))

	def apply(self, job, ins):
		self.orders[ins.tech_id].insert(ins.position, job.id)
		self.base[ins.tech_id] = ins.route.drive

	def routes(self):
		return [time_route(self.p, t, self.orders[t.id], self.locked) for t in self.p.techs]

	def _best_on(self, job, tech_id):
		tech, order = self.p.tech(tech_id), self.orders[tech_id]
		options = [self._try(job, tech, order, pos) for pos in range(len(order) + 1)]
		clean = [o for o in options if not o.blocked_by]
		return min(clean or options, key=lambda o: (bool(o.blocked_by), o.extra_drive))

	def _try(self, job, tech, order, pos):
		trial = [*order[:pos], job.id, *order[pos:]]
		route = time_route(self.p, tech, trial, self.locked)
		codes = [v.code for v in blocking(check_route(self.p, route))]
		return Insertion(tech.id, pos, route.drive - self.base[tech.id], route, codes)


def fill_gaps(problem, solution):
	"""Insert dropped jobs into the current routes without changing anything else."""
	inserter = Inserter(problem, solution.routes)
	left = []
	for np_ in sorted(solution.not_planned, key=lambda n: -problem.job(n.job_id).priority):
		job = problem.job(np_.job_id)
		ins, _ = inserter.best(job) if job.allowed else (None, [])
		if ins:
			inserter.apply(job, ins)
		else:
			left.append(np_)
	return Solution(inserter.routes(), explain(problem, inserter.routes(), left), solution.objective)


def explain(problem, routes, dropped):
	"""Give each dropped job a reason and a hint, using the final routes."""
	inserter = Inserter(problem, routes)
	return [_explain_one(problem, inserter, n) for n in dropped]


def _explain_one(problem, inserter, np_):
	if np_.reason not in ("DOES_NOT_FIT", "NOT_WORTH_IT"):
		return np_
	job = problem.job(np_.job_id)
	ins, blocked = inserter.best(job) if job.allowed else (None, [])
	if ins:
		return NotPlanned(
			job.id,
			"NOT_WORTH_IT",
			f"Fits with {ins.tech_id} but adds {ins.extra_drive // 60} min driving",
			ins.tech_id,
			ins.position,
			ins.extra_drive,
		)
	detail = (
		"No room: " + ", ".join(PLAIN.get(c, c) for c in blocked) if blocked else "Does not fit in any route"
	)
	return NotPlanned(job.id, "DOES_NOT_FIT", detail)
