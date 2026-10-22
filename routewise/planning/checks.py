# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Pre-solve checks: who may do each job, and why a job can never be planned."""

from routewise.planning.model import NotPlanned

UNREACHABLE = 10**6  # seconds. Road engines return nothing for unreachable pairs.


def filter_jobs(problem):
	"""Set `job.allowed` and return (plannable jobs, NotPlanned list)."""
	plannable, dropped = [], []
	for job in problem.jobs:
		reason = JobCheck(problem, job).run()
		if reason:
			dropped.append(reason)
		else:
			plannable.append(job)
	return plannable, dropped


class JobCheck:
	def __init__(self, problem, job):
		self.p = problem
		self.job = job

	def run(self):
		techs = self._days_open()
		if not techs:
			return self._no("NOBODY_WORKING", "Nobody works on the days this job can be done")
		with_skill = [t for t in techs if self.job.skills <= t.skills]
		if not with_skill:
			return self._no("NO_SKILL", "No technician has the required skills")
		with_vehicle = [t for t in with_skill if self._vehicle_ok(t)]
		if not with_vehicle:
			return self._no(
				"NO_VEHICLE",
				f"No technician has both the skills and the vehicle type {self.job.vehicle_type}",
			)
		self.job.allowed = [t.id for t in with_vehicle]
		if self.job.locked_to:
			self.job.allowed = [self.job.locked_to] if self.job.locked_to in self.job.allowed else []
		return self._timing_reason(with_vehicle)

	def _days_open(self):
		"""Technicians on the days this job may be done (week planning). All of them for a single day."""
		days = self.job.days
		return [t for t in self.p.techs if days is None or t.day in days]

	def _timing_reason(self, techs):
		fits, reachable = [], []
		for tech in techs:
			go, back = self._legs(tech)
			if go >= UNREACHABLE or back >= UNREACHABLE:
				continue
			reachable.append(tech)
			if self._fits(tech, go, back):
				fits.append(tech.id)
		if not reachable:
			return self._no("NO_ROAD", "No road route to this job")
		if not fits:
			return self._explain_misfit(reachable)
		self.job.allowed = [t for t in self.job.allowed if t in fits]
		return None

	def _fits(self, tech, go, back):
		start = tech.shift_start + go
		if self.job.window:
			start = max(start, self.job.window[0])
			if start > self.job.window[1]:
				return False
		return start + self.job.duration + back <= tech.shift_end + tech.max_overtime

	def _explain_misfit(self, techs):
		w = self.job.window
		if w and all(w[1] < t.shift_start or w[0] > t.shift_end + t.max_overtime for t in techs):
			return self._no("OUTSIDE_HOURS", "Time window is outside working hours")
		return self._no("DOES_NOT_FIT", "Does not fit in any technician's working day")

	def _legs(self, tech):
		return (
			self.p.travel(tech, tech.start_loc, self.job.loc),
			self.p.travel(tech, self.job.loc, tech.end_loc),
		)

	def _vehicle_ok(self, tech):
		return not self.job.vehicle_type or self.job.vehicle_type == tech.vehicle_type

	def _no(self, code, detail):
		return NotPlanned(self.job.id, code, detail)
