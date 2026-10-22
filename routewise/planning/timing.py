# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""The one place that turns an ordered list of jobs into arrival and finish times.

The solver output, drag-and-drop edits and the tests all use this, so they agree.
"""

from routewise.planning.model import Route, Stop


def time_route(problem, tech, job_ids, locked=frozenset()):
	"""Re-time one technician's route for the given job order."""
	return RouteTimer(problem, tech, locked).run(job_ids)


class RouteTimer:
	def __init__(self, problem, tech, locked):
		self.p = problem
		self.tech = tech
		self.locked = locked
		self.route = Route(tech_id=tech.id, day=tech.day)
		self.t = tech.shift_start
		self.loc = tech.start_loc
		self.break_pending = tech.break_rule is not None

	def run(self, job_ids):
		self._add(Stop("start", loc=self.loc, arrive=self.t, start=self.t, finish=self.t))
		for job_id in job_ids:
			job = self.p.job(job_id)
			self._maybe_break_before(job)
			self._visit(job)
		self._maybe_break_at_end()
		self._finish()
		return self.route

	def _visit(self, job):
		drive, metres = self._leg(job.loc)
		arrive = self.t + drive
		start = arrive
		if job.window and start < job.window[0]:
			start = job.window[0]
		if self._break_fits_in_wait(arrive, start):
			self._break_during_wait(job, arrive)
		stop = Stop(
			"job",
			job.id,
			job.loc,
			arrive,
			start,
			start + job.duration,
			wait=start - arrive,
			drive=drive,
			metres=metres,
			locked=job.id in self.locked,
		)
		if job.window and start > job.window[1]:
			stop.warnings.append("WINDOW_MISSED")
		self._add(stop)
		self.t, self.loc = stop.finish, job.loc

	def _break_fits_in_wait(self, arrive, start):
		"""The solver takes the break for free while a technician waits for a time window. Do the same."""
		if not self.break_pending:
			return False
		rule = self.tech.break_rule
		begin = max(arrive, rule.earliest)
		return begin <= rule.latest and begin + rule.duration <= start

	def _break_during_wait(self, job, arrive):
		rule = self.tech.break_rule
		begin = max(arrive, rule.earliest)
		self._add(
			Stop(
				"break",
				loc=job.loc,
				arrive=arrive,
				start=begin,
				finish=begin + rule.duration,
				wait=begin - arrive,
			)
		)
		self.break_pending = False

	def _maybe_break_before(self, job):
		"""Take the break now if the next stop would end after the latest break start."""
		if not self.break_pending:
			return
		rule = self.tech.break_rule
		drive, _ = self._leg(job.loc)
		arrive = self.t + drive
		start = max(arrive, job.window[0] if job.window else 0)
		if self._break_fits_in_wait(arrive, start):
			return  # taken at the next job, during its wait
		if self.t >= rule.earliest or start + job.duration > rule.latest:
			self._take_break()

	def _maybe_break_at_end(self):
		if self.break_pending and self.t >= self.tech.break_rule.earliest:
			self._take_break()

	def _take_break(self):
		rule = self.tech.break_rule
		start = max(self.t, rule.earliest)
		self._add(
			Stop(
				"break",
				loc=self.loc,
				arrive=self.t,
				start=start,
				finish=start + rule.duration,
				wait=start - self.t,
			)
		)
		self.t = start + rule.duration
		self.break_pending = False

	def _finish(self):
		drive, metres = self._leg(self.tech.end_loc)
		end = Stop("end", loc=self.tech.end_loc, arrive=self.t + drive, drive=drive, metres=metres)
		end.start = end.finish = end.arrive
		self._add(end)
		r = self.route
		r.drive = sum(s.drive for s in r.stops)
		r.metres = sum(s.metres for s in r.stops)
		r.work = sum(s.finish - s.start for s in r.stops if s.kind == "job")
		r.overtime = max(0, end.arrive - self.tech.shift_end)

	def _leg(self, loc):
		return self.p.travel(self.tech, self.loc, loc, self.t), self.p.metres(self.tech, self.loc, loc)

	def _add(self, stop):
		self.route.stops.append(stop)
