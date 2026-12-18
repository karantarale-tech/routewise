<script setup>
import { fmtDist, fmtDuration } from "@/lib/time";
defineProps({
	plan: Object,
	progress: Object,
	busy: Boolean,
	traffic: { type: Array, default: () => [] },
});
const PHASES = {
	collect: "Reading jobs",
	roads: "Getting road times",
	solve: "Finding the best routes",
	save: "Saving the plan",
	draw: "Drawing roads",
};
</script>

<template>
	<div class="border-b border-rw-border bg-rw-surface">
		<div v-if="busy" class="px-3 py-1.5" role="status" aria-live="polite">
			<div class="mb-1 flex justify-between text-xs text-rw-ink-2">
				<span>{{ PHASES[progress?.phase] || "Starting" }}…</span
				><span v-if="progress?.elapsed">{{ progress.elapsed }} s</span>
			</div>
			<div class="h-1.5 overflow-hidden rounded-full bg-rw-surface-3">
				<div
					class="h-full rounded-full bg-rw-accent transition-all duration-700"
					:style="{ width: (progress?.pct || 3) + '%' }"
				/>
			</div>
		</div>
		<div
			v-else-if="plan"
			class="flex flex-wrap items-center gap-x-6 gap-y-1 px-3 py-1.5 text-xs text-rw-ink-2"
		>
			<dl class="flex flex-wrap items-center gap-x-6 gap-y-1">
				<div>
					<dt class="inline">Planned</dt>
					<dd class="inline font-semibold text-rw-ink">
						{{ plan.jobs_planned }}/{{ plan.jobs_total }}
					</dd>
				</div>
				<div>
					<dt class="inline">Driving</dt>
					<dd class="inline font-semibold text-rw-ink">
						{{ fmtDuration(plan.drive_min) }} · {{ fmtDist(plan.drive_km) }}
					</dd>
				</div>
				<div>
					<dt class="inline">Overtime</dt>
					<dd class="inline font-semibold text-rw-ink">
						{{ fmtDuration(plan.overtime_min) }}
					</dd>
				</div>
				<div>
					<dt class="inline">Busy</dt>
					<dd class="inline font-semibold text-rw-ink">
						{{ Math.round(plan.utilization_pct || 0) }}%
					</dd>
				</div>
			</dl>
			<span
				v-if="plan.status === 'Published'"
				class="rounded-full bg-rw-green-soft px-2 py-0.5 font-medium text-rw-green-ink"
				>Published</span
			>
			<span
				v-if="plan.status === 'Failed'"
				class="rounded-full bg-rw-red-soft px-2 py-0.5 font-medium text-rw-red-ink"
				:title="plan.last_error"
				>Failed</span
			>
			<span
				v-if="traffic.length"
				class="rounded-full bg-rw-amber-soft px-2 py-0.5 font-medium text-rw-amber-ink"
				title="Drives are slowed at the rush hours set in Settings > Traffic"
				>Traffic</span
			>
			<span
				v-if="plan.road_source"
				class="ml-auto"
				:class="
					['Roads', 'Times only'].includes(plan.road_source)
						? 'text-rw-green-ink'
						: 'text-rw-amber-ink'
				"
				>{{
					["Roads", "Times only"].includes(plan.road_source)
						? "Road times"
						: "Estimated times"
				}}</span
			>
		</div>
	</div>
</template>
