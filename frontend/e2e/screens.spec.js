// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { creds, findPlannedDay, login } from "./helpers";

// Every app screen, in light and dark, at four widths: no sideways scroll, no console errors,
// no translucent surfaces, and no serious accessibility violations.
const SIZES = {
	desktop: { width: 1366, height: 768 },
	wide: { width: 1920, height: 1000 },
	tablet: { width: 768, height: 1024 },
	phone: { width: 390, height: 844 },
};
let target;

test.beforeAll(async ({ browser }) => {
	const context = await browser.newContext();
	await login(context, creds.manager);
	const page = await context.newPage();
	await page.goto("/routewise/dispatch");
	target = await findPlannedDay(page);
	await context.close();
});

async function open(browser, user, size, theme, path) {
	const context = await browser.newContext({
		viewport: SIZES[size],
		hasTouch: size === "phone",
	});
	await context.addInitScript((t) => {
		try {
			localStorage.setItem("rw_theme", t);
		} catch (e) {
			/* ignore */
		}
	}, theme);
	await login(context, user);
	const page = await context.newPage();
	const errors = [];
	page.on("pageerror", (e) => errors.push(e.message));
	page.on("console", (m) => {
		if (m.type() === "error" && !m.text().includes("socket.io")) errors.push(m.text());
	});
	await page.goto(path, { waitUntil: "networkidle" });
	await page.waitForTimeout(1500);
	return { context, page, errors };
}

const noSidewaysScroll = async (page) =>
	expect(
		await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
	).toBeLessThanOrEqual(1);

for (const theme of ["light", "dark"]) {
	for (const size of Object.keys(SIZES)) {
		test(`Dispatch, ${size}, ${theme}`, async ({ browser }) => {
			const { context, page, errors } = await open(
				browser,
				creds.manager,
				size,
				theme,
				`/routewise/dispatch?date=${target.day}&depot=${encodeURIComponent(target.depot)}`
			);
			await noSidewaysScroll(page);
			// panels and cards are solid: no background with alpha
			const see_through = await page.evaluate(
				() =>
					[...document.querySelectorAll("aside, section, header, [role=status]")].filter(
						(e) =>
							/rgba\\(.*,\\s*0?\\.\\d+\\)/.test(getComputedStyle(e).backgroundColor)
					).length
			);
			expect(see_through, "translucent panels").toBe(0);
			expect(errors).toEqual([]);
			await page.screenshot({ path: `test-results/dispatch-${size}-${theme}.png` });
			await context.close();
		});
	}
	for (const step of ["welcome", "roads", "depots", "technicians", "ready"]) {
		test(`Setup ${step}, phone and desktop, ${theme}`, async ({ browser }) => {
			for (const size of ["phone", "desktop"]) {
				const { context, page, errors } = await open(
					browser,
					creds.manager,
					size,
					theme,
					`/routewise/setup/${step}`
				);
				await noSidewaysScroll(page);
				expect(errors).toEqual([]);
				await context.close();
			}
		});
	}
}

test("accessibility: no serious violations on Dispatch, setup and the technician app", async ({
	browser,
}) => {
	for (const [user, path, size] of [
		[
			creds.manager,
			`/routewise/dispatch?date=${target.day}&depot=${encodeURIComponent(target.depot)}`,
			"desktop",
		],
		[creds.manager, "/routewise/setup/welcome", "desktop"],
		[creds.tech, "/routewise/tech", "phone"],
	]) {
		for (const theme of ["light", "dark"]) {
			const { context, page } = await open(browser, user, size, theme, path);
			const result = await new AxeBuilder({ page })
				.exclude(".maplibregl-map")
				.withTags(["wcag2a", "wcag2aa"])
				.analyze();
			const serious = result.violations
				.filter((v) => ["serious", "critical"].includes(v.impact))
				.map((v) => `${v.id}: ${v.nodes.length} (${v.help})`);
			expect(serious, `${path} ${theme}`).toEqual([]);
			await context.close();
		}
	}
});
