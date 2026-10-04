<script setup>
import { toast } from 'frappe-ui';
import { computed, ref } from 'vue';
import { useRouter } from 'vue-router';
import Icon from '@/components/Icon.vue';
import { navLinks } from '@/lib/navigate';
import { fmtTime } from '@/lib/time';
import { useTechRoute } from '@/stores/techRoute';
import TechShell from './TechShell.vue';

const props = defineProps({ seq: String });
const router = useRouter();
const tr = useTechRoute();
const stop = computed(() => tr.stops.value.find((s) => String(s.seq) === props.seq));
const job = computed(() => stop.value?.job || {});
const note = ref('');
const reason = ref('');
const late = ref(0);
const REASONS = ['Customer not home', 'Cannot access the site', 'Missing parts', 'Needs another visit', 'Other'];

async function finish(status) {
	if (status === 'Could not do' && !reason.value) return toast.error('Pick a reason first.');
	await tr.setStatus(props.seq, status, status === 'Could not do' ? `${reason.value}. ${note.value}`.trim() : note.value);
	router.replace('/tech');
}
async function sendLate(min) {
	late.value = min;
	await tr.runningLate(props.seq, min).catch(() => {});
	toast.success(`Dispatch knows you are ${min} min late.`);
}
</script>

<template>
	<TechShell :title="job.customer_name || stop?.job_id || 'Stop'" back="/tech">
		<div v-if="!stop" class="p-6 text-center text-sm text-ink-gray-5">This stop is no longer on your route.</div>
		<div v-else class="space-y-3 p-3">
			<section class="rounded-2xl bg-surface-white p-4 shadow-sm">
				<p class="text-sm text-ink-gray-6">{{ job.description }}</p>
				<dl class="mt-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm">
					<dt class="text-ink-gray-5">Address</dt><dd>{{ job.address_text }}</dd>
					<dt class="text-ink-gray-5">Arrive</dt><dd>{{ fmtTime(stop.arrive) }}<template v-if="job.window_from"> (window {{ fmtTime(job.window_from) }}–{{ fmtTime(job.window_to) }})</template></dd>
					<dt class="text-ink-gray-5">Duration</dt><dd>{{ job.duration_min }} min</dd>
					<dt class="text-ink-gray-5">Priority</dt><dd>{{ job.priority }}</dd>
				</dl>
				<div class="mt-3 grid grid-cols-3 gap-2">
					<a v-for="l in navLinks(stop.lat, stop.lng)" :key="l.label" :href="l.href" target="_blank" rel="noopener" class="rounded-lg border border-outline-gray-3 py-2 text-center text-xs font-medium">{{ l.label }}</a>
				</div>
				<div class="mt-2 flex gap-2">
					<a v-if="job.contact_phone" :href="`tel:${job.contact_phone}`" class="flex flex-1 items-center justify-center gap-2 rounded-xl border border-outline-gray-3 py-3 text-sm font-medium"><Icon name="phone" /> Call customer</a>
					<router-link :to="`/tech/directions/${stop.seq}`" class="flex flex-1 items-center justify-center gap-2 rounded-xl border border-outline-gray-3 py-3 text-sm font-medium"><Icon name="list" /> Directions</router-link>
				</div>
			</section>

			<section class="rounded-2xl bg-surface-white p-4 shadow-sm">
				<h2 class="text-sm font-semibold">Running late?</h2>
				<div class="mt-2 flex gap-2">
					<button v-for="m in [15, 30, 60]" :key="m" class="flex-1 rounded-lg border py-2 text-sm" :class="late === m ? 'border-[#0072B2] bg-blue-50' : 'border-outline-gray-3'" @click="sendLate(m)">{{ m }} min</button>
				</div>
			</section>

			<section class="rounded-2xl bg-surface-white p-4 shadow-sm">
				<label class="block text-sm font-semibold" for="note">Notes</label>
				<textarea id="note" v-model="note" rows="3" class="mt-1 w-full rounded-lg border border-outline-gray-3 bg-surface-white p-2 text-sm" placeholder="What was done? Anything the office should know?" />
				<div class="mt-3 grid grid-cols-2 gap-2">
					<button v-if="stop.done_status !== 'On the way' && stop.done_status !== 'Arrived'" class="col-span-2 rounded-xl bg-green-600 py-3 font-medium text-white" @click="tr.setStatus(stop.seq, 'On the way')">On my way</button>
					<button v-if="stop.done_status === 'On the way'" class="col-span-2 rounded-xl bg-green-600 py-3 font-medium text-white" @click="tr.setStatus(stop.seq, 'Arrived')">I have arrived</button>
					<button class="rounded-xl bg-[#0072B2] py-3 font-medium text-white" @click="finish('Done')">Done</button>
					<button class="rounded-xl border border-red-300 py-3 font-medium text-red-700" @click="reason = reason || ' '; $refs.reasons?.scrollIntoView?.()">Could not do</button>
				</div>
				<div v-if="reason" ref="reasons" class="mt-3 space-y-1.5">
					<p class="text-sm font-medium">Why?</p>
					<button v-for="r in REASONS" :key="r" class="block w-full rounded-lg border px-3 py-2 text-left text-sm" :class="reason === r ? 'border-red-400 bg-red-50' : 'border-outline-gray-3'" @click="reason = r">{{ r }}</button>
					<button class="mt-1 w-full rounded-xl bg-red-600 py-3 font-medium text-white disabled:opacity-40" :disabled="!reason.trim()" @click="finish('Could not do')">Confirm</button>
				</div>
			</section>
		</div>
	</TechShell>
</template>
