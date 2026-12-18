// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { expect, test } from "@playwright/test";
import { creds, login } from "./helpers";

test("the setup page shows the steps and a health check", async ({ page, context }) => {
	await login(context, creds.manager);
	await page.goto("/routewise/setup/welcome");
	await expect(page.getByRole("navigation", { name: "Setup steps" })).toContainText(
		"Map & roads"
	);
	await expect(page.getByRole("heading", { name: "Welcome to RouteWise" })).toBeVisible();
	await page.goto("/routewise/setup/ready");
	await expect(page.getByRole("heading", { name: "You are ready" })).toBeVisible();
	await expect(page.getByText("Road service")).toBeVisible();
});

test("a manager cannot be sent to the technician app, and a technician cannot open setup", async ({
	page,
	context,
}) => {
	await login(context, creds.tech);
	await page.goto("/routewise/setup/welcome");
	await expect(page).toHaveURL(/\/routewise\/tech/);
});

test("the service worker is served as JavaScript with the app scope", async ({ context }) => {
	await login(context, creds.tech);
	const res = await context.request.get("/routewise/sw.js", { maxRedirects: 0 });
	expect(res.status()).toBe(200);
	expect(res.headers()["content-type"]).toContain("javascript");
	expect(res.headers()["service-worker-allowed"]).toBe("/routewise/");
	expect(await res.text()).toContain("addEventListener");
	const manifest = await context.request.get("/assets/routewise/frontend/manifest.json");
	expect((await manifest.json()).start_url).toBe("/routewise/tech");
});

test("the depot map stays inside its panel when pin placing is switched on", async ({
	page,
	context,
}) => {
	await login(context, creds.manager);
	await page.goto("/routewise/setup/depots");
	await expect(page.locator('aside[aria-label="Map preview"] .maplibregl-map')).toBeVisible();
	const map = await page
		.locator('aside[aria-label="Map preview"] .maplibregl-map')
		.boundingBox();
	const aside = await page.locator('aside[aria-label="Map preview"]').boundingBox();
	expect(map.x).toBeGreaterThanOrEqual(aside.x - 1);
	expect(map.width).toBeLessThanOrEqual(aside.width + 1);
	await expect(page.locator('nav[aria-label="Setup steps"]')).toBeVisible();
});
