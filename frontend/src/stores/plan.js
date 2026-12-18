// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// State and actions for the Dispatch screen. One module-level store: the screen is a singleton.
import { toast } from "frappe-ui";
import { computed, reactive } from "vue";
import { call } from "@/lib/api";
import { colorFor } from "@/lib/colors";
import { along } from "@/lib/geo";
import { decode } from "@/lib/polyline";
import { useSocket } from "@/lib/socket";
import { addDays, isoDay, mondayOf, toSec } from "@/lib/time";

const state = reactive({
	date: isoDay(new Date()),
	depot: "",
	depots: [],
	plan: null,
	routes: [],
	notPlanned: [],
	technicians: [],
	jobs: [],
	traffic: [],
	stripStart: "",
	attribution: "",
	loading: false,
	error: "", // the day could not be loaded: the screen offers Retry
	busy: false, // a plan run or edit is in progress
	weekRun: false, // Plan week is running. It spans several plans, so the plan status cannot show it
	progress: null, // {phase, pct}
	days: [],
	selected: new Set(), // selected job ids
	focusTech: "",
	hoverJob: "",
	openJob: "",
	scrubSec: null, // time-of-day scrubber, seconds
	live: {}, // technician -> {lat, lng, at}: where the technician app last was
	lastResult: null, // {text, undo} for the toast
});

// Compare plans: the same day solved in every planning style
const compare = reactive({ open: false, loading: false, data: null, error: "" });

const jobIndex = computed(() => Object.fromEntries(state.jobs.map((j) => [j.name, j])));
const colors = computed(() => {
	const names = state.technicians.map((t) => t.name).sort();
	return Object.fromEntries(
		state.technicians.map((t) => [t.name, colorFor(names.indexOf(t.name), t.color)])
	);
});
const onRoute = computed(
	() => new Set(state.routes.flatMap((r) => r.stops.filter((s) => s.job).map((s) => s.job)))
);
const unplannedJobs = computed(() =>
	state.jobs.filter((j) => !onRoute.value.has(j.name) && j.status !== "Cancelled")
);
const revision = computed(() => state.plan?.revision ?? 0);
const solving = computed(() => state.busy);
// Other days that have jobs but no plan yet
const plannableDays = computed(() =>
	state.days.filter(
		(d) =>
			d.jobs > 0 &&
			d.date !== state.date &&
			(!d.plan || ["Draft", "Failed"].includes(d.plan.status))
	)
);

async function init() {
	const q = new URLSearchParams(window.location.search);
	if (q.get("date")) state.date = q.get("date");
	if (q.get("depot")) state.depot = q.get("depot");
	state.stripStart = mondayOf(state.date);
	active = true;
	state.error = "";
	state.loading = true;
	try {
		state.depots = await call("routewise.api.board.depots", {}, { get: true });
	} catch (e) {
		state.error = e.message;
		toast.error(e.message);
		return;
	} finally {
		state.loading = false;
	}
	state.depot = state.depot || window.default_depot || state.depots[0]?.name || "";
	listen();
	await openDay();
	if (q.get("job")) state.openJob = q.get("job");
	if (q.get("tech")) state.focusTech = q.get("tech");
}

// Leaving Dispatch: stop the timers and the realtime handlers, and leave the plan's room.
let active = false;
function stop() {
	active = false;
	clearInterval(pollTimer);
	clearInterval(dayTimer);
	pollTimer = dayTimer = null;
	const socket = useSocket();
	if (socket && listening) {
		for (const [event, handler] of Object.entries(handlers)) socket.off(event, handler);
		if (room) socket.emit("doc_unsubscribe", "Route Plan", room);
	}
	listening = false;
	room = "";
}

async function openDay() {
	if (!state.depot) return;
	state.loading = true;
	try {
		const name = await call("routewise.api.board.open_plan", {
			date: state.date,
			depot: state.depot,
		});
		await load(name);
		state.error = "";
		refreshDays();
	} catch (e) {
		state.error = e.message;
		toast.error(e.message);
	} finally {
		state.loading = false;
	}
}

