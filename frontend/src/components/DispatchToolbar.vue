<script setup>
import { Button } from "frappe-ui";
import { computed } from "vue";
import { fmtDay } from "@/lib/time";
import Icon from "./Icon.vue";
import MoreMenu from "./MoreMenu.vue";

const props = defineProps({
	date: String,
	depot: String,
	depots: Array,
	plan: Object,
	busy: Boolean,
	hasRoutes: Boolean,
	query: String,
	narrow: Boolean,
	showDays: Boolean,
	showTimeline: Boolean,
	plannable: Number,
	noJobs: Boolean,
});
const emit = defineEmits([
	"day",
	"depot",
	"style",
	"run",
	"cancel",
	"publish",
	"undo",
	"redo",
	"unlock",
	"search",
	"update:query",
	"shortcuts",
	"toggle-days",
	"toggle-timeline",
	"plan-days",
	"redraw",
	"compare",
	"plan-week",
]);
const styles = ["Balanced", "Least driving", "Important jobs first", "Fair workload"];
const published = computed(() => props.plan?.status === "Published");
const menu = computed(() => [
	{
		label: "Fill gaps (keep everything else)",
		onSelect: () => emit("run", "fill"),
		disabled: props.busy,
		hidden: !props.hasRoutes,
	},
	{
		label: "Compare plans (try every style)",
		onSelect: () => emit("compare"),
		disabled: props.busy,
		hidden: !props.hasRoutes,
	},
	{
		label: "Unlock all jobs",
		onSelect: () => emit("unlock"),
		disabled: props.busy,
		hidden: !props.hasRoutes,
	},
	{
		label: "Redraw roads (travel times were estimated)",
		onSelect: () => emit("redraw"),
		disabled: props.busy,
		hidden: props.plan?.road_source !== "Partly estimated",
	},
	{
		label: props.plannable
			? `Plan the ${props.plannable} other days with jobs`
			: "Plan other days with jobs",
		onSelect: () => emit("plan-days"),
		disabled: props.busy || !props.plannable,
	},
	{
		label: "Plan the next 3 days together",
		onSelect: () => emit("plan-week", 3),
		disabled: props.busy,
	},
	{
		label: "Plan the next 7 days together",
		onSelect: () => emit("plan-week", 7),
		disabled: props.busy,
	},
	{ label: "Day strip", onSelect: () => emit("toggle-days"), checked: props.showDays },
	{ label: "Timeline", onSelect: () => emit("toggle-timeline"), checked: props.showTimeline },
	{ label: "Keyboard shortcuts", onSelect: () => emit("shortcuts"), key: "?" },
]);
</script>

<template>
	<div
		class="flex flex-wrap items-center gap-x-2 gap-y-2 border-b border-rw-border bg-rw-surface px-3 py-2"
	>
		<div class="flex items-center">
			<button
				class="grid h-9 w-9 place-items-center rounded-md text-rw-ink-2 hover:bg-rw-surface-2"
				aria-label="Previous day"
				@click="emit('day', -1)"
			>
				<Icon name="chevron-left" />
			</button>
			<div class="min-w-[9.5rem] text-center text-sm font-semibold text-rw-ink">
				{{
					fmtDay(date, {
						weekday: "short",
						day: "numeric",
						month: "short",
						year: "numeric",
					})
				}}
			</div>
			<button
				class="grid h-9 w-9 place-items-center rounded-md text-rw-ink-2 hover:bg-rw-surface-2"
				aria-label="Next day"
				@click="emit('day', 1)"
			>
				<Icon name="chevron-right" />
			</button>
		</div>
		<select
			v-if="depots.length > 1"
			:value="depot"
			class="h-9 rounded-md border px-2 text-sm"
			aria-label="Depot"
			@change="emit('depot', $event.target.value)"
		>
			<option v-for="d in depots" :key="d.name" :value="d.name">{{ d.name }}</option>
		</select>
		<select
			:value="plan?.planning_style"
			class="h-9 rounded-md border px-2 text-sm"
			aria-label="Planning style"
			title="Planning style"
			@change="emit('style', $event.target.value)"
		>
			<option v-for="s in styles" :key="s" :value="s">{{ s }}</option>
			<option v-if="plan?.planning_style === 'Custom'" value="Custom">Custom</option>
		</select>
		<div
			class="relative order-last w-full min-w-[10rem] sm:order-none sm:w-auto sm:flex-1 sm:max-w-xs"
		>
			<Icon
				name="search"
				:size="14"
				class="pointer-events-none absolute left-2.5 top-3 text-rw-ink-3"
			/>
			<input
				id="rw-search"
				:value="query"
				type="search"
				placeholder="Search jobs or customers"
				aria-label="Search jobs or customers"
				class="h-9 w-full rounded-md border pl-8 pr-2 text-sm"
				@input="emit('update:query', $event.target.value)"
				@keydown.enter="emit('search')"
			/>
		</div>
		<div class="ml-auto flex items-center gap-1">
			<button
				class="grid h-9 w-9 place-items-center rounded-md text-rw-ink-2 hover:bg-rw-surface-2 disabled:opacity-40"
				:disabled="busy"
				aria-label="Undo"
				title="Undo (Ctrl+Z)"
				@click="emit('undo')"
			>
				<Icon name="undo" />
			</button>
			<button
				class="grid h-9 w-9 place-items-center rounded-md text-rw-ink-2 hover:bg-rw-surface-2 disabled:opacity-40"
				:disabled="busy"
				aria-label="Redo"
				title="Redo (Ctrl+Shift+Z)"
				@click="emit('redo')"
			>
				<Icon name="redo" />
			</button>
			<template v-if="busy"
				><Button variant="subtle" @click="emit('cancel')">Cancel</Button></template
			>
			<template v-else-if="!hasRoutes"
				><Button
					variant="solid"
					class="rw-primary"
					:disabled="noJobs"
					:title="noJobs ? 'Add a job for this day first' : ''"
					@click="emit('run', 'full')"
					><span class="flex items-center gap-1.5"
						><Icon name="play" :size="12" /> Plan day</span
					></Button
				></template
			>
			<template v-else>
				<Button variant="subtle" @click="emit('run', 'replan')">Re-plan</Button>
				<Button variant="solid" class="rw-primary" @click="emit('publish')">{{
					published ? "Re-publish" : "Publish"
				}}</Button>
			</template>
			<MoreMenu :items="menu" />
		</div>
	</div>
</template>
