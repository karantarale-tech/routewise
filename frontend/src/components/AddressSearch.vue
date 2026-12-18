<script setup>
import { ref } from "vue";
import { call } from "@/lib/api";
import Icon from "./Icon.vue";

defineProps({ placeholder: { type: String, default: "Search an address…" } });
const emit = defineEmits(["pick"]);
const q = ref("");
const results = ref([]);
const busy = ref(false);
let timer;

function onInput() {
	clearTimeout(timer);
	if (q.value.trim().length < 3) return (results.value = []);
	timer = setTimeout(async () => {
		busy.value = true;
		try {
			results.value = await call(
				"routewise.api.setup.search_address",
				{ q: q.value },
				{ get: true }
			);
		} catch (e) {
			results.value = [];
		} finally {
			busy.value = false;
		}
	}, 350);
}
function pick(r) {
	q.value = r.label;
	results.value = [];
	emit("pick", r);
}
</script>

<template>
	<div class="relative">
		<Icon
			name="search"
			:size="14"
			class="pointer-events-none absolute left-3 top-3 text-rw-ink-3"
		/>
		<input
			v-model="q"
			type="search"
			:placeholder="placeholder"
			class="w-full rounded-lg border border-rw-border bg-rw-surface py-2 pl-9 pr-3 text-sm"
			autocomplete="off"
			aria-label="Address"
			@input="onInput"
		/>
		<ul
			v-if="results.length"
			class="absolute z-20 mt-1 max-h-64 w-full overflow-auto rounded-lg border border-rw-border bg-rw-surface shadow-rw-pop"
		>
			<li v-for="r in results" :key="r.label + r.lat">
				<button
					class="block w-full px-3 py-2 text-left text-sm hover:bg-rw-surface-2"
					@click="pick(r)"
				>
					{{ r.label }}
				</button>
			</li>
		</ul>
		<p v-else-if="busy" class="mt-1 text-xs text-rw-ink-3">Searching…</p>
	</div>
</template>
