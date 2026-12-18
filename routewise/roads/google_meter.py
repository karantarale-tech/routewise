# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Counts the matrix elements asked from Google this month, and stops at the limit set in Settings.

Google bills per element after a small free amount. The count is kept in the cache, per calendar month."""

import frappe
from frappe.utils import nowdate

from routewise.roads.google import BudgetError

KEEP_SECONDS = 45 * 24 * 3600


class Meter:
	def __init__(self, limit):
		self.limit = int(limit or 0)  # 0 = no limit

	@staticmethod
	def key():
		return f"rw:google:elements:{nowdate()[:7]}"

	def used(self):
		return int(frappe.cache.get(self._redis_key()) or 0)  # nosemgrep -- make_key adds the site prefix

	def take(self, elements):
		"""Count first, then check: two plans that ask at the same moment can never both pass the limit."""
		key = self._redis_key()
		total = frappe.cache.incrby(key, elements)
		frappe.cache.expire(key, KEEP_SECONDS)
		if self.limit and total > self.limit:
			frappe.cache.decrby(key, elements)
			raise BudgetError(
				f"The monthly Google limit of {self.limit:,} elements is used up ({total - elements:,} so far). "
				"Raise the limit in RouteWise Settings, or wait until next month."
			)

	def _redis_key(self):
		# a plain Redis counter (not a pickled cache value), so INCRBY works on it
		return frappe.cache.make_key(self.key())
