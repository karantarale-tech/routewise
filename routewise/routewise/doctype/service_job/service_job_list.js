// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

frappe.listview_settings["Service Job"] = {
	add_fields: ["status", "priority"],
	get_indicator(doc) {
		const colors = {
			Open: "gray",
			Planned: "blue",
			Scheduled: "light-blue",
			"On the way": "orange",
			"In progress": "orange",
			Done: "green",
			"Could not do": "red",
			Cancelled: "gray",
		};
		const label =
			doc.priority === "Urgent" && doc.status === "Open"
				? __("Open, urgent")
				: __(doc.status);
		return [
			label,
			doc.priority === "Urgent" && doc.status === "Open"
				? "red"
				: colors[doc.status] || "gray",
			`status,=,${doc.status}`,
		];
	},
};
