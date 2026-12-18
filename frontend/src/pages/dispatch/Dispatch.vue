<script setup>
import { Dialog, toast } from "frappe-ui";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { call } from "@/lib/api";
import { boot } from "@/lib/boot";
import { socketState } from "@/lib/socket";
import { addDays, fmtTime, toSec } from "@/lib/time";
import { usePlan } from "@/stores/plan";
import ComparePlans from "@/components/ComparePlans.vue";
import DayStrip from "@/components/DayStrip.vue";
import DispatchToolbar from "@/components/DispatchToolbar.vue";
import Icon from "@/components/Icon.vue";
import JobCard from "@/components/JobCard.vue";
import KpiBar from "@/components/KpiBar.vue";
import NotPlannedPanel from "@/components/NotPlannedPanel.vue";
import RouteMap from "@/components/RouteMap.vue";
import TechnicianRail from "@/components/TechnicianRail.vue";
import Timeline from "@/components/Timeline.vue";

const store = usePlan();
const { state, jobIndex, colors } = store;

const mapRef = ref(null);
const query = ref("");
const fullMap = ref(false);
const narrow = ref(window.innerWidth < 1180);
const tab = ref("map"); // phone layout shows one pane at a time
const showTimeline = ref(true),
	tallTimeline = ref(false),
	showDays = ref(window.innerWidth >= 1024);
const showKeys = ref(false);
const snack = ref(null);
const forceOffer = ref(null);
let snackTimer;

const onResize = () => {
	narrow.value = window.innerWidth < 1180;
};
onMounted(async () => {
	await store.init();
	window.addEventListener("keydown", onKey);
	window.addEventListener("resize", onResize);
});
onBeforeUnmount(() => {
	store.stop();
	window.removeEventListener("keydown", onKey);
	window.removeEventListener("resize", onResize);
});

const hasRoutes = computed(() => state.routes.length > 0);
const working = computed(() => state.busy || state.weekRun);
const readonly = computed(() => working.value);
const notPlanned = computed(() => {
	const known = new Set(state.notPlanned.map((n) => n.job));
	const fresh = store.unplannedJobs.value
		.filter((j) => !known.has(j.name))
		.map((j) => ({
			job: j.name,
			reason: "NEW",
			detail: hasRoutes.value
				? "Added after the last plan."
				: "Click Plan day to give it a place.",
		}));
	return [
		...state.notPlanned.filter((n) => store.unplannedJobs.value.some((j) => j.name === n.job)),
		...fresh,
	];
});
const open = computed(() => state.openJob);
const openJobData = computed(() => jobIndex.value[open.value]);
const openStop = computed(() =>
	state.routes.flatMap((r) => r.stops).find((s) => s.job === open.value)
);
const openTech = computed(
	() => state.routes.find((r) => r.stops.some((s) => s.job === open.value))?.technician
);
// The scrubber shows the plan at a time of day. Without it the map shows where the technicians are now.
const positions = computed(() =>
	state.scrubSec == null ? store.livePositions.value : store.positionsAt(state.scrubSec)
);
const empty = computed(() => !state.loading && state.plan && !state.jobs.length);

// ---- edits ----
async function drop({ job, tech, position }) {
	const jobs = state.selected.has(job) && state.selected.size > 1 ? [...state.selected] : [job];
	if (tech === null) return afterEdit(await store.remove(jobs));
	const r = await store.move(jobs, tech, position);
	if (!r && boot.isManager && state.lastBlocked?.length)
		forceOffer.value = { jobs, tech, position };
	afterEdit(r);
}
const put = (n) => drop({ job: n.job, tech: n.hint_technician, position: n.hint_position });
const lock = (job, locked) =>
	store.setLocked(state.selected.has(job) ? [...state.selected] : [job], locked).then(afterEdit);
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
	try {
		await call("routewise.api.plan.set_style", { plan: state.plan.name, style });
		await store.load();
		if (hasRoutes.value) toast.info("Style saved. Click Re-plan to apply it.");
	} catch (e) {
		toast.error(e.message);
	}
}

