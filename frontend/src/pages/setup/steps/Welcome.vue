<script setup>
import { Button, toast } from 'frappe-ui';
import { inject, reactive, ref } from 'vue';
import { useRouter } from 'vue-router';
import Field from '@/components/Field.vue';
import { call } from '@/lib/api';
import { useSetup } from '@/stores/setup';
import StepFrame from './StepFrame.vue';

const nav = inject('nav');
const router = useRouter();
const { state, save, load, settings } = useSetup();
const form = reactive({ company: settings.value.company || '', country_code: settings.value.country_code || '', units: settings.value.units || 'km', time_format: settings.value.time_format || '24 h' });
const demoBusy = ref(false);

async function next() {
	await save({ ...form, country_code: form.country_code.toUpperCase() }, 'roads');
	nav.next();
}
async function demo() {
	demoBusy.value = true;
	try {
		await save({ ...form, country_code: form.country_code.toUpperCase() });
		const r = await call('routewise.api.setup.load_demo');
		await call('routewise.api.setup.complete');
		toast.success('Demo data is ready.');
		router.push(`/dispatch?date=${r.date || ''}`);
	} catch (e) { toast.error(e.message); } finally { demoBusy.value = false; }
}
</script>

<template>
	<StepFrame title="Welcome to RouteWise" intro="Plan every technician's day on real roads. This setup takes about 15 minutes. You can stop at any time and come back." hide-back @next="next">
		<div class="grid gap-4 sm:grid-cols-2">
			<Field label="Company" for="company">
				<select id="company" v-model="form.company" class="w-full rounded-lg border border-outline-gray-3 bg-surface-white px-3 py-2 text-sm"><option v-for="c in state.data.companies" :key="c" :value="c">{{ c }}</option></select>
			</Field>
			<Field label="Country code" for="cc" hint="Two letters, for address search. Example: US, GB, IN.">
				<input id="cc" v-model="form.country_code" maxlength="2" class="w-full rounded-lg border border-outline-gray-3 bg-surface-white px-3 py-2 text-sm uppercase" />
			</Field>
			<Field label="Distance units" for="units">
				<select id="units" v-model="form.units" class="w-full rounded-lg border border-outline-gray-3 bg-surface-white px-3 py-2 text-sm"><option>km</option><option>mi</option></select>
			</Field>
			<Field label="Time format" for="tf">
				<select id="tf" v-model="form.time_format" class="w-full rounded-lg border border-outline-gray-3 bg-surface-white px-3 py-2 text-sm"><option>24 h</option><option>12 h</option></select>
			</Field>
		</div>
		<div class="rounded-xl border border-dashed border-outline-gray-3 p-4">
			<h3 class="text-sm font-semibold">Just want to look around?</h3>
			<p class="mt-1 text-sm text-ink-gray-6">Load a sample depot, 8 technicians and 60 jobs, then plan a day in one click. You can remove it later.</p>
			<Button class="mt-3" variant="subtle" :loading="demoBusy" :disabled="!form.company" @click="demo">Explore with demo data</Button>
		</div>
	</StepFrame>
</template>
