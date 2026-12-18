// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

frappe.listview_settings["Technician"] = {
	add_fields: ["active"],
	get_indicator(doc) {
		return doc.active
			? [__("Active"), "green", "active,=,1"]
			: [__("Not active"), "gray", "active,=,0"];
	},
};
