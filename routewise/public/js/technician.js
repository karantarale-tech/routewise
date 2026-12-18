// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

frappe.ui.form.on("Technician", {
	refresh(frm) {
		if (!frm.is_new() && frm.doc.home_address)
			routewise.pinButton(frm, "Technician", frm.doc.name);
	},
});
