# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Load a plan's current state so it can be edited, re-planned or previewed."""

import frappe

from routewise.planning import checks
from routewise.planning.collect import collect
from routewise.planning.model import NotPlanned
from routewise.roads import factory, status
from routewise.roads.matrix import MatrixBuilder


class PlanState:
	def __init__(self, plan_name):
		self.plan = frappe.get_doc("Route Plan", plan_name)
		self.settings = factory.settings()
		self.got = collect(self.plan, self.settings)
		self.problem = self.got.problem
		self.road_source = fetch_matrices(self.got, self.settings)
		self.plannable, self.early = checks.filter_jobs(self.problem)
		self.orders = {
			t.id: self.known(self.problem.initial_routes.get(t.id, [])) for t in self.problem.techs
		}

	def known(self, job_ids):
		"""Only jobs the Problem holds. A cancelled job may still sit on a stored route or snapshot."""
		ids = {j.id for j in self.problem.jobs}
		return [j for j in job_ids if j in ids]

	def known_not_planned(self, exclude=()):
		"""Reasons already stored on the plan, minus jobs now placed or collected as 'early'."""
		early = {n.job_id for n in self.got.early}
		return [
			NotPlanned(
				r.service_job,
				r.reason,
				r.detail or "",
				r.hint_technician or "",
				-1 if r.hint_position is None else r.hint_position,
				(r.hint_extra_min or 0) * 60,
			)
			for r in self.plan.not_planned
			if r.reason != "NO_PIN" and r.service_job not in exclude and r.service_job not in early
		]


def fetch_matrices(got, s):
	"""Road matrices per vehicle profile. Returns 'Roads' or 'Partly estimated'."""
	engine, est = factory.get_engine(s), factory.get_estimator(s)
	estimated = engine is None
	errors = []
	for profile in {t.profile for t in got.problem.techs}:
		builder = MatrixBuilder(engine, factory.cache_prefix(engine, profile, s), est)
		result = builder.build(got.points, profile)
		got.problem.matrices[profile] = (result.seconds, result.metres)
		estimated |= bool(result.estimated_pairs)
		errors += result.errors
		if engine and not result.estimated_pairs:
			status.learn_estimates(got.points, result.seconds, result.metres)
	if engine:
		status.record(not errors, errors[0] if errors else "Road times received.")
	if estimated:
		return "Partly estimated"
	return "Times only" if engine is not None and not engine.draws_routes else "Roads"
