<script setup>
import { toast } from "frappe-ui";
import { inject, ref } from "vue";
import { call } from "@/lib/api";
import { useSetup } from "@/stores/setup";
import StepFrame from "./StepFrame.vue";

const nav = inject("nav");
const { state, load, save, counts } = useSetup();
const busy = ref("");
const newSkill = ref("");

async function apply(name) {
	busy.value = name;
	try {
		await call("routewise.api.setup.apply_template", { name });
		await load();
		toast.success(`${name} template added.`);
	} catch (e) {
		toast.error(e.message);
	} finally {
		busy.value = "";
	}
}
async function addSkill() {
	const name = newSkill.value.trim();
	if (!name) return;
	await call("frappe.client.insert", {
		doc: { doctype: "Service Skill", skill_name: name },
	}).catch((e) => toast.error(e.message));
	newSkill.value = "";
	await load();
}
async function next() {
	await save({}, "technicians");
	nav.next();
}
</script>

<template>
	<StepFrame
		title="Skills and job types"
		intro="Skills decide who can do which job. Job types fill in the duration and skills when you create a job. Start from a template for your trade."
		:next-disabled="!counts.skills"
		@next="next"
	>
		<div class="grid grid-cols-2 gap-2 sm:grid-cols-3">
			<button
				v-for="t in state.data.templates"
				:key="t"
				class="rounded-xl border border-rw-border p-3 text-left text-sm hover:bg-rw-surface-2 disabled:opacity-50"
				:disabled="!!busy"
				@click="apply(t)"
			>
				<span class="block font-medium">{{ t }}</span
				><span class="text-xs text-rw-ink-3">{{
					busy === t
						? "Adding…"
						: t === "Blank"
						? "Start empty"
						: "Add skills and job types"
				}}</span>
			</button>
		</div>
		<div>
			<h3 class="mb-2 text-sm font-semibold">Skills ({{ state.skills.length }})</h3>
			<div class="flex flex-wrap gap-1.5">
				<span
					v-for="s in state.skills"
					:key="s"
					class="rounded-full bg-rw-surface-3 px-2.5 py-1 text-xs"
					>{{ s }}</span
				>
				<span v-if="!state.skills.length" class="text-sm text-rw-ink-3"
					>No skills yet. Pick a template or add one below.</span
				>
			</div>
			<form class="mt-3 flex gap-2" @submit.prevent="addSkill">
				<input
					v-model="newSkill"
					placeholder="Add a skill"
					aria-label="New skill"
					class="flex-1 rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
				/>
				<button class="rounded-lg bg-rw-surface-3 px-3 text-sm font-medium">Add</button>
			</form>
		</div>
		<p class="text-xs text-rw-ink-3">
			{{ counts.job_types }} job type{{ counts.job_types === 1 ? "" : "s" }} ready. Edit them
			any time in
			<a href="/desk/service-job-type" target="_blank" class="underline">Service Job Type</a
			>.
		</p>
	</StepFrame>
</template>
