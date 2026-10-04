<script setup>
import { toast } from 'frappe-ui';
import { computed, inject, reactive, ref } from 'vue';
import { call } from '@/lib/api';
import { useSetup } from '@/stores/setup';
import Field from '@/components/Field.vue';
import Icon from '@/components/Icon.vue';
import StepFrame from './StepFrame.vue';

const nav = inject('nav');
const preview = inject('preview');
const { save, settings, state } = useSetup();
const form = reactive({
	road_engine: settings.value.road_engine || 'Estimates only', engine_url: settings.value.engine_url || '', ors_api_key: '',
	map_style: settings.value.map_style || 'Positron', dark_map_style: settings.value.dark_map_style || 'Dark',
});
const test = ref(null);
const testing = ref(false);
const keySet = computed(() => state.data.settings.ors_key_set || !!form.ors_api_key);
const engines = [
	{ id: 'OpenRouteService', title: 'OpenRouteService', text: 'Real roads with a free key. No server to run. Good for small teams.' },
	{ id: 'Valhalla', title: 'Your own Valhalla server', text: 'No limits. Runs in Docker on your server. Best for bigger teams.' },
	{ id: 'Estimates only', title: 'Straight-line estimates', text: 'Works at once, but times are rough and routes are drawn as straight lines.' },
];

async function runTest() {
	testing.value = true;
	test.value = null;
	try {
		test.value = await call('routewise.api.setup.test_roads', { road_engine: form.road_engine, engine_url: form.engine_url, api_key: form.ors_api_key });
		preview.value.shape = test.value.shape || '';
		preview.value.points = [];
	} catch (e) { test.value = { ok: false, message: e.message }; } finally { testing.value = false; }
}
async function next() {
	if (form.road_engine === 'Estimates only' && !confirm('Travel times will be rough estimates and routes will be straight lines. Continue?')) return;
	await save({ ...form }, 'depots');
	preview.value.shape = '';
	nav.next();
}
const hasTool = computed(() => form.road_engine !== 'Estimates only');
</script>

<template>
	<StepFrame title="Map and roads" intro="Routes are planned with real road travel times. Pick a road service, then press Test roads." @next="next">
		<fieldset class="space-y-2">
			<legend class="sr-only">Road service</legend>
			<label v-for="e in engines" :key="e.id" class="flex cursor-pointer gap-3 rounded-xl border p-3 transition" :class="form.road_engine === e.id ? 'border-[#0072B2] bg-blue-50/40' : 'border-outline-gray-2 hover:bg-surface-gray-2'">
				<input v-model="form.road_engine" type="radio" name="engine" :value="e.id" class="mt-1" />
				<span><span class="block text-sm font-medium">{{ e.title }}</span><span class="block text-xs text-ink-gray-6">{{ e.text }}</span></span>
			</label>
		</fieldset>

		<template v-if="form.road_engine === 'OpenRouteService'">
			<Field label="API key" for="key" :hint="keySet && !form.ors_api_key ? 'A key is saved. Leave empty to keep it.' : 'Free key from openrouteservice.org. The free plan allows 500 matrix and 2,000 route requests a day.'">
				<input id="key" v-model="form.ors_api_key" type="password" autocomplete="off" class="w-full rounded-lg border border-outline-gray-3 bg-surface-white px-3 py-2 text-sm" />
			</Field>
			<a href="https://openrouteservice.org/dev/#/signup" target="_blank" rel="noopener" class="text-sm text-[#0072B2] underline">Get a free key</a>
		</template>
		<template v-if="form.road_engine === 'Valhalla'">
			<Field label="Server URL" for="url" hint="Example: http://localhost:8002">
				<input id="url" v-model="form.engine_url" placeholder="http://localhost:8002" class="w-full rounded-lg border border-outline-gray-3 bg-surface-white px-3 py-2 text-sm" />
			</Field>
			<pre class="overflow-x-auto rounded-lg bg-ink-gray-9 p-3 text-xs text-surface-white">docker run -dt -v $PWD/custom_files:/custom_files -p 127.0.0.1:8002:8002 \
  -e tile_urls=https://download.geofabrik.de/&lt;your-region&gt;-latest.osm.pbf \
  ghcr.io/valhalla/valhalla-scripted:latest</pre>
		</template>

		<div v-if="hasTool" class="rounded-xl border border-outline-gray-2 p-3">
			<div class="flex items-center gap-3">
				<button class="rounded-lg bg-surface-gray-3 px-3 py-2 text-sm font-medium hover:bg-surface-gray-4" :disabled="testing" @click="runTest">{{ testing ? 'Testing…' : 'Test roads' }}</button>
				<p v-if="test?.ok" class="flex items-center gap-1.5 text-sm text-green-700"><Icon name="check" /> Road route found: {{ test.minutes }} min, {{ test.km }} km. See the map.</p>
				<p v-else-if="test" class="text-sm text-red-700">{{ test.message }}</p>
			</div>
		</div>

		<Field label="Map style">
			<div class="grid grid-cols-3 gap-2">
				<label v-for="m in ['Positron', 'Liberty', 'Bright']" :key="m" class="cursor-pointer rounded-lg border p-2 text-center text-sm" :class="form.map_style === m ? 'border-[#0072B2] bg-blue-50/40' : 'border-outline-gray-2'">
					<input v-model="form.map_style" type="radio" class="sr-only" :value="m" />{{ m }}
				</label>
			</div>
			<p class="text-xs text-ink-gray-5">Free OpenFreeMap tiles. Positron keeps the colourful routes easy to read. Dark mode uses the Dark style.</p>
		</Field>
	</StepFrame>
</template>
