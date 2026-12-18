<script setup>
import { toast } from "frappe-ui";
import { computed, inject, reactive, ref } from "vue";
import { call } from "@/lib/api";
import { reload as reloadMap, testGoogle } from "@/lib/basemap";
import { useSetup } from "@/stores/setup";
import Field from "@/components/Field.vue";
import Icon from "@/components/Icon.vue";
import StepFrame from "./StepFrame.vue";

const nav = inject("nav");
const preview = inject("preview");
const { save, settings, state, refresh, when } = useSetup();
const form = reactive({
	road_engine: settings.value.road_engine || "Estimates only",
	engine_url: settings.value.engine_url || "",
	ors_api_key: "",
	google_api_key: "",
	google_monthly_limit: settings.value.google_monthly_limit ?? 9000,
	google_draw_routes: !!settings.value.google_draw_routes,
	average_speed_kmh: settings.value.average_speed_kmh || 40,
	road_factor: settings.value.road_factor || 1.3,
	map_provider: settings.value.map_provider || "OpenFreeMap",
	google_map_type: settings.value.google_map_type || "roadmap",
	google_maps_browser_key: settings.value.google_maps_browser_key || "",
	google_tiles_monthly_limit: settings.value.google_tiles_monthly_limit ?? 90000,
	google_logo_url: settings.value.google_logo_url || "",
	map_style: settings.value.map_style || "Positron",
	dark_map_style: settings.value.dark_map_style || "Dark",
});
const test = ref(null);
const testing = ref(false);
const keySet = computed(() => state.data.settings.ors_key_set || !!form.ors_api_key);
const roads = computed(() => state.data?.roads || {});
const savedEngine = computed(() =>
	settings.value.road_engine && settings.value.road_engine !== "Estimates only"
		? settings.value.road_engine
		: ""
);
const health = computed(() =>
	!roads.value.checked_on ? "unknown" : roads.value.ok ? "ok" : "bad"
);
const statusLine = computed(
	() =>
		({
			unknown: "Not tested yet. Press Test roads.",
			ok: `Working. Last checked ${when(roads.value.checked_on)}.`,
			bad: `Not answering (${when(roads.value.checked_on)}): ${roads.value.message}`,
		}[health.value])
);
const engines = [
	{
		id: "OpenRouteService",
		title: "OpenRouteService",
		text: "Real roads with a free key. No server to run. Good for small teams.",
	},
	{
		id: "Valhalla",
		title: "Your own Valhalla server",
		text: "No limits. Runs in Docker on your server. Best for bigger teams.",
	},
	{
		id: "OSRM",
		title: "Your own OSRM server",
		text: "No limits and very fast. Runs in Docker on your server. One server serves one vehicle type.",
	},
	{
		id: "Google Maps",
		title: "Google Maps",
		text: "Real roads from Google. Not free: it needs a Google Cloud key with billing, and only a small amount each month is free.",
	},
	{
		id: "Estimates only",
		title: "Straight-line estimates",
		text: "Works at once, but times are rough and routes are drawn as straight lines.",
	},
];

async function runTest() {
	testing.value = true;
	test.value = null;
	try {
		test.value = await call("routewise.api.setup.test_roads", {
			road_engine: form.road_engine,
			engine_url: form.engine_url,
			api_key: form.road_engine === "Google Maps" ? form.google_api_key : form.ors_api_key,
		});
		preview.value.shape = test.value.shape || "";
		preview.value.points = [];
	} catch (e) {
		test.value = { ok: false, message: e.message };
	} finally {
		testing.value = false;
	}
	refresh();
}
const google = computed(
	() => state.data?.google || { used: 0, limit: 0, tiles_used: 0, tiles_limit: 0 }
);
const tileUsage = computed(
	() =>
		`${(google.value.tiles_used || 0).toLocaleString()} of ${
			google.value.tiles_limit ? google.value.tiles_limit.toLocaleString() : "unlimited"
		} map tiles used this month`
);
const mapTest = ref(null),
	mapTesting = ref(false);
async function testMap() {
	mapTesting.value = true;
	mapTest.value = await testGoogle({
		key: form.google_maps_browser_key,
		language: "en-US",
		region: "US",
	});
	mapTesting.value = false;
}
const usage = computed(
	() =>
		`${google.value.used.toLocaleString()} of ${
			google.value.limit ? google.value.limit.toLocaleString() : "unlimited"
		} matrix elements used this month`
);
async function next() {
	if (
		form.road_engine === "Estimates only" &&
		!confirm(
			"Travel times will be rough estimates and routes will be straight lines. Continue?"
		)
	)
		return;
	await save({ ...form, google_draw_routes: form.google_draw_routes ? 1 : 0 }, "traffic");
	await reloadMap();
	preview.value.shape = "";
	nav.next();
}
const hasTool = computed(() => form.road_engine !== "Estimates only");
</script>

