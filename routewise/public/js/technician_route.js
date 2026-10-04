frappe.ui.form.on("Technician Route", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Show on map"), () => {
			frappe.db.get_value("Route Plan", frm.doc.route_plan, "depot").then((r) => {
				routewise.openDispatch({ date: frm.doc.plan_date, depot: r.message.depot, tech: frm.doc.technician });
			});
		});
	},
});
