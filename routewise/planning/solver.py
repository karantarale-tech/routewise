# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""OR-Tools routing model. Pure Python: no Frappe imports."""

import time
from itertools import pairwise

import numpy as np
from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from routewise.planning import weights as W
from routewise.planning.checks import UNREACHABLE
from routewise.planning.insert import explain
from routewise.planning.model import DAY, NotPlanned, Solution
from routewise.planning.repair import repair
from routewise.planning.timing import time_route


def solve(problem, jobs, progress=None, should_cancel=None):
	"""Plan `jobs` (already filtered by checks). Returns a Solution."""
	if not jobs or not problem.techs:
		return Solution(routes=[time_route(problem, t, []) for t in problem.techs], not_planned=[])
	return OrToolsSolver(problem, jobs).run(progress, should_cancel)


class OrToolsSolver:
	def __init__(self, problem, jobs):
		self.p = problem
		self.jobs = jobs
		self.T = len(problem.techs)
		self.locs = [t.start_loc for t in problem.techs] + [t.end_loc for t in problem.techs]
		self.locs += [j.loc for j in jobs]
		self.service = [0] * (2 * self.T) + [j.duration for j in jobs]
		self.manager = pywrapcp.RoutingIndexManager(
			len(self.locs), self.T, list(range(self.T)), list(range(self.T, 2 * self.T))
		)
		self.routing = pywrapcp.RoutingModel(self.manager)

	def run(self, progress, should_cancel):
		self._add_costs_and_time()
		self._add_job_rules()
		self._add_tech_rules()
		params = self._search_params()
		self._add_callback(progress, should_cancel)
		self.routing.CloseModelWithParameters(params)
		solution = self.routing.SolveFromAssignmentWithParameters(self._warm_start(), params)
		return self._extract(solution)

	# --- model ---
	def _add_costs_and_time(self):
		"""One time callback per kind of vehicle, one cost callback per kind and person-day.

		Each callback holds a full matrix, so a callback per vehicle would use memory for nothing."""
		w = self.p.weights
		ix = np.array(self.locs)
		service = np.array(self.service)[:, None]
		travel, transit, costs, evaluators = {}, {}, {}, []
		by_person = any(j.preferred for j in self.jobs)  # else the cost does not depend on who drives
		for v, tech in enumerate(self.p.techs):
			key = (tech.profile, tech.speed_factor, self.p.traffic_factor(tech))
			if key not in travel:
				travel[key] = self._travel_matrix(tech, ix)
				transit[key] = self.routing.RegisterTransitMatrix((travel[key] + service).tolist())
			evaluators.append(transit[key])
			cost_key = (key, tech.person if by_person else "", tech.day)
			if cost_key not in costs:
				cost = self._cost_matrix(tech, travel[key], w)
				costs[cost_key] = self.routing.RegisterTransitMatrix(cost.tolist())
			self.routing.SetArcCostEvaluatorOfVehicle(costs[cost_key], v)
		self.routing.AddDimensionWithVehicleTransits(evaluators, DAY, DAY, False, "Time")
		self.time = self.routing.GetDimensionOrDie("Time")

	def _travel_matrix(self, tech, ix):
		sec, _ = self.p.matrices[tech.profile]
		m = np.minimum(np.array(sec, dtype=np.int64), UNREACHABLE)
		return (m[np.ix_(ix, ix)] * tech.speed_factor * self.p.traffic_factor(tech)).astype(np.int64)

	def _cost_matrix(self, tech, travel, w):
		cost = (travel * w.driving).astype(np.int64)
		extra = np.zeros(len(self.locs), dtype=np.int64)
		for i, job in enumerate(self.jobs):
			if job.preferred and job.preferred != tech.person:
				extra[2 * self.T + i] += W.preferred_cost(w)
			extra[2 * self.T + i] += W.day_cost(job, tech.day)
		return cost + extra[None, :]

	def _add_job_rules(self):
		w = self.p.weights
		for i, job in enumerate(self.jobs):
			idx = self.manager.NodeToIndex(2 * self.T + i)
			if job.window:
				self.time.CumulVar(idx).SetRange(*job.window)
			vehicles = [self.p.techs.index(self.p.tech(t)) for t in job.allowed]
			self.routing.VehicleVar(idx).SetValues([-1, *vehicles])
			self.routing.AddDisjunction([idx], W.drop_penalty(w, job))
		self._add_locked_order()

	def _add_locked_order(self):
		for order in self.p.locked_order.values():
			ids = [j.id for j in self.jobs]
			nodes = [2 * self.T + ids.index(j) for j in order if j in ids]
			for a, b in pairwise(nodes):
				ca = self.time.CumulVar(self.manager.NodeToIndex(a))
				cb = self.time.CumulVar(self.manager.NodeToIndex(b))
				self.routing.solver().Add(ca <= cb)

	def _add_tech_rules(self):
		w = self.p.weights
		total_service = sum(self.service)
		for v, tech in enumerate(self.p.techs):
			start, end = self.routing.Start(v), self.routing.End(v)
			self.time.CumulVar(start).SetRange(tech.shift_start, tech.shift_start)
			self.time.CumulVar(end).SetMax(tech.shift_end + tech.max_overtime)
			if w.overtime > 0:
				self.time.SetCumulVarSoftUpperBound(end, tech.shift_end, W.overtime_coefficient(w))
			if w.even > 0 and self.T > 1:
				target = W.fair_end(tech.shift_start, total_service, self.T)
				self.time.SetCumulVarSoftUpperBound(end, target, int(w.even))
			if tech.break_rule:
				self._add_break(v, tech.break_rule)
		self._add_job_counter()

	def _add_break(self, v, rule):
		solver = self.routing.solver()
		interval = solver.FixedDurationIntervalVar(
			rule.earliest, rule.latest, rule.duration, False, f"break{v}"
		)
		self.time.SetBreakIntervalsOfVehicle([interval], v, self._visit_durations())

	def _visit_durations(self):
		"""Service time of each routing INDEX (not node): a break may not overlap a visit.

		OR-Tools numbers indexes differently from nodes when there is more than one vehicle."""
		return [self.service[self.manager.IndexToNode(i)] for i in range(self.routing.Size())]

	def _add_job_counter(self):
		units = [0] * (2 * self.T) + [1] * len(self.jobs)
		cb = self.routing.RegisterUnaryTransitVector(units)
		caps = [t.max_jobs or len(self.jobs) for t in self.p.techs]
		self.routing.AddDimensionWithVehicleCapacity(cb, 0, caps, True, "Count")

	# --- search ---
	def _search_params(self):
		params = pywrapcp.DefaultRoutingSearchParameters()
		first = routing_enums_pb2.FirstSolutionStrategy.PARALLEL_CHEAPEST_INSERTION
		params.first_solution_strategy = first
		meta = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
		params.local_search_metaheuristic = meta
		params.time_limit.FromMilliseconds(int(self.p.time_limit * 1000))
		return params

	def _warm_start(self):
		if not self.p.initial_routes:
			return None
		ids = {j.id: 2 * self.T + i for i, j in enumerate(self.jobs)}
		routes = []
		for tech in self.p.techs:
			nodes = [ids[j] for j in self.p.initial_routes.get(tech.id, []) if j in ids]
			routes.append([self.manager.NodeToIndex(n) for n in nodes])
		return self.routing.ReadAssignmentFromRoutes(routes, True)

	def _add_callback(self, progress, should_cancel):
		started = time.monotonic()
		last = [0.0]

		def on_solution():
			if should_cancel and should_cancel():
				self.routing.solver().FinishCurrentSearch()
			now = time.monotonic()
			if progress and now - last[0] > 1.5:
				last[0] = now
				progress({"elapsed": round(now - started, 1)})

		self.routing.AddAtSolutionCallback(on_solution)

	# --- result ---
	def _extract(self, solution):
		if solution is None:
			dropped = [NotPlanned(j.id, "DOES_NOT_FIT", "No feasible plan found") for j in self.jobs]
			return Solution([time_route(self.p, t, []) for t in self.p.techs], dropped)
		order = {t.id: [] for t in self.p.techs}
		for v, tech in enumerate(self.p.techs):
			idx = solution.Value(self.routing.NextVar(self.routing.Start(v)))
			while not self.routing.IsEnd(idx):
				node = self.manager.IndexToNode(idx)
				order[tech.id].append(self.jobs[node - 2 * self.T].id)
				idx = solution.Value(self.routing.NextVar(idx))
		return self._to_solution(order, solution.ObjectiveValue())

	def _to_solution(self, order, objective):
		locked = {j.id for j in self.jobs if j.locked_to}
		routes = [time_route(self.p, t, order[t.id], locked) for t in self.p.techs]
		planned = {j for ids in order.values() for j in ids}
		dropped = [NotPlanned(j.id, "DOES_NOT_FIT") for j in self.jobs if j.id not in planned]
		fixed = repair(self.p, Solution(routes, dropped, objective))
		return Solution(fixed.routes, explain(self.p, fixed.routes, fixed.not_planned), objective)
