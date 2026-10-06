# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe

from routewise.api import sources
from routewise.tests.test_plan_flow import PlanFlowCase


def line(name="r1", item="Pump", qty=2, uom="Nos", date="2031-03-03"):
	return frappe._dict(name=name, item_name=item, item_code=item, qty=qty, uom=uom, delivery_date=date)


def order(**kw):
	values = {
		"name": "SO-1",
		"customer": "C1",
		"company": "Co",
		"shipping_address_name": "A1",
		"customer_address": "A2",
		"delivery_date": "2031-04-04",
		"contact_phone": "",
		"contact_mobile": "555-0100\n555-0101",
	}
	values.update(kw)
	return frappe._dict(values)


class TestJobValues(PlanFlowCase):
	def values(self, so=None, row=None, **settings):
		return sources.job_values(so or order(), row or line(), frappe._dict(settings))

	def test_maps_one_line_to_one_job(self):
		v = self.values(default_depot="North", default_job_type="Repair")
		self.assertEqual(
			(v["customer"], v["address"], v["job_date"], v["depot"], v["job_type"]),
			("C1", "A1", "2031-03-03", "North", "Repair"),
		)
		self.assertEqual(v["description"], "Pump: 2 Nos (SO-1)")
		self.assertEqual(
			(v["source_doctype"], v["source_name"], v["source_row"]), ("Sales Order", "SO-1", "r1")
		)

	def test_line_date_wins_over_order_date(self):
		self.assertEqual(self.values(row=line(date="2031-05-05"))["job_date"], "2031-05-05")
		self.assertEqual(self.values(row=line(date=None))["job_date"], "2031-04-04")

	def test_shipping_address_wins_and_phone_takes_first_mobile_line(self):
		self.assertEqual(self.values(order(shipping_address_name=""))["address"], "A2")
		self.assertEqual(self.values()["contact_phone"], "555-0100")

	def test_reasons_for_skipping(self):
		why = sources._why_not
		self.assertIn("already", why(order(), line(), {"r1"}))
		self.assertIn("address", why(order(shipping_address_name="", customer_address=""), line(), set()))
		self.assertIn("delivery date", why(order(delivery_date=None), line(date=None), set()))
		self.assertIsNone(why(order(), line(), set()))


class TestCreateFromSalesOrder(PlanFlowCase):
	def real_order(self):
		"""A submitted Sales Order on this site that has an address and a delivery date on every line."""
		for name in frappe.get_all(
			"Sales Order", {"docstatus": 1}, pluck="name", order_by="creation desc", limit=40
		):
			so = frappe.get_doc("Sales Order", name)
			if (
				(so.shipping_address_name or so.customer_address)
				and so.items
				and all(r.delivery_date or so.delivery_date for r in so.items)
			):
				return so
		self.skipTest("No suitable submitted Sales Order on this site")

	def test_creates_one_job_per_line_and_is_safe_to_repeat(self):
		so = self.real_order()
		first = sources.create_jobs_from_sales_order(so.name)
		self.assertEqual(len(first["created"]), len(so.items))
		jobs = frappe.get_all(
			"Service Job", {"name": ["in", first["created"]]}, ["customer", "status", "source_name"]
		)
		self.assertTrue(
			all(j.customer == so.customer and j.status == "Open" and j.source_name == so.name for j in jobs)
		)
		again = sources.create_jobs_from_sales_order(so.name)
		self.assertEqual((again["created"], len(again["skipped"])), ([], len(so.items)))

	def test_a_draft_order_is_refused(self):
		draft = frappe.get_all("Sales Order", {"docstatus": 0}, pluck="name", limit=1)
		if not draft:
			self.skipTest("No draft Sales Order on this site")
		with self.assertRaises(frappe.ValidationError):
			sources.create_jobs_from_sales_order(draft[0])
