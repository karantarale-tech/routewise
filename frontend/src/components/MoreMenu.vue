<script setup>
// A small menu for the actions that are not needed all day. Opaque, closes on outside click and Escape.
import { onBeforeUnmount, onMounted, ref } from "vue";
import Icon from "./Icon.vue";

defineProps({ items: Array, label: { type: String, default: "More actions" } });
const open = ref(false);
const root = ref(null);

const outside = (e) => {
	if (root.value && !root.value.contains(e.target)) open.value = false;
};
const esc = (e) => {
	if (e.key === "Escape") open.value = false;
};
onMounted(() => {
	document.addEventListener("mousedown", outside);
	document.addEventListener("keydown", esc);
});
onBeforeUnmount(() => {
	document.removeEventListener("mousedown", outside);
	document.removeEventListener("keydown", esc);
});
</script>

<template>
	<div ref="root" class="relative">
		<button
			class="grid h-9 w-9 place-items-center rounded-md text-rw-ink-2 hover:bg-rw-surface-2"
			:aria-label="label"
			aria-haspopup="menu"
			:aria-expanded="open"
			@click="open = !open"
		>
			<Icon name="more" :size="18" />
		</button>
		<ul
			v-if="open"
			role="menu"
			class="absolute right-0 top-full z-40 mt-1 w-60 glass rounded-lg py-1"
		>
			<li v-for="it in items.filter((i) => !i.hidden)" :key="it.label" role="none">
				<button
					role="menuitem"
					class="flex w-full items-center gap-2 px-3 py-2 text-left text-sm text-rw-ink hover:bg-rw-surface-2 disabled:opacity-40"
					:disabled="it.disabled"
					@click="
						open = false;
						it.onSelect();
					"
				>
					<span class="w-4 shrink-0 text-rw-accent-text"
						><Icon v-if="it.checked" name="check" :size="14"
					/></span>
					<span class="flex-1">{{ it.label }}</span>
					<kbd
						v-if="it.key"
						class="rounded border border-rw-border px-1.5 text-xs text-rw-ink-3"
						>{{ it.key }}</kbd
					>
				</button>
			</li>
		</ul>
	</div>
</template>
