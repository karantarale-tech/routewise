# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Common types for road engines. Points are (lat, lng) tuples."""

from dataclasses import dataclass, field


class RoadError(Exception):
	"""The road engine failed or is not configured."""


class DailyLimitError(RoadError):
	"""The road service refused because the day's quota is used up. Asking again today is pointless."""


@dataclass
class Leg:
	shape: str  # polyline6, from the previous point to the next
	sec: int
	metres: int
	steps: list = field(default_factory=list)  # [{"text", "metres", "sec"}]


class RoadEngine:
	"""One interface for every engine. `None` in a matrix means 'no road'."""

	name = "base"
	max_pairs = 2500
	draws_routes = (
		True  # False: route lines are not taken from this engine (straight lines are drawn instead)
	)

	def matrix(self, sources, targets, profile):
		"""Return (seconds, metres), each len(sources) x len(targets)."""
		raise NotImplementedError

	def route(self, points, profile):
		"""Return one Leg per consecutive pair of points."""
		raise NotImplementedError

	def snap(self, point, profile):
		"""Distance in metres to the nearest road, or None if there is none."""
		raise NotImplementedError

	def check(self):
		"""Cheap call used by the 'Test roads' button. Raises RoadError on failure."""
		raise NotImplementedError
