// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// The technician's route, with an offline copy and a queue of status updates.
// Everything stored on the phone is kept per user: a shared phone never shows or sends another user's work.
import { toast } from "frappe-ui";
import { del, get, set } from "idb-keyval";
import { computed, reactive } from "vue";
import { call } from "@/lib/api";
import { boot } from "@/lib/boot";
import { useSocket } from "@/lib/socket";
import { isoDay } from "@/lib/time";

const ROUTE_KEY = `rw_route:${boot.user}`;
const OUTBOX_KEY = `rw_outbox:${boot.user}`;
const FAILED_KEY = `rw_failed:${boot.user}`;
// Older versions kept one route and one queue for whoever used the phone
const OLD_ROUTE_KEY = "rw_route";
const OLD_OUTBOX_KEY = "rw_outbox";
const DONE = ["Done", "Could not do"];

const state = reactive({
	route: null,
	loading: false,
	loaded: false,
	offline: false,
	error: "",
	pending: 0,
	failed: [],
	started: false,
});

const stops = computed(() => state.route?.stops || []);
const jobStops = computed(() => stops.value.filter((s) => s.type === "Job"));
const nextStop = computed(() => jobStops.value.find((s) => !DONE.includes(s.done_status)));
const doneCount = computed(
	() => jobStops.value.filter((s) => DONE.includes(s.done_status)).length
);

async function load() {
	state.loading = true;
	try {
		state.route = (await call("routewise.api.tech.get_my_route", {}, { get: true })) || null;
		state.offline = false;
		state.error = "";
		if (state.route) await set(ROUTE_KEY, JSON.parse(JSON.stringify(state.route)));
		else await del(ROUTE_KEY);
		await applyOutbox();
	} catch (e) {
		// Without signal, or while the server is down, show the last copy of this user's route
		if (e.status === 0 || e.status >= 500) {
			state.offline = e.status === 0;
			if (e.status) state.error = e.message;
			state.route = (await get(ROUTE_KEY)) || state.route;
			await applyOutbox();
		} else {
			state.error = e.message;
		}
	} finally {
		state.loading = false;
		state.loaded = true;
	}
}

// Load once when a page opens on its own (a reload or a link straight to a stop)
async function ensure() {
	start();
	if (!state.route && !state.loading) await load();
}

// Show queued updates on top of the loaded route, so the screen never goes backwards.
// Updates find their stop by job: dispatch edits make a new route with new stop numbers.
async function applyOutbox() {
	const queue = await outbox();
	state.pending = queue.length;
	for (const q of queue) {
		const stop = q.args.job
			? jobStops.value.find((s) => s.job_id === q.args.job)
			: q.args.route === state.route?.name && stops.value.find((s) => s.seq === q.args.seq);
		if (!stop) continue;
		if (q.method === "update_stop_status") stop.done_status = q.args.status;
		else if (q.method === "add_proof") showProof(stop, q.args.kind);
		else if (q.method === "running_late") stop.late_min = q.args.minutes;
	}
}

// Updates saved by an older version of the app have no method: they are status updates.
const outbox = async () =>
	((await get(OUTBOX_KEY)) || []).map((q, i) =>
		q.method ? q : { id: `old${i}`, method: "update_stop_status", args: q }
	);

// Adding and removing both read the queue, change it and write it back. One at a time, or a quick
// second tap is lost when the first one is written back.
let turn = Promise.resolve();
function changeOutbox(change) {
	turn = turn.then(async () => {
		const queue = change(await outbox());
		await set(OUTBOX_KEY, queue);
		state.pending = queue.length;
	});
	return turn;
}

// The queue of an older version has no owner. Its updates name their route, and the server only
// accepts a route of the signed-in user, so they move to this user's queue. The old route copy is dropped.
async function adoptOldStore() {
	const old = await get(OLD_OUTBOX_KEY);
	if (old?.length) {
		const entries = old.map((q, i) =>
			q.method ? q : { id: `old${i}`, method: "update_stop_status", args: q }
		);
		await changeOutbox((queue) => [...queue, ...entries]);
	}
	await del(OLD_OUTBOX_KEY);
	await del(OLD_ROUTE_KEY);
}

function showProof(stop, kind) {
	stop.proof = stop.proof || { photos: 0, signed: false };
	if (kind === "photo") stop.proof.photos += 1;
	else stop.proof.signed = true;
}

// Every change goes to the queue first, then to the server. Without signal it waits in the queue.
async function send(method, stop, args) {
	const entry = {
		id: newKey(),
		method,
		args: { route: state.route.name, seq: stop.seq, job: stop.job_id, ...args },
	};
	await changeOutbox((queue) => [...queue, entry]);
	await set(ROUTE_KEY, JSON.parse(JSON.stringify(state.route)));
	flush();
}