<template>
	<StepFrame
		title="Map and roads"
		intro="Routes are planned with real road travel times. Pick a road service, then press Test roads."
		@next="next"
	>
		<div
			v-if="savedEngine"
			class="flex items-start gap-3 rounded-xl border p-3"
			:class="
				health === 'bad'
					? 'border-amber-500 bg-rw-amber-soft'
					: 'border-rw-border bg-rw-surface-2'
			"
		>
			<span
				class="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full text-white"
				:class="
					health === 'ok'
						? 'bg-green-700'
						: health === 'bad'
						? 'bg-amber-500'
						: 'bg-rw-ink-3'
				"
				><Icon :name="health === 'bad' ? 'alert' : 'check'" :size="13"
			/></span>
			<div class="min-w-0 text-sm">
				<div class="font-medium text-rw-ink">{{ savedEngine }} is set up</div>
				<div
					class="text-xs"
					:class="health === 'bad' ? 'text-rw-amber-ink' : 'text-rw-ink-2'"
				>
					{{ statusLine }}
				</div>
				<div
					v-if="savedEngine === 'OpenRouteService' && settings.ors_key_set"
					class="text-xs text-rw-ink-3"
				>
					API key saved: {{ settings.ors_key_hint }}
				</div>
				<div
					v-if="savedEngine === 'Google Maps' && settings.google_key_set"
					class="text-xs text-rw-ink-3"
				>
					API key saved: {{ settings.google_key_hint }} · {{ usage }}
				</div>
				<div
					v-if="
						!['OpenRouteService', 'Google Maps'].includes(savedEngine) &&
						settings.engine_url
					"
					class="break-all text-xs text-rw-ink-3"
				>
					Server: {{ settings.engine_url }}
				</div>
			</div>
		</div>

		<fieldset class="space-y-2">
			<legend class="sr-only">Road service</legend>
			<label
				v-for="e in engines"
				:key="e.id"
				class="flex cursor-pointer gap-3 rounded-xl border p-3 transition"
				:class="
					form.road_engine === e.id
						? 'border-rw-accent bg-rw-blue-soft'
						: 'border-rw-border hover:bg-rw-surface-2'
				"
			>
				<input
					v-model="form.road_engine"
					type="radio"
					name="engine"
					:value="e.id"
					class="mt-1"
				/>
				<span
					><span class="block text-sm font-medium">{{ e.title }}</span
					><span class="block text-xs text-rw-ink-2">{{ e.text }}</span></span
				>
			</label>
		</fieldset>

		<template v-if="form.road_engine === 'OpenRouteService'">
			<Field
				label="API key"
				for="key"
				:hint="
					keySet && !form.ors_api_key
						? `A key is saved (${settings.ors_key_hint}). Leave this empty to keep it.`
						: 'Free key from openrouteservice.org. The free plan allows 500 matrix and 2,000 route requests a day.'
				"
			>
				<input
					id="key"
					v-model="form.ors_api_key"
					type="password"
					autocomplete="off"
					:placeholder="settings.ors_key_set ? settings.ors_key_hint : ''"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
				/>
			</Field>
			<a
				href="https://openrouteservice.org/dev/#/signup"
				target="_blank"
				rel="noopener"
				class="text-sm text-rw-accent-text underline"
				>Get a free key</a
			>
		</template>
		<template v-if="form.road_engine === 'Google Maps'">
			<Field
				label="Google API key"
				for="gkey"
				:hint="
					settings.google_key_set && !form.google_api_key
						? `A key is saved (${settings.google_key_hint}). Leave this empty to keep it.`
						: 'From Google Cloud. Switch on the Routes API for the key.'
				"
			>
				<input
					id="gkey"
					v-model="form.google_api_key"
					type="password"
					autocomplete="off"
					:placeholder="settings.google_key_set ? settings.google_key_hint : ''"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
				/>
			</Field>
			<Field
				label="Monthly limit (matrix elements)"
				for="glimit"
				:hint="`${usage}. RouteWise stops asking Google at the limit, so you stay in the free amount. 0 = no limit.`"
			>
				<input
					id="glimit"
					v-model.number="form.google_monthly_limit"
					type="number"
					min="0"
					step="500"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
				/>
			</Field>
			<label class="flex items-start gap-2 text-sm"
				><input v-model="form.google_draw_routes" type="checkbox" class="mt-1" />
				<span
					>Draw Google's route lines on the map<span class="block text-xs text-rw-ink-3"
						>Off (recommended): lines are straight and only the times come from Google.
						On: Google's lines are drawn with a "Route lines © Google" label. Check
						that this fits Google's terms for maps that are not Google maps.</span
					></span
				>
			</label>
			<div class="rounded-lg bg-rw-surface-2 p-3 text-xs text-rw-ink-2">
				<p class="font-medium text-rw-ink">What it costs</p>
				<p class="mt-1">
					Google asks for a billing account with a card. Each month a small amount is
					free, then it is paid per matrix element (one origin to one destination). A day
					with 60 places uses about 3,600 elements the first time, and RouteWise saves
					every answer so later plans use far fewer. Also set a daily limit for the key
					in Google Cloud.
				</p>
				<a
					href="https://console.cloud.google.com/google/maps-apis"
					target="_blank"
					rel="noopener"
					class="mt-1 inline-block text-rw-accent-text underline"
					>Open Google Cloud</a
				>
			</div>
		</template>
		<template v-if="form.road_engine === 'Valhalla'">
			<Field label="Server URL" for="url" hint="Example: http://localhost:8902">
				<input
					id="url"
					v-model="form.engine_url"
					placeholder="http://localhost:8902"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
				/>
			</Field>
			<pre
				class="max-w-full overflow-x-auto whitespace-pre-wrap break-all rounded-lg bg-rw-inverse p-3 text-xs text-rw-inverse-ink"
			>
