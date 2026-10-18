// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

frappe.ui.form.on("RouteWise Settings", {
	refresh(frm) {
		frm.add_custom_button(__("Open guided setup"), () => window.open("/routewise/setup", "_blank"));
		if (frappe.user.has_role(["System Manager", "RouteWise Manager"])) {
			const call = (method, msg) => frappe.call({ method, freeze: true, freeze_message: msg, callback: () => frappe.show_alert({ message: __("Started. This runs in the background and takes several minutes."), indicator: "blue" }, 8) });
			frm.add_custom_button(__("Load large US demo data"), () => frappe.confirm(__("Create 3 depots, 20 technicians and 15 days of planned jobs? This takes several minutes."), () => call("routewise.api.setup.load_large_demo", __("Starting…"))), __("Demo data"));
			frm.add_custom_button(__("Remove large US demo data"), () => frappe.confirm(__("Delete the large demo data?"), () => call("routewise.api.setup.remove_large_demo", __("Starting…"))), __("Demo data"));
		}
		if (frm.doc.traffic_mode && frm.doc.traffic_mode !== "Off") {
			frm.add_custom_button(__("Use typical rush hours"), () => {
				frm.clear_table("traffic_periods");
				[["07:00:00", "09:00:00", 1.3], ["16:00:00", "18:30:00", 1.4]].forEach(([a, b, f]) => frm.add_child("traffic_periods", { start_time: a, end_time: b, factor: f, source: "Manual" }));
				frm.refresh_field("traffic_periods");
				frm.dirty();
			}, __("Traffic"));
		}
		if (["HERE typical traffic", "Google typical traffic"].includes(frm.doc.traffic_mode)) {
			const google = frm.doc.traffic_mode === "Google typical traffic";
			const typed = google ? frm.doc.google_api_key : frm.doc.traffic_api_key;
			frm.add_custom_button(__(google ? "Update from Google" : "Update from HERE"), () => frappe.call({
				method: "routewise.api.traffic.update_traffic",
				args: { key: typed && !/^\*+$/.test(typed) ? typed : "" },
				freeze: true,
				freeze_message: __("Asking for typical traffic…"),
				callback: ({ message: r }) => {
					if (r.ok) {
						frappe.show_alert({ message: __("Updated {0} periods.", [r.periods.length]), indicator: "green" }, 8);
						frm.reload_doc();
					} else frappe.msgprint({ title: __("Traffic"), message: r.message, indicator: "red" });
				},
			}), __("Traffic"));
		}
		frm.add_custom_button(__("Clear saved road times"), () => frappe.confirm(__("Forget every saved road time? Plans will fetch them again from your road service."), () => frappe.call({
			method: "routewise.api.setup.clear_road_times",
			callback: () => { frappe.show_alert({ message: __("Saved road times cleared."), indicator: "green" }, 6); frm.reload_doc(); },
		})), __("Roads"));
		frm.add_custom_button(__("Test roads"), () => {
			frappe.call({
				method: "routewise.api.setup.test_roads",
				args: { road_engine: frm.doc.road_engine, engine_url: frm.doc.engine_url || "" },
				freeze: true,
				freeze_message: __("Asking the road service…"),
				callback: ({ message: r }) => {
					if (r.ok) frappe.show_alert({ message: __("Roads work: {0} min, {1} km for the test route.", [r.minutes, r.km]), indicator: "green" }, 8);
					else frappe.msgprint({ title: __("Road service"), message: r.message, indicator: "red" });
				},
			});
		});
	},
});
