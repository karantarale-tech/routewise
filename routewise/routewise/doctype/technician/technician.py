# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from routewise.planning.units import to_sec


class Technician(Document):
	def validate(self):
		self._check_hours()
		self._fill_home_pin()
		self._check_user()

	def on_update(self):
		"""Routes keep a copy of the login so permissions are cheap. Keep the copy in step."""
		if self.has_value_changed("user"):
			frappe.db.set_value(
				"Technician Route",
				{"technician": self.name},
				"user",
				self.user or None,
				update_modified=False,
			)

	def _check_hours(self):
		if not self.custom_hours:
			return
		if self.work_start and self.work_end and to_sec(self.work_start) >= to_sec(self.work_end):
			frappe.throw(_("Work start must be before work end."))
		if self.break_minutes and self.break_after and self.break_before:
			if to_sec(self.break_before) < to_sec(self.break_after):
				frappe.throw(_("The break window must end after it starts."))

	def _fill_home_pin(self):
		if self.home_address and not (self.home_latitude and self.home_longitude):
			lat, lng = frappe.db.get_value("Address", self.home_address, ["rw_latitude", "rw_longitude"]) or (
				None,
				None,
			)
			self.home_latitude, self.home_longitude = lat, lng
		needs_home = "Home" in (self.start_from, self.end_at)
		if needs_home and not (self.home_latitude and self.home_longitude):
			frappe.msgprint(
				_("No home pin yet. The depot is used until you set one."), indicator="orange", alert=True
			)

	def _check_user(self):
		if self.user and not frappe.db.exists(
			"Has Role", {"parent": self.user, "role": "RouteWise Technician"}
		):
			user = frappe.get_doc("User", self.user)
			user.add_roles("RouteWise Technician")
