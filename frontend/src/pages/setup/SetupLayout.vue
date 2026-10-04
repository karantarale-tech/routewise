<script setup>
import { computed, defineAsyncComponent, onMounted, provide, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import Icon from '@/components/Icon.vue';
import PreviewMap from '@/components/PreviewMap.vue';
import { STEPS, useSetup } from '@/stores/setup';

const route = useRoute();
const router = useRouter();
const setup = useSetup();
const { state, done } = setup;

const parts = {
	welcome: defineAsyncComponent(() => import('./steps/Welcome.vue')),
	roads: defineAsyncComponent(() => import('./steps/MapRoads.vue')),
	depots: defineAsyncComponent(() => import('./steps/Depots.vue')),
	hours: defineAsyncComponent(() => import('./steps/WorkingDay.vue')),
	skills: defineAsyncComponent(() => import('./steps/SkillsJobTypes.vue')),
	technicians: defineAsyncComponent(() => import('./steps/Technicians.vue')),
	extras: defineAsyncComponent(() => import('./steps/Extras.vue')),
	style: defineAsyncComponent(() => import('./steps/PlanningStyle.vue')),
	jobs: defineAsyncComponent(() => import('./steps/Jobs.vue')),
	ready: defineAsyncComponent(() => import('./steps/Ready.vue')),
};

// What the right-hand map shows. Steps update it through `preview`.
const preview = ref({ points: [], shape: '', pin: null, pickable: false, onPick: null });
provide('preview', preview);

const index = computed(() => Math.max(0, STEPS.findIndex((s) => s.id === route.params.step)));
const current = computed(() => STEPS[index.value]);

onMounted(async () => {
	await setup.load();
	if (!route.params.step) {
		const resume = STEPS.findIndex((s) => s.id === state.data.setup_step);
		router.replace(`/setup/${STEPS[Math.max(0, resume)].id}`);
	}
	preview.value.points = state.depots.map((d) => [d.latitude, d.longitude]).filter((p) => p[0]);
});

const go = (id) => router.push(`/setup/${id}`);
const next = () => go(STEPS[Math.min(STEPS.length - 1, index.value + 1)].id);
const back = () => go(STEPS[Math.max(0, index.value - 1)].id);
provide('nav', { next, back, go, index });
</script>

<template>
	<div class="grid h-full min-h-0 grid-cols-1 lg:grid-cols-[240px_minmax(0,1fr)_minmax(0,38%)]">
		<nav class="hidden overflow-y-auto border-r border-outline-gray-2 bg-surface-white p-4 lg:block" aria-label="Setup steps">
			<h1 class="mb-4 text-sm font-semibold">Set up RouteWise</h1>
			<ol class="space-y-0.5">
				<li v-for="(s, i) in STEPS" :key="s.id">
					<button class="flex w-full items-center gap-3 rounded-lg px-2.5 py-2 text-left text-sm" :class="s.id === current.id ? 'bg-surface-gray-3 font-medium' : 'hover:bg-surface-gray-2 text-ink-gray-7'" :aria-current="s.id === current.id ? 'step' : undefined" @click="go(s.id)">
						<span class="grid h-5 w-5 shrink-0 place-items-center rounded-full border text-[10px]" :class="done[s.id] ? 'border-green-600 bg-green-600 text-white' : 'border-outline-gray-4 text-ink-gray-5'">
							<Icon v-if="done[s.id]" name="check" :size="11" /><template v-else>{{ i + 1 }}</template>
						</span>
						{{ s.label }}
					</button>
				</li>
			</ol>
		</nav>

		<main class="min-h-0 overflow-y-auto">
			<div class="mx-auto max-w-2xl px-5 py-6">
				<div class="mb-1 flex items-center gap-2 text-xs text-ink-gray-5">
					Step {{ index + 1 }} of {{ STEPS.length }}
					<span v-if="state.saving" class="text-ink-gray-4">· Saving…</span>
				</div>
				<div v-if="!state.loaded" class="py-16 text-center text-sm text-ink-gray-5">Loading…</div>
				<component :is="parts[current.id]" v-else :key="current.id" />
			</div>
		</main>

		<aside class="hidden border-l border-outline-gray-2 lg:block" aria-label="Map preview">
			<PreviewMap :points="preview.points" :shape="preview.shape" :pin="preview.pin" :pickable="preview.pickable" @pick="(p) => preview.onPick?.(p)" />
		</aside>
	</div>
</template>
