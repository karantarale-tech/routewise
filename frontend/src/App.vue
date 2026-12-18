<script setup>
import { FrappeUIProvider } from "frappe-ui";
import { computed } from "vue";
import { useRoute } from "vue-router";
import Icon from "./components/Icon.vue";
import { boot } from "./lib/boot";
import { dark, toggleTheme } from "./lib/theme";

const route = useRoute();
const showNav = computed(() => boot.isStaff && !route.path.startsWith("/tech"));
const links = computed(() => [
	{ to: "/dispatch", label: "Dispatch", icon: "route" },
	{ to: "/insights", label: "Insights", icon: "chart" },
	...(boot.isManager ? [{ to: "/setup", label: "Setup", icon: "settings" }] : []),
]);
</script>

<template>
	<FrappeUIProvider>
		<div class="flex h-dvh flex-col bg-rw-page text-rw-ink">
			<header
				v-if="showNav"
				class="flex h-12 shrink-0 items-center gap-2 border-b border-rw-border bg-rw-surface px-3 sm:gap-6 sm:px-4"
			>
				<router-link to="/" class="flex items-center gap-2 font-semibold tracking-tight">
					<span
						class="grid h-6 w-6 place-items-center rounded-md bg-rw-accent text-white"
						><Icon name="route" :size="14"
					/></span>
					<span class="hidden sm:inline">RouteWise</span>
				</router-link>
				<nav class="flex gap-1" aria-label="Main">
					<router-link
						v-for="l in links"
						:key="l.to"
						:to="l.to"
						class="flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-sm text-rw-ink-2 hover:bg-rw-surface-2 sm:px-3"
						active-class="!bg-rw-surface-3 !text-rw-ink font-medium"
					>
						<Icon :name="l.icon" />
						<span class="max-[420px]:sr-only">{{ l.label }}</span>
					</router-link>
				</nav>
				<div class="ml-auto flex shrink-0 items-center gap-1">
					<a
						href="/desk/routewise"
						class="hidden rounded-md px-2 py-1 text-xs text-rw-ink-3 hover:bg-rw-surface-2 sm:block"
						>Desk</a
					>
					<button
						class="grid h-9 w-9 place-items-center rounded-md text-rw-ink-2 hover:bg-rw-surface-2"
						:aria-label="dark ? 'Switch to light theme' : 'Switch to dark theme'"
						@click="toggleTheme"
					>
						<Icon :name="dark ? 'sun' : 'moon'" :size="16" />
					</button>
				</div>
			</header>
			<main class="min-h-0 flex-1"><router-view /></main>
		</div>
	</FrappeUIProvider>
</template>
