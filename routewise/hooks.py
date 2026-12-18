# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

app_name = "routewise"
app_title = "RouteWise"
app_publisher = "Karan"
app_description = "Technician routing and scheduling for ERPNext"
app_email = "karantarale.01@gmail.com"
app_license = "agpl-3.0"
app_logo_url = "/assets/routewise/images/logo.svg"

required_apps = ["frappe", "erpnext"]

after_install = "routewise.install.after_install"
before_uninstall = "routewise.install.before_uninstall"
before_tests = "routewise.tests.bootstrap.before_tests"
after_migrate = [
	"routewise.install.ensure_settings",
	"routewise.install.ensure_indexes",
]

fixtures = [
	{"dt": "Custom Field", "filters": [["module", "=", "RouteWise"]]},
	{"dt": "Property Setter", "filters": [["module", "=", "RouteWise"]]},
]

doc_events = {
	"Address": {"validate": "routewise.roads.pins.on_address_validate"},
}

scheduler_events = {
	"cron": {
		"*/10 * * * *": ["routewise.roads.pins.find_missing_pins"],
		"*/15 * * * *": ["routewise.planning.auto.auto_plan_tomorrow"],
		"0 3 1 * *": ["routewise.api.traffic.refresh_monthly"],
	},
}

permission_query_conditions = {
	"Technician Route": "routewise.permissions.technician_route_conditions",
	"Service Job": "routewise.permissions.service_job_conditions",
}

has_permission = {
	"Technician Route": "routewise.permissions.technician_route_has_permission",
	"Service Job": "routewise.permissions.service_job_has_permission",
}

website_route_rules = [
	{"from_route": "/track/<token>", "to_route": "track"},
	{"from_route": "/routewise/<path:app_path>", "to_route": "routewise"},
	{"from_route": "/routewise", "to_route": "routewise"},
]

add_to_apps_screen = [
	{
		"name": "routewise",
		"logo": "/assets/routewise/images/logo.svg",
		"title": "RouteWise",
		"route": "/routewise",
		"has_permission": "routewise.permissions.check_app_permission",
	}
]

page_renderer = ["routewise.pwa.ServiceWorkerRenderer"]

app_include_js = "/assets/routewise/js/routewise_desk.js"

doctype_js = {
	"Address": "public/js/address.js",
	"Depot": "public/js/depot.js",
	"Technician": "public/js/technician.js",
	"Service Job": "public/js/service_job.js",
	"Sales Order": "public/js/sales_order.js",
	"Route Plan": "public/js/route_plan.js",
	"Technician Route": "public/js/technician_route.js",
}
