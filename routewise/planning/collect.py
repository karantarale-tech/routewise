# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Read the site's data and build a Problem for the planner."""

import frappe
from erpnext.setup.doctype.holiday_list.holiday_list import is_holiday
from frappe.utils import get_datetime, getdate

from routewise.planning import weights as W
from routewise.planning.model import BreakRule, Job, NotPlanned, Problem, Technician, Weights
from routewise.planning.traffic import TrafficProfile
from routewise.planning.units import auto_time_limit, to_sec

PRIORITY = {"Low": 1, "Normal": 2, "High": 3, "Urgent": 4}
PLANNABLE = ("Open", "Planned", "Scheduled")
STARTED = ("On the way", "In progress", "Done", "Could not do")  # frozen: never moved


class Collected:
	"""What collect found: the Problem plus the context needed to save and draw."""

	def __init__(self):
		self.problem = None
		self.points = []  # [(lat, lng)] indexed by location
		self.early = []  # NotPlanned found while collecting (no pin, ...)
		self.notes = {}  # technician id -> note shown on the plan


def traffic_profile(settings, day):
	"""The slow-downs to plan with on this day, or None when traffic is off (or the day is a weekend)."""
	if (settings.get("traffic_mode") or "Off") == "Off":
		return None
	if settings.get("traffic_weekdays_only") and getdate(day).weekday() >= 5:
		return None
	rows = [
		(to_sec(r.start_time, None), to_sec(r.end_time, None), r.factor)
		for r in settings.get("traffic_periods") or []
	]
	profile = TrafficProfile.build(rows)
	return profile if profile.periods else None


def collect(plan, settings):
	return Collector(plan, settings).run()


