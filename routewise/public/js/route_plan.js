// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

frappe.ui.form.on("Route Plan", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Open in Dispatch"), () => {
			routewise.openDispatch({ date: frm.doc.plan_date, depot: frm.doc.depot });
		}).addClass("btn-primary");
	},
});
