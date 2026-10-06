// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { expect } from '@playwright/test';

export const creds = {
	manager: process.env.RW_E2E_MANAGER || 'rwtest.manager@example.com',
	tech: process.env.RW_E2E_TECH || 'rwtest.tech@example.com',
	password: process.env.RW_E2E_PASSWORD || 'Rw-test-9f3k!x',
};

export async function login(context, user) {
	const res = await context.request.post('/api/method/login', { form: { usr: user, pwd: creds.password } });
	expect(res.ok(), `login as ${user}`).toBeTruthy();
}

// Call a whitelisted method as the logged-in user (POST, with the CSRF token from the page).
export async function api(page, method, args = {}) {
	return page.evaluate(async ([m, a]) => {
		const res = await fetch(`/api/method/${m}`, {
			method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Frappe-CSRF-Token': window.csrf_token || '' }, body: JSON.stringify(a),
		});
		return (await res.json()).message;
	}, [method, args]);
}

export async function get(page, method, args = {}) {
	return page.evaluate(async ([m, a]) => {
		const q = new URLSearchParams(Object.entries(a).map(([k, v]) => [k, typeof v === 'object' ? JSON.stringify(v) : v]));
		return (await (await fetch(`/api/method/${m}?${q}`)).json()).message;
	}, [method, args]);
}

// Make sure the demo day exists and is planned. Returns its date.
export async function ensureDemoPlan(page) {
	let state = await get(page, 'routewise.api.setup.get_state');
	if (!state.demo_data_loaded) await api(page, 'routewise.api.setup.load_demo');
	const depots = await get(page, 'routewise.api.board.depots');
	const days = await get(page, 'routewise.api.board.day_strip', { start: new Date().toISOString().slice(0, 10), days: 14, depot: 'Demo Depot' });
	const day = days.find((d) => d.jobs > 0).date;
	const plan = await api(page, 'routewise.api.board.open_plan', { date: day, depot: depots[0].name });
	const board = await get(page, 'routewise.api.board.get_board', { plan });
	if (!board.routes.length) {
		await api(page, 'routewise.api.plan.run', { plan, mode: 'full' });
		await expect.poll(async () => (await get(page, 'routewise.api.board.get_board', { plan })).plan.status, { timeout: 60_000 }).toBe('Planned');
	}
	return { day, plan };
}

export const revision = async (page, plan) => (await get(page, 'routewise.api.board.get_board', { plan })).plan.revision;

// Put a technician's route back to "nothing done yet", so a test can run again.
export async function resetProgress(page, technician) {
	const routes = await get(page, 'frappe.client.get_list', { doctype: 'Technician Route', filters: { technician }, fields: ['name'], limit_page_length: 50 });
	for (const { name } of routes) {
		const doc = await get(page, 'frappe.client.get', { doctype: 'Technician Route', name });
		for (const stop of doc.stops) Object.assign(stop, { done_status: '', actual_arrive: null, actual_finish: null, late_min: 0, note: '' });
		await api(page, 'frappe.client.save', { doc });
		for (const stop of doc.stops.filter((x) => x.service_job)) {
			await api(page, 'frappe.client.set_value', { doctype: 'Service Job', name: stop.service_job, fieldname: 'status', value: 'Scheduled' });
		}
	}
}
