<script setup>
import { computed, defineAsyncComponent, onMounted, provide, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import Icon from "@/components/Icon.vue";
import PreviewMap from "@/components/PreviewMap.vue";
import { STEPS, useSetup } from "@/stores/setup";

const route = useRoute();
const router = useRouter();
const setup = useSetup();
const { state, done, status } = setup;

const parts = {
	welcome: defineAsyncComponent(() => import("./steps/Welcome.vue")),
	roads: defineAsyncComponent(() => import("./steps/MapRoads.vue")),
	traffic: defineAsyncComponent(() => import("./steps/Traffic.vue")),
	depots: defineAsyncComponent(() => import("./steps/Depots.vue")),
	hours: defineAsyncComponent(() => import("./steps/WorkingDay.vue")),
	skills: defineAsyncComponent(() => import("./steps/SkillsJobTypes.vue")),
	technicians: defineAsyncComponent(() => import("./steps/Technicians.vue")),
	extras: defineAsyncComponent(() => import("./steps/Extras.vue")),
	style: defineAsyncComponent(() => import("./steps/PlanningStyle.vue")),
	jobs: defineAsyncComponent(() => import("./steps/Jobs.vue")),
	ready: defineAsyncComponent(() => import("./steps/Ready.vue")),
};

// What the right-hand map shows. Steps update it through `preview`.
const preview = ref({ points: [], shape: "", pin: null, pickable: false, onPick: null });
provide("preview", preview);

const index = computed(() =>
	Math.max(
		0,
		STEPS.findIndex((s) => s.id === route.params.step)
	)
);
const current = computed(() => STEPS[index.value]);

onMounted(start);

async function start() {
	if (!(await setup.load())) return;
	if (!route.params.step) {
		const resume = STEPS.findIndex((s) => s.id === state.data.setup_step);
		router.replace(`/setup/${STEPS[Math.max(0, resume)].id}`);
	}
	preview.value.points = state.depots.map((d) => [d.latitude, d.longitude]).filter((p) => p[0]);
}

const go = (id) => router.push(`/setup/${id}`);
const next = () => go(STEPS[Math.min(STEPS.length - 1, index.value + 1)].id);
const back = () => go(STEPS[Math.max(0, index.value - 1)].id);
provide("nav", { next, back, go, index });
</script>

<template>
	<div class="grid h-full min-h-0 grid-cols-1 lg:grid-cols-[272px_minmax(0,1fr)_minmax(0,36%)]">
		<nav
			class="hidden overflow-y-auto border-r border-rw-border bg-rw-surface p-4 lg:block"
			aria-label="Setup steps"
		>
			<h1 class="mb-4 text-sm font-semibold">Set up RouteWise</h1>
			<ol class="space-y-0.5">
				<li v-for="(s, i) in STEPS" :key="s.id">
					<button
						class="flex w-full items-start gap-3 rounded-4 px-2.5 py-2 text-left text-sm"
						:class="s.id === current.id ? 'bg-rw-surface-3' : 'hover:bg-rw-surface-2'"
						:aria-current="s.id === current.id ? 'step' : undefined"
						@click="go(s.id)"
					>
						<span
							class="mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full border text-xs"
							:class="
								status[s.id].state === 'ok'
									? 'border-rw-green-ink bg-green-700 text-white'
									: status[s.id].state === 'warn'
									? 'border-amber-500 bg-amber-500 text-white'
									: 'border-rw-border text-rw-ink-3'
							"
						>
							<Icon
								v-if="status[s.id].state === 'ok'"
								name="check"
								:size="11"
							/><Icon
								v-else-if="status[s.id].state === 'warn'"
								name="alert"
								:size="11"
							/><template v-else>{{ i + 1 }}</template>
						</span>
						<span class="min-w-0 flex-1">
							<span
								class="block"
								:class="
									s.id === current.id
										? 'font-medium text-rw-ink'
										: 'text-rw-ink-2'
								"
								>{{ s.label }}</span
							>
							<span
								v-if="status[s.id].summary"
								class="block truncate text-xs"
								:class="
									status[s.id].state === 'warn'
										? 'text-rw-amber-ink'
										: 'text-rw-ink-3'
								"
								:title="status[s.id].summary"
								>{{ status[s.id].summary }}</span
							>
						</span>
					</button>
				</li>
			</ol>
		</nav>

		<main class="relative min-h-0 min-w-0 overflow-y-auto">
			<div class="mx-auto max-w-2xl px-5 py-6">
				<div class="mb-1 flex items-center gap-2 text-xs text-rw-ink-3">
					Step {{ index + 1 }} of {{ STEPS.length }}
					<span v-if="state.saving" class="text-rw-ink-3">· Saving…</span>
				</div>
				<div v-if="state.error && !state.loaded" class="py-16 text-center" role="alert">
					<p class="text-sm text-rw-red-ink">{{ state.error }}</p>
					<button
						class="mt-3 rounded-3 bg-rw-accent px-4 py-2 text-sm font-medium text-white"
						@click="start"
					>
						Retry
					</button>
				</div>
				<div v-else-if="!state.loaded" class="py-16 text-center text-sm text-rw-ink-3">
					Loading…
				</div>
				<component :is="parts[current.id]" v-else :key="current.id" />
			</div>
		</main>

		<aside class="hidden border-l border-rw-border lg:block" aria-label="Map preview">
			<PreviewMap
				:points="preview.points"
				:shape="preview.shape"
				:pin="preview.pin"
				:pickable="preview.pickable"
				@pick="(p) => preview.onPick?.(p)"
			/>
		</aside>
	</div>
</template>
