# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class RouteWiseSettings(Document):
	def validate(self):
		self._map_key_must_not_be_a_server_key()

	def _map_key_must_not_be_a_server_key(self):
		"""The map key is sent to every browser. A key that also pays for routing must never go there."""
		key = (self.google_maps_browser_key or "").strip()
		if not key:
			return
		typed = self.google_api_key if self.google_api_key and set(self.google_api_key) != {"*"} else ""
		stored = self.get_password("google_api_key", raise_exception=False) or ""
		if key in (typed, stored):
			frappe.throw(
				_(
					"The Google key for the map must be a different key from the Google API key. "
					"The map key is sent to every browser, so limit it to the Map Tiles API and to your website address."
				)
			)
