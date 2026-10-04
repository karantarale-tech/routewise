<script setup>
import { computed } from 'vue';
import { fmtDist, fmtDuration, fmtTime, toSec } from '@/lib/time';
import DragList from './DragList.vue';
import Icon from './Icon.vue';

const props = defineProps({ technicians: Array, routes: Array, colors: Object, jobs: Object, focusTech: String, openJob: String, hoverJob: String, readonly: Boolean });
const emit = defineEmits(['focus', 'open-job', 'drop', 'lock', 'hover-job']);

const byTech = computed(() => Object.fromEntries((props.routes || []).map((r) => [r.technician, r])));
const sorted = computed(() => [...(props.technicians || [])].sort((a, b) => a.name.localeCompare(b.name)));

const jobStops = (tech) => (byTech.value[tech]?.stops || []).filter((s) => s.type === 'Job');
function load(tech) {
	const r = byTech.value[tech];
	if (!r) return 0;
	const shift = toSec(r.shift_end) - toSec(r.start_time);
	return shift > 0 ? Math.min(1.2, (toSec(r.end_time) - toSec(r.start_time)) / shift) : 0;
}
const barColor = (p) => (p > 1 ? 'bg-red-500' : p > 0.92 ? 'bg-amber-500' : 'bg-green-500');
</script>

<template>
	<div class="flex h-full flex-col gap-2 overflow-y-auto p-2">
		<section v-for="t in sorted" :key="t.name" class="rounded-xl border bg-surface-white shadow-sm transition" :class="focusTech === t.name ? 'border-[var(--c)] ring-1 ring-[var(--c)]' : 'border-outline-gray-2'" :style="{ '--c': colors[t.name] }">
			<button class="flex w-full items-center gap-2 px-3 py-2 text-left" :aria-pressed="focusTech === t.name" @click="emit('focus', focusTech === t.name ? '' : t.name)">
				<span class="h-3 w-3 shrink-0 rounded-full" :style="{ background: colors[t.name] }" />
				<span class="min-w-0 flex-1 truncate text-sm font-medium">{{ t.technician_name || t.name }}</span>
				<span v-if="byTech[t.name]?.overtime_min" class="rounded bg-red-50 px-1.5 py-0.5 text-[10px] font-medium text-red-700">+{{ fmtDuration(byTech[t.name].overtime_min) }} overtime</span>
				<span class="text-xs text-ink-gray-5">{{ jobStops(t.name).length }} jobs</span>
			</button>
			<div v-if="byTech[t.name]" class="px-3 pb-1">
				<div class="h-1.5 overflow-hidden rounded-full bg-surface-gray-3" role="progressbar" :aria-valuenow="Math.round(load(t.name) * 100)" aria-valuemin="0" aria-valuemax="100" :aria-label="`Day filled: ${Math.round(load(t.name) * 100)}%`">
					<div class="h-full rounded-full" :class="barColor(load(t.name))" :style="{ width: Math.min(100, load(t.name) * 100) + '%' }" />
				</div>
				<div class="mt-1 flex justify-between text-[11px] text-ink-gray-5">
					<span>{{ fmtTime(byTech[t.name].start_time) }}–{{ fmtTime(byTech[t.name].end_time) }}</span>
					<span>{{ fmtDuration(byTech[t.name].drive_min) }} · {{ fmtDist(byTech[t.name].drive_km) }}</span>
				</div>
			</div>
			<p v-else-if="t.note" class="px-3 pb-1 text-[11px] text-amber-700">{{ t.note }}</p>
			<DragList :tech="t.name" :disabled="readonly" class="space-y-1 px-2 pb-2 pt-1" @drop="emit('drop', $event)">
				<div v-for="(s, i) in jobStops(t.name)" :key="s.job" :data-job="s.job" class="group flex items-center gap-2 rounded-lg border px-2 py-1.5 text-xs" :class="[openJob === s.job ? 'border-[var(--c)] bg-surface-gray-2' : 'border-transparent hover:bg-surface-gray-2', hoverJob === s.job ? 'bg-surface-gray-2' : '']" @mouseenter="emit('hover-job', s.job)" @mouseleave="emit('hover-job', '')">
					<span data-handle class="grid h-5 w-5 shrink-0 cursor-grab place-items-center rounded-full text-[10px] font-semibold text-white" :style="{ background: colors[t.name] }" title="Drag to move">{{ i + 1 }}</span>
					<button class="min-w-0 flex-1 truncate text-left" @click="emit('open-job', s.job)">
						<span class="font-medium">{{ jobs[s.job]?.customer_name || s.job }}</span>
						<span class="ml-1 text-ink-gray-5">{{ fmtTime(s.arrive) }}</span>
					</button>
					<span v-if="s.warnings" class="text-amber-600" title="Time window missed"><Icon name="alert" :size="12" /></span>
					<button class="text-ink-gray-4 hover:text-ink-gray-8" :class="s.locked ? '!text-ink-gray-9' : 'opacity-0 group-hover:opacity-100'" :aria-label="s.locked ? 'Unlock job' : 'Lock job'" @click="emit('lock', s.job, !s.locked)"><Icon :name="s.locked ? 'lock' : 'unlock'" :size="12" /></button>
				</div>
				<p v-if="!jobStops(t.name).length" class="rounded-lg border border-dashed border-outline-gray-2 px-2 py-2 text-center text-[11px] text-ink-gray-4">Drop a job here</p>
			</DragList>
		</section>
	</div>
</template>
