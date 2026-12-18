<script setup>
import { Button, Dialog } from "frappe-ui";
import { computed } from "vue";
import { fmtDuration } from "@/lib/time";

const props = defineProps({ compare: Object, busy: Boolean });
const emit = defineEmits(["use", "again", "close"]);

// better: +1 when a bigger number is better, -1 when a smaller one is
const ROWS = [
	{ key: "planned", label: "Jobs planned", better: 1 },
	{ key: "not_planned", label: "Not planned", better: -1 },
	{ key: "drive_min", label: "Driving", better: -1, time: true },
	{ key: "overtime_min", label: "Overtime", better: -1, time: true },
	{
		key: "spread_min",
		label: "Busiest vs. least busy",
		better: -1,
		time: true,
		noCurrent: true,
	},
];

const current = computed(() => props.compare.data?.current || {});
const cards = computed(() => props.compare.data?.candidates || []);
const show = (row, value) => (row.time ? fmtDuration(value) : value);

function delta(row, value) {
	if (row.noCurrent) return null;
	const d = value - (current.value[row.key] ?? 0);
	if (!d) return { text: "same", cls: "text-rw-ink-3" };
	const good = d * row.better > 0;
	const text = `${d > 0 ? "+" : "−"}${row.time ? fmtDuration(Math.abs(d)) : Math.abs(d)}`;
	return { text, cls: good ? "text-rw-green-ink" : "text-rw-red-ink" };
}
</script>

<template>
	<Dialog
		:model-value="compare.open"
		:options="{ title: 'Compare plans', size: '4xl' }"
		@update:model-value="emit('close')"
	>
		<template #body-content>
			<p class="mb-3 text-sm text-rw-ink-2">
				The same day, planned in each style. Changes are against the plan you have now.
				Nothing changes until you pick one.
			</p>
			<div
				v-if="compare.loading"
				class="rounded-xl border border-dashed border-rw-border p-6 text-center text-sm text-rw-ink-3"
				role="status"
			>
				Planning the day in every style. This takes about as long as one plan.
			</div>
			<div
				v-else-if="compare.error"
				class="rounded-xl border border-rw-border bg-rw-red-soft p-4 text-sm text-rw-red-ink"
				role="alert"
			>
				{{ compare.error }}
				<Button class="ml-2" variant="subtle" @click="emit('again')">Try again</Button>
			</div>
			<div v-else-if="cards.length" class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
				<article
					v-for="c in cards"
					:key="c.index"
					class="flex flex-col rounded-xl border border-rw-border bg-rw-surface p-3"
				>
					<h3 class="text-sm font-semibold text-rw-ink">{{ c.styles.join(" · ") }}</h3>
					<dl class="mt-2 flex-1 space-y-1.5 text-sm">
						<div
							v-for="row in ROWS"
							:key="row.key"
							class="flex items-baseline justify-between gap-2"
						>
							<dt class="text-rw-ink-3">{{ row.label }}</dt>
							<dd class="text-rw-ink">
								{{ show(row, c.kpis[row.key]) }}
								<span
									v-if="delta(row, c.kpis[row.key])"
									class="ml-1 text-xs"
									:class="delta(row, c.kpis[row.key]).cls"
									>{{ delta(row, c.kpis[row.key]).text }}</span
								>
							</dd>
						</div>
					</dl>
					<Button
						class="mt-3 w-full"
						variant="solid"
						:disabled="busy"
						@click="emit('use', c.index)"
						>Use this plan</Button
					>
				</article>
			</div>
		</template>
	</Dialog>
</template>
