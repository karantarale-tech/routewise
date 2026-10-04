<script setup>
import { fmtDist, fmtDuration } from '@/lib/time';
defineProps({ plan: Object, progress: Object, busy: Boolean });
const PHASES = { collect: 'Reading jobs', roads: 'Getting road times', solve: 'Finding the best routes', save: 'Saving the plan', draw: 'Drawing roads' };
</script>

<template>
	<div class="border-b border-outline-gray-2 bg-surface-white">
		<div v-if="busy" class="px-3 py-1.5" role="status" aria-live="polite">
			<div class="mb-1 flex justify-between text-xs text-ink-gray-6"><span>{{ PHASES[progress?.phase] || 'Starting' }}…</span><span v-if="progress?.elapsed">{{ progress.elapsed }} s</span></div>
			<div class="h-1.5 overflow-hidden rounded-full bg-surface-gray-3"><div class="h-full rounded-full bg-[#0072B2] transition-all duration-700" :style="{ width: (progress?.pct || 3) + '%' }" /></div>
		</div>
		<dl v-else-if="plan" class="flex flex-wrap items-center gap-x-6 gap-y-1 px-3 py-1.5 text-xs text-ink-gray-6">
			<div><dt class="inline">Planned </dt><dd class="inline font-semibold text-ink-gray-9">{{ plan.jobs_planned }}/{{ plan.jobs_total }}</dd></div>
			<div><dt class="inline">Driving </dt><dd class="inline font-semibold text-ink-gray-9">{{ fmtDuration(plan.drive_min) }} · {{ fmtDist(plan.drive_km) }}</dd></div>
			<div><dt class="inline">Overtime </dt><dd class="inline font-semibold text-ink-gray-9">{{ fmtDuration(plan.overtime_min) }}</dd></div>
			<div><dt class="inline">Busy </dt><dd class="inline font-semibold text-ink-gray-9">{{ Math.round(plan.utilization_pct || 0) }}%</dd></div>
			<span v-if="plan.status === 'Published'" class="rounded-full bg-green-100 px-2 py-0.5 font-medium text-green-800">Published</span>
			<span v-if="plan.status === 'Failed'" class="rounded-full bg-red-100 px-2 py-0.5 font-medium text-red-800" :title="plan.last_error">Failed</span>
			<span v-if="plan.road_source" class="ml-auto" :class="plan.road_source === 'Roads' ? 'text-green-700' : 'text-amber-700'">{{ plan.road_source === 'Roads' ? 'Road times' : 'Estimated times' }}</span>
		</dl>
	</div>
</template>
