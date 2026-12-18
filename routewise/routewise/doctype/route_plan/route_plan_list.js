// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

frappe.listview_settings["Route Plan"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {
			Draft: "gray",
			Planning: "orange",
			Planned: "blue",
			Failed: "red",
			Published: "green",
		};
		return [__(doc.status), colors[doc.status] || "gray", `status,=,${doc.status}`];
	},
};
