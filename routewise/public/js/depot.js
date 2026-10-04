frappe.ui.form.on("Depot", {
	refresh(frm) {
		if (!frm.is_new()) routewise.pinButton(frm, "Depot", frm.doc.name);
	},
});
