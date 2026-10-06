// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

frappe.ui.form.on("Depot", {
	refresh(frm) {
		if (!frm.is_new()) routewise.pinButton(frm, "Depot", frm.doc.name);
	},
});
