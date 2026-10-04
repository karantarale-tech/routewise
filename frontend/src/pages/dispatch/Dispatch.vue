<script setup>
import { Dialog, toast } from 'frappe-ui';
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { call } from '@/lib/api';
import { boot } from '@/lib/boot';
import { addDays, fmtTime, toSec } from '@/lib/time';
import { usePlan } from '@/stores/plan';
import DayStrip from '@/components/DayStrip.vue';
import DispatchToolbar from '@/components/DispatchToolbar.vue';
import Icon from '@/components/Icon.vue';
import JobCard from '@/components/JobCard.vue';
import KpiBar from '@/components/KpiBar.vue';
import NotPlannedPanel from '@/components/NotPlannedPanel.vue';
import RouteMap from '@/components/RouteMap.vue';
import TechnicianRail from '@/components/TechnicianRail.vue';
import Timeline from '@/components/Timeline.vue';

const store = usePlan();
const { state, jobIndex, colors } = store;

const mapRef = ref(null);
const query = ref('');
const fullMap = ref(false);
const showLeft = ref(true), showRight = ref(true), showTimeline = ref(true), showDays = ref(true);
const showKeys = ref(false);
const snack = ref(null);
const forceOffer = ref(null);
let snackTimer;

onMounted(async () => {
	await store.init();
	window.addEventListener('keydown', onKey);
});
onBeforeUnmount(() => window.removeEventListener('keydown', onKey));

const hasRoutes = computed(() => state.routes.length > 0);
const readonly = computed(() => state.busy);
const notPlanned = computed(() => {
	const known = new Set(state.notPlanned.map((n) => n.job));
	const fresh = store.unplannedJobs.value.filter((j) => !known.has(j.name)).map((j) => ({ job: j.name, reason: 'NEW', detail: 'Added after the last plan.' }));
	return [...state.notPlanned.filter((n) => store.unplannedJobs.value.some((j) => j.name === n.job)), ...fresh];
});
const open = computed(() => state.openJob);
const openJobData = computed(() => jobIndex.value[open.value]);
const openStop = computed(() => state.routes.flatMap((r) => r.stops).find((s) => s.job === open.value));
const openTech = computed(() => state.routes.find((r) => r.stops.some((s) => s.job === open.value))?.technician);
const positions = computed(() => (state.scrubSec == null ? [] : store.positionsAt(state.scrubSec)));
const empty = computed(() => !state.loading && state.plan && !state.jobs.length);

// ---- edits ----
async function drop({ job, tech, position }) {
	const jobs = state.selected.has(job) && state.selected.size > 1 ? [...state.selected] : [job];
	if (tech === null) return afterEdit(await store.remove(jobs));
	const r = await store.move(jobs, tech, position);
	if (!r && boot.isManager && state.lastBlocked?.length) forceOffer.value = { jobs, tech, position };
	afterEdit(r);
}
const put = (n) => drop({ job: n.job, tech: n.hint_technician, position: n.hint_position });
const lock = (job, locked) => store.setLocked(state.selected.has(job) ? [...state.selected] : [job], locked).then(afterEdit);
async function force() {
	const f = forceOffer.value;
	forceOffer.value = null;
	afterEdit(await store.move(f.jobs, f.tech, f.position, true));
}
function afterEdit(r) {
	if (!r) return;
	state.selected = new Set();
	clearTimeout(snackTimer);
	snack.value = state.lastResult;
	snackTimer = setTimeout(() => (snack.value = null), 7000);
}
const undo = async () => afterEdit(await store.undo());
const redo = async () => afterEdit(await store.redo());

async function setStyle(style) {
	await call('routewise.api.plan.set_style', { plan: state.plan.name, style });
	await store.load();
	if (hasRoutes.value) toast.info('Style saved. Click Re-plan to apply it.');
}

function search() {
	const q = query.value.trim().toLowerCase();
	if (!q) return;
	const hit = state.jobs.find((j) => j.name.toLowerCase().includes(q) || (j.customer_name || '').toLowerCase().includes(q));
	if (!hit) return toast.error('No job matches that search.');
	state.openJob = hit.name;
}

function onSelectBox(ids) {
	state.selected = new Set(ids);
	if (ids.length) toast.info(`${ids.length} job${ids.length > 1 ? 's' : ''} selected. Drag one onto a route, or use Move to.`);
}

function fixAddress(n) {
	const job = jobIndex.value[n.job];
	window.open(job?.address ? `/app/address/${job.address}` : `/app/service-job/${n.job}`, '_blank');
}

