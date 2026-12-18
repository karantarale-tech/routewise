<script setup>
import { toast } from "frappe-ui";
import { onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import AddressSearch from "@/components/AddressSearch.vue";
import PreviewMap from "@/components/PreviewMap.vue";
import { call } from "@/lib/api";

// Opened from a Desk form: /routewise/pin?doctype=Address&name=ADDR-0001
const route = useRoute();
const info = ref(null);
const pin = ref(null);
const saving = ref(false);
const saved = ref(false);

onMounted(async () => {
	info.value = await call(
		"routewise.api.geo.get_pin",
		{ doctype: route.query.doctype, name: route.query.name },
		{ get: true }
	).catch((e) => {
		toast.error(e.message);
		return null;
	});
	if (info.value?.lat) pin.value = [info.value.lat, info.value.lng];
});

const place = (p) => {
	pin.value = [Number(p.lat.toFixed(6)), Number(p.lng.toFixed(6))];
	saved.value = false;
};

async function save() {
	saving.value = true;
	try {
		await call("routewise.api.geo.set_pin", {
			doctype: info.value.doctype,
			name: info.value.name,
			lat: pin.value[0],
			lng: pin.value[1],
		});
		saved.value = true;
		toast.success("Pin saved.");
	} catch (e) {
		toast.error(e.message);
	} finally {
		saving.value = false;
	}
}
</script>

<template>
	<div class="flex h-dvh flex-col bg-rw-page">
		<header
			class="flex flex-wrap items-center gap-3 border-b border-rw-border bg-rw-surface px-4 py-3"
		>
			<div class="min-w-0">
				<h1 class="text-base font-semibold">Set map pin</h1>
				<p class="truncate text-xs text-rw-ink-3">{{ info?.label || route.query.name }}</p>
			</div>
			<div class="ml-auto w-full sm:w-96">
				<AddressSearch placeholder="Search to jump to a place…" @pick="place" />
			</div>
			<button
				class="rounded-lg bg-rw-accent px-4 py-2 text-sm font-medium text-white disabled:opacity-40"
				:disabled="!pin || saving"
				@click="save"
			>
				{{ saving ? "Saving…" : "Save pin" }}
			</button>
		</header>
		<p class="px-4 py-2 text-xs text-rw-ink-3">
			Click the map to place the pin, then drag it to fine-tune. A pin you set here is never
			changed by automatic lookups.
		</p>
		<p
			v-if="saved"
			class="mx-4 mb-2 rounded-lg bg-rw-green-soft px-3 py-2 text-sm text-rw-green-ink"
		>
			Saved. You can close this tab and return to the form.
		</p>
		<div class="min-h-0 flex-1"><PreviewMap :pin="pin" :pickable="true" @pick="place" /></div>
	</div>
</template>
