# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from routewise.customers import notify as customer
from routewise.planning import jobs, notify, weights
from routewise.planning.collect import STARTED

STYLE_FIELDS = ("w_driving", "w_important", "w_overtime", "w_even", "w_preferred")


def open_plan(date, depot):
	"""The plan for a day and depot. Makes it when missing. There is one plan per day and depot."""
	key = {"plan_date": date, "depot": depot}
	name = frappe.db.get_value("Route Plan", key)
	if name:
		return name
	try:
		return frappe.get_doc({"doctype": "Route Plan", **key}).insert().name
	except (frappe.DuplicateEntryError, frappe.ValidationError):
		# Someone else opened the same day a moment ago.
		name = frappe.db.get_value("Route Plan", key)
		if not name:
			raise
		return name


class RoutePlan(Document):
	def before_insert(self):
		s = frappe.get_cached_doc("RouteWise Settings")
		self.planning_style = self.planning_style or s.planning_style or "Balanced"
		self.time_limit_sec = self.time_limit_sec or s.time_limit_sec or 0  # 0 = automatic
		for field in STYLE_FIELDS:
			if self.get(field) is None:
				self.set(field, s.get(field))

	def validate(self):
		self.company = self.company or frappe.db.get_value("Depot", self.depot, "company")
		self._one_plan_per_day()
		self._apply_style()

	def after_insert(self):
		if not self.technicians:
			self._add_depot_technicians()
			self.save(ignore_permissions=True)

	def on_trash(self):
		"""Delete what belongs to the plan, and free its jobs."""
		for doctype in ("Technician Route", "Route Plan Snapshot"):
			for name in frappe.get_all(doctype, {"route_plan": self.name}, pluck="name"):
				frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
		mine = {"route_plan": self.name}
		# Reopen first: clearing the plan link would hide these jobs from the second step.
		frappe.db.set_value(
			"Service Job",
			{**mine, "status": ["in", ["Planned", "Scheduled"]]},
			"status",
			"Open",
			update_modified=False,
		)
		frappe.db.set_value(
			"Service Job",
			{**mine, "status": ["not in", list(STARTED)]},
			{"route_plan": None, "technician": None, "planned_start": None, "planned_end": None},
			update_modified=False,
		)
		# Started or finished work keeps its technician and times. Only the link to the deleted plan goes.
		frappe.db.set_value("Service Job", mine, "route_plan", None, update_modified=False)

	@frappe.whitelist(methods=["POST"])
	def plan_day(self, mode: str = "full"):
		self.check_permission("write")
		if mode not in jobs.MODES:
			frappe.throw(_("Unknown planning mode"))
		if jobs.recover_if_stuck(self.name):
			self.reload()
		if self.status == "Published" and mode == "full":
			frappe.throw(_("This plan is published. Use Re-plan to keep your changes."))
		if self.status == "Planning":
			frappe.throw(_("The plan is already being calculated."))
		return {"job": jobs.enqueue_plan(self.name, mode)}

	@frappe.whitelist(methods=["POST"])
	def cancel_plan(self):
		self.check_permission("write")
		jobs.cancel_plan(self.name)

	@frappe.whitelist(methods=["POST"])
	def publish(self):
		self.check_permission("write")
		jobs.recover_if_stuck(self.name)
		# Lock the plan row: an edit or a plan run that starts now waits until the publish is done.
		current = frappe.db.get_value(
			"Route Plan", self.name, ["status", "revision"], as_dict=True, for_update=True
		)
		if current.status == "Planning":
			frappe.throw(_("The plan is still being calculated. Try again in a moment."))
		if current.status not in ("Planned", "Published"):
			frappe.throw(_("Plan the day before you publish."))
		published = self._publish_routes()
		# A new revision: an edit made from the page as it was before the publish is refused.
		self.db_set({"status": "Published", "revision": (current.revision or 0) + 1})
		users = [user for user in published if user]
		for user in users:
			frappe.publish_realtime(
				"routewise_route_changed", {"plan": self.name}, user=user, after_commit=True
			)
		return {"routes": len(published), "without_login": len(published) - len(users)}

	@frappe.whitelist(methods=["POST"])
	def unlock_all(self):
		self.check_permission("write")
		frappe.db.set_value("Service Job", {"route_plan": self.name}, "locked", 0, update_modified=False)
		frappe.db.set_value(
			"Technician Route Stop",
			{"parenttype": "Technician Route", "parent": ["in", self._route_names()]},
			"locked",
			0,
		)

	def _publish_routes(self):
		"""Publish every new or changed route. Returns the login of each one (None: the technician has no login)."""
		users = []
		for name in self._route_names():
			route = frappe.get_doc("Technician Route", name)
			if route.status == "Published" and not route.changed_after_publish:
				continue
			changed = bool(route.changed_after_publish)
			route.db_set({"status": "Published", "changed_after_publish": 0, "acknowledged_on": None})
			self._schedule_jobs(route)
			customer.route_published(route)
			users.append(route.user or None)
			if route.user:
				notify.route_published(route, changed)
		return users

	def _schedule_jobs(self, route):
		"""Planned jobs become Scheduled. A job the technician already started keeps its status."""
		jobs_on_route = [s.service_job for s in route.stops if s.service_job]
		frappe.db.set_value(
			"Service Job",
			{"name": ["in", jobs_on_route or [""]], "status": ["in", ["Open", "Planned"]]},
			"status",
			"Scheduled",
			update_modified=False,
		)

	def _route_names(self):
		return frappe.get_all("Technician Route", {"route_plan": self.name}, pluck="name") or [""]

	def _one_plan_per_day(self):
		clash = frappe.db.exists(
			"Route Plan", {"plan_date": self.plan_date, "depot": self.depot, "name": ["!=", self.name]}
		)
		if clash:
			frappe.throw(
				_("There is already a plan for {0} at {1}: {2}").format(self.plan_date, self.depot, clash)
			)

	def _apply_style(self):
		if self.planning_style and self.planning_style != "Custom":
			preset = weights.preset(self.planning_style)
			for field, value in zip(STYLE_FIELDS, vars(preset).values(), strict=True):
				self.set(field, value)

	def _add_depot_technicians(self):
		for name in frappe.get_all("Technician", {"depot": self.depot, "active": 1}, pluck="name"):
			self.append("technicians", {"technician": name, "include": 1})
