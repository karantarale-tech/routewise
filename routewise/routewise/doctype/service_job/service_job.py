# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from routewise.planning.units import to_sec


class ServiceJob(Document):
	def validate(self):
		self._apply_job_type()
		self._check_window()
		self._fill_pin()

	def _apply_job_type(self):
		"""Copy defaults from the job type when the job has none of its own."""
		if not self.job_type:
			return
		jt = frappe.get_cached_doc("Service Job Type", self.job_type)
		if self.is_new() and (not self.duration_min or self.duration_min == 60) and jt.default_duration_min:
			self.duration_min = jt.default_duration_min
		if not self.skills:
			for row in jt.skills:
				self.append("skills", {"skill": row.skill})
		self.vehicle_type = self.vehicle_type or jt.vehicle_type

	def _check_window(self):
		if bool(self.window_from) != bool(self.window_to):
			frappe.throw(_("Set both window times, or neither."))
		if self.window_from and to_sec(self.window_from) >= to_sec(self.window_to):
			frappe.throw(_("The time window must end after it starts."))
		if (self.duration_min or 0) <= 0:
			frappe.throw(_("Duration must be more than zero."))

	def _fill_pin(self):
		if self.address and not (self.latitude and self.longitude):
			lat, lng = frappe.db.get_value("Address", self.address, ["rw_latitude", "rw_longitude"]) or (
				None,
				None,
			)
			self.latitude, self.longitude = lat, lng
