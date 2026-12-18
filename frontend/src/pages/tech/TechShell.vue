<script setup>
import Icon from "@/components/Icon.vue";
defineProps({ title: String, back: String });
</script>

<template>
	<div class="flex h-full flex-col bg-rw-page pb-[env(safe-area-inset-bottom)]">
		<header
			class="flex shrink-0 items-center gap-2 border-b border-rw-border bg-rw-surface px-3 py-2.5 pt-[max(0.625rem,env(safe-area-inset-top))]"
		>
			<router-link
				v-if="back"
				:to="back"
				class="grid h-9 w-9 place-items-center rounded-full hover:bg-rw-surface-2"
				aria-label="Back"
				><Icon name="chevron-left" :size="20"
			/></router-link>
			<h1 class="min-w-0 flex-1 truncate text-base font-semibold">{{ title }}</h1>
			<slot name="actions" />
		</header>
		<div class="min-h-0 flex-1 overflow-y-auto"><slot /></div>
	</div>
</template>
