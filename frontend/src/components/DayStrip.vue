<script setup>
import { fmtDay } from '@/lib/time';
defineProps({ days: Array, current: String });
const emit = defineEmits(['pick']);
const load = (d) => (d.capacity_hours ? d.job_hours / d.capacity_hours : d.jobs ? 2 : 0);
const tone = (p) => (p >= 1 ? 'bg-red-500' : p >= 0.85 ? 'bg-amber-500' : 'bg-green-500');
</script>

<template>
	<div class="flex gap-1.5 overflow-x-auto border-b border-outline-gray-2 bg-surface-white px-3 py-1.5" role="listbox" aria-label="Days">
		<button v-for="d in days" :key="d.date" role="option" :aria-selected="d.date === current" class="w-[74px] shrink-0 rounded-lg border px-2 py-1 text-left transition" :class="d.date === current ? 'border-[#0072B2] bg-surface-gray-2' : 'border-outline-gray-2 hover:bg-surface-gray-2'" @click="emit('pick', d.date)">
			<div class="flex items-center justify-between text-[11px] font-medium">
				{{ fmtDay(d.date, { weekday: 'short', day: 'numeric' }) }}
				<span v-if="d.plan" class="h-1.5 w-1.5 rounded-full" :class="d.plan.status === 'Published' ? 'bg-green-500' : 'bg-[#0072B2]'" :title="d.plan.status" />
			</div>
			<div class="mt-1 h-1 overflow-hidden rounded-full bg-surface-gray-3"><div class="h-full" :class="tone(load(d))" :style="{ width: Math.min(100, load(d) * 100) + '%' }" /></div>
			<div class="mt-0.5 text-[10px] text-ink-gray-5">{{ d.jobs }} jobs</div>
		</button>
	</div>
</template>
