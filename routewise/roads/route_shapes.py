# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Road shapes for legs: cache first, then one engine call, estimate on failure."""

import json
from itertools import pairwise

import redis

from routewise.roads.base import DailyLimitError, Leg, RoadError
from routewise.roads.cache import TTL, point_key


class LegShapes:
	def __init__(self, engine, prefix, estimator, store=None):
		self.engine = engine
		self.prefix = prefix
		self.est = estimator
		self.store = store or _LegStore()

	def legs(self, points, profile):
		"""Return (legs, estimated_flags) for consecutive pairs of points."""
		keys = [self._key(a, b) for a, b in pairwise(points)]
		cached = [self._load(k) for k in keys]
		if all(cached):
			return cached, [False] * len(cached)
		if self.engine is None:
			return self._estimate(points, cached)
		if not self.engine.draws_routes:
			return [c or self.est.leg(a, b) for c, (a, b) in zip(cached, pairwise(points), strict=True)], [
				False
			] * len(cached)
		try:
			fresh = self.engine.route(points, profile)
		except DailyLimitError:
			return self._estimate(points, cached)  # every request would fail the same way
		except RoadError:
			return self._leg_by_leg(points, keys, cached, profile)
		for k, leg in zip(keys, fresh, strict=True):
			self._save(k, leg)
		return fresh, [False] * len(fresh)

	def _leg_by_leg(self, points, keys, cached, profile):
		"""One bad point must not turn the whole route into straight lines: ask for each leg alone."""
		if len(points) <= 2:
			return self._estimate(points, cached)
		legs, flags = [], []
		for i, (a, b) in enumerate(pairwise(points)):
			leg = cached[i]
			if leg is None:
				try:
					leg = self.engine.route([a, b], profile)[0]
					self._save(keys[i], leg)
				except DailyLimitError:
					legs.extend(self.est.leg(x, y) for x, y in list(pairwise(points))[i:])
					flags.extend([True] * (len(points) - 1 - i))
					return legs, flags
				except RoadError:
					legs.append(self.est.leg(a, b))
					flags.append(True)
					continue
			legs.append(leg)
			flags.append(False)
		return legs, flags

	def _estimate(self, points, cached):
		legs, flags = [], []
		for i, (a, b) in enumerate(pairwise(points)):
			legs.append(cached[i] or self.est.leg(a, b))
			flags.append(cached[i] is None)
		return legs, flags

	def _key(self, a, b):
		return f"rw:leg:{self.prefix}:{point_key(a)}:{point_key(b)}"

	def _load(self, key):
		raw = self.store.get(key)
		if not raw:
			return None
		d = json.loads(raw)
		return Leg(d["shape"], d["sec"], d["metres"], d["steps"])

	def _save(self, key, leg):
		data = {"shape": leg.shape, "sec": leg.sec, "metres": leg.metres, "steps": leg.steps}
		self.store.set(key, json.dumps(data), TTL)


class _LegStore:
	def __init__(self):
		import frappe

		self.cache = frappe.cache

	def get(self, key):
		return redis.Redis.get(self.cache, self.cache.make_key(key))

	def set(self, key, value, ttl):
		redis.Redis.set(self.cache, self.cache.make_key(key), value, ex=ttl)


class DictLegStore:
	def __init__(self):
		self.data = {}

	def get(self, key):
		return self.data.get(key)

	def set(self, key, value, ttl):
		self.data[key] = value
