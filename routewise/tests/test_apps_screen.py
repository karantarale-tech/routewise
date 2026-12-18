# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase

from routewise.permissions import check_app_permission


class TestAppsScreenTile(IntegrationTestCase):
	def user(self, email, roles):
		doc = frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": "Tile", "send_welcome_email": 0}
		).insert(ignore_permissions=True)
		doc.add_roles(*roles)
		return doc.name

	def as_user(self, name):
		self.addCleanup(frappe.set_user, frappe.session.user)
		frappe.set_user(name)

	def test_a_user_without_a_routewise_role_does_not_see_the_tile(self):
		self.as_user(self.user("rw.tile.none@example.com", []))
		self.assertIs(check_app_permission(), False)

	def test_a_dispatcher_sees_the_tile(self):
		self.as_user(self.user("rw.tile.dispatcher@example.com", ["RouteWise Dispatcher"]))
		self.assertIs(check_app_permission(), True)

	def test_a_technician_sees_the_tile(self):
		self.as_user(self.user("rw.tile.tech@example.com", ["RouteWise Technician"]))
		self.assertIs(check_app_permission(), True)
