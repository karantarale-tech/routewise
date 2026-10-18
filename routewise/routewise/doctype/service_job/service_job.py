# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from routewise.planning.units import to_sec
from routewise.roads.pins import queue_lookup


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
		"""Take the pin from the address. If the address has none yet, look it up in the background."""
		if not self.address or (self.latitude and self.longitude):
			return
		row = frappe.db.get_value("Address", self.address, ["rw_latitude", "rw_longitude", "rw_pin_status"])
		lat, lng, status = row or (None, None, None)
		self.latitude, self.longitude = lat, lng
		if (
			not lat
			and status in ("Not set", None, "")
			and frappe.db.get_single_value("RouteWise Settings", "setup_complete")
		):
			queue_lookup(self.address)
