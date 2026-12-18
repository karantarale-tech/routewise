# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Read several days at once and build one Problem for Plan week."""

import frappe
from frappe.utils import getdate

from routewise.planning import week
from routewise.planning.collect import PLANNABLE, STARTED, Collected, Collector, traffic_profile
from routewise.planning.model import NotPlanned, Problem
from routewise.planning.units import auto_time_limit


class WeekCollected:
	"""The week Problem plus what is needed to save each day. `offsets` = days that have technicians."""

	def __init__(self):
		self.problem = None
		self.points = []
		self.offsets = []
		self.dates = {}  # offset -> date
		self.plans = {}  # offset -> saved Route Plan name, or None when it must be made
		self.early = {}  # offset -> NotPlanned found while collecting
		self.notes = {}  # offset -> {technician: note}

	def day(self, offset, problem):
		"""A Collected for one day, to hand to `save_solution`."""
		out = Collected()
		out.problem, out.points = problem, self.points
		out.early, out.notes = self.early.get(offset, []), self.notes.get(offset, {})
		return out


def collect_week(depot, dates, settings, claimed=()):
	return WeekCollector(depot, dates, settings, claimed).run()


class WeekCollector:
	def __init__(self, depot, dates, settings, claimed=()):
		"""`claimed` = plan names this run marked 'Planning'. Another run's 'Planning' day is left alone."""
		self.depot, self.s = depot, settings
		self.claimed = set(claimed)
		self.open_plans = set()  # saved plans of these days that this run may change
		self.dates = [getdate(d) for d in dates]
		self.shared = ({}, [])
		self.out = WeekCollected()
		self.collectors = {}  # offset -> Collector
		self.fixed = set()  # offsets whose plan is published: left alone
		self.by_day = {}

	def run(self):
		by_day = self.by_day = self._technicians()
		self.out.points = self.shared[1]
		self.out.offsets = sorted(by_day)
		if not by_day:
			return self.out
		primary = self.collectors[self.out.offsets[0]]
		techs = week.week_techs(by_day)
		jobs = self._jobs({t.id for ts in by_day.values() for t in ts})
		self.out.problem = Problem(
			techs,
			jobs,
			{},
			primary.weights(),
			time_limit=primary.plan.time_limit_sec or auto_time_limit(len(jobs), len(techs)),
		)
		self.out.problem.traffic = traffic_profile(self.s, primary.day)
		self.out.problem.locked_order = self._locked_order()
		return self.out

	# --- technicians ---
	def _technicians(self):
		by_day = {}
		for offset, date in enumerate(self.dates):
			plan = self._plan(offset, date)
			if plan is None:
				continue
			collector = Collector(plan, self.s, self.shared)
			techs = collector.technicians()
			self.out.notes[offset] = dict(collector.out.notes)
			if techs:
				by_day[offset] = techs
				self.collectors[offset] = collector
				self.out.dates[offset] = date
				self.out.plans[offset] = None if plan.is_new() else plan.name
		return by_day

	def _plan(self, offset, date):
		"""The day's plan, or an unsaved one so technicians can be read. None = published, leave it."""
		name = frappe.db.get_value("Route Plan", {"plan_date": date, "depot": self.depot})
		if not name:
			plan = frappe.get_doc({"doctype": "Route Plan", "plan_date": date, "depot": self.depot})
			plan.before_insert()  # style, weights and time limit from Settings
			return plan
		status = frappe.db.get_value("Route Plan", name, "status")
		if status == "Published" or (status == "Planning" and name not in self.claimed):
			self.fixed.add(offset)
			return None
		self.open_plans.add(name)
		return frappe.get_doc("Route Plan", name)

	# --- jobs ---
	def _jobs(self, tech_ids):
		plans = {n: o for o, n in self.out.plans.items() if n}
		rows = frappe.get_all(
			"Service Job",
			filters={
				"status": ["in", PLANNABLE + STARTED],
				"job_date": ["between", [self.dates[0], self.dates[-1]]],
			},
			fields=["name", "status", "route_plan"],
			order_by="name",
		)
		jobs = []
		for row in rows:
			if self._fixed(row):
				continue
			job = self._job(frappe.get_doc("Service Job", row.name), tech_ids, plans)
			if job:
				jobs.append(job)
		return jobs

	def _fixed(self, row):
		"""Started on a day that is not planned now, or on a plan this run may not change:
		a published day, another run's day, another depot's plan or a day outside the week."""
		planned_now = {n for n in self.out.plans.values() if n}
		if row.status in STARTED:
			return not row.route_plan or row.route_plan not in planned_now
		if not row.route_plan or row.route_plan in self.open_plans:
			return False
		return bool(frappe.db.exists("Route Plan", row.route_plan))

	def _job(self, doc, tech_ids, plans):
		primary = self.collectors[self.out.offsets[0]]
		earliest = max(getdate(doc.job_date), self.dates[0])
		before = len(primary.out.early)
		job = primary.job(doc, tech_ids, earliest)
		if job is None:
			for n in primary.out.early[before:]:
				self.out.early.setdefault(self._offset_of(earliest), []).append(n)
			return None
		job.days = self._days(doc, earliest)
		job.locked_to = self._locked_to(doc, job, plans)
		if doc.status in STARTED and not job.locked_to:
			# Started with someone who does not work that day here: report it, never give it to another person.
			note = f"{doc.status} with {doc.technician or 'nobody'}, who is not on this plan"
			offset = plans.get(doc.route_plan, self._offset_of(earliest))
			self.out.early.setdefault(offset, []).append(NotPlanned(doc.name, "ALREADY_STARTED", note))
			return None
		if job.locked_to:
			job.days = (plans[doc.route_plan],)
		return job

	def _days(self, doc, earliest):
		"""Days from the earliest date to the due date. A late job still gets the first open day."""
		open_days = [o for o in self.out.offsets if self.dates[o] >= earliest]
		if not open_days:
			return ()
		last = getdate(doc.due_date) if doc.due_date else self.dates[-1]
		last = max(last, self.dates[open_days[0]])
		return tuple(o for o in open_days if self.dates[o] <= last)

	def _locked_to(self, doc, job, plans):
		"""A lock or a started job keeps its technician on its day. A lock that does not fit is ignored."""
		offset = plans.get(doc.route_plan)
		works = offset in self.by_day and any(t.id == job.locked_to for t in self.by_day[offset])
		return week.day_id(job.locked_to, offset) if job.locked_to and works else ""

	def _offset_of(self, date):
		return next((o for o in self.out.offsets if self.dates[o] >= date), self.out.offsets[-1])

	def _locked_order(self):
		locked = {}
		for offset, collector in self.collectors.items():
			if self.out.plans.get(offset) and frappe.db.exists("Route Plan", self.out.plans[offset]):
				locked.update(week.lift_orders(collector.existing_routes()[0], offset))
		return locked
