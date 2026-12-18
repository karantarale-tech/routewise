<script setup>
import { inject, reactive } from "vue";
import Field from "@/components/Field.vue";
import { useSetup } from "@/stores/setup";
import StepFrame from "./StepFrame.vue";

const nav = inject("nav");
const { state, save, settings } = useSetup();
const form = reactive({
	company: settings.value.company || "",
	country_code: settings.value.country_code || "",
	units: settings.value.units || "km",
	time_format: settings.value.time_format || "24 h",
});

async function next() {
	await save({ ...form, country_code: form.country_code.toUpperCase() }, "roads");
	nav.next();
}
</script>

<template>
	<StepFrame
		title="Welcome to RouteWise"
		intro="Plan every technician's day on real roads. This setup takes about 15 minutes. You can stop at any time and come back."
		hide-back
		@next="next"
	>
		<div class="grid gap-4 sm:grid-cols-2">
			<Field label="Company" for="company">
				<select
					id="company"
					v-model="form.company"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
				>
					<option v-for="c in state.data.companies" :key="c" :value="c">{{ c }}</option>
				</select>
			</Field>
			<Field
				label="Country code"
				for="cc"
				hint="Two letters, for address search. Example: US, GB, IN."
			>
				<input
					id="cc"
					v-model="form.country_code"
					maxlength="2"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm uppercase"
				/>
			</Field>
			<Field label="Distance units" for="units">
				<select
					id="units"
					v-model="form.units"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
				>
					<option>km</option>
					<option>mi</option>
				</select>
			</Field>
			<Field label="Time format" for="tf">
				<select
					id="tf"
					v-model="form.time_format"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
				>
					<option>24 h</option>
					<option>12 h</option>
				</select>
			</Field>
		</div>
	</StepFrame>
</template>
