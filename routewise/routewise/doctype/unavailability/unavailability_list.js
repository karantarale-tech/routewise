// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

frappe.listview_settings["Unavailability"] = {
	add_fields: ["reason"],
	get_indicator(doc) {
		const colors = { Leave: "blue", Training: "purple", Maintenance: "orange", Other: "gray" };
		return [__(doc.reason), colors[doc.reason] || "gray", `reason,=,${doc.reason}`];
	},
};
