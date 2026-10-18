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
		return int(frappe.cache.get_value(self.key()) or 0)

	def take(self, elements):
		used = self.used()
		if self.limit and used + elements > self.limit:
			raise BudgetError(
				f"The monthly Google limit of {self.limit:,} elements is used up ({used:,} so far). "
				"Raise the limit in RouteWise Settings, or wait until next month."
			)
		frappe.cache.set_value(self.key(), used + elements, expires_in_sec=KEEP_SECONDS)
