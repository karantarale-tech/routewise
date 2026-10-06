// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// Setup wizard state. Every step saves as it goes, so the page can be closed and resumed.
import { toast } from 'frappe-ui';
import { computed, reactive } from 'vue';
import { call } from '@/lib/api';

export const STEPS = [
	{ id: 'welcome', label: 'Welcome' },
	{ id: 'roads', label: 'Map & roads' },
	{ id: 'depots', label: 'Depots' },
	{ id: 'hours', label: 'Working day' },
	{ id: 'skills', label: 'Skills & job types' },
	{ id: 'technicians', label: 'Technicians' },
	{ id: 'extras', label: 'Extras' },
	{ id: 'style', label: 'Planning style' },
	{ id: 'jobs', label: 'Jobs' },
	{ id: 'ready', label: 'Ready' },
];

const state = reactive({ loaded: false, saving: false, data: null, depots: [], skills: [], vehicleTypes: [] });

async function load() {
	state.data = await call('routewise.api.setup.get_state', {}, { get: true });
	state.depots = await call('routewise.api.board.depots', {}, { get: true });
	state.skills = (await list('Service Skill', ['name'])).map((r) => r.name);
	state.vehicleTypes = (await list('Vehicle Type', ['name'])).map((r) => r.name);
	state.loaded = true;
}

const list = (doctype, fields) => call('frappe.client.get_list', { doctype, fields, limit_page_length: 500 }, { get: true });

async function save(values, step) {
	state.saving = true;
	try {
		await call('routewise.api.setup.save_settings', { values, step });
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
const done = computed(() => ({
	welcome: !!settings.value.company,
	roads: settings.value.road_engine && settings.value.road_engine !== 'Estimates only',
	depots: counts.value.depots_pinned > 0,
	hours: !!settings.value.work_start,
	skills: counts.value.skills > 0 && counts.value.job_types > 0,
	technicians: counts.value.technicians > 0,
	extras: true,
	style: !!settings.value.planning_style,
	jobs: counts.value.jobs_open > 0,
	ready: !!state.data?.setup_complete,
}));

export const useSetup = () => ({ state, load, save, counts, settings, done, list });
