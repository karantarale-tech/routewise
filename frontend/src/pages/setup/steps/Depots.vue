<script setup>
import { toast } from "frappe-ui";
import { inject, onBeforeUnmount, reactive, ref } from "vue";
import { call } from "@/lib/api";
import { useSetup } from "@/stores/setup";
import AddressSearch from "@/components/AddressSearch.vue";
import Field from "@/components/Field.vue";
import StepFrame from "./StepFrame.vue";

const nav = inject("nav");
const preview = inject("preview");
const { state, load, save } = useSetup();
const form = reactive({ name: "", lat: null, lng: null, text: "" });
const adding = ref(false);

function pin(p, label) {
	form.lat = Number(p.lat.toFixed(6));
	form.lng = Number(p.lng.toFixed(6));
	if (label) form.text = label;
	preview.value.pin = [form.lat, form.lng];
}
preview.value.pickable = true;
preview.value.onPick = (p) => pin(p);
onBeforeUnmount(() => {
	preview.value.pickable = false;
	preview.value.onPick = null;
	preview.value.pin = null;
});

async function add() {
	if (!form.name || form.lat == null)
		return toast.error("Give the depot a name and place it on the map.");
	adding.value = true;
	try {
		await call("routewise.api.setup.save_depot", {
			name: form.name,
			lat: form.lat,
			lng: form.lng,
			address_text: form.text,
		});
		if (!state.data.settings.default_depot) await save({ default_depot: form.name });
		await load();
		preview.value.points = state.depots.map((d) => [d.latitude, d.longitude]);
		preview.value.pin = null;
		Object.assign(form, { name: "", lat: null, lng: null, text: "" });
		toast.success("Depot added.");
	} catch (e) {
		toast.error(e.message);
	} finally {
		adding.value = false;
	}
}
async function next() {
	await save({}, "hours");
	nav.next();
}
</script>

<template>
	<StepFrame
		title="Depots"
		intro="A depot is where technicians pick up parts and usually start and end their day. Search an address, or click the map to place the pin."
		:next-disabled="!state.depots.length"
		@next="next"
	>
		<ul
			v-if="state.depots.length"
			class="divide-y divide-rw-border rounded-xl border border-rw-border"
		>
			<li
				v-for="d in state.depots"
				:key="d.name"
				class="flex items-center gap-2 px-3 py-2 text-sm"
			>
				<span
					class="grid h-5 w-5 place-items-center rounded bg-rw-inverse text-xs text-rw-inverse-ink"
					>D</span
				>{{ d.name
				}}<span class="ml-auto text-xs text-rw-ink-3"
					>{{ d.latitude?.toFixed(4) }}, {{ d.longitude?.toFixed(4) }}</span
				>
			</li>
		</ul>
		<div class="space-y-4 rounded-xl border border-rw-border p-4">
			<h3 class="text-sm font-semibold">
				{{ state.depots.length ? "Add another depot" : "Add your first depot" }}
			</h3>
			<Field label="Name" for="dn"
				><input
					id="dn"
					v-model="form.name"
					placeholder="North depot"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
			/></Field>
			<Field
				label="Address"
				hint="Pick a result, then drag the map pin or click to fine-tune."
				><AddressSearch @pick="(r) => pin(r, r.label)"
			/></Field>
			<p v-if="form.lat != null" class="text-xs text-rw-green-ink">
				Pin set at {{ form.lat }}, {{ form.lng }}
			</p>
			<button
				class="rounded-lg bg-rw-surface-3 px-3 py-2 text-sm font-medium hover:bg-rw-surface-3"
				:disabled="adding"
				@click="add"
			>
				{{ adding ? "Adding…" : "Add depot" }}
			</button>
		</div>
	</StepFrame>
</template>
