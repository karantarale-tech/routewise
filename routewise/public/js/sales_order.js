// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

frappe.ui.form.on("Sales Order", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1) return;
		frappe.db
			.count("Service Job", { source_doctype: "Sales Order", source_name: frm.doc.name })
			.then((n) => {
				if (n) frm.dashboard.add_indicator(__("{0} service job(s)", [n]), "blue");
			});
		frm.add_custom_button(
			__("Create Service Jobs"),
			() => {
				frappe.confirm(
					__(
						"Create one Service Job for each item line? The delivery date of the line is the job date."
					),
					() =>
						frappe.call({
							method: "routewise.api.sources.create_jobs_from_sales_order",
							args: { sales_order: frm.doc.name },
							freeze: true,
							callback: (r) => {
								const { created, skipped } = r.message;
								let html = created.length
									? `<p>${__("Created {0} job(s):", [
											created.length,
									  ])}</p><ul>${created
											.map(
												(n) =>
													`<li><a href="/desk/service-job/${n}">${n}</a></li>`
											)
											.join("")}</ul>`
									: "";
								if (skipped.length)
									html += `<p>${__("Skipped:")}</p><ul>${skipped
										.map(
											(s) =>
												`<li>${frappe.utils.escape_html(s.item)}: ${
													s.reason
												}</li>`
										)
										.join("")}</ul>`;
								frappe.msgprint({
									title: __("Service Jobs"),
									message: html || __("Nothing to create."),
									indicator: created.length ? "green" : "orange",
								});
							},
						})
				);
			},
			__("RouteWise")
		);
	},
});
