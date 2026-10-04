<script setup>
import { inject, reactive } from 'vue';
import { useSetup } from '@/stores/setup';
import StepFrame from './StepFrame.vue';

const nav = inject('nav');
const { state, save, settings } = useSetup();
const form = reactive({
	read_hrms_leave: !!settings.value.read_hrms_leave, auto_plan: !!settings.value.auto_plan,
	auto_plan_time: (settings.value.auto_plan_time || '19:00:00').slice(0, 5), auto_publish: !!settings.value.auto_publish,
});
async function next() { await save({ ...form, auto_plan_time: `${form.auto_plan_time}:00` }, 'style'); nav.next(); }
</script>

<template>
	<StepFrame title="Extras" intro="All optional. You can change these any time in RouteWise Settings." @next="next">
		<label class="flex gap-3 rounded-xl border border-outline-gray-2 p-3"><input v-model="form.auto_plan" type="checkbox" class="mt-1" />
			<span class="flex-1"><span class="block text-sm font-medium">Plan tomorrow automatically</span><span class="block text-xs text-ink-gray-6">Every evening RouteWise plans the next working day, so the dispatcher starts the morning with a draft.</span>
				<span v-if="form.auto_plan" class="mt-2 flex items-center gap-2 text-xs">at <input v-model="form.auto_plan_time" type="time" aria-label="Time" class="rounded border border-outline-gray-3 bg-surface-white px-2 py-1" /></span></span></label>
		<label v-if="form.auto_plan" class="flex gap-3 rounded-xl border border-outline-gray-2 p-3"><input v-model="form.auto_publish" type="checkbox" class="mt-1" />
			<span><span class="block text-sm font-medium">Publish it too</span><span class="block text-xs text-ink-gray-6">Technicians see the plan straight away. Leave off if a dispatcher should check it first.</span></span></label>
		<label v-if="state.data.hrms_installed" class="flex gap-3 rounded-xl border border-outline-gray-2 p-3"><input v-model="form.read_hrms_leave" type="checkbox" class="mt-1" />
			<span><span class="block text-sm font-medium">Read approved leave from HRMS</span><span class="block text-xs text-ink-gray-6">Technicians linked to an Employee are not planned on days of approved leave.</span></span></label>
	</StepFrame>
</template>