class Collector:
	def __init__(self, plan, s, shared=None):
		"""`shared` = (loc_ids, points) of another Collector: week planning gives all days one set of locations."""
		self.plan, self.s = plan, s
		self.out = Collected()
		self.loc_ids = {}
		if shared:
			self.loc_ids, self.out.points = shared
		self.depot = frappe.get_cached_doc("Depot", plan.depot)
		self.day = getdate(plan.plan_date)

	def run(self):
		techs = self.technicians()
		jobs = self._jobs({t.id for t in techs})
		weights = self.weights()
		self.out.problem = Problem(
			techs,
			jobs,
			{},
			weights,
			time_limit=self.plan.time_limit_sec or auto_time_limit(len(jobs), len(techs)),
		)
		self.out.problem.traffic = traffic_profile(self.s, self.day)
		self.out.problem.locked_order, self.out.problem.initial_routes = self.existing_routes()
		return self.out

	# --- technicians ---
	def technicians(self):
		rows = {r.technician: r for r in self.plan.technicians if r.include}
		names = list(rows) or frappe.get_all(
			"Technician", {"depot": self.plan.depot, "active": 1}, pluck="name"
		)
		techs = []
		for name in names:
			tech = self._technician(frappe.get_cached_doc("Technician", name), rows.get(name))
			if tech:
				techs.append(tech)
		return techs

	def _technician(self, doc, row):
		if not doc.active or self._off_today(doc):
			self.out.notes[doc.name] = "Not working (holiday or unavailable)"
			return None
		start, end = self._hours(doc, row)
		start, end, note = self._apply_unavailability(doc, start, end)
		if end <= start:
			self.out.notes[doc.name] = "Not working (unavailable)"
			return None
		if note:
			self.out.notes[doc.name] = note
		profile, factor = self._vehicle(doc)
		return Technician(
			id=doc.name,
			start_loc=self._loc(*self._place(doc, doc.start_from)),
			end_loc=self._loc(*self._place(doc, doc.end_at)),
			shift_start=start,
			shift_end=end,
			max_overtime=self._pick(doc, "max_overtime_min", 0) * 60,
			skills=frozenset(s.skill for s in doc.skills),
			vehicle_type=doc.vehicle_type or "",
			profile=profile,
			speed_factor=factor,
			max_jobs=doc.max_jobs_per_day or 0,
			break_rule=self._break(doc),
		)

	def _hours(self, doc, row):
		start = to_sec(row.work_start) if row and row.work_start else None
		end = to_sec(row.work_end) if row and row.work_end else None
		start = start if start is not None else to_sec(self._pick(doc, "work_start", None), 8 * 3600)
		end = end if end is not None else to_sec(self._pick(doc, "work_end", None), 17 * 3600)
		return start, end

	def _pick(self, doc, field, default):
		"""Technician's own value when 'custom hours' is on, else the Settings default."""
		return (doc.get(field) if doc.custom_hours else None) or self.s.get(field) or default

	def _break(self, doc):
		minutes = int(self._pick(doc, "break_minutes", 0) or 0)
		after, before = (
			to_sec(self._pick(doc, "break_after", None)),
			to_sec(self._pick(doc, "break_before", None)),
		)
		if minutes <= 0 or before < after:
			return None
		return BreakRule(after, before, minutes * 60)

	def _off_today(self, doc):
		holidays = doc.holiday_list or self.depot.holiday_list or self.s.default_holiday_list
		return bool(holidays and is_holiday(holidays, self.day))

	def _apply_unavailability(self, doc, start, end):
		"""Shorten the day for leave and unavailability at its start or end. Mid-day gaps are only noted."""
		note = ""
		blocks = [self._clip(row) for row in self._unavailable(doc.name)] + self._leave_blocks(
			doc, start, end
		)
		for a, b in blocks:
			if a <= start:
				start = max(start, b)
			elif b >= end:
				end = min(end, a)
			else:
				note = "Mid-day unavailability is not planned around"
		return start, end, note

	def _leave_blocks(self, doc, start, end):
		"""Approved HRMS leave as (from, to) seconds. A half day is taken as the second half of the shift."""
		if not (self.s.read_hrms_leave and doc.employee and frappe.db.exists("DocType", "Leave Application")):
			return []
		leaves = frappe.get_all(
			"Leave Application",
			{
				"employee": doc.employee,
				"docstatus": 1,
				"status": "Approved",
				"from_date": ["<=", self.day],
				"to_date": [">=", self.day],
			},
			["half_day", "half_day_date"],
		)
		blocks = []
		for leave in leaves:
			half = leave.half_day and leave.half_day_date and getdate(leave.half_day_date) == self.day
			blocks.append(((start + end) // 2, end) if half else (0, 86400))
		return blocks

	def _unavailable(self, tech):
		day_start, day_end = (
			get_datetime(self.day),
			get_datetime(self.day).replace(hour=23, minute=59, second=59),
		)
		return frappe.get_all(
			"Unavailability",
			{"technician": tech, "from_datetime": ["<=", day_end], "to_datetime": [">=", day_start]},
			["from_datetime", "to_datetime"],
		)

	def _clip(self, row):
		midnight = get_datetime(self.day)
		a = max(0, int((get_datetime(row.from_datetime) - midnight).total_seconds()))
		b = min(86400, int((get_datetime(row.to_datetime) - midnight).total_seconds()))
		return a, b

	def _vehicle(self, doc):
		if not doc.vehicle_type:
			return "car", 1.0
		vt = frappe.get_cached_doc("Vehicle Type", doc.vehicle_type)
		return ("truck" if vt.road_profile == "Truck" else "car"), float(vt.speed_factor or 1)

	def _place(self, doc, where):
		if where == "Home" and doc.home_latitude and doc.home_longitude:
			return doc.home_latitude, doc.home_longitude
		if where == "Home":
			self.out.notes[doc.name] = "No home pin: using the depot"
		return self.depot.latitude, self.depot.longitude

	# --- jobs ---
	def _jobs(self, tech_ids):
		rows = frappe.get_all(
			"Service Job",
			filters={"status": ["in", PLANNABLE + STARTED]},
			or_filters=[{"job_date": self.plan.plan_date}, {"route_plan": self.plan.name}],
			fields=["name", "status", "route_plan"],
			order_by="name",
		)
		# Started jobs only matter when they sit on this plan's routes.
		rows = [r.name for r in rows if self._belongs_here(r)]
		jobs = []
		for name in rows:
			job = self._job(frappe.get_doc("Service Job", name), tech_ids)
			if job:
				jobs.append(job)
		return jobs

	def _belongs_here(self, row):
		"""A job on another plan stays there: another day (Plan week) or another depot on the same day.

		Only a link to a deleted plan sets a job free."""
		if row.route_plan == self.plan.name:
			return True
		if row.status not in PLANNABLE:
			return False
		return not row.route_plan or not frappe.db.exists("Route Plan", row.route_plan)

	def job(self, doc, tech_ids, day=None):
		return self._job(doc, tech_ids, day)

	def _job(self, doc, tech_ids, day=None):
		if doc.depot and doc.depot != self.plan.depot:
			return None
		if not (doc.latitude and doc.longitude):
			self.out.early.append(NotPlanned(doc.name, "NO_PIN", "Address has no map pin"))
			return None
		window = None
		if doc.window_from and doc.window_to:
			window = (to_sec(doc.window_from), to_sec(doc.window_to))
		frozen = doc.status in STARTED
		if frozen and doc.technician not in tech_ids:
			# The work started with someone who is not on this plan today. It must not move to another person.
			self.out.early.append(NotPlanned(doc.name, "ALREADY_STARTED", self._started_note(doc)))
			return None
		locked = doc.technician if (doc.locked or frozen) and doc.technician in tech_ids else ""
		return Job(
			id=doc.name,
			loc=self._loc(doc.latitude, doc.longitude),
			duration=(doc.duration_min or 60) * 60,
			priority=PRIORITY.get(doc.priority, 2),
			window=window,
			skills=frozenset(s.skill for s in doc.skills),
			vehicle_type=doc.vehicle_type or "",
			preferred=doc.preferred_technician or "",
			locked_to=locked,
			due_boost=self._due_boost(doc, day or self.day),
		)

	def _started_note(self, doc):
		if doc.technician:
			return f"{doc.status} with {doc.technician}, who is not on this plan"
		return f"{doc.status} without a technician"

	def _due_boost(self, doc, day):
		if not doc.due_date:
			return 0
		due = getdate(doc.due_date)
		return 2 if due < day else 1 if due == day else 0

	# --- shared ---
	def _loc(self, lat, lng):
		key = (round(float(lat), 5), round(float(lng), 5))
		if key not in self.loc_ids:
			self.loc_ids[key] = len(self.out.points)
			self.out.points.append(key)
		return self.loc_ids[key]

	def weights(self):
		p = self.plan
		if p.planning_style and p.planning_style != "Custom":
			return W.preset(p.planning_style)
		return W.clamp(Weights(p.w_driving, p.w_important, p.w_overtime, p.w_even, p.w_preferred))

	def existing_routes(self):
		"""Current stops of this plan: used to keep locked order and to warm-start Re-plan.

		A stop whose job is not in the Problem any more (cancelled, lost its pin) is left out."""
		known = {j.id for j in self.out.problem.jobs} if self.out.problem else None
		locked, initial = {}, {}
		for r in frappe.get_all("Technician Route", {"route_plan": self.plan.name}, pluck="name"):
			route = frappe.get_doc("Technician Route", r)
			jobs = [
				s for s in route.stops if s.stop_type == "Job" and (known is None or s.service_job in known)
			]
			initial[route.technician] = [s.service_job for s in jobs]
			locked[route.technician] = [s.service_job for s in jobs if s.locked]
		return locked, initial
