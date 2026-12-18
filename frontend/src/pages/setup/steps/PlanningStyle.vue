<script setup>
import { inject, reactive, ref } from "vue";
import { useSetup } from "@/stores/setup";
import StepFrame from "./StepFrame.vue";

const nav = inject("nav");
const { save, settings } = useSetup();
const PRESETS = {
	Balanced: {
		w_driving: 5,
		w_important: 5,
		w_overtime: 5,
		w_even: 3,
		w_preferred: 3,
		text: "A sensible mix. Start here.",
	},
	"Least driving": {
		w_driving: 10,
		w_important: 4,
		w_overtime: 5,
		w_even: 1,
		w_preferred: 2,
		text: "Cut fuel and drive time. Some technicians may work more than others.",
	},
	"Important jobs first": {
		w_driving: 4,
		w_important: 10,
		w_overtime: 3,
		w_even: 3,
		w_preferred: 3,
		text: "Urgent and high-priority jobs are almost never dropped.",
	},
	"Fair workload": {
		w_driving: 5,
		w_important: 5,
		w_overtime: 6,
		w_even: 10,
		w_preferred: 3,
		text: "Spread work evenly across technicians.",
	},
};
const SLIDERS = [
	["w_driving", "Less driving", "10 = will accept a lot of overtime to save driving"],
	["w_important", "Important jobs first", "10 = urgent jobs are never dropped"],
	["w_overtime", "Avoid overtime", "10 = rather leave a job out than work late"],
	["w_even", "Share work evenly", "10 = everyone finishes at about the same time"],
	["w_preferred", "Use preferred technician", "10 = customers keep their usual technician"],
];
const style = ref(settings.value.planning_style || "Balanced");
const form = reactive({
	w_driving: 5,
	w_important: 5,
	w_overtime: 5,
	w_even: 3,
	w_preferred: 3,
	...Object.fromEntries(SLIDERS.map(([k]) => [k, settings.value[k] ?? 5])),
});
const open = ref(false);

function pick(name) {
	style.value = name;
	Object.assign(form, PRESETS[name]);
}
const custom = () => (style.value = "Custom");
async function next() {
	await save(
		{ planning_style: style.value, ...Object.fromEntries(SLIDERS.map(([k]) => [k, form[k]])) },
		"jobs"
	);
	nav.next();
}
</script>

<template>
	<StepFrame
		title="Planning style"
		intro="What matters most when jobs are assigned? You can change this for each day on the Dispatch screen."
		@next="next"
	>
		<div class="grid gap-2 sm:grid-cols-2">
			<button
				v-for="(p, name) in PRESETS"
				:key="name"
				class="rounded-xl border p-3 text-left"
				:class="
					style === name
						? 'border-rw-accent bg-rw-blue-soft'
						: 'border-rw-border hover:bg-rw-surface-2'
				"
				:aria-pressed="style === name"
				@click="pick(name)"
			>
				<span class="block text-sm font-medium">{{ name }}</span
				><span class="text-xs text-rw-ink-2">{{ p.text }}</span>
			</button>
		</div>
		<button class="text-sm text-rw-accent-text underline" @click="open = !open">
			{{ open ? "Hide" : "Fine-tune with sliders" }}
		</button>
		<div v-if="open" class="space-y-4 rounded-xl border border-rw-border p-4">
			<div v-for="[key, label, hint] in SLIDERS" :key="key">
				<div class="flex justify-between text-sm">
					<label :for="key" class="font-medium">{{ label }}</label
					><span>{{ form[key] }}</span>
				</div>
				<input
					:id="key"
					v-model.number="form[key]"
					type="range"
					min="0"
					max="10"
					step="1"
					class="w-full"
					@input="custom"
				/>
				<p class="text-xs text-rw-ink-3">{{ hint }}</p>
			</div>
		</div>
	</StepFrame>
</template>
