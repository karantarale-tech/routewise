// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { expect, test } from '@playwright/test';
import { api, creds, ensureDemoPlan, get, login, resetProgress } from './helpers';

let plan, day;

test.beforeAll(async ({ browser }) => {
	const context = await browser.newContext();
	await login(context, creds.manager);
	const page = await context.newPage();
	await page.goto('/routewise/dispatch');
	({ plan, day } = await ensureDemoPlan(page));
	// Give the first technician the technician login, and publish.
	await api(page, 'frappe.client.set_value', { doctype: 'Technician', name: 'Demo Anna', fieldname: 'user', value: creds.tech });
	await api(page, 'routewise.api.plan.publish', { plan });
	await resetProgress(page, 'Demo Anna');
	await context.close();
});

test.use({ viewport: { width: 390, height: 844 }, hasTouch: true });

test('a technician sees only their route and can work through a stop, even offline', async ({ page, context }) => {
	await login(context, creds.tech);
	await page.goto('/routewise');
	await expect(page).toHaveURL(/\/routewise\/tech/);
	await expect(page.locator('h1')).toContainText('done');
	await expect(page.getByText('Next stop')).toBeVisible();

	await page.getByRole('button', { name: /On my way|I have arrived/ }).first().click();
	await context.setOffline(true);
	const arrived = page.getByRole('button', { name: 'I have arrived' });
	if (await arrived.count()) await arrived.click();
	await expect(page.getByText(/to sync/)).toBeVisible();
	await context.setOffline(false);
	await page.evaluate(() => window.dispatchEvent(new Event('online')));
	await expect(page.getByText(/to sync/)).toBeHidden({ timeout: 15_000 });
	const route = await get(page, 'routewise.api.tech.get_my_route');
	expect(route.technician).toBe('Demo Anna');
});

test('a technician cannot read the dispatch board data', async ({ page, context }) => {
	await login(context, creds.tech);
	await page.goto('/routewise/tech');
	const res = await page.evaluate(async (p) => (await fetch(`/api/method/routewise.api.board.get_board?plan=${p}`)).status, plan);
	expect(res).toBeGreaterThanOrEqual(400);
});
