// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// Small helpers shared by the RouteWise form scripts.
window.routewise = {
	openPin(doctype, name) {
		window.open(
			`/routewise/pin?doctype=${encodeURIComponent(doctype)}&name=${encodeURIComponent(
				name
			)}`,
			"_blank"
		);
	},
	openDispatch(params) {
		window.open(`/routewise/dispatch?${new URLSearchParams(params)}`, "_blank");
	},
	pinButton(frm, doctype, name) {
		frm.add_custom_button(
			__("Set map pin"),
			() => {
				routewise.openPin(doctype, name);
				// Refresh when the user comes back from the pin page.
				$(window).one("focus", () => frm.reload_doc());
			},
			__("RouteWise")
		);
	},
};
