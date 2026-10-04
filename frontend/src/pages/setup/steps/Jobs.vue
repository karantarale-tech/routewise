<script setup>
import { inject } from 'vue';
import { useSetup } from '@/stores/setup';
import StepFrame from './StepFrame.vue';

const nav = inject('nav');
const { counts, save } = useSetup();
async function next() { await save({}, 'ready'); nav.next(); }
const options = [
	{ title: 'Enter jobs one by one', text: 'A short form: customer, address, date, time window. Job types fill in the rest.', href: '/app/service-job/new', cta: 'New job' },
	{ title: 'Import a spreadsheet', text: 'Download the template, fill it in, and upload. Good for many jobs at once.', href: '/app/data-import/new?reference_doctype=Service%20Job', cta: 'Open Data Import' },
];
</script>

<template>
	<StepFrame title="Jobs" intro="Jobs are what you plan. Add a few now, or later from Desk." @next="next">
		<p class="rounded-lg px-3 py-2 text-sm" :class="counts.jobs_open ? 'bg-green-50 text-green-800' : 'bg-surface-gray-2 text-ink-gray-6'">{{ counts.jobs_open }} open job{{ counts.jobs_open === 1 ? '' : 's' }} so far.</p>
		<div class="grid gap-3 sm:grid-cols-2">
			<a v-for="o in options" :key="o.title" :href="o.href" target="_blank" rel="noopener" class="rounded-xl border border-outline-gray-2 p-4 hover:bg-surface-gray-2">
				<span class="block text-sm font-semibold">{{ o.title }}</span><span class="mt-1 block text-xs text-ink-gray-6">{{ o.text }}</span><span class="mt-3 inline-block text-sm text-[#0072B2]">{{ o.cta }} →</span>
			</a>
		</div>
		<p class="text-xs text-ink-gray-5">Each job needs an address with a map pin. Addresses you type in Desk are looked up automatically.</p>
	</StepFrame>
</template>