async function load(name = state.plan?.name) {
	if (!name) return;
	const b = await call("routewise.api.board.get_board", { plan: name }, { get: true });
	state.plan = b.plan;
	state.routes = b.routes;
	state.notPlanned = b.not_planned;
	state.technicians = b.technicians;
	state.jobs = b.jobs;
	state.traffic = b.traffic || [];
	state.attribution = b.attribution || "";
	state.live = Object.fromEntries(
		b.routes.filter((r) => r.position).map((r) => [r.technician, r.position])
	);
	state.busy = b.plan.status === "Planning";
	if (!state.busy) state.progress = null;
	subscribe(b.plan.name);
	syncPolling();
}

// Realtime events for a plan go to its document room: join it, and leave the previous one.
let room = "";
function subscribe(name) {
	const socket = useSocket();
	if (!socket || !active || room === name) return;
	if (room) socket.emit("doc_unsubscribe", "Route Plan", room);
	socket.emit("doc_subscribe", "Route Plan", name);
	room = name;
}

// Safety net: while a run is in progress, ask the server every 3 s in case an event was missed.
let pollTimer = null;
function syncPolling() {
	if (state.busy && !pollTimer && active) {
		pollTimer = setInterval(async () => {
			await load().catch(() => {}); // a missed poll is tried again in 3 s
			if (!state.busy) refreshDays();
		}, 3000);
	} else if (!state.busy && pollTimer) {
		clearInterval(pollTimer);
		pollTimer = null;
	}
}

async function refreshDays() {
	try {
		state.days = await call(
			"routewise.api.board.day_strip",
			{ start: state.stripStart || mondayOf(state.date), days: 28, depot: state.depot },
			{ get: true }
		);
	} catch (e) {
		return; // the strip keeps its last state; the next refresh tries again
	}
	watchDays();
}

// While other days are being planned, keep the strip fresh.
let dayTimer = null;
function watchDays() {
	const planning = state.days.some((d) => d.plan?.status === "Planning");
	if (planning && !dayTimer && active) dayTimer = setInterval(refreshDays, 5000);
	else if (!planning && dayTimer) {
		clearInterval(dayTimer);
		dayTimer = null;
	}
}

async function planOtherDays() {
	const dates = plannableDays.value.map((d) => d.date);
	if (!dates.length) return;
	try {
		const started = await call("routewise.api.plan.run_days", { depot: state.depot, dates });
		toast.success(
			`Planning ${started.length} day${
				started.length === 1 ? "" : "s"
			}. The day strip shows progress.`
		);
		await refreshDays();
	} catch (e) {
		toast.error(e.message);
	}
}

function setStripStart(iso) {
	state.stripStart = iso;
	refreshDays();
}

function setDay(iso) {
	state.date = iso;
	state.selected = new Set();
	state.openJob = "";
	openDay();
}

// ---- plan runs ----
async function run(mode) {
	state.busy = true;
	state.progress = { phase: "collect", pct: 2 };
	try {
		await call("routewise.api.plan.run", { plan: state.plan.name, mode });
		state.plan.status = "Planning";
		syncPolling();
	} catch (e) {
		state.busy = false;
		state.progress = null;
		toast.error(e.message);
	}
}

async function cancel() {
	try {
		await call("routewise.api.plan.cancel", { plan: state.plan.name });
	} catch (e) {
		toast.error(e.message);
	}
}

async function redrawRoads() {
	try {
		await call("routewise.api.plan.redraw_roads", { plan: state.plan.name });
		toast.info("Redrawing the roads. This takes a moment.");
		setTimeout(load, 8000);
	} catch (e) {
		toast.error(e.message);
	}
}

// ---- plan week ----
async function planWeek(days) {
	state.weekRun = true;
	state.progress = { phase: "collect", pct: 2 };
	try {
		await call("routewise.api.plan.plan_week", {
			depot: state.depot,
			start: state.date,
			days,
		});
	} catch (e) {
		state.weekRun = false;
		state.progress = null;
		toast.error(e.message);
	}
}

