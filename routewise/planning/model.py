# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Plain data classes for the planner. No Frappe imports here, so the core is easy to test.

Times are integer seconds from local midnight. Distances are integer metres.
"""

from dataclasses import dataclass, field

PRIORITY_FACTOR = {1: 1, 2: 3, 3: 8, 4: 50}  # Low, Normal, High, Urgent
DAY = 86400


@dataclass
class BreakRule:
	earliest: int  # earliest start
	latest: int  # latest start
	duration: int


@dataclass
class Technician:
	id: str
	start_loc: int
	end_loc: int
	shift_start: int = 8 * 3600
	shift_end: int = 17 * 3600
	max_overtime: int = 3600
	skills: frozenset = frozenset()
	vehicle_type: str = ""
	profile: str = "car"
	speed_factor: float = 1.0
	max_jobs: int = 0  # 0 = no limit
	break_rule: BreakRule | None = None
	# Week planning: one Technician per person per day. `id` is unique, `person` is the real technician.
	day: int = 0  # days after the first planned day
	person: str = ""

	def __post_init__(self):
		self.person = self.person or self.id


@dataclass
class Job:
	id: str
	loc: int
	duration: int
	priority: int = 2  # 1 Low .. 4 Urgent
	window: tuple[int, int] | None = None  # service must start inside
	skills: frozenset = frozenset()
	vehicle_type: str = ""
	preferred: str = ""
	locked_to: str = ""  # technician id
	due_boost: int = 0  # 1 = due today, 2 = overdue
	allowed: list[str] | None = None  # filled by checks
	days: tuple[int, ...] | None = None  # week planning: days it may be done on. None = any


@dataclass
class Weights:
	driving: float = 5
	important: float = 5
	overtime: float = 5
	even: float = 3
	preferred: float = 3


@dataclass
class Problem:
	techs: list[Technician]
	jobs: list[Job]
	# profile -> (seconds[][], metres[][]) over location indexes
	matrices: dict
	weights: Weights = field(default_factory=Weights)
	time_limit: int = 30
	# technician id -> ordered job ids, for warm start and locks
	initial_routes: dict = field(default_factory=dict)
	locked_order: dict = field(default_factory=dict)
	traffic: object = None  # TrafficProfile or None

	def job(self, job_id):
		return next(j for j in self.jobs if j.id == job_id)

	def tech(self, tech_id):
		return next(t for t in self.techs if t.id == tech_id)

	def travel(self, tech, a, b, depart=None):
		"""Seconds from a to b. With a departure time and a traffic profile, rush hours make it longer."""
		sec, _ = self.matrices[tech.profile]
		free = sec[a][b] * tech.speed_factor
		if depart is not None and self.traffic:
			return self.traffic.drive(depart, free)
		return int(free)

	def traffic_factor(self, tech):
		"""One average slow-down for the technician's working day. The solver cannot see the clock."""
		return self.traffic.average(tech.shift_start, tech.shift_end) if self.traffic else 1.0

	def metres(self, tech, a, b):
		_, dist = self.matrices[tech.profile]
		return int(dist[a][b])


@dataclass
class Stop:
	kind: str  # start | job | break | end
	job_id: str = ""
	loc: int = -1
	arrive: int = 0
	start: int = 0
	finish: int = 0
	wait: int = 0
	drive: int = 0
	metres: int = 0
	locked: bool = False
	warnings: list = field(default_factory=list)


@dataclass
class Route:
	tech_id: str
	day: int = 0
	stops: list = field(default_factory=list)
	drive: int = 0
	metres: int = 0
	work: int = 0
	overtime: int = 0

	@property
	def job_ids(self):
		return [s.job_id for s in self.stops if s.kind == "job"]


@dataclass
class NotPlanned:
	job_id: str
	reason: str
	detail: str = ""
	hint_tech: str = ""
	hint_position: int = -1
	hint_extra: int = 0


@dataclass
class Solution:
	routes: list
	not_planned: list
	objective: int = 0
