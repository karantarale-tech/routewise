// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { expect, test } from "@playwright/test";
import { api, creds, findPlannedDay, get, login, revision } from "./helpers";

let plan, day, depot;

test.beforeAll(async ({ browser }) => {
	const context = await browser.newContext();
	await login(context, creds.manager);
	const page = await context.newPage();
	await page.goto("/routewise/dispatch");
	({ plan, day, depot } = await findPlannedDay(page));
	await context.close();
});

test.beforeEach(async ({ page, context }) => {
	await login(context, creds.manager);
	await page.goto(`/routewise/dispatch?date=${day}&depot=${encodeURIComponent(depot)}`);
	await expect(page.getByLabel("Map of today's routes")).toBeVisible();
	await expect(page.locator("[data-job]").first()).toBeVisible();
});

test("shows technicians, stops, the timeline and plan totals", async ({ page }) => {
	await expect(page.locator('section[aria-label="Timeline"]')).toBeVisible();
	await expect(page.locator("dl").first()).toContainText("Planned");
	expect(await page.locator('[data-tech]:not([data-tech=""])').count()).toBeGreaterThan(1);
});

test("clicking a stop opens its card, and Escape closes it", async ({ page }) => {
	await page.locator("[data-job] button").first().click();
	await expect(page.getByRole("complementary", { name: "Job details" })).toBeVisible();
	await page.keyboard.press("Escape");
	await expect(page.getByRole("complementary", { name: "Job details" })).toBeHidden();
});

test("the shortcuts dialog opens with ?", async ({ page }) => {
	await page.keyboard.press("?");
	await expect(page.getByText("Keyboard shortcuts")).toBeVisible();
});

test("dragging a stop to another technician moves it, and Ctrl+Z puts it back", async ({
	page,
}) => {
	const before = await revision(page, plan);
	const lists = page.locator('[data-tech]:not([data-tech=""])');
	const handle = lists.nth(0).locator("[data-job] [data-handle]").first();
	const target = lists.nth(1).locator("[data-job]").first();
	const a = await handle.boundingBox(),
		b = await target.boundingBox();
	await page.mouse.move(a.x + 8, a.y + 8);
	await page.mouse.down();
	await page.mouse.move(a.x + 20, a.y + 20, { steps: 4 });
	await page.mouse.move(b.x + 40, b.y + 4, { steps: 12 });
	await page.mouse.up();
	await expect.poll(() => revision(page, plan)).toBeGreaterThan(before);
	await expect(page.getByRole("status").filter({ hasText: "Undo" })).toBeVisible();
	const moved = await revision(page, plan);
	await page.keyboard.press("Control+z");
	await expect.poll(() => revision(page, plan), { timeout: 20000 }).toBeGreaterThan(moved);
});

test("moving a job to a technician without the skill is refused", async ({ page }) => {
	const board = await get(page, "routewise.api.board.get_board", { plan });
	const withSkill = board.jobs.find((j) => j.skills.length && j.technician);
	const wrong = board.technicians.find(
		(t) =>
			t.name !== withSkill.technician && !withSkill.skills.every((s) => t.skills.includes(s))
	);
	test.skip(!wrong, "every technician has the skills in this data");
	const result = await api(page, "routewise.api.edit.move_jobs", {
		plan,
		revision: board.plan.revision,
		jobs: [withSkill.name],
		to_technician: wrong.name,
	});
	expect(result.ok).toBe(false);
	expect(result.blocked.map((b) => b.code)).toContain("SKILL_MISMATCH");
});
