// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { expect, test } from "@playwright/test";
import { creds, login } from "./helpers";

// Every page must open without a script error. A build can pass and still show a blank page,
// for example when a library update changes its API or needs a new setting.
// This test needs only one login that can see RouteWise, such as Administrator. It makes no records.
//   RW_E2E_USER   the login (default Administrator)     RW_E2E_PASSWORD   its password
const USER = process.env.RW_E2E_USER || "Administrator";

const SETUP_STEPS = [
	"welcome",
	"roads",
	"traffic",
	"depots",
	"hours",
	"skills",
	"technicians",
	"extras",
	"style",
	"jobs",
	"ready",
];

const PAGES = [
	{ path: "/routewise/dispatch" },
	{ path: "/routewise/insights" },
	...SETUP_STEPS.map((step) => ({ path: `/routewise/setup/${step}`, map: true })),
];

// Things that are not a fault of the app: the browser could not reach an outside service
// (map tiles, address search), or the realtime server is not running, as on a test site.
const IGNORED = [
	/Failed to load resource/i,
	/socket\.io/i,
	/WebSocket/i,
	/AJAXError/i,
	/net::ERR_/i,
	/NetworkError/i,
	/Failed to fetch/i,
];

test.describe("Pages open without script errors", () => {
	test.beforeEach(async ({ context }) => login(context, USER));

	for (const { path, map } of PAGES) {
		test(path, async ({ page }) => {
			const errors = [];
			page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
			page.on("console", (m) => {
				const text = m.text();
				if (m.type() === "error" && !IGNORED.some((re) => re.test(text)))
					errors.push(`console: ${text}`);
			});

			await page.goto(path);
			await expect(page.getByText("RouteWise", { exact: true }).first()).toBeVisible();
			// The map starts its worker when the style loads. A broken worker fails here, not in the build.
			if (map) await expect(page.locator("canvas.maplibregl-canvas").first()).toBeVisible();
			// Not "networkidle": a page keeps polling, so the network is never idle. Wait a fixed time instead.
			await page.waitForLoadState("load");
			await page.waitForTimeout(4000);

			expect(errors, `errors on ${path}`).toEqual([]);
			// Only the panels scroll. A taller page hides the top bar when the user scrolls it.
			const height = await page.evaluate(() => [
				document.scrollingElement.scrollHeight,
				innerHeight,
			]);
			expect(height[0], `page height on ${path} (window ${height[1]})`).toBeLessThanOrEqual(
				height[1]
			);
		});
	}
});
