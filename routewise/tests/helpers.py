# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Small fixed scenarios for solver tests. Locations sit on a plane; 1 unit = 60 s and 1 km."""

import math

from routewise.planning.checks import filter_jobs
from routewise.planning.model import BreakRule, Job, Problem, Technician, Weights
from routewise.planning.solver import solve

H = 3600


def matrices(points, scale=60):
	sec = [[int(math.dist(a, b) * scale) for b in points] for a in points]
	dist = [[int(math.dist(a, b) * 1000) for b in points] for a in points]
	return {"car": (sec, dist), "truck": ([[int(v * 1.3) for v in r] for r in sec], dist)}


def tech(id, loc=0, **kw):
	return Technician(id=id, start_loc=loc, end_loc=loc, skills=frozenset(kw.pop("skills", [])), **kw)


def job(id, loc, **kw):
	skills = frozenset(kw.pop("skills", []))
	return Job(id=id, loc=loc, duration=kw.pop("duration", 30 * 60), skills=skills, **kw)


def plan(points, techs, jobs, weights=None, limit=1, **kw):
	problem = Problem(techs, jobs, matrices(points), weights or Weights(), time_limit=limit, **kw)
	plannable, early = filter_jobs(problem)
	solution = solve(problem, plannable)
	solution.not_planned = early + solution.not_planned
	return problem, solution


def filter_jobs_for(problem, jobs):
	problem.jobs = jobs
	return filter_jobs(problem)


def planned_ids(solution):
	return {j for r in solution.routes for j in r.job_ids}


def reasons(solution):
	return {n.job_id: n.reason for n in solution.not_planned}


__all__ = ["BreakRule", "H", "filter_jobs_for", "job", "matrices", "plan", "planned_ids", "reasons", "tech"]
