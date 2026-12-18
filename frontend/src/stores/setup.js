// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// Setup wizard state. Every step saves as it goes, so the page can be closed and resumed.
import { toast } from "frappe-ui";
import { computed, reactive } from "vue";
import { call } from "@/lib/api";
import { fmtTime } from "@/lib/time";

export const STEPS = [
	{ id: "welcome", label: "Welcome" },
	{ id: "roads", label: "Map & roads" },
	{ id: "traffic", label: "Traffic" },
	{ id: "depots", label: "Depots" },
	{ id: "hours", label: "Working day" },
	{ id: "skills", label: "Skills & job types" },
	{ id: "technicians", label: "Technicians" },
	{ id: "extras", label: "Extras" },
	{ id: "style", label: "Planning style" },
	{ id: "jobs", label: "Jobs" },
	{ id: "ready", label: "Ready" },
];

const state = reactive({
	loaded: false,
	error: "",
	saving: false,
	data: null,
	depots: [],
	skills: [],
	vehicleTypes: [],
});

// Returns false when the server could not be reached: the page shows the error and a Retry button.
async function load() {
	state.error = "";
	try {
		state.data = await call("routewise.api.setup.get_state", {}, { get: true });
		state.depots = await call("routewise.api.board.depots", {}, { get: true });
		state.skills = (await list("Service Skill", ["name"])).map((r) => r.name);
		state.vehicleTypes = (await list("Vehicle Type", ["name"])).map((r) => r.name);
		state.loaded = true;
		return true;
	} catch (e) {
		state.error = e.message;
		toast.error(e.message);
		return false;
	}
}

const list = (doctype, fields) =>
	call("frappe.client.get_list", { doctype, fields, limit_page_length: 500 }, { get: true });

async function save(values, step) {
	state.saving = true;
	try {
		await call("routewise.api.setup.save_settings", { values, step });
		Object.assign(state.data.settings, values);
	} catch (e) {
		toast.error(e.message);
		throw e;
	} finally {
		state.saving = false;
	}
}

const counts = computed(() => state.data?.counts || {});
const settings = computed(() => state.data?.settings || {});

const when = (iso) =>
	iso
		? new Date(iso.replace(" ", "T")).toLocaleString(undefined, {
				day: "numeric",
				month: "short",
				hour: "numeric",
				minute: "2-digit",
		  })
		: "";
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

// For every step: ok (set up), warn (set up but needs attention) or todo, plus one line saying what is saved.
const status = computed(() => {
	const st = settings.value,
		c = counts.value,
		roads = state.data?.roads || {},
		traffic = state.data?.traffic || {};
	const engine = st.road_engine && st.road_engine !== "Estimates only" ? st.road_engine : "";
	const rows = traffic.periods?.length || 0;
	const modes = {
		Off: "Off",
		Manual: `Manual · ${plural(rows, "period")}`,
		"HERE typical traffic": `HERE · ${rows ? plural(rows, "period") : "not updated yet"}`,
		"Google typical traffic": `Google · ${rows ? plural(rows, "period") : "not updated yet"}`,
	};
	const trafficEmpty = st.traffic_mode && st.traffic_mode !== "Off" && !rows;
	return {
		welcome: {
			state: st.company ? "ok" : "todo",
			summary: [st.company, st.country_code, st.units].filter(Boolean).join(" · "),
		},
		roads: engine
			? {
					state: roads.checked_on && !roads.ok ? "warn" : "ok",
					summary: `${engine} · ${
						roads.checked_on
							? roads.ok
								? "working"
								: "not answering"
							: "not tested yet"
					}`,
			  }
			: { state: "todo", summary: "Estimates only" },
		traffic: { state: trafficEmpty ? "warn" : "ok", summary: modes[st.traffic_mode || "Off"] },
		depots: {
			state: c.depots_pinned > 0 ? "ok" : "todo",
			summary: c.depots
				? `${plural(c.depots, "depot")}${
						c.depots_pinned < c.depots
							? ` · ${c.depots - c.depots_pinned} not pinned`
							: ""
				  }`
				: "None yet",
		},
		hours: {
			state: st.work_start ? "ok" : "todo",
			summary: st.work_start ? `${fmtTime(st.work_start)} – ${fmtTime(st.work_end)}` : "",
		},
		skills: {
			state: c.skills > 0 && c.job_types > 0 ? "ok" : "todo",
			summary: c.skills
				? `${plural(c.skills, "skill")} · ${plural(c.job_types, "job type")}`
				: "None yet",
		},
		technicians: {
			state: c.technicians > 0 ? "ok" : "todo",
			summary: c.technicians ? plural(c.technicians, "technician") : "None yet",
		},
		extras: {
			state: "ok",
			summary: st.auto_plan ? "Plans tomorrow automatically" : "Manual planning",
		},
		style: { state: st.planning_style ? "ok" : "todo", summary: st.planning_style || "" },
		jobs: {
			state: c.jobs_open > 0 ? "ok" : "todo",
			summary: c.jobs_open ? plural(c.jobs_open, "open job") : "No open jobs",
		},
		ready: {
			state: state.data?.setup_complete ? "ok" : "todo",
			summary: state.data?.setup_complete ? "Complete" : "",
		},
	};
});
const done = computed(() =>
	Object.fromEntries(Object.entries(status.value).map(([k, v]) => [k, v.state === "ok"]))
);

// Reload what the server holds, without resetting the page (after Test roads, saving a key, updating traffic)
async function refresh() {
	state.data = await call("routewise.api.setup.get_state", {}, { get: true });
}

export const useSetup = () => ({
	state,
	load,
	refresh,
	save,
	counts,
	settings,
	done,
	status,
	when,
	list,
});
