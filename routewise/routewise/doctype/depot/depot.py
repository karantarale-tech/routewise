# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class Depot(Document):
	def validate(self):
		if self.address and not (self.latitude and self.longitude):
			lat, lng = frappe.db.get_value("Address", self.address, ["rw_latitude", "rw_longitude"]) or (
				None,
				None,
			)
			self.latitude, self.longitude = lat, lng
		if self.latitude and self.longitude and self.pin_status == "Not set":
			self.pin_status = "Found"
