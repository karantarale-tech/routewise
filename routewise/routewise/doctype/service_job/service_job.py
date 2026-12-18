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

	def on_update(self):
		if self.status == "Cancelled" and self.has_value_changed("status"):
			self._leave_plan()

	def _leave_plan(self):
		"""A cancelled job leaves its plan, and its stop leaves every route.

		On a published route the technician would otherwise drive to a visit that is off. The route is marked
		changed, so dispatch sees that its times are from before, and the technician's app reloads."""
		plan = self.route_plan
		if not plan:
			return
		for name in frappe.get_all("Technician Route", {"route_plan": plan}, pluck="name"):
			route = frappe.get_doc("Technician Route", name)
			if route.status == "Published" and any(r.service_job == self.name for r in route.stops):
				route.changed_after_publish = 1
				if route.user:
					frappe.publish_realtime(
						"routewise_route_changed", {"plan": plan}, user=route.user, after_commit=True
					)
			_drop_stop(route, self.name)
		frappe.db.delete("Route Plan Not Planned", {"parent": plan, "service_job": self.name})
		self.db_set(
			{"route_plan": None, "technician": None, "planned_start": None, "planned_end": None, "locked": 0}
		)
		# Pages that show the plan must reload before their next edit.
		revision = frappe.db.get_value("Route Plan", plan, "revision", for_update=True) or 0
		frappe.db.set_value("Route Plan", plan, "revision", revision + 1, update_modified=False)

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


def _drop_stop(route, job):
	"""Take the job's stop off the route. The next leg loses its road line: it now starts somewhere else."""
	at = next((i for i, r in enumerate(route.stops) if r.service_job == job), None)
	if at is None:
		return
	if at + 1 < len(route.stops):
		route.stops[at + 1].leg_shape = route.stops[at + 1].leg_steps = None
	keep = [r for r in route.stops if r.service_job != job]
	for i, row in enumerate(keep, 1):
		row.seq = i
	route.set("stops", keep)
	route.job_count = sum(1 for r in keep if r.stop_type == "Job")
	route.save(ignore_permissions=True)
