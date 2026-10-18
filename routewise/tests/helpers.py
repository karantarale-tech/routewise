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


class SettingsGuard:
	"""Mixin for tests that change RouteWise Settings: put every field and traffic row back afterwards.

	The demo site keeps its real configuration in the same Single record, so a test must not leave changes."""

	def setUp(self):
		import frappe

		super().setUp()
		doc = frappe.get_doc("RouteWise Settings")
		self._settings_before = {
			f.fieldname: doc.get(f.fieldname)
			for f in doc.meta.fields
			if f.fieldtype not in ("Table", "Section Break", "Column Break", "Tab Break", "Password")
		}
		self._periods_before = [
			{k: r.get(k) for k in ("start_time", "end_time", "factor", "source")} for r in doc.traffic_periods
		]
		self._passwords_before = {
			f.fieldname: doc.get_password(f.fieldname, raise_exception=False)
			for f in doc.meta.fields
			if f.fieldtype == "Password"
		}
		self.addCleanup(self._restore_settings)

	def _restore_settings(self):
		import frappe

		doc = frappe.get_doc("RouteWise Settings")
		for key, value in self._settings_before.items():
			doc.set(key, value)
		doc.flags.ignore_validate = (
			True  # the saved state may break a rule added later. Put it back as it was.
		)
		doc.set("traffic_periods", self._periods_before)
		for field, value in self._passwords_before.items():  # a test that saved a key must not keep it
			if doc.get_password(field, raise_exception=False) != value:
				doc.set(field, value or "")
		doc.save(ignore_permissions=True)
		frappe.db.commit()
