// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

frappe.ui.form.on("Service Job", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.address) routewise.pinButton(frm, "Service Job", frm.doc.name);
		frm.add_custom_button(
			__("Show on map"),
			() => {
				routewise.openDispatch({
					date: frm.doc.job_date,
					depot: frm.doc.depot || "",
					job: frm.doc.name,
				});
			},
			__("RouteWise")
		);
		if (!frm.doc.latitude || !frm.doc.longitude) {
			frm.dashboard.set_headline_alert(
				__("The address has no map pin, so this job cannot be planned yet."),
				"orange"
			);
		}
	},
});
