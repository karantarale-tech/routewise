<script setup>
import { computed, onMounted } from "vue";
import { fmtDist, fmtDuration } from "@/lib/time";
import { navLinks } from "@/lib/navigate";
import { useTechRoute } from "@/stores/techRoute";
import TechShell from "./TechShell.vue";

const props = defineProps({ seq: String });
const tr = useTechRoute();
const stop = computed(() => tr.stops.value.find((s) => String(s.seq) === props.seq));
const steps = computed(() => stop.value?.steps || []);
// Opened straight from a link or a reload: the route is not loaded yet
onMounted(tr.ensure);
</script>

<template>
	<TechShell title="Directions" :back="`/tech/stop/${seq}`">
		<div v-if="!stop" class="p-6 text-center text-sm text-rw-ink-3">
			{{
				tr.state.loading || !tr.state.loaded
					? "Loading…"
					: "This stop is no longer on your route."
			}}
		</div>
		<div v-else class="space-y-3 p-3">
			<p class="rounded-xl bg-rw-surface p-3 text-sm">
				{{ fmtDuration(stop.drive_min) }} · {{ fmtDist(stop.km) }} to
				{{ stop.job?.customer_name || stop.job_id }}
			</p>
			<ol
				v-if="steps.length"
				class="divide-y divide-rw-border overflow-hidden rounded-xl bg-rw-surface"
			>
				<li v-for="(s, i) in steps" :key="i" class="flex gap-3 px-3 py-2.5 text-sm">
					<span class="w-6 shrink-0 text-rw-ink-3">{{ i + 1 }}</span
					><span class="flex-1">{{ s.text }}</span
					><span class="text-xs text-rw-ink-3">{{ fmtDist(s.metres / 1000) }}</span>
				</li>
			</ol>
			<div v-else class="rounded-xl bg-rw-surface p-4 text-sm text-rw-ink-2">
				Turn-by-turn steps are not available for this leg. Use Navigate for voice
				directions.
				<div class="mt-3 grid grid-cols-3 gap-2">
					<a
						v-for="l in navLinks(stop.lat, stop.lng)"
						:key="l.label"
						:href="l.href"
						target="_blank"
						rel="noopener"
						class="rounded-lg border border-rw-border py-2 text-center text-xs font-medium"
						>{{ l.label }}</a
					>
				</div>
			</div>
		</div>
	</TechShell>
</template>
