# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Serve the PWA service worker from /routewise/sw.js so its scope covers /routewise/."""

import os

import frappe
from frappe.website.page_renderers.base_renderer import BaseRenderer
from werkzeug.wrappers import Response

SW_PATH = "routewise/sw.js"


class ServiceWorkerRenderer(BaseRenderer):
	def can_render(self):
		# The route rule for /routewise/<path> rewrites self.path to "routewise", so check the real request path.
		return frappe.local.request.path.strip("/") == SW_PATH

	def render(self):
		file = frappe.get_app_path("routewise", "public", "frontend", "sw.js")
		body = open(file, "rb").read() if os.path.exists(file) else b""
		headers = {"Service-Worker-Allowed": "/routewise/", "Cache-Control": "no-cache"}
		return Response(body, content_type="application/javascript", headers=headers)
