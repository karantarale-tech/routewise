<script setup>
import { Button } from 'frappe-ui';
import { computed } from 'vue';
import { fmtDay } from '@/lib/time';
import Icon from './Icon.vue';

const props = defineProps({ date: String, depot: String, depots: Array, plan: Object, busy: Boolean, canUndo: Boolean, hasRoutes: Boolean, query: String });
const emit = defineEmits(['day', 'depot', 'style', 'run', 'cancel', 'publish', 'undo', 'redo', 'unlock', 'search', 'update:query', 'shortcuts']);
const styles = ['Balanced', 'Least driving', 'Important jobs first', 'Fair workload'];
const published = computed(() => props.plan?.status === 'Published');
</script>

<template>
	<div class="flex flex-wrap items-center gap-2 border-b border-outline-gray-2 bg-surface-white px-3 py-2">
		<div class="flex items-center gap-1">
			<button class="grid h-8 w-8 place-items-center rounded-md hover:bg-surface-gray-2" aria-label="Previous day" @click="emit('day', -1)"><Icon name="chevron-left" /></button>
			<div class="min-w-[130px] text-center text-sm font-semibold">{{ fmtDay(date, { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' }) }}</div>
			<button class="grid h-8 w-8 place-items-center rounded-md hover:bg-surface-gray-2" aria-label="Next day" @click="emit('day', 1)"><Icon name="chevron-right" /></button>
		</div>
		<select v-if="depots.length > 1" :value="depot" class="rounded-md border border-outline-gray-3 bg-surface-white px-2 py-1.5 text-sm" aria-label="Depot" @change="emit('depot', $event.target.value)">
			<option v-for="d in depots" :key="d.name" :value="d.name">{{ d.name }}</option>
		</select>
		<label class="flex items-center gap-1.5 text-xs text-ink-gray-5">
			Style
			<select :value="plan?.planning_style" class="rounded-md border border-outline-gray-3 bg-surface-white px-2 py-1.5 text-sm text-ink-gray-8" @change="emit('style', $event.target.value)">
				<option v-for="s in styles" :key="s" :value="s">{{ s }}</option>
				<option v-if="plan?.planning_style === 'Custom'" value="Custom">Custom</option>
			</select>
		</label>
		<div class="relative ml-2 min-w-[180px] flex-1 sm:max-w-xs">
			<Icon name="search" :size="14" class="pointer-events-none absolute left-2.5 top-2.5 text-ink-gray-4" />
			<input id="rw-search" :value="query" type="search" placeholder="Search jobs or customers  (/)" class="w-full rounded-md border border-outline-gray-3 bg-surface-white py-1.5 pl-8 pr-2 text-sm" @input="emit('update:query', $event.target.value)" @keydown.enter="emit('search')" />
		</div>
		<div class="ml-auto flex items-center gap-1.5">
			<button class="grid h-8 w-8 place-items-center rounded-md hover:bg-surface-gray-2 disabled:opacity-30" :disabled="busy" aria-label="Undo (Ctrl+Z)" title="Undo (Ctrl+Z)" @click="emit('undo')"><Icon name="undo" /></button>
			<button class="grid h-8 w-8 place-items-center rounded-md hover:bg-surface-gray-2 disabled:opacity-30" :disabled="busy" aria-label="Redo (Ctrl+Shift+Z)" title="Redo (Ctrl+Shift+Z)" @click="emit('redo')"><Icon name="redo" /></button>
			<button class="grid h-8 w-8 place-items-center rounded-md text-xs text-ink-gray-5 hover:bg-surface-gray-2" aria-label="Keyboard shortcuts" @click="emit('shortcuts')">?</button>
			<template v-if="busy">
				<Button variant="subtle" size="sm" @click="emit('cancel')">Cancel</Button>
			</template>
			<template v-else-if="!hasRoutes">
				<Button variant="solid" theme="blue" size="sm" @click="emit('run', 'full')"><span class="flex items-center gap-1"><Icon name="play" :size="12" /> Plan day</span></Button>
			</template>
			<template v-else>
				<Button variant="subtle" size="sm" @click="emit('run', 'replan')">Re-plan</Button>
				<Button variant="subtle" size="sm" @click="emit('run', 'fill')">Fill gaps</Button>
				<Button variant="subtle" size="sm" @click="emit('unlock')">Unlock all</Button>
				<Button variant="solid" theme="blue" size="sm" @click="emit('publish')">{{ published ? 'Re-publish' : 'Publish' }}</Button>
			</template>
		</div>
	</div>
</template>
