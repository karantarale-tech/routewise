<script setup>
import { inject, onMounted, ref } from "vue";
import { useSetup } from "@/stores/setup";
import StepFrame from "./StepFrame.vue";

const nav = inject("nav");
const { counts, save, settings, list } = useSetup();
const jobTypes = ref([]);
const jobType = ref(settings.value.default_job_type || "");
onMounted(async () => {
	jobTypes.value = (await list("Service Job Type", ["name"])).map((r) => r.name);
});
async function next() {
	await save({ default_job_type: jobType.value || null }, "ready");
	nav.next();
}
const options = [
	{
		title: "Enter jobs one by one",
		text: "A short form: customer, address, date, time window. Job types fill in the rest.",
		href: "/desk/service-job/new",
		cta: "New job",
	},
	{
		title: "Import a spreadsheet",
		text: "Download the template, fill it in, and upload. Good for many jobs at once.",
		href: "/desk/data-import/new?reference_doctype=Service%20Job",
		cta: "Open Data Import",
	},
];
</script>

<template>
	<StepFrame
		title="Jobs"
		intro="Jobs are what you plan. Add a few now, or later from Desk."
		@next="next"
	>
		<p
			class="rounded-lg px-3 py-2 text-sm"
			:class="
				counts.jobs_open
					? 'bg-rw-green-soft text-rw-green-ink'
					: 'bg-rw-surface-2 text-rw-ink-2'
			"
		>
			{{ counts.jobs_open }} open job{{ counts.jobs_open === 1 ? "" : "s" }} so far.
		</p>
		<div class="grid gap-3 sm:grid-cols-2">
			<a
				v-for="o in options"
				:key="o.title"
				:href="o.href"
				target="_blank"
				rel="noopener"
				class="rounded-xl border border-rw-border p-4 hover:bg-rw-surface-2"
			>
				<span class="block text-sm font-semibold">{{ o.title }}</span
				><span class="mt-1 block text-xs text-rw-ink-2">{{ o.text }}</span
				><span class="mt-3 inline-block text-sm text-rw-accent-text">{{ o.cta }} →</span>
			</a>
		</div>
		<div class="rounded-xl border border-rw-border p-4">
			<h3 class="text-sm font-semibold">Jobs from Sales Orders</h3>
			<p class="mt-1 text-xs text-rw-ink-2">
				Open a submitted Sales Order and click <b>RouteWise &gt; Create Service Jobs</b>.
				You get one job for each item line, dated by its delivery date. Pick the job type
				that gives these jobs their duration and skills.
			</p>
			<label class="mt-3 block text-sm font-medium" for="djt">Default job type</label>
			<select
				id="djt"
				v-model="jobType"
				class="mt-1 w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
			>
				<option value="">None (60 minutes, no skills)</option>
				<option v-for="t in jobTypes" :key="t" :value="t">{{ t }}</option>
			</select>
		</div>
		<p class="text-xs text-rw-ink-3">
			Each job needs an address with a map pin. Addresses you type in Desk are looked up
			automatically.
		</p>
	</StepFrame>
</template>
