frappe.ui.form.on("Technician", {
	refresh(frm) {
		if (!frm.is_new() && frm.doc.home_address) routewise.pinButton(frm, "Technician", frm.doc.name);
	},
});
