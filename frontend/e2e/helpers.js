// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { expect } from "@playwright/test";

// Logins for the test site (see docs/testing.md). The password has no default: set RW_E2E_PASSWORD.
export const creds = {
	manager: process.env.RW_E2E_MANAGER || "rw.manager@example.com",
	dispatcher: process.env.RW_E2E_DISPATCHER || "rw.dispatcher@example.com",
	tech: process.env.RW_E2E_TECH || "rw.tech1@example.com",
	password: process.env.RW_E2E_PASSWORD,
};

export async function login(context, user) {
	if (!creds.password)
		throw new Error("Set RW_E2E_PASSWORD to the password of the test logins.");
	const res = await context.request.post("/api/method/login", {
		form: { usr: user, pwd: creds.password },
	});
	expect(res.ok(), `login as ${user}`).toBeTruthy();
}

// Call a whitelisted method as the logged-in user (POST, with the CSRF token from the page).
export async function api(page, method, args = {}) {
	return page.evaluate(
		async ([m, a]) => {
			const res = await fetch(`/api/method/${m}`, {
				method: "POST",
				headers: {
					"Content-Type": "application/json",
					"X-Frappe-CSRF-Token":
						window.csrf_token || (window.frappe && frappe.csrf_token) || "",
				},
				body: JSON.stringify(a),
			});
			return (await res.json()).message;
		},
		[method, args]
	);
}

export async function get(page, method, args = {}) {
	return page.evaluate(
		async ([m, a]) => {
			const q = new URLSearchParams(
				Object.entries(a).map(([k, v]) => [
					k,
					typeof v === "object" ? JSON.stringify(v) : v,
				])
			);
			return (await (await fetch(`/api/method/${m}?${q}`)).json()).message;
		},
		[method, args]
	);
}

// The first day that has a plan in one of the given states. Works with any data set that has planned days.
export async function findPlannedDay(page, states = ["Planned", "Published"]) {
	const depots = await get(page, "routewise.api.board.depots");
	const start = new Date().toISOString().slice(0, 10);
	for (const depot of depots) {
		const days = await get(page, "routewise.api.board.day_strip", {
			start,
			days: 28,
			depot: depot.name,
		});
		const hit = days.find((d) => d.jobs > 0 && d.plan && states.includes(d.plan.status));
		if (hit) return { day: hit.date, depot: depot.name, plan: hit.plan.name };
	}
	throw new Error(
		"No planned day found. Plan a day on the test site first (see docs/testing.md)."
	);
}

export const revision = async (page, plan) =>
	(await get(page, "routewise.api.board.get_board", { plan })).plan.revision;

// Put a technician's routes back to "nothing done yet", so a test can run again.
export async function resetProgress(page, technician) {
	const routes = await get(page, "frappe.client.get_list", {
		doctype: "Technician Route",
		filters: { technician },
		fields: ["name"],
		limit_page_length: 50,
	});
	for (const { name } of routes) {
		const doc = await get(page, "frappe.client.get", { doctype: "Technician Route", name });
		for (const stop of doc.stops)
			Object.assign(stop, {
				done_status: "",
				actual_arrive: null,
				actual_finish: null,
				late_min: 0,
				note: "",
			});
		await api(page, "frappe.client.save", { doc });
		for (const stop of doc.stops.filter((x) => x.service_job)) {
			await api(page, "frappe.client.set_value", {
				doctype: "Service Job",
				name: stop.service_job,
				fieldname: "status",
				value: "Scheduled",
			});
		}
	}
}
