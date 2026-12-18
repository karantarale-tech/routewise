# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

from unittest import mock

from frappe.tests import UnitTestCase

from routewise.roads import geocode
from routewise.roads.openrouteservice import API_BASE, GEOCODE_BASE, OpenRouteService, public_base


class TestOpenRouteServiceHost(UnitTestCase):
	"""HeiGIT closed api.openrouteservice.org on 2026-11-24. The API is now under api.heigit.org."""

	def test_an_empty_address_uses_the_new_public_api(self):
		self.assertEqual(OpenRouteService("key").base, "https://api.heigit.org/openrouteservice")
		self.assertEqual(OpenRouteService("key", "").base, API_BASE)

	def test_the_old_address_saved_on_a_site_goes_to_the_new_api(self):
		self.assertEqual(public_base("https://api.openrouteservice.org/"), API_BASE)
		self.assertEqual(public_base("http://api.openrouteservice.org"), API_BASE)

	def test_your_own_server_is_kept(self):
		self.assertEqual(public_base("http://ors.internal:8082/ors/"), "http://ors.internal:8082/ors")

	def test_address_search_uses_the_new_pelias_path(self):
		answer = mock.Mock()
		answer.json.return_value = {"features": []}
		s = mock.Mock()
		s.get_password.return_value = "key"
		with mock.patch("routewise.roads.geocode.requests.get", return_value=answer) as get:
			geocode._ors("1 Main St", 2, None, s)
		self.assertEqual(get.call_args.args[0], f"{GEOCODE_BASE}/search")
		self.assertEqual(GEOCODE_BASE, "https://api.heigit.org/pelias/v1")