// ---- keyboard ----
function onKey(e) {
	const tag = e.target.tagName;
	if (['INPUT', 'SELECT', 'TEXTAREA'].includes(tag)) { if (e.key === 'Escape') e.target.blur(); return; }
	const k = e.key.toLowerCase();
	if ((e.ctrlKey || e.metaKey) && k === 'z') { e.preventDefault(); return e.shiftKey ? redo() : undo(); }
	if (e.ctrlKey || e.metaKey || e.altKey) return;
	if (e.key === 'ArrowLeft') store.setDay(addDays(state.date, -1));
	else if (e.key === 'ArrowRight') store.setDay(addDays(state.date, 1));
	else if (k === '/') { e.preventDefault(); document.getElementById('rw-search')?.focus(); }
	else if (k === 'p' && !hasRoutes.value) store.run('full');
	else if (k === 'r' && hasRoutes.value) store.run('replan');
	else if (k === 'f') fullMap.value = !fullMap.value;
	else if (k === '?') showKeys.value = !showKeys.value;
	else if (e.key === 'Escape') { state.openJob = ''; state.focusTech = ''; state.selected = new Set(); state.scrubSec = null; }
}
watch(fullMap, () => setTimeout(() => mapRef.value?.resize(), 50));
watch([showLeft, showRight, showTimeline], () => setTimeout(() => mapRef.value?.resize(), 50));

const scrubOn = computed(() => state.scrubSec != null);
const toggleScrub = () => (state.scrubSec = scrubOn.value ? null : toSec('10:00'));
</script>