docker run -dt -v $PWD/custom_files:/custom_files -p 127.0.0.1:8902:8002 \
  -e tile_urls=https://download.geofabrik.de/&lt;your-region&gt;-latest.osm.pbf \
  ghcr.io/valhalla/valhalla-scripted:latest</pre
			>
		</template>

		<template v-if="form.road_engine === 'OSRM'">
			<Field label="Server URL" for="osrm-url" hint="Example: http://localhost:5000">
				<input
					id="osrm-url"
					v-model="form.engine_url"
					placeholder="http://localhost:5000"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
				/>
			</Field>
			<pre
				class="max-w-full overflow-x-auto whitespace-pre-wrap break-all rounded-lg bg-rw-inverse p-3 text-xs text-rw-inverse-ink"
			>
docker run -t -v $PWD:/data ghcr.io/project-osrm/osrm-backend osrm-extract -p /opt/car.lua /data/region.osm.pbf
docker run -t -v $PWD:/data ghcr.io/project-osrm/osrm-backend osrm-partition /data/region.osrm
docker run -t -v $PWD:/data ghcr.io/project-osrm/osrm-backend osrm-customize /data/region.osrm
docker run -d -p 127.0.0.1:5000:5000 -v $PWD:/data ghcr.io/project-osrm/osrm-backend \
  osrm-routed --algorithm mld --max-table-size 100 /data/region.osrm</pre
			>
		</template>

		<div v-if="form.road_engine === 'Estimates only'" class="grid grid-cols-2 gap-3">
			<Field
				label="Estimate speed (km/h)"
				for="spd"
				hint="Used because no road service is picked."
				><input
					id="spd"
					v-model.number="form.average_speed_kmh"
					type="number"
					min="10"
					max="120"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
			/></Field>
			<Field label="Detour factor" for="fac" hint="Roads are longer than a straight line."
				><input
					id="fac"
					v-model.number="form.road_factor"
					type="number"
					step="0.05"
					min="1"
					max="2.5"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
			/></Field>
		</div>

		<div v-if="hasTool" class="rounded-xl border border-rw-border p-3">
			<div class="flex items-center gap-3">
				<button
					class="shrink-0 whitespace-nowrap rounded-lg bg-rw-surface-3 px-3 py-2 text-sm font-medium hover:bg-rw-surface-3"
					:disabled="testing"
					@click="runTest"
				>
					{{ testing ? "Testing…" : "Test roads" }}
				</button>
				<p v-if="test?.ok" class="flex items-center gap-1.5 text-sm text-rw-green-ink">
					<Icon name="check" /> Road route found: {{ test.minutes }} min,
					{{ test.km }} km. See the map.
				</p>
				<p v-else-if="test" class="text-sm text-rw-red-ink">{{ test.message }}</p>
				<p
					v-else-if="roads.checked_on && form.road_engine === savedEngine"
					class="text-sm"
					:class="roads.ok ? 'text-rw-green-ink' : 'text-rw-amber-ink'"
				>
					Last check: {{ roads.ok ? "working" : roads.message }} ({{
						when(roads.checked_on)
					}})
				</p>
			</div>
		</div>

		<fieldset class="space-y-2">
			<legend class="mb-1 text-sm font-medium">Map</legend>
			<label
				class="flex cursor-pointer gap-3 rounded-xl border p-3"
				:class="
					form.map_provider === 'OpenFreeMap'
						? 'border-rw-accent bg-rw-blue-soft'
						: 'border-rw-border hover:bg-rw-surface-2'
				"
			>
				<input
					v-model="form.map_provider"
					type="radio"
					name="provider"
					value="OpenFreeMap"
					class="mt-1"
				/>
				<span
					><span class="block text-sm font-medium">OpenFreeMap</span
					><span class="block text-xs text-rw-ink-2"
						>Free, with no limits and no account. A good default.</span
					></span
				>
			</label>
			<label
				class="flex cursor-pointer gap-3 rounded-xl border p-3"
				:class="
					form.map_provider === 'Google Maps'
						? 'border-rw-accent bg-rw-blue-soft'
						: 'border-rw-border hover:bg-rw-surface-2'
				"
			>
				<input
					v-model="form.map_provider"
					type="radio"
					name="provider"
					value="Google Maps"
					class="mt-1"
				/>
				<span
					><span class="block text-sm font-medium">Google Maps</span
					><span class="block text-xs text-rw-ink-2"
						>Google's map, with satellite and hybrid views. About 100,000 map tiles a
						month are free, then it is paid.</span
					></span
				>
			</label>
		</fieldset>
		<template v-if="form.map_provider === 'Google Maps'">
			<Field
				label="Google key for the map"
				for="mkey"
				hint="The map loads in the browser, so this key is visible to your users. Use a separate key. In Google Cloud, limit it to the Map Tiles API and to your website address."
			>
				<input
					id="mkey"
					v-model="form.google_maps_browser_key"
					autocomplete="off"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
				/>
			</Field>
			<div class="grid grid-cols-2 gap-3">
				<Field label="Map type" for="mtype"
					><select
						id="mtype"
						v-model="form.google_map_type"
						class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
					>
						<option value="roadmap">Roadmap</option>
						<option value="satellite">Satellite</option>
						<option value="hybrid">Hybrid</option>
						<option value="terrain">Terrain</option>
					</select></Field
				>
				<Field label="Monthly limit (map tiles)" for="mlimit" :hint="tileUsage"
					><input
						id="mlimit"
						v-model.number="form.google_tiles_monthly_limit"
						type="number"
						min="0"
						step="5000"
						class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
				/></Field>
			</div>
			<Field
				label="Google logo image address (optional)"
				for="mlogo"
				hint="Google asks for its logo on its map. Download it from Google's brand resources, put it on your site, and enter its address. Without it, the words Google Maps are shown."
				><input
					id="mlogo"
					v-model="form.google_logo_url"
					placeholder="/assets/routewise/google_logo.png"
					class="w-full rounded-lg border border-rw-border bg-rw-surface px-3 py-2 text-sm"
			/></Field>
			<div class="flex items-center gap-3">
				<button
					class="shrink-0 whitespace-nowrap rounded-lg bg-rw-surface-3 px-3 py-2 text-sm font-medium"
					:disabled="mapTesting || !form.google_maps_browser_key"
					@click="testMap"
				>
					{{ mapTesting ? "Testing…" : "Test map" }}
				</button>
				<p v-if="mapTest?.ok" class="flex items-center gap-1.5 text-sm text-rw-green-ink">
					<Icon name="check" /> Google's map loads from this browser.
				</p>
				<p v-else-if="mapTest" class="text-sm text-rw-red-ink">{{ mapTest.message }}</p>
			</div>
			<p class="rounded-lg bg-rw-surface-2 p-3 text-xs text-rw-ink-2">
				Tiles are not cached or stored on your server, as Google's terms ask. RouteWise
				counts the tiles each browser loads and goes back to OpenFreeMap when the monthly
				limit is reached. The count is rough: it errs on the side of stopping early. Also
				set a daily quota for the Map Tiles API in Google Cloud.
			</p>
		</template>

		<Field v-if="form.map_provider !== 'Google Maps'" label="Map style">
			<div class="grid grid-cols-3 gap-2">
				<label
					v-for="m in ['Positron', 'Liberty', 'Bright']"
					:key="m"
					class="cursor-pointer rounded-lg border p-2 text-center text-sm"
					:class="
						form.map_style === m
							? 'border-rw-accent bg-rw-blue-soft'
							: 'border-rw-border'
					"
				>
					<input v-model="form.map_style" type="radio" class="sr-only" :value="m" />{{
						m
					}}
				</label>
			</div>
			<p class="text-xs text-rw-ink-3">
				Free OpenFreeMap tiles. Positron keeps the colourful routes easy to read. Dark mode
				uses the Dark style.
			</p>
		</Field>
	</StepFrame>
</template>
