<script setup>
import { FrappeUIProvider } from 'frappe-ui';
import { computed } from 'vue';
import { useRoute } from 'vue-router';
import Icon from './components/Icon.vue';
import { boot } from './lib/boot';
import { dark, toggleTheme } from './lib/theme';

const route = useRoute();
const showNav = computed(() => boot.isStaff && !route.path.startsWith('/tech'));
const links = computed(() => [
	{ to: '/dispatch', label: 'Dispatch', icon: 'route' },
	...(boot.isManager ? [{ to: '/setup', label: 'Setup', icon: 'settings' }] : []),
]);
</script>

<template>
	<FrappeUIProvider>
		<div class="flex h-screen flex-col bg-surface-gray-1 text-ink-gray-8">
			<header v-if="showNav" class="flex h-12 shrink-0 items-center gap-6 border-b border-outline-gray-2 bg-surface-white px-4">
				<router-link to="/" class="flex items-center gap-2 font-semibold tracking-tight">
					<span class="grid h-6 w-6 place-items-center rounded-md bg-[#0072B2] text-white"><Icon name="route" :size="14" /></span>
					RouteWise
				</router-link>
				<nav class="flex gap-1" aria-label="Main">
					<router-link
						v-for="l in links" :key="l.to" :to="l.to"
						class="flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm text-ink-gray-6 hover:bg-surface-gray-2"
						active-class="!bg-surface-gray-3 !text-ink-gray-9 font-medium"
					>
						<Icon :name="l.icon" /> {{ l.label }}
					</router-link>
				</nav>
				<div class="ml-auto flex items-center gap-2">
					<a href="/app/routewise" class="rounded-md px-2 py-1 text-xs text-ink-gray-5 hover:bg-surface-gray-2">Open Desk</a>
					<button class="grid h-8 w-8 place-items-center rounded-md hover:bg-surface-gray-2" :aria-label="dark ? 'Switch to light theme' : 'Switch to dark theme'" @click="toggleTheme">
						<Icon :name="dark ? 'sun' : 'moon'" :size="16" />
					</button>
				</div>
			</header>
			<main class="min-h-0 flex-1"><router-view /></main>
		</div>
	</FrappeUIProvider>
</template>
