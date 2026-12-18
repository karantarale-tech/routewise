// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

frappe.ui.form.on("Address", {
	refresh(frm) {
		if (frm.is_new()) return;
		routewise.pinButton(frm, "Address", frm.doc.name);
		frm.add_custom_button(
			__("Find pin automatically"),
			() => {
				frappe.call({
					method: "routewise.api.geo.find_pin_now",
					args: { address: frm.doc.name },
					freeze: true,
					callback: (r) => {
						frappe.show_alert({
							message: r.message.lat
								? __("Pin found")
								: __("No match. Set the pin on the map."),
							indicator: r.message.lat ? "green" : "orange",
						});
						frm.reload_doc();
					},
				});
			},
			__("RouteWise")
		);
		if (frm.doc.rw_pin_status === "Not found" || frm.doc.rw_pin_status === "Not set") {
			frm.dashboard.set_headline_alert(
				__("This address has no map pin. Jobs here cannot be planned."),
				"orange"
			);
		}
	},
});
