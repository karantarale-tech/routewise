# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Redis cache for road pairs and leg shapes. The only place that touches Redis hashes."""

import redis

TTL = 30 * 24 * 3600


def point_key(p):
	return f"{p[0]:.5f},{p[1]:.5f}"


class PairCache:
	"""One Redis hash per origin: field = destination, value = 'sec,metres' ('x' = no road)."""

	def __init__(self, prefix, store=None):
		self.prefix = prefix
		self.store = store or RedisStore()

	def get_row(self, origin, targets):
		keys = [point_key(t) for t in targets]
		values = self.store.hmget(self._name(origin), keys)
		return [self._parse(v) for v in values]

	def set_row(self, origin, targets, pairs):
		mapping = {point_key(t): self._dump(p) for t, p in zip(targets, pairs, strict=True)}
		if mapping:
			self.store.hset(self._name(origin), mapping, TTL)

	def _name(self, origin):
		return f"rw:mx:{self.prefix}:{point_key(origin)}"

	@staticmethod
	def _dump(pair):
		return "x" if pair is None else f"{pair[0]},{pair[1]}"

	@staticmethod
	def _parse(value):
		"""Return 'miss' for unknown, None for 'no road', else (sec, metres)."""
		if value is None:
			return "miss"
		value = value.decode() if isinstance(value, bytes) else value
		if value == "x":
			return None
		sec, metres = value.split(",")
		return int(sec), int(metres)


class RedisStore:
	"""Thin wrapper around frappe.cache so tests can swap in a dict."""

	def __init__(self):
		import frappe

		self.cache = frappe.cache

	def hmget(self, name, keys):
		return redis.Redis.hmget(self.cache, self.cache.make_key(name), keys)

	def hset(self, name, mapping, ttl):
		key = self.cache.make_key(name)
		redis.Redis.hset(self.cache, key, mapping=mapping)
		self.cache.expire(key, ttl)


class DictStore:
	def __init__(self):
		self.data = {}

	def hmget(self, name, keys):
		row = self.data.get(name, {})
		return [row.get(k) for k in keys]

	def hset(self, name, mapping, ttl):
		self.data.setdefault(name, {}).update(mapping)
