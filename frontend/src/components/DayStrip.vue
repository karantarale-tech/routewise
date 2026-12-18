<script setup>
import { computed, watch } from "vue";
import { addDays, fmtDay, isoDay } from "@/lib/time";
import Icon from "./Icon.vue";

const props = defineProps({
	days: Array,
	current: String,
	start: String,
	cols: { type: Number, default: 14 },
});
const emit = defineEmits(["pick", "shift"]);

const today = isoDay(new Date());
const byDate = computed(() => Object.fromEntries((props.days || []).map((d) => [d.date, d])));
const cells = computed(() =>
	Array.from({ length: props.cols }, (_, i) => {
		const date = addDays(props.start, i);
		return byDate.value[date] || { date, jobs: 0, loading: true };
	})
);
const end = computed(() => addDays(props.start, props.cols - 1));
const sameMonth = computed(
	() => fmtDay(props.start, { month: "short" }) === fmtDay(end.value, { month: "short" })
);
const range = computed(() =>
	sameMonth.value
		? `${fmtDay(props.start, { month: "short", day: "numeric" })} – ${fmtDay(end.value, {
				day: "numeric",
		  })}`
		: `${fmtDay(props.start, { day: "numeric", month: "short" })} – ${fmtDay(end.value, {
				day: "numeric",
				month: "short",
		  })}`
);
const year = computed(() => fmtDay(props.start, { month: "long", year: "numeric" }));

// Keep the chosen day inside the visible weeks
watch(
	() => [props.current, props.cols],
	() => {
		if (props.current < props.start || props.current > end.value)
			emit("shift", weekStart(props.current));
	}
);
function weekStart(iso) {
	const d = new Date(`${iso}T12:00:00`);
	return addDays(iso, -((d.getDay() + 6) % 7));
}

const load = (d) =>
	d.holiday ? 0 : d.capacity_hours ? d.job_hours / d.capacity_hours : d.jobs ? 2 : 0;
const tone = (p) => (p >= 1 ? "bg-red-500" : p >= 0.85 ? "bg-amber-500" : "bg-green-500");
const STATUS = {
	Published: ["bg-green-500", "Published"],
	Planned: ["bg-rw-accent", "Planned, not published"],
	Planning: ["bg-amber-500", "Planning now"],
	Failed: ["bg-red-500", "Planning failed"],
	Draft: ["bg-rw-ink-3", "Not planned yet"],
};
const weekend = (iso) => [0, 6].includes(new Date(`${iso}T12:00:00`).getDay());
const label = (d) =>
	`${fmtDay(d.date, { weekday: "long", day: "numeric", month: "long" })}: ${
		d.holiday ? "day off" : `${d.jobs || 0} jobs`
	}${d.plan ? `, ${STATUS[d.plan.status]?.[1] || d.plan.status}` : ""}`;
</script>

<template>
	<div
		class="flex flex-col gap-1 border-b border-rw-border bg-rw-surface px-3 py-2 lg:flex-row lg:items-stretch lg:gap-3"
	>
		<div
			class="flex shrink-0 items-center justify-between lg:w-[9.5rem] lg:flex-col lg:items-start lg:justify-center lg:gap-1.5"
		>
			<div class="leading-tight">
				<div class="text-sm font-semibold text-rw-ink">{{ range }}</div>
				<div class="text-xs text-rw-ink-3">{{ year }}</div>
			</div>
			<div class="flex items-center gap-1">
				<button
					class="grid h-7 w-7 place-items-center rounded-md text-rw-ink-2 hover:bg-rw-surface-2"
					aria-label="Previous weeks"
					@click="emit('shift', addDays(start, -7))"
				>
					<Icon name="chevron-left" :size="16" />
				</button>
				<button
					class="h-7 rounded-md px-2 text-xs font-medium text-rw-ink-2 hover:bg-rw-surface-2"
					@click="emit('pick', today)"
				>
					Today
				</button>
				<button
					class="grid h-7 w-7 place-items-center rounded-md text-rw-ink-2 hover:bg-rw-surface-2"
					aria-label="Next weeks"
					@click="emit('shift', addDays(start, 7))"
				>
					<Icon name="chevron-right" :size="16" />
				</button>
			</div>
		</div>

		<div
			class="grid min-w-0 flex-1 gap-1"
			:style="{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }"
			role="listbox"
			aria-label="Days"
		>
			<button
				v-for="d in cells"
				:key="d.date"
				role="option"
				:aria-selected="d.date === current"
				:aria-label="label(d)"
				class="flex min-w-0 flex-col items-center gap-1 rounded-xl px-1 py-1.5 transition"
				:class="[
					d.date === current
						? 'bg-rw-blue-soft ring-1 ring-rw-accent'
						: 'hover:bg-rw-surface-2',
					d.holiday || (weekend(d.date) && !d.jobs) ? 'text-rw-ink-3' : 'text-rw-ink',
				]"
				@click="emit('pick', d.date)"
			>
				<span class="text-[11px] font-medium uppercase tracking-wide text-rw-ink-3">{{
					fmtDay(d.date, { weekday: "short" })
				}}</span>
				<span
					class="grid h-7 min-w-7 place-items-center rounded-full px-1 text-sm font-semibold tabular-nums"
					:class="d.date === today ? 'bg-rw-accent text-white' : ''"
					>{{ fmtDay(d.date, { day: "numeric" }) }}</span
				>
				<span
					class="block h-1 w-full max-w-[3.5rem] overflow-hidden rounded-full"
					:class="
						d.holiday || !d.jobs
							? 'border border-dashed border-rw-border'
							: 'bg-rw-surface-3'
					"
				>
					<span
						v-if="d.jobs && !d.holiday"
						class="block h-full"
						:class="tone(load(d))"
						:style="{ width: Math.min(100, load(d) * 100) + '%' }"
					/>
				</span>
				<span class="flex h-4 items-center gap-1 text-[11px] tabular-nums text-rw-ink-3">
					<span
						v-if="d.plan"
						class="h-1.5 w-1.5 shrink-0 rounded-full"
						:class="STATUS[d.plan.status]?.[0] || 'bg-rw-ink-3'"
						:title="STATUS[d.plan.status]?.[1]"
					/>
					<template v-if="d.holiday">Off</template>
					<template v-else-if="d.jobs"
						>{{ d.jobs }}<span class="hidden sm:inline">&nbsp;jobs</span></template
					>
					<template v-else>–</template>
				</span>
			</button>
		</div>

		<div
			class="hidden shrink-0 flex-col justify-center gap-1 text-[11px] text-rw-ink-3 2xl:flex"
		>
			<span class="flex items-center gap-1.5"
				><i class="h-1.5 w-1.5 rounded-full bg-green-500" />Published</span
			>
			<span class="flex items-center gap-1.5"
				><i class="h-1.5 w-1.5 rounded-full bg-rw-accent" />Planned</span
			>
			<span class="flex items-center gap-1.5"
				><i class="h-1.5 w-1.5 rounded-full bg-rw-ink-3" />Not planned</span
			>
		</div>
	</div>
</template>
