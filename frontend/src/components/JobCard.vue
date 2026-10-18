<script setup>
import { computed } from 'vue';
import { PRIORITY_STYLE } from '@/lib/colors';
import { fmtTime } from '@/lib/time';
import Icon from './Icon.vue';

const props = defineProps({ job: Object, stop: Object, tech: String, technicians: Array, colors: Object, readonly: Boolean });
const emit = defineEmits(['close', 'lock', 'remove', 'move']);
const others = computed(() => (props.technicians || []).filter((t) => t.name !== props.tech));
</script>

<template>
	<aside v-if="job" class="absolute bottom-3 left-3 z-10 w-[320px] max-w-[calc(100%-1.5rem)] glass rounded-xl p-3 text-sm" aria-label="Job details">
		<div class="flex items-start gap-2">
			<div class="min-w-0 flex-1">
				<h3 class="truncate font-semibold">{{ job.customer_name || job.name }}</h3>
				<p class="text-xs text-rw-ink-3">{{ job.name }} · {{ job.job_type }}</p>
			</div>
			<span class="text-xs font-semibold" :class="PRIORITY_STYLE[job.priority]?.cls">{{ job.priority }}</span>
			<button class="text-rw-ink-3 hover:text-rw-ink" aria-label="Close" @click="emit('close')"><Icon name="x" /></button>
		</div>
		<dl class="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs">
			<dt class="text-rw-ink-3">Technician</dt>
			<dd class="flex items-center gap-1.5"><template v-if="tech"><span class="h-2 w-2 rounded-full" :style="{ background: colors[tech] }" />{{ tech }}</template><template v-else>Not planned</template></dd>
			<template v-if="stop"><dt class="text-rw-ink-3">Arrives</dt><dd>{{ fmtTime(stop.arrive) }} · done {{ fmtTime(stop.finish) }}</dd></template>
			<dt class="text-rw-ink-3">Window</dt>
			<dd>{{ job.window_from ? `${fmtTime(job.window_from)}–${fmtTime(job.window_to)}` : 'Any time' }} · {{ job.duration_min }} min</dd>
			<template v-if="job.skills?.length"><dt class="text-rw-ink-3">Skills</dt><dd>{{ job.skills.join(', ') }}</dd></template>
			<template v-if="stop?.warnings"><dt class="text-rw-ink-3">Warning</dt><dd class="text-rw-amber-ink">Time window is missed</dd></template>
		</dl>
		<div v-if="!readonly" class="mt-3 flex flex-wrap items-center gap-1.5">
			<button v-if="tech" class="inline-flex items-center gap-1 rounded-md border border-rw-border px-2 py-1 text-xs hover:bg-rw-surface-2" @click="emit('lock', !stop?.locked)">
				<Icon :name="stop?.locked ? 'unlock' : 'lock'" :size="12" /> {{ stop?.locked ? 'Unlock' : 'Lock' }}
			</button>
			<button v-if="tech" class="inline-flex items-center gap-1 rounded-md border border-rw-border px-2 py-1 text-xs hover:bg-rw-surface-2" @click="emit('remove')"><Icon name="x" :size="12" /> Remove</button>
			<select class="rounded-md border border-rw-border bg-rw-surface px-2 py-1 text-xs" aria-label="Move to technician" @change="(e) => { if (e.target.value) emit('move', e.target.value); e.target.value = ''; }">
				<option value="">Move to…</option>
				<option v-for="t in others" :key="t.name" :value="t.name">{{ t.technician_name || t.name }}</option>
			</select>
			<a :href="`/app/service-job/${job.name}`" target="_blank" class="ml-auto text-xs text-rw-ink-3 underline">Open</a>
			<a v-if="job.contact_phone" :href="`tel:${job.contact_phone}`" class="inline-flex items-center gap-1 text-xs text-rw-ink-2"><Icon name="phone" :size="12" /></a>
		</div>
	</aside>
</template>