async function weekEvent(d) {
	if (d.depot !== state.depot) return;
	if (!d.status) {
		state.progress = d;
		return;
	}
	state.weekRun = false;
	state.progress = null;
	if (d.status === "Failed") toast.error(d.error || "Planning failed");
	else toast.success(`Planned ${d.plans.length} days together`);
	await openDay();
	refreshDays();
}

// ---- compare plans ----
async function openCompare() {
	compare.open = true;
	compare.error = "";
	const saved = await call(
		"routewise.api.plan.alternatives",
		{ plan: state.plan.name },
		{ get: true }
	);
	compare.data = saved?.revision === revision.value ? saved : null;
	if (!compare.data) await startCompare();
}

async function startCompare() {
	compare.loading = true;
	compare.error = "";
	compare.data = null;
	try {
		await call("routewise.api.plan.compare_plans", { plan: state.plan.name });
	} catch (e) {
		compare.loading = false;
		compare.error = e.message;
	}
}

async function useAlternative(index) {
	const done = await edit("apply_alternative", { index }, "Applied a compared plan");
	if (done) compare.open = false;
	return done;
}

async function publish() {
	try {
		const r = await call("routewise.api.plan.publish", { plan: state.plan.name });
		const n = (count, word) => `${count} ${word}${count === 1 ? "" : "s"}`;
		if (r.without_login)
			toast.warning(
				`Published ${n(r.routes, "route")}. ${n(
					r.without_login,
					"technician"
				)} without a login cannot open the app: add a login on the Technician.`
			);
		else
			toast.success(
				r.routes
					? `Published ${n(r.routes, "route")}`
					: "Nothing changed since the last publish"
			);
		await load();
	} catch (e) {
		toast.error(e.message);
	}
}

async function unlockAll() {
	try {
		await call("routewise.api.plan.unlock_all", { plan: state.plan.name });
		await load();
	} catch (e) {
		toast.error(e.message);
	}
}

// ---- edits: every path (map, list, timeline, card) ends here ----
async function edit(method, args, summary) {
	try {
		const before = state.plan.drive_min;
		const r = await call(`routewise.api.edit.${method}`, {
			plan: state.plan.name,
			revision: revision.value,
			...args,
		});
		if (!r.ok) return explainBlocked(r.blocked);
		await load();
		const delta = state.plan.drive_min - before;
		state.lastResult = {
			text: `${summary}${delta ? ` (${delta > 0 ? "+" : ""}${delta} min driving)` : ""}`,
			at: Date.now(),
		};
		refreshDays();
		return r;
	} catch (e) {
		toast.error(e.message);
		await load();
	}
}

const move = (jobs, technician, position = -1, force = false) =>
	edit(
		"move_jobs",
		{ jobs, to_technician: technician, position, force },
		`Moved ${jobs.length} job${jobs.length > 1 ? "s" : ""} to ${technician}`
	);
const remove = (jobs) => edit("remove_jobs", { jobs }, "Removed from the plan");
const setLocked = (jobs, locked) =>
	edit("set_locked", { jobs, locked }, locked ? "Locked" : "Unlocked");
const undo = () => edit("undo", {}, "Undone");
const redo = () => edit("redo", {}, "Redone");

const bestPosition = (job, technician) =>
	call(
		"routewise.api.edit.best_position",
		{ plan: state.plan.name, job, technician },
		{ get: true }
	);

const BLOCK_TEXT = {
	SKILL_MISMATCH: "the technician does not have the skills",
	VEHICLE_TYPE_MISMATCH: "the vehicle type does not match",
	WINDOW_VIOLATION: "the time window would be missed",
	SHIFT_LIMIT: "it would run past the working day",
	MAX_JOBS: "the job limit for the day is reached",
	ALREADY_STARTED: "the technician already started or finished a job this would move",
	NOTHING_TO_UNDO: "there is nothing to undo",
	NOTHING_TO_REDO: "there is nothing to redo",
};

