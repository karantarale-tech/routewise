<script setup>
import { useTechRoute } from '@/stores/techRoute';
import TechShell from './TechShell.vue';

const tr = useTechRoute();
</script>

<template>
	<TechShell title="Load list" back="/tech">
		<ul v-if="tr.state.route?.load?.length" class="space-y-1.5 p-3">
			<li v-for="(l, i) in tr.state.route.load" :key="i" class="flex items-center gap-3 rounded-xl bg-surface-white px-3 py-3 shadow-sm">
				<input :id="`l${i}`" type="checkbox" class="h-5 w-5" />
				<label :for="`l${i}`" class="flex-1 text-sm">{{ l.description || l.item_code }}</label>
				<span class="text-sm text-ink-gray-5">× {{ l.qty }}</span>
			</li>
		</ul>
		<p v-else class="p-8 text-center text-sm text-ink-gray-5">Nothing to load from the depot today.</p>
	</TechShell>
</template>