function search() {
	const q = query.value.trim().toLowerCase();
	if (!q) return;
	const hit = state.jobs.find(
		(j) =>
			j.name.toLowerCase().includes(q) || (j.customer_name || "").toLowerCase().includes(q)
	);
	if (!hit) return toast.error("No job matches that search.");
	state.openJob = hit.name;
}

function onSelectBox(ids) {
	state.selected = new Set(ids);
	if (ids.length)
		toast.info(
			`${ids.length} job${
				ids.length > 1 ? "s" : ""
			} selected. Drag one onto a route, or use Move to.`
		);
}

function fixAddress(n) {
	const job = jobIndex.value[n.job];
	window.open(
		job?.address ? `/desk/address/${job.address}` : `/desk/service-job/${n.job}`,
		"_blank"
	);
}

// ---- keyboard ----
function onKey(e) {
	const tag = e.target.tagName;
	if (["INPUT", "SELECT", "TEXTAREA"].includes(tag)) {
		if (e.key === "Escape") e.target.blur();
		return;
	}
	const k = e.key.toLowerCase();
	if ((e.ctrlKey || e.metaKey) && k === "z") {
		e.preventDefault();
		return e.shiftKey ? redo() : undo();
	}
	if (e.ctrlKey || e.metaKey || e.altKey) return;
	if (e.key === "ArrowLeft") store.setDay(addDays(state.date, -1));
	else if (e.key === "ArrowRight") store.setDay(addDays(state.date, 1));
	else if (k === "/") {
		e.preventDefault();
		document.getElementById("rw-search")?.focus();
	} else if (k === "p" && !hasRoutes.value && !empty.value) store.run("full");
	else if (k === "r" && hasRoutes.value) store.run("replan");
	else if (k === "f") fullMap.value = !fullMap.value;
	else if (k === "?") showKeys.value = !showKeys.value;
	else if (e.key === "Escape") {
		state.openJob = "";
		state.focusTech = "";
		state.selected = new Set();
		state.scrubSec = null;
	}
}
watch([fullMap, showTimeline, tallTimeline, narrow, tab], () =>
	setTimeout(() => mapRef.value?.resize(), 80)
);
// The first routes of a day bring the timeline in, so the map is smaller: show every route again.
watch(hasRoutes, (now) => {
	if (now)
		setTimeout(() => {
			mapRef.value?.resize();
			mapRef.value?.fit();
		}, 150);
});
// A job opened from a list should be seen on the map
watch(
	() => state.openJob,
	(j) => {
		if (j && narrow.value && tab.value !== "map") tab.value = "map";
	}
);
const tabs = computed(() => [
	{ id: "map", label: "Map" },
	{ id: "techs", label: "Technicians", n: state.technicians.length },
	{ id: "np", label: "Not planned", n: notPlanned.value.length },
	...(hasRoutes.value ? [{ id: "timeline", label: "Timeline" }] : []),
]);

const scrubOn = computed(() => state.scrubSec != null);
const toggleScrub = () => (state.scrubSec = scrubOn.value ? null : toSec("10:00"));
</script>

