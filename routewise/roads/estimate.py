# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Straight-line fallback. Always labelled 'estimate' in the UI; never the normal path."""

import math

from routewise.roads.base import Leg
from routewise.roads.polyline import encode


def haversine_m(a, b):
	r = 6371000
	p1, p2 = math.radians(a[0]), math.radians(b[0])
	dp, dl = p2 - p1, math.radians(b[1] - a[1])
	h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
	return 2 * r * math.asin(math.sqrt(h))


class Estimator:
	def __init__(self, speed_kmh=40, road_factor=1.3):
		self.speed = speed_kmh / 3.6
		self.factor = road_factor

	def pair(self, a, b):
		metres = int(haversine_m(a, b) * self.factor)
		return int(metres / self.speed), metres

	def leg(self, a, b):
		sec, metres = self.pair(a, b)
		return Leg(encode([a, b]), sec, metres)
