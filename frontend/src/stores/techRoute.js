// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// The technician's route, with an offline copy and a queue of status updates.
import { del, get, set } from 'idb-keyval';
import { computed, reactive } from 'vue';
import { call } from '@/lib/api';
import { isoDay } from '@/lib/time';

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
	const queue = await outbox();
	state.pending = queue.length;
	for (const q of queue) {
		const stop = stops.value.find((s) => s.seq === q.args.seq);
		if (!stop || q.args.route !== state.route?.name) continue;
		if (q.method === 'update_stop_status') stop.done_status = q.args.status;
		else if (q.method === 'add_proof') showProof(stop, q.args.kind);
	}
}

// Updates saved by an older version of the app have no method: they are status updates.
const outbox = async () => ((await get(OUTBOX_KEY)) || []).map((q, i) => (q.method ? q : { id: `old${i}`, method: 'update_stop_status', args: q }));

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

function showProof(stop, kind) {
	stop.proof = stop.proof || { photos: 0, signed: false };
	if (kind === 'photo') stop.proof.photos += 1;
	else stop.proof.signed = true;
}

// Every change goes to the queue first, then to the server. Without signal it waits in the queue.
async function send(method, args) {
	const entry = { id: newKey(), method, args: { route: state.route.name, ...args } };
	await changeOutbox((queue) => [...queue, entry]);
	await set(ROUTE_KEY, JSON.parse(JSON.stringify(state.route)));
	flush();
}

const stopAt = (seq) => stops.value.find((s) => s.seq === Number(seq));
const now = () => new Date().toISOString(); // UTC: the server turns it into its own time zone
const newKey = () => Math.random().toString(36).slice(2, 12).padEnd(8, '0');

async function setStatus(seq, status, note = '') {
	const stop = stopAt(seq);
	if (!stop) return;
	stop.done_status = status;
	await send('update_stop_status', { seq: Number(seq), status, note, at: now() });
}

// kind: 'photo' or 'signature'. data: a JPEG or PNG data URL.
async function addProof(seq, kind, data, signedBy = '') {
	const stop = stopAt(seq);
	if (!stop) return;
	showProof(stop, kind);
	await send('add_proof', { seq: Number(seq), kind, data, key: newKey(), signed_by: signedBy });
}

let flushing = false;
async function flush() {
	if (flushing) return;
	flushing = true;
	try {
		// Read the queue again each round: new entries arrive while one is on its way.
		for (let q = (await outbox())[0]; q; q = (await outbox())[0]) {
			try {
				await call(`routewise.api.tech.${q.method}`, q.args);
			} catch (e) {
				// Offline or a server fault: keep the queue. A refusal (4xx) cannot succeed later: drop it.
				if (!e.status || e.status >= 500) break;
			}
			const sent = q.id;
			await changeOutbox((queue) => queue.filter((x) => x.id !== sent));
		}
	} finally {
		flushing = false;
	}
}

// Dispatch sees where the technician is while the app is open. At most one report in 30 seconds.
let lastReport = 0;
function reportPosition(lat, lng) {
	const today = state.route?.date === isoDay(new Date());
	if (!today || state.offline || Date.now() - lastReport < 30000) return;
	lastReport = Date.now();
	call('routewise.api.tech.report_position', { route: state.route.name, lat, lng }).catch(() => {});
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

export const useTechRoute = () => ({ state, stops, jobStops, nextStop, doneCount, load, setStatus, addProof, reportPosition, flush, acknowledge, runningLate, start, clear: () => del(ROUTE_KEY) });
