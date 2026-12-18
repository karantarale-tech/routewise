<script setup>
import { inject, reactive } from "vue";
import { useSetup } from "@/stores/setup";
import StepFrame from "./StepFrame.vue";

const nav = inject("nav");
const { state, save, settings } = useSetup();
const form = reactive({
	read_hrms_leave: !!settings.value.read_hrms_leave,
	auto_plan: !!settings.value.auto_plan,
	auto_plan_time: (settings.value.auto_plan_time || "19:00:00").slice(0, 5),
	auto_publish: !!settings.value.auto_publish,
	notify_customers: !!settings.value.notify_customers,
	notify_done: !!settings.value.notify_done,
	notify_sms: !!settings.value.notify_sms,
	eta_window_min: settings.value.eta_window_min || 60,
});
async function next() {
	await save({ ...form, auto_plan_time: `${form.auto_plan_time}:00` }, "style");
	nav.next();
}
</script>

<template>
	<StepFrame
		title="Extras"
		intro="All optional. You can change these any time in RouteWise Settings."
		@next="next"
	>
		<label class="flex gap-3 rounded-xl border border-rw-border p-3"
			><input v-model="form.auto_plan" type="checkbox" class="mt-1" />
			<span class="flex-1"
				><span class="block text-sm font-medium">Plan tomorrow automatically</span
				><span class="block text-xs text-rw-ink-2"
					>Every evening RouteWise plans the next working day, so the dispatcher starts
					the morning with a draft.</span
				>
				<span v-if="form.auto_plan" class="mt-2 flex items-center gap-2 text-xs"
					>at
					<input
						v-model="form.auto_plan_time"
						type="time"
						aria-label="Time"
						class="rounded border border-rw-border bg-rw-surface px-2 py-1" /></span></span
		></label>
		<label v-if="form.auto_plan" class="flex gap-3 rounded-xl border border-rw-border p-3"
			><input v-model="form.auto_publish" type="checkbox" class="mt-1" />
			<span
				><span class="block text-sm font-medium">Publish it too</span
				><span class="block text-xs text-rw-ink-2"
					>Technicians see the plan straight away. Leave off if a dispatcher should check
					it first.</span
				></span
			></label
		>
		<label
			v-if="state.data.hrms_installed"
			class="flex gap-3 rounded-xl border border-rw-border p-3"
			><input v-model="form.read_hrms_leave" type="checkbox" class="mt-1" />
			<span
				><span class="block text-sm font-medium">Read approved leave from HRMS</span
				><span class="block text-xs text-rw-ink-2"
					>Technicians linked to an Employee are not planned on days of approved
					leave.</span
				></span
			></label
		>
		<label class="flex gap-3 rounded-xl border border-rw-border p-3"
			><input v-model="form.notify_customers" type="checkbox" class="mt-1" />
			<span class="flex-1"
				><span class="block text-sm font-medium">Send visit updates to customers</span
				><span class="block text-xs text-rw-ink-2"
					>An email when you publish the visit and when the technician is on the way,
					with a link to a page that shows the arrival time.</span
				>
				<span
					v-if="form.notify_customers && !state.data.email_ready"
					class="mt-2 block rounded-md bg-rw-amber-soft px-2 py-1.5 text-xs text-rw-amber-ink"
					role="status"
					>This site has no outgoing email account yet, so no message can go out.
					<a href="/desk/email-account" target="_blank" class="font-medium underline"
						>Add one in Desk</a
					>.</span
				>
				<span v-if="form.notify_customers" class="mt-2 flex items-center gap-2 text-xs"
					>Arrival window
					<select
						v-model.number="form.eta_window_min"
						aria-label="Arrival window"
						class="rounded border border-rw-border px-2 py-1"
					>
						<option :value="30">30 min</option>
						<option :value="60">1 hour</option>
						<option :value="120">2 hours</option>
						<option :value="240">4 hours</option>
					</select></span
				></span
			></label
		>
		<label
			v-if="form.notify_customers"
			class="flex gap-3 rounded-xl border border-rw-border p-3"
			><input v-model="form.notify_done" type="checkbox" class="mt-1" />
			<span
				><span class="block text-sm font-medium">Also when the job is done</span
				><span class="block text-xs text-rw-ink-2"
					>A short thank-you message after the technician taps Done.</span
				></span
			></label
		>
		<label
			v-if="form.notify_customers"
			class="flex gap-3 rounded-xl border border-rw-border p-3"
			><input v-model="form.notify_sms" type="checkbox" class="mt-1" />
			<span
				><span class="block text-sm font-medium">Also send a text message</span
				><span class="block text-xs text-rw-ink-2"
					>Needs a gateway in SMS Settings in Desk, and a phone number on the job.</span
				></span
			></label
		>
	</StepFrame>
</template>
