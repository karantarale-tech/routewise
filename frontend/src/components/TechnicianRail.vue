<script setup>
import { computed } from "vue";
import { textOn } from "@/lib/colors";
import { fmtDist, fmtDuration, fmtTime, toSec } from "@/lib/time";
import DragList from "./DragList.vue";
import Icon from "./Icon.vue";

const props = defineProps({
	technicians: Array,
	routes: Array,
	colors: Object,
	jobs: Object,
	focusTech: String,
	openJob: String,
	hoverJob: String,
	readonly: Boolean,
});
const emit = defineEmits(["focus", "open-job", "drop", "lock", "hover-job"]);

const byTech = computed(() =>
	Object.fromEntries((props.routes || []).map((r) => [r.technician, r]))
);
const sorted = computed(() =>
	[...(props.technicians || [])].sort((a, b) => a.name.localeCompare(b.name))
);

// What the technician reported from the app
const LIVE = { "On the way": "On the way", Arrived: "On site" };
const finished = (s) => ["Done", "Could not do"].includes(s.done_status);

const jobStops = (tech) => (byTech.value[tech]?.stops || []).filter((s) => s.type === "Job");
function load(tech) {
	const r = byTech.value[tech];
	if (!r) return 0;
	const shift = toSec(r.shift_end) - toSec(r.start_time);
	return shift > 0 ? Math.min(1.2, (toSec(r.end_time) - toSec(r.start_time)) / shift) : 0;
}
const barColor = (p) => (p > 1 ? "bg-red-500" : p > 0.92 ? "bg-amber-500" : "bg-green-500");
const count = (tech) => {
	const n = jobStops(tech).length;
	return `${n} ${n === 1 ? "job" : "jobs"}`;
};
</script>

<template>
	<div class="flex h-full flex-col gap-3 overflow-y-auto p-3">
		<section
			v-for="t in sorted"
			:key="t.name"
			class="shrink-0 rounded-xl bg-rw-surface ring-1 transition"
			:class="focusTech === t.name ? 'ring-2 ring-[var(--c)]' : 'ring-rw-border'"
			:style="{ '--c': colors[t.name] }"
		>
			<button
				class="block w-full px-3 pb-2 pt-3 text-left"
				:aria-pressed="focusTech === t.name"
				@click="emit('focus', focusTech === t.name ? '' : t.name)"
			>
				<span class="flex items-center gap-2">
					<span
						class="h-2.5 w-2.5 shrink-0 rounded-full"
						:style="{ background: colors[t.name] }"
					/>
					<span class="min-w-0 flex-1 truncate text-sm font-semibold text-rw-ink">{{
						t.technician_name || t.name
					}}</span>
					<span class="shrink-0 text-xs text-rw-ink-3">{{ count(t.name) }}</span>
				</span>
				<template v-if="byTech[t.name]">
					<span class="mt-1 block text-xs tabular-nums text-rw-ink-3"
						>{{ fmtTime(byTech[t.name].start_time) }} –
						{{ fmtTime(byTech[t.name].end_time) }} ·
						{{ fmtDuration(byTech[t.name].drive_min) }} ·
						{{ fmtDist(byTech[t.name].drive_km) }}</span
					>
					<span
						class="mt-2 block h-1 overflow-hidden rounded-full bg-rw-surface-3"
						role="progressbar"
						:aria-valuenow="Math.round(load(t.name) * 100)"
						aria-valuemin="0"
						aria-valuemax="100"
						:aria-label="`Day filled: ${Math.round(load(t.name) * 100)}%`"
					>
						<span
							class="block h-full rounded-full"
							:class="barColor(load(t.name))"
							:style="{ width: Math.min(100, load(t.name) * 100) + '%' }"
						/>
					</span>
					<span
						v-if="byTech[t.name].overtime_min"
						class="mt-1.5 block text-xs font-medium text-rw-amber-ink"
						>Overtime {{ fmtDuration(byTech[t.name].overtime_min) }}</span
					>
				</template>
				<span v-else-if="t.note" class="mt-1 block text-xs text-rw-amber-ink">{{
					t.note
				}}</span>
			</button>
			<DragList
				:tech="t.name"
				:disabled="readonly"
				class="px-1.5 pb-1.5"
				@drop="emit('drop', $event)"
			>
				<div
					v-for="(s, i) in jobStops(t.name)"
					:key="s.job"
					:data-job="s.job"
					class="group grid grid-cols-[1.25rem_minmax(0,1fr)_4.25rem_1rem] items-center gap-2 rounded-lg px-1.5 py-1.5 text-sm"
					:class="
						openJob === s.job || hoverJob === s.job
							? 'bg-rw-surface-2'
							: 'hover:bg-rw-surface-2'
					"
					@mouseenter="emit('hover-job', s.job)"
					@mouseleave="emit('hover-job', '')"
				>
					<span
						data-handle
						class="grid h-5 w-5 cursor-grab place-items-center rounded-full text-xs font-semibold"
						:style="{
							background: colors[t.name],
							color: textOn(colors[t.name] || '#0072B2'),
						}"
						title="Drag to move"
						><Icon v-if="s.done_status === 'Done'" name="check" :size="12" /><Icon
							v-else-if="s.done_status === 'Could not do'"
							name="x"
							:size="12"
						/><template v-else>{{ i + 1 }}</template></span
					>
					<button
						class="truncate text-left"
						:class="finished(s) ? 'text-rw-ink-3' : 'text-rw-ink'"
						:title="jobs[s.job]?.customer_name || s.job"
						@click="emit('open-job', s.job)"
					>
						{{ jobs[s.job]?.customer_name || s.job }}
					</button>
					<span
						v-if="LIVE[s.done_status]"
						class="text-right text-xs font-medium text-rw-accent-text"
						>{{ LIVE[s.done_status] }}</span
					>
					<span v-else class="text-right text-xs tabular-nums text-rw-ink-3">{{
						fmtTime(s.arrive)
					}}</span>
					<span class="grid place-items-center">
						<span
							v-if="s.warnings"
							class="text-rw-amber-ink"
							title="Misses its time window"
							><Icon name="alert" :size="12"
						/></span>
						<button
							v-else
							class="text-rw-ink-3 hover:text-rw-ink"
							:class="
								s.locked
									? '!text-rw-ink'
									: 'opacity-0 group-hover:opacity-100 focus-visible:opacity-100'
							"
							:aria-label="s.locked ? 'Unlock job' : 'Lock job'"
							@click="emit('lock', s.job, !s.locked)"
						>
							<Icon :name="s.locked ? 'lock' : 'unlock'" :size="12" />
						</button>
					</span>
				</div>
				<p
					v-if="!jobStops(t.name).length"
					class="mx-1.5 rounded-lg border border-dashed border-rw-border px-2 py-2 text-center text-xs text-rw-ink-3"
				>
					Drop a job here
				</p>
			</DragList>
		</section>
	</div>
</template>