function explainBlocked(blocked = []) {
	const why = [...new Set(blocked.map((b) => BLOCK_TEXT[b.code] || b.code))].join(", ");
	toast.error(`Not possible: ${why}`);
	state.lastBlocked = blocked;
	return null;
}

// ---- realtime ----
const handlers = {
	connect: () => {
		room = "";
		if (state.plan) subscribe(state.plan.name);
	},
	routewise_progress: (d) => {
		if (d.plan === state.plan?.name) state.progress = d;
	},
	routewise_done: async (d) => {
		if (d.plan !== state.plan?.name) return;
		state.busy = false;
		await reload();
		refreshDays();
		if (d.status === "Failed") toast.error(state.plan.last_error || "Planning failed");
		else toast.success(`Planned ${state.plan.jobs_planned} of ${state.plan.jobs_total} jobs`);
	},
	routewise_week: weekEvent,
	routewise_alternatives: (d) => {
		if (d.plan !== state.plan?.name || (!d.summary && !d.error)) return;
		compare.loading = false;
		compare.error = d.error || "";
		compare.data = d.summary || null;
	},
	routewise_plan_updated: (d) => {
		if (d.plan === state.plan?.name && d.revision !== revision.value && d.by !== window.user)
			reload();
	},
	routewise_stop_status: () => reload(),
	routewise_position: (d) => {
		if (state.routes.some((r) => r.name === d.route))
			state.live = { ...state.live, [d.technician]: d };
	},
};

// A reload after an event: a failure only shows a toast, the board keeps what it shows
const reload = () => load().catch((e) => toast.error(e.message));

let listening = false;
function listen() {
	const socket = useSocket();
	if (listening || !socket) return;
	listening = true;
	for (const [event, handler] of Object.entries(handlers)) socket.on(event, handler);
}

// ---- time scrubber: where is each technician at `sec`? ----
function positionsAt(sec) {
	const out = [];
	for (const r of state.routes) {
		const p = pointAt(r, sec);
		if (p) out.push({ tech: r.technician, color: colors.value[r.technician], point: p });
	}
	return out;
}

// Where each technician's phone last was. Only for today's plan, and only while the app reports.
const livePositions = computed(() =>
	Object.entries(state.live).map(([tech, p]) => ({
		tech,
		color: colors.value[tech],
		point: [p.lng, p.lat],
	}))
);

function pointAt(route, sec) {
	const stops = route.stops;
	for (let i = 1; i < stops.length; i++) {
		const prev = stops[i - 1],
			cur = stops[i];
		const leaveAt = toSec(prev.finish),
			arriveAt = toSec(cur.arrive);
		if (sec >= leaveAt && sec < arriveAt) {
			const line = cur.shape
				? decode(cur.shape)
				: [
						[prev.lng, prev.lat],
						[cur.lng, cur.lat],
				  ];
			return along(line, (sec - leaveAt) / Math.max(arriveAt - leaveAt, 1));
		}
		if (sec >= arriveAt && sec < toSec(cur.finish)) return [cur.lng, cur.lat];
	}
	const first = stops[0],
		last = stops[stops.length - 1];
	if (sec < toSec(first.start)) return [first.lng, first.lat];
	return last ? [last.lng, last.lat] : null;
}

export const usePlan = () => ({
	state,
	compare,
	jobIndex,
	colors,
	unplannedJobs,
	onRoute,
	revision,
	solving,
	plannableDays,
	planOtherDays,
	redrawRoads,
	setStripStart,
	init,
	stop,
	openDay,
	load,
	setDay,
	run,
	cancel,
	publish,
	unlockAll,
	openCompare,
	startCompare,
	useAlternative,
	planWeek,
	move,
	remove,
	setLocked,
	undo,
	redo,
	bestPosition,
	positionsAt,
	livePositions,
});
