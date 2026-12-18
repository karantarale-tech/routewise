// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { expect, test } from "@playwright/test";
import { creds, login } from "./helpers";

// Every RouteWise Desk form and list must open without errors and without leftover scaffolding in the layout.
const DOCTYPES = [
	["Service Job", "service-job"],
	["Technician", "technician"],
	["Depot", "depot"],
	["Route Plan", "route-plan"],
	["Technician Route", "technician-route"],
	["Unavailability", "unavailability"],
	["Service Skill", "service-skill"],
	["Vehicle Type", "vehicle-type"],
	["Service Job Type", "service-job-type"],
	["Address", "address"],
];

test.describe("Desk forms and lists", () => {
	test.beforeEach(async ({ context }) => login(context, creds.manager));

	for (const [doctype, slug] of DOCTYPES) {
		test(`${doctype}: list, new form and a saved form open cleanly`, async ({ page }) => {
			const errors = [];
			page.on("pageerror", (e) => errors.push(e.message));
			page.on("console", (m) => {
				if (m.type() === "error" && !m.text().includes("socket.io")) errors.push(m.text());
			});

			await page.goto(`/desk/${slug}`);
			await expect(page.locator(".list-row-container, .no-result").first()).toBeVisible();

			await page.goto(`/desk/${slug}/new`);
			await page.waitForFunction(() => window.cur_frm && window.cur_frm.layout, null, {
				timeout: 15000,
			});
			const layout = await page.evaluate(() =>
				window.cur_frm.layout.sections.map((s) => ({
					label: s.df.label || "",
					hidden: s.wrapper.is(":hidden"),
					tables: s.fields_list
						.filter((f) => f.df.fieldtype === "Table" && !f.df.hidden)
						.map((f) => f.df.label),
				}))
			);
			for (const s of layout.filter((x) => !x.hidden)) {
				// a section heading must not repeat the label of the only table it holds
				if (s.label && s.tables.length === 1)
					expect(s.label, `${doctype}: section repeats its table label`).not.toBe(
						s.tables[0]
					);
			}
			// column breaks must not print a heading such as "Column Break" or "Location Col"
			const text = await page.locator(".layout-main-section").innerText();
			expect(text).not.toMatch(/Column Break|\\b\\w+ Col\\b/);

			const first = await page.evaluate(
				async (dt) =>
					(
						await (
							await fetch(
								`/api/method/frappe.client.get_list?doctype=${encodeURIComponent(
									dt
								)}&limit_page_length=1`
							)
						).json()
					).message?.[0]?.name,
				doctype
			);
			if (first) {
				await page.goto(`/desk/${slug}/${encodeURIComponent(first)}`);
				await page.waitForFunction(
					() => window.cur_frm && window.cur_frm.doc && !window.cur_frm.doc.__islocal,
					null,
					{ timeout: 15000 }
				);
			}
			expect(errors, errors.join("\n")).toEqual([]);
		});
	}

	test("RouteWise Settings opens with tabs and no setup flags on top", async ({ page }) => {
		await page.goto("/desk/routewise-settings");
		await page.waitForFunction(() => window.cur_frm && window.cur_frm.layout, null, {
			timeout: 15000,
		});
		await expect(page.getByRole("tab", { name: "Roads and map" })).toBeVisible();
		await expect(page.getByText("Setup Complete")).toHaveCount(0);
	});

	test("the Address form shows the RouteWise map pin section in place", async ({ page }) => {
		await page.goto("/desk/address/new");
		await page.waitForFunction(() => window.cur_frm && window.cur_frm.layout, null, {
			timeout: 15000,
		});
		const order = await page.evaluate(() =>
			window.cur_frm.meta.fields.map((f) => f.fieldname)
		);
		const i = order.indexOf("rw_section");
		expect(i).toBeGreaterThan(order.indexOf("links"));
		expect(order.slice(i, i + 6)).toEqual([
			"rw_section",
			"rw_latitude",
			"rw_longitude",
			"rw_pin_col",
			"rw_pin_status",
			"rw_pin_note",
		]);
	});
});