<template>
	<div class="flex h-full min-h-0 flex-col">
		<template v-if="!fullMap">
			<DispatchToolbar
				v-model:query="query" :date="state.date" :depot="state.depot" :depots="state.depots" :plan="state.plan" :busy="state.busy" :has-routes="hasRoutes"
				@day="(n) => store.setDay(addDays(state.date, n))" @depot="(d) => { state.depot = d; store.openDay(); }" @style="setStyle"
				@run="store.run" @cancel="store.cancel" @publish="store.publish" @undo="undo" @redo="redo" @unlock="store.unlockAll" @search="search" @shortcuts="showKeys = true"
			/>
			<DayStrip v-if="showDays && state.days.length" :days="state.days" :current="state.date" @pick="store.setDay" />
			<KpiBar :plan="state.plan" :progress="state.progress" :busy="state.busy" />
		</template>

		<div v-if="!state.depots.length && !state.loading" class="m-auto max-w-md rounded-2xl border border-outline-gray-2 bg-surface-white p-8 text-center shadow-sm">
			<Icon name="pin" :size="28" class="mx-auto mb-3 text-[#0072B2]" />
			<h2 class="text-lg font-semibold">Set up your first depot</h2>
			<p class="mt-1 text-sm text-ink-gray-6">Technicians start and end their day at a depot. The guided setup takes about 15 minutes.</p>
			<router-link to="/setup" class="mt-4 inline-block rounded-md bg-[#0072B2] px-4 py-2 text-sm font-medium text-white">Open guided setup</router-link>
		</div>

		<div v-else class="flex min-h-0 flex-1">
			<aside v-if="showLeft && !fullMap" class="w-[300px] shrink-0 overflow-hidden border-r border-outline-gray-2 bg-surface-gray-1">
				<TechnicianRail :technicians="state.technicians" :routes="state.routes" :colors="colors" :jobs="jobIndex" :focus-tech="state.focusTech" :open-job="state.openJob" :hover-job="state.hoverJob" :readonly="readonly"
					@focus="(t) => (state.focusTech = t)" @open-job="(j) => (state.openJob = j)" @drop="drop" @lock="lock" @hover-job="(j) => (state.hoverJob = j)" />
			</aside>

			<div class="relative min-w-0 flex-1">
				<RouteMap
					ref="mapRef" :routes="state.routes" :unplanned="store.unplannedJobs.value" :colors="colors" :technicians="state.technicians" :depot="state.plan?.depot_point"
					:focus-tech="state.focusTech" :open-job="state.openJob" :hover-job="state.hoverJob" :positions="positions" :road-source="state.plan?.road_source" :best-position="store.bestPosition"
					@open-job="(j) => (state.openJob = j)" @hover-job="(j) => (state.hoverJob = j)" @drop="drop" @select="onSelectBox" @focus-tech="(t) => (state.focusTech = t)"
				/>
				<JobCard :job="openJobData" :stop="openStop" :tech="openTech" :technicians="state.technicians" :colors="colors" :readonly="readonly"
					@close="state.openJob = ''" @lock="(v) => lock(open, v)" @remove="drop({ job: open, tech: null })" @move="(t) => drop({ job: open, tech: t, position: -1 })" />

				<div v-if="empty" class="absolute left-1/2 top-6 z-10 -translate-x-1/2 rounded-xl border border-outline-gray-2 bg-surface-white px-5 py-3 text-center text-sm shadow-lg">
					No jobs for this day. <a :href="`/app/service-job/new?job_date=${state.date}`" target="_blank" class="font-medium text-[#0072B2] underline">Add a job</a>
				</div>

				<div v-if="hasRoutes" class="absolute bottom-9 right-14 z-10 flex items-center gap-2 rounded-full border border-outline-gray-2 bg-surface-white px-3 py-1.5 text-xs shadow-lg">
					<button class="font-medium" :aria-pressed="scrubOn" @click="toggleScrub"><Icon name="clock" :size="14" class="mr-1 inline" />{{ scrubOn ? fmtTime(state.scrubSec) : 'Where is everyone?' }}</button>
					<input v-if="scrubOn" v-model.number="state.scrubSec" type="range" min="21600" max="75600" step="300" class="w-40" aria-label="Time of day" />
				</div>

				<div class="absolute right-3 top-3 z-10 flex gap-1.5">
					<button class="grid h-8 w-8 place-items-center rounded-md border border-outline-gray-2 bg-surface-white shadow" :aria-label="fullMap ? 'Exit full map' : 'Full map'" title="Full map (F)" @click="fullMap = !fullMap"><Icon name="expand" /></button>
					<button v-if="!fullMap" class="grid h-8 w-8 place-items-center rounded-md border border-outline-gray-2 bg-surface-white shadow" aria-label="Fit all routes" title="Fit all" @click="mapRef?.fit()"><Icon name="route" /></button>
				</div>

				<Transition name="fade">
					<div v-if="snack" class="absolute bottom-16 left-1/2 z-20 flex -translate-x-1/2 items-center gap-3 rounded-full bg-ink-gray-9 px-4 py-2 text-sm text-surface-white shadow-xl" role="status">
						{{ snack.text }}
						<button class="font-semibold text-blue-300 hover:underline" @click="undo(); snack = null">Undo</button>
					</div>
				</Transition>
			</div>

			<aside v-if="showRight && !fullMap" class="w-[300px] shrink-0 overflow-hidden border-l border-outline-gray-2 bg-surface-gray-1">
				<NotPlannedPanel :items="notPlanned" :jobs="jobIndex" :colors="colors" :readonly="readonly" @open-job="(j) => (state.openJob = j)" @put="put" @drop="drop" @fix="fixAddress" />
			</aside>
		</div>

		<section v-if="showTimeline && !fullMap && hasRoutes" class="h-[250px] shrink-0 border-t border-outline-gray-2 bg-surface-white" aria-label="Timeline">
			<Timeline :date="state.date" :routes="state.routes" :technicians="state.technicians" :colors="colors" :jobs="jobIndex" :open-job="state.openJob" :scrub-sec="state.scrubSec"
				@open-job="(j) => (state.openJob = j)" @move="drop" @scrub="(s) => (state.scrubSec = s)" />
		</section>

		<Dialog v-model="showKeys" :options="{ title: 'Keyboard shortcuts', size: 'sm' }">
			<template #body-content>
				<dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm">
					<template v-for="[k, d] in [['← →', 'Previous / next day'], ['/', 'Search jobs'], ['P', 'Plan the day'], ['R', 'Re-plan (keeps locked jobs)'], ['F', 'Full map'], ['Ctrl+Z', 'Undo'], ['Ctrl+Shift+Z', 'Redo'], ['Shift + drag', 'Select jobs on the map'], ['Esc', 'Clear focus and selection']]" :key="k">
						<dt class="font-mono text-xs"><kbd class="rounded border border-outline-gray-3 px-1.5 py-0.5">{{ k }}</kbd></dt><dd>{{ d }}</dd>
					</template>
				</dl>
			</template>
		</Dialog>
		<Dialog :model-value="!!forceOffer" :options="{ title: 'This breaks a rule', size: 'sm', actions: [{ label: 'Do it anyway', variant: 'solid', theme: 'red', onClick: force }] }" @update:model-value="forceOffer = null">
			<template #body-content>
				<p class="text-sm text-ink-gray-7">The move is not allowed as planned. As a manager you can override it. The override is logged on the plan.</p>
			</template>
		</Dialog>
	</div>
</template>

<style>
.fade-enter-active, .fade-leave-active { transition: opacity 0.2s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
