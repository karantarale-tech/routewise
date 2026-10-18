# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Typical traffic as slow-down factors by time of day. No Frappe imports here.

A factor of 1.3 means a drive takes 30 % longer than at free flow. The road engines give free-flow times,
so every drive is scaled by the factor in force while the technician is on the road."""

from dataclasses import dataclass
from itertools import pairwise

MIN_FACTOR, MAX_FACTOR = 1.0, 3.0


@dataclass(frozen=True)
class TrafficProfile:
	periods: tuple  # ((start_sec, end_sec, factor), ...) with start < end

	@classmethod
	def build(cls, rows):
		"""rows: iterable of (start, end, factor). Bad or empty rows are skipped. Overlaps: the later row wins."""
		clean = []
		for start, end, factor in rows:
			if start is None or end is None or end <= start or not factor:
				continue
			clean.append((int(start), int(end), min(MAX_FACTOR, max(MIN_FACTOR, float(factor)))))
		return cls(tuple(sorted(clean)))

	def factor_at(self, t):
		found = 1.0
		for start, end, factor in self.periods:
			if start <= t < end:
				found = factor
		return found

	def drive(self, depart, free_seconds):
		"""Seconds on the road for a drive that takes `free_seconds` at free flow, leaving at `depart`."""
		if free_seconds <= 0 or not self.periods:
			return int(free_seconds)
		t, left = float(depart), float(free_seconds)
		bounds = sorted({b for s, e, _ in self.periods for b in (s, e)})
		while left > 1e-9:
			factor = self.factor_at(t)
			nxt = next((b for b in bounds if b > t), None)
			room = (nxt - t) / factor if nxt is not None else float("inf")
			if left <= room:
				t += left * factor
				break
			left -= room
			t = nxt
		return round(t - depart)

	def average(self, start, end):
		"""Mean factor over [start, end), weighted by time. The solver uses this one number per technician."""
		if end <= start:
			return 1.0
		cuts = sorted({start, end, *(b for s, e, _ in self.periods for b in (s, e) if start < b < end)})
		total = sum((b - a) * self.factor_at(a) for a, b in pairwise(cuts))
		return total / (end - start)

	def as_rows(self):
		return [list(p) for p in self.periods]


def time_steps(start, end, step):
	"""Back-to-back (start, end) periods that cover [start, end), each `step` seconds long."""
	return [(a, min(a + step, end)) for a in range(start, end, step)]


def merge_periods(periods, factors, tolerance=0.03):
	"""Join neighbouring periods whose factors are about the same, so the table stays short.

	Returns [(start, end, factor)], with the factor averaged by duration."""
	merged = []
	for (start, end), factor in zip(periods, factors, strict=True):
		if (
			merged
			and merged[-1][1] == start
			and abs(merged[-1][3] / (merged[-1][1] - merged[-1][0]) - factor) <= tolerance
		):
			a, _, b, weighted = merged[-1]
			merged[-1] = (a, end, b, weighted + factor * (end - start))
		else:
			merged.append((start, end, factor, factor * (end - start)))
	return [(a, b, round(w / (b - a), 2)) for a, b, _, w in merged]
