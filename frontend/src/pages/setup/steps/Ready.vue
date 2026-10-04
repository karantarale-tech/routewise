<script setup>
import { toast } from 'frappe-ui';
import { inject, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { call } from '@/lib/api';
import Icon from '@/components/Icon.vue';
import StepFrame from './StepFrame.vue';

const router = useRouter();
const nav = inject('nav');
const checks = ref([]);

onMounted(async () => { checks.value = await call('routewise.api.health.health_check', {}, { get: true }); });

async function finish() {
	await call('routewise.api.setup.complete');
	toast.success('Setup complete.');
	router.push('/dispatch');
}
const fix = (c) => (c.fix.startsWith('/') ? c.fix : null);
</script>

<template>
	<StepFrame title="You are ready" intro="A quick check of your setup. Amber items will not stop you, but they affect the plan." next-label="Plan your first day" @next="finish">
		<ul class="divide-y divide-outline-gray-2 rounded-xl border border-outline-gray-2">
			<li v-for="c in checks" :key="c.id" class="flex items-start gap-3 px-3 py-2.5">
				<span class="mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full text-white" :class="c.status === 'ok' ? 'bg-green-600' : 'bg-amber-500'"><Icon :name="c.status === 'ok' ? 'check' : 'alert'" :size="12" /></span>
				<span class="min-w-0 flex-1"><span class="block text-sm font-medium">{{ c.label }}</span><span v-if="c.message" class="block text-xs text-ink-gray-6">{{ c.message }}</span></span>
				<a v-if="c.status !== 'ok' && fix(c)" :href="c.fix" target="_blank" class="text-xs text-[#0072B2] underline">Fix</a>
				<button v-else-if="c.status !== 'ok'" class="text-xs text-[#0072B2] underline" @click="nav.go(c.fix.split('/')[1])">Fix</button>
			</li>
		</ul>
	</StepFrame>
</template>
