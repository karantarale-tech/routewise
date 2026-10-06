// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// The technician's route, with an offline copy and a queue of status updates.
import { del, get, set } from 'idb-keyval';
import { computed, reactive } from 'vue';
import { call } from '@/lib/api';

const ROUTE_KEY = 'rw_route';
const OUTBOX_KEY = 'rw_outbox';
const DONE = ['Done', 'Could not do'];

const state = reactive({ route: null, loading: false, offline: false, error: '', pending: 0, started: false });

const stops = computed(() => state.route?.stops || []);
const jobStops = computed(() => stops.value.filter((s) => s.type === 'Job'));
const nextStop = computed(() => jobStops.value.find((s) => !DONE.includes(s.done_status)));
const doneCount = computed(() => jobStops.value.filter((s) => DONE.includes(s.done_status)).length);

async function load() {
	state.loading = true;
	try {
		state.route = (await call('routewise.api.tech.get_my_route', {}, { get: true })) || null;
		state.offline = false;
		state.error = '';
		if (state.route) await set(ROUTE_KEY, JSON.parse(JSON.stringify(state.route)));
		else await del(ROUTE_KEY);
		await applyOutbox();
	} catch (e) {
		if (e.status === 0) {
			state.offline = true;
			state.route = (await get(ROUTE_KEY)) || state.route;
			await applyOutbox();
		} else {
			state.error = e.message;
		}
	} finally {
		state.loading = false;
	}
}

// Show queued updates on top of the loaded route, so the screen never goes backwards.
async function applyOutbox() {
	const queue = (await get(OUTBOX_KEY)) || [];
	state.pending = queue.length;
	for (const q of queue) {
		const stop = stops.value.find((s) => s.seq === q.seq);
		if (stop && q.route === state.route?.name) stop.done_status = q.status;
	}
}

async function setStatus(seq, status, note = '') {
	const stop = stops.value.find((s) => s.seq === Number(seq));
	if (!stop) return;
	stop.done_status = status;
	const queue = (await get(OUTBOX_KEY)) || [];
	queue.push({ route: state.route.name, seq: Number(seq), status, note, at: new Date().toISOString().replace('T', ' ').slice(0, 19) });
	await set(OUTBOX_KEY, queue);
	state.pending = queue.length;
	await set(ROUTE_KEY, JSON.parse(JSON.stringify(state.route)));
	flush();
}

let flushing = false;
async function flush() {
	if (flushing) return;
	flushing = true;
	try {
		let queue = (await get(OUTBOX_KEY)) || [];
		while (queue.length) {
			const q = queue[0];
			try {
				await call('routewise.api.tech.update_stop_status', q);
			} catch (e) {
				if (e.status === 0) break; // still offline: keep the queue
				if (e.status && e.status < 500) { /* the server refused it: drop it, it cannot succeed */ } else break;
			}
			queue = queue.slice(1);
			await set(OUTBOX_KEY, queue);
		}
		state.pending = queue.length;
	} finally {
		flushing = false;
	}
}

const acknowledge = async () => {
	await call('routewise.api.tech.acknowledge_route', { route: state.route.name });
	state.route.changed = false;
};

const runningLate = (seq, minutes) => call('routewise.api.tech.running_late', { route: state.route.name, seq, minutes });

function start() {
	if (state.started) return;
	state.started = true;
	window.addEventListener('online', () => { flush().then(load); });
	setInterval(() => { if (!document.hidden) flush().then(load); }, 60000);
}

export const useTechRoute = () => ({ state, stops, jobStops, nextStop, doneCount, load, setStatus, flush, acknowledge, runningLate, start, clear: () => del(ROUTE_KEY) });