<template>
	<div class="flex h-full min-h-0 flex-col bg-rw-page">
		<template v-if="!fullMap">
			<DispatchToolbar
				v-model:query="query"
				:date="state.date"
				:depot="state.depot"
				:depots="state.depots"
				:plan="state.plan"
				:busy="working"
				:has-routes="hasRoutes"
				:no-jobs="empty"
				:narrow="narrow"
				:show-days="showDays"
				:show-timeline="showTimeline"
				:plannable="store.plannableDays.value.length"
				@day="(n) => store.setDay(addDays(state.date, n))"
				@depot="
					(d) => {
						state.depot = d;
						store.openDay();
					}
				"
				@style="setStyle"
				@run="store.run"
				@cancel="store.cancel"
				@publish="store.publish"
				@undo="undo"
				@redo="redo"
				@unlock="store.unlockAll"
				@search="search"
				@shortcuts="showKeys = true"
				@toggle-days="showDays = !showDays"
				@toggle-timeline="showTimeline = !showTimeline"
				@plan-days="store.planOtherDays"
				@redraw="store.redrawRoads"
				@compare="store.openCompare"
				@plan-week="store.planWeek"
			/>
			<DayStrip
				v-if="showDays && state.stripStart"
				:days="state.days"
				:current="state.date"
				:start="state.stripStart"
				:cols="narrow ? 7 : 14"
				@pick="store.setDay"
				@shift="store.setStripStart"
			/>
			<KpiBar
				:plan="state.plan"
				:progress="state.progress"
				:busy="working"
				:traffic="state.traffic"
			/>
			<div
				v-if="narrow"
				class="flex gap-1 overflow-x-auto border-b border-rw-border bg-rw-surface px-2 py-1"
				role="tablist"
				aria-label="Dispatch panes"
			>
				<button
					v-for="t in tabs"
					:key="t.id"
					role="tab"
					:aria-selected="tab === t.id"
					class="shrink-0 rounded-md px-3 py-1.5 text-sm"
					:class="
						tab === t.id
							? 'bg-rw-surface-3 font-semibold text-rw-ink'
							: 'text-rw-ink-2 hover:bg-rw-surface-2'
					"
					@click="tab = t.id"
				>
					{{ t.label
					}}<span v-if="t.n != null" class="ml-1.5 text-rw-ink-3">{{ t.n }}</span>
				</button>
			</div>
		</template>

		<div
			v-if="state.error && !state.plan"
			class="m-auto max-w-md rounded-2xl border border-rw-border bg-rw-surface p-8 text-center"
			role="alert"
		>
			<Icon name="alert" :size="28" class="mx-auto mb-3 text-rw-red-ink" />
			<h2 class="text-lg font-semibold text-rw-ink">The board could not be loaded</h2>
			<p class="mt-1 text-sm text-rw-ink-2">{{ state.error }}</p>
			<button
				class="mt-4 rounded-md bg-rw-accent px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
				:disabled="state.loading"
				@click="state.depots.length ? store.openDay() : store.init()"
			>
				Retry
			</button>
		</div>

		<div
			v-else-if="!state.depots.length && !state.loading"
			class="m-auto max-w-md rounded-2xl border border-rw-border bg-rw-surface p-8 text-center"
		>
			<Icon name="pin" :size="28" class="mx-auto mb-3 text-rw-accent-text" />
			<h2 class="text-lg font-semibold text-rw-ink">Set up your first depot</h2>
			<p class="mt-1 text-sm text-rw-ink-2">
				Technicians start and end their day at a depot. The guided setup takes about 15
				minutes.
			</p>
			<router-link
				to="/setup"
				class="mt-4 inline-block rounded-md bg-rw-accent px-4 py-2 text-sm font-medium text-white"
				>Open guided setup</router-link
			>
		</div>

		<div v-else class="flex min-h-0 flex-1">
			<aside
				v-if="!fullMap && (narrow ? tab === 'techs' : true)"
				class="shrink-0 overflow-hidden border-r border-rw-border bg-rw-page"
				:class="narrow ? 'w-full' : 'w-[300px] xl:w-[344px]'"
			>
				<TechnicianRail
					:technicians="state.technicians"
					:routes="state.routes"
					:colors="colors"
					:jobs="jobIndex"
					:focus-tech="state.focusTech"
					:open-job="state.openJob"
					:hover-job="state.hoverJob"
					:readonly="readonly"
					@focus="(t) => (state.focusTech = t)"
					@open-job="(j) => (state.openJob = j)"
					@drop="drop"
					@lock="lock"
					@hover-job="(j) => (state.hoverJob = j)"
				/>
			</aside>

			<div
				v-show="!narrow || tab === 'map' || fullMap"
				class="relative isolate min-w-0 flex-1"
			>
				<RouteMap
					ref="mapRef"
					:routes="state.routes"
					:unplanned="store.unplannedJobs.value"
					:colors="colors"
					:technicians="state.technicians"
					:depot="state.plan?.depot_point"
					:focus-tech="state.focusTech"
					:open-job="state.openJob"
					:hover-job="state.hoverJob"
					:positions="positions"
					:road-source="state.plan?.road_source"
					:attribution="state.attribution"
					:best-position="store.bestPosition"
					@open-job="(j) => (state.openJob = j)"
					@hover-job="(j) => (state.hoverJob = j)"
					@drop="drop"
					@select="onSelectBox"
					@focus-tech="(t) => (state.focusTech = t)"
				/>
				<JobCard
					:job="openJobData"
					:stop="openStop"
					:tech="openTech"
					:technicians="state.technicians"
					:colors="colors"
					:readonly="readonly"
					@close="state.openJob = ''"
					@lock="(v) => lock(open, v)"
					@remove="drop({ job: open, tech: null })"
					@move="(t) => drop({ job: open, tech: t, position: -1 })"
				/>

				<div
					v-if="empty"
					class="absolute left-1/2 top-16 z-10 w-max max-w-[calc(100%-1.5rem)] sm:top-4 -translate-x-1/2 glass rounded-xl px-5 py-3 text-center text-sm text-rw-ink"
				>
					No jobs for this day.
					<a
						:href="`/desk/service-job/new?job_date=${state.date}`"
						target="_blank"
						class="font-medium text-rw-accent-text underline"
						>Add a job</a
					>
				</div>

				<div
					v-if="hasRoutes && !(narrow && open)"
					class="absolute left-3 top-3 z-10 flex items-center gap-2 glass rounded-full px-3 py-1.5 text-sm text-rw-ink"
				>
					<button
						class="flex items-center gap-1.5 font-medium"
						:aria-pressed="scrubOn"
						@click="toggleScrub"
					>
						<Icon name="clock" :size="14" />{{
							scrubOn ? fmtTime(state.scrubSec) : "Where is everyone?"
						}}
					</button>
					<input
						v-if="scrubOn"
						v-model.number="state.scrubSec"
						type="range"
						min="21600"
						max="75600"
						step="300"
						class="w-36"
						aria-label="Time of day"
					/>
				</div>

				<div
					v-if="!socketState.connected"
					class="absolute bottom-3 left-3 z-10 flex items-center gap-1.5 glass rounded-full px-3 py-1 text-xs text-rw-ink-2"
					role="status"
				>
					<span class="h-2 w-2 rounded-full bg-amber-500" aria-hidden="true" />Live
					updates paused
				</div>

				<div class="absolute right-3 top-3 z-10 flex gap-1.5">
					<button
						class="glass grid h-9 w-9 place-items-center rounded-md text-rw-ink"
						:aria-label="fullMap ? 'Exit full map' : 'Full map'"
						title="Full map (F)"
						@click="fullMap = !fullMap"
					>
						<Icon name="expand" />
					</button>
					<button
						v-if="!fullMap"
						class="glass grid h-9 w-9 place-items-center rounded-md text-rw-ink"
						aria-label="Fit all routes"
						title="Fit all routes"
						@click="mapRef?.fit()"
					>
						<Icon name="route" />
					</button>
				</div>

				<Transition name="fade">
					<div
						v-if="snack"
						class="absolute bottom-14 left-1/2 z-20 flex max-w-[calc(100%-1.5rem)] -translate-x-1/2 items-center gap-3 glass-dark rounded-full px-4 py-2 text-sm"
						role="status"
					>
						<span class="min-w-0 truncate">{{ snack.text }}</span>
						<button
							class="shrink-0 font-semibold text-rw-inverse-link hover:underline"
							@click="
								undo();
								snack = null;
							"
						>
							Undo
						</button>
					</div>
				</Transition>
			</div>

			<aside
				v-if="!fullMap && (narrow ? tab === 'np' : true)"
				class="shrink-0 overflow-hidden border-l border-rw-border bg-rw-page"
				:class="narrow ? 'w-full' : 'w-[300px] xl:w-[344px]'"
			>
				<NotPlannedPanel
					:items="notPlanned"
					:jobs="jobIndex"
					:colors="colors"
					:readonly="readonly"
					@open-job="(j) => (state.openJob = j)"
					@put="put"
					@drop="drop"
					@fix="fixAddress"
				/>
			</aside>
		</div>

		<section
			v-if="!fullMap && hasRoutes && (narrow ? tab === 'timeline' : showTimeline)"
			class="flex shrink-0 flex-col border-t border-rw-border bg-rw-surface"
			:class="
				narrow
					? 'min-h-0 flex-1'
					: tallTimeline
					? 'h-[58vh]'
					: 'h-[clamp(200px,32vh,320px)]'
			"
			aria-label="Timeline"
		>
			<header
				v-if="!narrow"
				class="flex h-8 shrink-0 items-center gap-3 border-b border-rw-border px-3 text-xs text-rw-ink-3"
			>
				<span class="font-semibold text-rw-ink-2">Timeline</span>
				<span class="flex items-center gap-1.5"
					><i
						class="inline-block h-2.5 w-4 rounded-sm bg-rw-surface-2 ring-1 ring-rw-border"
					/>Working hours</span
				>
				<span class="flex items-center gap-1.5"
					><i
						class="inline-block h-2.5 w-4 rounded-sm bg-rw-red-soft ring-1 ring-rw-border"
					/>Overtime</span
				>
				<span v-if="state.traffic.length" class="flex items-center gap-1.5"
					><i
						class="inline-block h-2.5 w-4 rounded-sm bg-rw-amber-soft ring-1 ring-rw-border"
					/>Rush hour</span
				>
				<button
					class="ml-auto grid h-6 w-6 place-items-center rounded hover:bg-rw-surface-2"
					:aria-label="
						tallTimeline ? 'Make the timeline smaller' : 'Make the timeline taller'
					"
					:title="tallTimeline ? 'Smaller' : 'Taller'"
					@click="tallTimeline = !tallTimeline"
				>
					<Icon :name="tallTimeline ? 'chevron-down' : 'chevron-up'" :size="14" />
				</button>
			</header>
			<div class="min-h-0 flex-1">
				<Timeline
					:date="state.date"
					:plan="state.plan?.name"
					:routes="state.routes"
					:technicians="state.technicians"
					:colors="colors"
					:jobs="jobIndex"
					:open-job="state.openJob"
					:scrub-sec="state.scrubSec"
					:traffic="state.traffic"
					@open-job="(j) => (state.openJob = j)"
					@move="drop"
					@scrub="(s) => (state.scrubSec = s)"
					@focus="(t) => (state.focusTech = state.focusTech === t ? '' : t)"
				/>
			</div>
		</section>

		<ComparePlans
			:compare="store.compare"
			:busy="state.busy"
			@use="(i) => store.useAlternative(i).then(afterEdit)"
			@again="store.startCompare"
			@close="store.compare.open = false"
		/>
		<Dialog v-model="showKeys" :options="{ title: 'Keyboard shortcuts', size: 'sm' }">
			<template #body-content>
				<dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm text-rw-ink">
					<template
						v-for="[k, d] in [
							['← →', 'Previous / next day'],
							['/', 'Search jobs'],
							['P', 'Plan the day'],
							['R', 'Re-plan (keeps locked jobs)'],
							['F', 'Full map'],
							['Ctrl+Z', 'Undo'],
							['Ctrl+Shift+Z', 'Redo'],
							['Shift + drag', 'Select jobs on the map'],
							['Esc', 'Clear focus and selection'],
						]"
						:key="k"
					>
						<dt>
							<kbd
								class="rounded border border-rw-border px-1.5 py-0.5 font-mono text-xs"
								>{{ k }}</kbd
							>
						</dt>
						<dd>{{ d }}</dd>
					</template>
				</dl>
			</template>
		</Dialog>
		<Dialog
			:model-value="!!forceOffer"
			:options="{
				title: 'This breaks a rule',
				size: 'sm',
				actions: [
					{ label: 'Do it anyway', variant: 'solid', theme: 'red', onClick: force },
				],
			}"
			@update:model-value="forceOffer = null"
		>
			<template #body-content>
				<p class="text-sm text-rw-ink-2">
					The move is not allowed as planned. As a manager you can override it. The
					override is logged on the plan.
				</p>
			</template>
		</Dialog>
	</div>
</template>

<style>
.fade-enter-active,
.fade-leave-active {
	transition: opacity 0.2s;
}
.fade-enter-from,
.fade-leave-to {
	opacity: 0;
}
</style>
