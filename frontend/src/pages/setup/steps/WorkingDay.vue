<script setup>
import { inject, reactive } from "vue";
import { useSetup } from "@/stores/setup";
import Field from "@/components/Field.vue";
import StepFrame from "./StepFrame.vue";

const nav = inject("nav");
const { state, save, settings } = useSetup();
const hm = (t) => (t || "").slice(0, 5);
const form = reactive({
	work_start: hm(settings.value.work_start) || "08:00",
	work_end: hm(settings.value.work_end) || "17:00",
	break_minutes: settings.value.break_minutes ?? 30,
	break_after: hm(settings.value.break_after) || "12:00",
	break_before: hm(settings.value.break_before) || "13:30",
	max_overtime_min: settings.value.max_overtime_min ?? 60,
	default_holiday_list: settings.value.default_holiday_list || "",
});
const bad = () =>
	form.work_start >= form.work_end ||
	(form.break_minutes > 0 && form.break_before < form.break_after);

async function next() {
	await save(
		{
			...form,
			work_start: `${form.work_start}:00`,
			work_end: `${form.work_end}:00`,
			break_after: `${form.break_after}:00`,
			break_before: `${form.break_before}:00`,
		},
		"skills"
	);
	nav.next();
}
const input = "w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm";
</script>

<template>
	<StepFrame
		title="Working day"
		intro="Default hours for every technician. You can give one technician their own hours later."
		:next-disabled="bad()"
		@next="next"
	>
		<div class="grid gap-4 sm:grid-cols-2">
			<Field label="Day starts" for="ws"
				><input id="ws" v-model="form.work_start" type="time" :class="input"
			/></Field>
			<Field label="Day ends" for="we"
				><input id="we" v-model="form.work_end" type="time" :class="input"
			/></Field>
			<Field label="Break length (minutes)" for="bm" hint="0 = no break"
				><input
					id="bm"
					v-model.number="form.break_minutes"
					type="number"
					min="0"
					:class="input"
			/></Field>
			<Field label="Longest overtime (minutes)" for="ot"
				><input
					id="ot"
					v-model.number="form.max_overtime_min"
					type="number"
					min="0"
					:class="input"
			/></Field>
			<Field label="Break starts no earlier than" for="ba"
				><input id="ba" v-model="form.break_after" type="time" :class="input"
			/></Field>
			<Field label="Break starts no later than" for="bb"
				><input id="bb" v-model="form.break_before" type="time" :class="input"
			/></Field>
		</div>
		<p v-if="bad()" class="text-sm text-rw-red-ink">
			Check the times: the day must end after it starts, and the break window must end after
			it starts.
		</p>
		<Field
			label="Holiday list"
			for="hl"
			hint="Days on this list are skipped when planning. Weekly days off belong in the holiday list."
		>
			<select id="hl" v-model="form.default_holiday_list" :class="input">
				<option value="">None</option>
				<option v-for="h in state.data.holiday_lists" :key="h" :value="h">{{ h }}</option>
			</select>
			<a
				href="/desk/holiday-list/new"
				target="_blank"
				class="mt-1 inline-block text-xs text-rw-accent-text underline"
				>Create a holiday list</a
			>
		</Field>
	</StepFrame>
</template>
