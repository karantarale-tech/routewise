// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

frappe.listview_settings["Technician Route"] = {
	add_fields: ["status", "changed_after_publish"],
	get_indicator(doc) {
		if (doc.status === "Published" && doc.changed_after_publish)
			return [__("Changed, re-publish"), "orange", "changed_after_publish,=,1"];
		const colors = { Planned: "blue", Published: "green", Done: "gray" };
		return [__(doc.status), colors[doc.status] || "gray", `status,=,${doc.status}`];
	},
};
