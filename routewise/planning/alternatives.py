# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Solve one day once per planning style, so the dispatcher can compare. Pure Python: no Frappe imports."""

import math
import multiprocessing
import os
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass, field, replace

from routewise.planning import solver
from routewise.planning import weights as W

STYLES = tuple(W.PRESETS)
HIGH_PRIORITY = 3


@dataclass
class Candidate:
	styles: list
	solution: object
	kpis: dict = field(default_factory=dict)

	@property
	def order(self):
		return {r.tech_id: list(r.job_ids) for r in self.solution.routes}


def compare(problem, plannable, early, styles=STYLES, workers=None):
	"""One Candidate per distinct result. Styles that give the same routes share a Candidate."""
	workers = min(len(styles), workers or os.cpu_count() or 1)
	waves = math.ceil(len(styles) / workers)
	limit = max(1, problem.time_limit // waves)
	args = [(problem, plannable, early, style, limit) for style in styles]
	solutions = _run_parallel(args, workers) if workers > 1 else None
	if solutions is None:
		limit = max(1, problem.time_limit // len(styles))
		solutions = [_solve_one((*a[:4], limit)) for a in args]
	return _merge(problem, styles, solutions)


def kpis(problem, solution):
	"""The numbers a dispatcher compares. Times are minutes."""
	routes = solution.routes
	busy = [r.work + r.drive for r in routes]
	priority = {j.id: j.priority + j.due_boost for j in problem.jobs}
	planned = [j for r in routes for j in r.job_ids]
	return {
		"planned": len(planned),
		"not_planned": len(solution.not_planned),
		"high_priority": sum(1 for j in planned if priority.get(j, 0) >= HIGH_PRIORITY),
		"drive_min": round(sum(r.drive for r in routes) / 60),
		"overtime_min": round(sum(r.overtime for r in routes) / 60),
		"spread_min": round((max(busy) - min(busy)) / 60) if busy else 0,
	}


def _solve_one(args):  # nosemgrep -- solver options, kept explicit
	problem, plannable, early, style, limit = args
	p = replace(problem, weights=W.preset(style), time_limit=limit, initial_routes={})
	solution = solver.solve(p, plannable)
	solution.not_planned = early + solution.not_planned
	return solution


def _run_parallel(args, workers):
	"""Fork keeps the road matrices without a copy. None means 'could not start, run one by one'."""
	try:
		context = multiprocessing.get_context("fork")
		with ProcessPoolExecutor(workers, mp_context=context) as pool:
			return list(pool.map(_solve_one, args))
	except (OSError, BrokenProcessPool, ValueError):
		return None


def _merge(problem, styles, solutions):
	merged = {}
	for style, solution in zip(styles, solutions, strict=True):
		key = tuple(sorted((r.tech_id, tuple(r.job_ids)) for r in solution.routes))
		if key in merged:
			merged[key].styles.append(style)
		else:
			merged[key] = Candidate([style], solution, kpis(problem, solution))
	return list(merged.values())
