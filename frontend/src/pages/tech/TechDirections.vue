<script setup>
import { computed } from 'vue';
import { fmtDist, fmtDuration } from '@/lib/time';
import { navLinks } from '@/lib/navigate';
import { useTechRoute } from '@/stores/techRoute';
import TechShell from './TechShell.vue';

const props = defineProps({ seq: String });
const tr = useTechRoute();
const stop = computed(() => tr.stops.value.find((s) => String(s.seq) === props.seq));
const steps = computed(() => stop.value?.steps || []);
</script>

<template>
	<TechShell title="Directions" :back="`/tech/stop/${seq}`">
		<div v-if="stop" class="space-y-3 p-3">
			<p class="rounded-xl bg-surface-white p-3 text-sm shadow-sm">{{ fmtDuration(stop.drive_min) }} · {{ fmtDist(stop.km) }} to {{ stop.job?.customer_name || stop.job_id }}</p>
			<ol v-if="steps.length" class="divide-y divide-outline-gray-2 overflow-hidden rounded-xl bg-surface-white shadow-sm">
				<li v-for="(s, i) in steps" :key="i" class="flex gap-3 px-3 py-2.5 text-sm">
					<span class="w-6 shrink-0 text-ink-gray-5">{{ i + 1 }}</span><span class="flex-1">{{ s.text }}</span><span class="text-xs text-ink-gray-5">{{ fmtDist(s.metres / 1000) }}</span>
				</li>
			</ol>
			<div v-else class="rounded-xl bg-surface-white p-4 text-sm text-ink-gray-6 shadow-sm">
				Turn-by-turn steps are not available for this leg. Use Navigate for voice directions.
				<div class="mt-3 grid grid-cols-3 gap-2"><a v-for="l in navLinks(stop.lat, stop.lng)" :key="l.label" :href="l.href" target="_blank" rel="noopener" class="rounded-lg border border-outline-gray-3 py-2 text-center text-xs font-medium">{{ l.label }}</a></div>
			</div>
		</div>
	</TechShell>
</template>