const stopAt = (seq) => stops.value.find((s) => s.seq === Number(seq));
const now = () => new Date().toISOString(); // UTC: the server turns it into its own time zone
const newKey = () => Math.random().toString(36).slice(2, 12).padEnd(8, "0");

async function setStatus(seq, status, note = "") {
	const stop = stopAt(seq);
	if (!stop) return;
	stop.done_status = status;
	await send("update_stop_status", stop, { status, note, at: now() });
}

// kind: 'photo' or 'signature'. data: a JPEG or PNG data URL.
async function addProof(seq, kind, data, signedBy = "") {
	const stop = stopAt(seq);
	if (!stop) return;
	showProof(stop, kind);
	await send("add_proof", stop, { kind, data, key: newKey(), signed_by: signedBy });
}

// Returns true when dispatch has it now, false when it waits in the queue for signal.
async function runningLate(seq, minutes) {
	const stop = stopAt(seq);
	if (!stop) return false;
	stop.late_min = minutes;
	await send("running_late", stop, { minutes });
	await flush();
	return state.pending === 0;
}

// Send the queue in order. Offline, a server fault or "too many requests": keep it and try again later.
// A lost session: keep it, stop, and sign in again (the API client sends the user to the login page).
// Any other refusal cannot succeed later: the entry moves to the failed list, which the technician sees.
let flushRun = null;
function flush() {
	flushRun = flushRun || sendQueue().finally(() => (flushRun = null));
	return flushRun;
}

async function sendQueue() {
	// Read the queue again each round: new entries arrive while one is on its way.
	for (let q = (await outbox())[0]; q; q = (await outbox())[0]) {
		try {
			await call(`routewise.api.tech.${q.method}`, q.args);
		} catch (e) {
			if (!e.status || e.status >= 500 || e.status === 429 || e.auth) break;
			await addFailed(q, e.message);
		}
		const sent = q.id;
		await changeOutbox((queue) => queue.filter((x) => x.id !== sent));
	}
}

// ---- updates the server refused ----
async function addFailed(q, error) {
	const { data, ...args } = q.args; // a photo is too big to keep only for showing an error
	const stop = jobStops.value.find((s) => s.job_id === args.job);
	const entry = {
		id: q.id,
		method: q.method,
		args,
		error,
		label: stop?.job?.customer_name || args.job || `Stop ${args.seq}`,
		at: now(),
	};
	state.failed = [...state.failed.filter((f) => f.id !== q.id), entry];
	await set(FAILED_KEY, JSON.parse(JSON.stringify(state.failed)));
	toast.error(`An update for ${entry.label} was not accepted: ${error}`);
}

async function dismissFailed(id) {
	state.failed = id ? state.failed.filter((f) => f.id !== id) : [];
	await set(FAILED_KEY, JSON.parse(JSON.stringify(state.failed)));
}

// Dispatch sees where the technician is while the app is open. At most one report in 30 seconds.
let lastReport = 0;
function reportPosition(lat, lng) {
	const today = state.route?.date === isoDay(new Date());
	if (!today || state.offline || Date.now() - lastReport < 30000) return;
	lastReport = Date.now();
	call("routewise.api.tech.report_position", { route: state.route.name, lat, lng }).catch(
		() => {}
	);
}

async function acknowledge() {
	try {
		await call("routewise.api.tech.acknowledge_route", { route: state.route.name });
		state.route.changed = false;
	} catch (e) {
		toast.error(e.message);
	}
}

async function start() {
	if (state.started) return;
	state.started = true;
	window.addEventListener("online", () => {
		flush().then(load);
	});
	setInterval(() => {
		if (!document.hidden) flush().then(load);
	}, 60000);
	// Dispatch published a new version of the route
	useSocket()?.on("routewise_route_changed", () => load());
	state.failed = (await get(FAILED_KEY)) || [];
	await adoptOldStore();
	flush();
}

// Sign out: remove this user's route copy and the offline pages. Unsent updates stay for the next sign-in.
async function logout() {
	try {
		await call("logout");
	} catch (e) {
		if (e.status === 0) return toast.error("You are offline. Sign out when you have signal.");
	}
	await clear();
	if (window.caches)
		await Promise.all(
			(await caches.keys()).filter((k) => k.startsWith("rw-")).map((k) => caches.delete(k))
		);
	window.location.href = "/login?redirect-to=/routewise/tech";
}

async function clear() {
	await del(ROUTE_KEY);
	state.route = null;
}

export const useTechRoute = () => ({
	state,
	stops,
	jobStops,
	nextStop,
	doneCount,
	load,
	ensure,
	setStatus,
	addProof,
	reportPosition,
	flush,
	acknowledge,
	runningLate,
	dismissFailed,
	start,
	logout,
	clear,
});
