# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Build a full road matrix from cache + engine, in blocks, with estimate fallback."""

import math
from dataclasses import dataclass, field

from routewise.roads.base import RoadError
from routewise.roads.cache import PairCache


@dataclass
class MatrixResult:
	seconds: list
	metres: list
	estimated_pairs: int = 0
	engine_calls: int = 0
	errors: list = field(default_factory=list)

	@property
	def source(self):
		return "Partly estimated" if self.estimated_pairs else "Roads"


class MatrixBuilder:
	def __init__(self, engine, cache_prefix, estimator, store=None, unreachable=10**6):
		self.engine = engine
		self.cache = PairCache(cache_prefix, store)
		self.est = estimator
		self.unreachable = unreachable

	def build(self, points, profile):
		n = len(points)
		sec = [[0] * n for _ in range(n)]
		met = [[0] * n for _ in range(n)]
		result = MatrixResult(sec, met)
		missing = self._read_cache(points, sec, met)
		self._fetch_missing(points, profile, missing, sec, met, result)
		return result

	def _read_cache(self, points, sec, met):
		"""Fill known pairs; return {origin_index: [missing target indexes]}."""
		missing = {}
		for i, origin in enumerate(points):
			row = self.cache.get_row(origin, points)
			for j, value in enumerate(row):
				if i == j:
					continue
				if value == "miss":
					missing.setdefault(i, []).append(j)
				else:
					self._put(sec, met, i, j, value)
		return missing

	def _fetch_missing(self, points, profile, missing, sec, met, result):
		pairs = self.engine.max_pairs if self.engine else 2500
		side = max(1, int(math.sqrt(pairs)))
		for rows in _chunks(sorted(missing), side):
			cols = sorted({j for i in rows for j in missing[i]})
			for cols_chunk in _chunks(cols, side):
				self._block(points, profile, rows, cols_chunk, missing, sec, met, result)

	def _block(self, points, profile, rows, cols, missing, sec, met, result):
		srcs, dsts = [points[i] for i in rows], [points[j] for j in cols]
		s = m = None
		if self.engine is not None:
			try:
				result.engine_calls += 1
				s, m = self.engine.matrix(srcs, dsts, profile)
			except RoadError as err:
				result.errors.append(str(err))
		for a, i in enumerate(rows):
			wanted = [j for j in cols if j in set(missing[i])]
			pairs = []
			for j in wanted:
				b = cols.index(j)
				if s is None:
					value, est = self.est.pair(points[i], points[j]), True
					result.estimated_pairs += 1
				else:
					value = None if s[a][b] is None else (int(s[a][b]), int(m[a][b]))
					est = False
				self._put(sec, met, i, j, value)
				pairs.append(None if est else value)
			if s is not None:
				self.cache.set_row(points[i], [points[j] for j in wanted], pairs)

	def _put(self, sec, met, i, j, value):
		sec[i][j], met[i][j] = value if value is not None else (self.unreachable, 0)


def _chunks(items, size):
	for k in range(0, len(items), size):
		yield items[k : k + size]
