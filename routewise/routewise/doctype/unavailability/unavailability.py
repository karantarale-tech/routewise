import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime


class Unavailability(Document):
	def validate(self):
		if get_datetime(self.to_datetime) <= get_datetime(self.from_datetime):
			frappe.throw(_("The end must be after the start."))
