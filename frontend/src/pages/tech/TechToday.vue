<script setup>
import maplibregl from "maplibre-gl";
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import Icon from "@/components/Icon.vue";
import { boot } from "@/lib/boot";
import { BasemapAttribution, basemap, styleFor, transformRequest } from "@/lib/basemap";
import { bounds } from "@/lib/geo";
import { textOn } from "@/lib/colors";
import { navLinks } from "@/lib/navigate";
import { decode } from "@/lib/polyline";
import { dark } from "@/lib/theme";
import { fmtDay, fmtDist, fmtDuration, fmtTime, isoDay } from "@/lib/time";
import { useTechRoute } from "@/stores/techRoute";
import TechShell from "./TechShell.vue";

const tr = useTechRoute();
const { state, jobStops, nextStop, doneCount } = tr;
const el = ref(null);
const navOpen = ref(false);
const showFailed = ref(false);
let map,
	here = null,
	watchId,
	fittedRoute = "";

onMounted(async () => {
	tr.start();
	await tr.load();
	if (navigator.geolocation)
		watchId = navigator.geolocation.watchPosition(
			(p) => {
				here = [p.coords.longitude, p.coords.latitude];
				drawHere();
				tr.reportPosition(p.coords.latitude, p.coords.longitude);
			},
			() => {},
			{ enableHighAccuracy: true }
		);
});
onBeforeUnmount(() => {
	map?.remove();
	if (watchId) navigator.geolocation.clearWatch(watchId);
});

// The map element only exists once a route is loaded, so the map is created then.
async function ensureMap() {
	await nextTick();
	if (map || !el.value) return;
	const style = await styleFor(dark.value);
	if (map || !el.value) return;
	map = new maplibregl.Map({
		container: el.value,
		style,
		center: [0, 20],
		zoom: 2,
		attributionControl: false,
		transformRequest,
	});
	map.addControl(new BasemapAttribution(), "bottom-right");
	map.on("style.load", () => {
		draw();
		drawHere();
	});
}
watch(
	() => state.route,
	async (r) => {
		if (!r) return;
		await ensureMap();
		if (map?.isStyleLoaded()) draw();
	},
	{ deep: true }
);
watch([dark, () => basemap.version], async () => {
	if (map) map.setStyle(await styleFor(dark.value));
});

function draw() {
	const r = state.route;
	if (!r || !map) return;
	const lines = r.stops
		.slice(1)
		.filter((s) => s.shape)
		.map((s) => ({
			type: "Feature",
			geometry: { type: "LineString", coordinates: decode(s.shape) },
		}));
	const pts = r.stops
		.filter((s) => s.type === "Job")
		.map((s, i) => ({
			type: "Feature",
			properties: {
				n: i + 1,
				done: ["Done", "Could not do"].includes(s.done_status) ? 1 : 0,
				next: s === nextStop.value ? 1 : 0,
			},
			geometry: { type: "Point", coordinates: [s.lng, s.lat] },
		}));
	for (const [id, data] of [
		["r-line", lines],
		["r-pts", pts],
	]) {
		const src = map.getSource(id);
		if (src) src.setData({ type: "FeatureCollection", features: data });
		else
			map.addSource(id, {
				type: "geojson",
				data: { type: "FeatureCollection", features: data },
			});
	}
	const color = r.color || "#0072B2";
	if (!map.getLayer("r-casing"))
		map.addLayer({
			id: "r-casing",
			type: "line",
			source: "r-line",
			paint: { "line-color": "#fff", "line-width": 9 },
			layout: { "line-cap": "round", "line-join": "round" },
		});
	if (!map.getLayer("r-line"))
		map.addLayer({
			id: "r-line",
			type: "line",
			source: "r-line",
			paint: { "line-color": color, "line-width": 5 },
			layout: { "line-cap": "round", "line-join": "round" },
		});
	if (!map.getLayer("r-pts"))
		map.addLayer({
			id: "r-pts",
			type: "circle",
			source: "r-pts",
			paint: {
				"circle-radius": ["case", ["==", ["get", "next"], 1], 13, 10],
				"circle-color": ["case", ["==", ["get", "done"], 1], "#8a8f98", color],
				"circle-stroke-width": 3,
				"circle-stroke-color": "#fff",
			},
		});
	// Fit the route once: the page reloads every minute and must not undo the technician's zoom
	if (fittedRoute === r.name) return;
	const all = r.stops.map((s) => [s.lng, s.lat]).filter((p) => p[0]);
	map.resize();
	if (all.length) map.fitBounds(bounds(all), { padding: 40, maxZoom: 15, duration: 0 });
	fittedRoute = r.name;
}

function drawHere() {
	if (!map || !here) return;
	const data = {
		type: "FeatureCollection",
		features: [{ type: "Feature", geometry: { type: "Point", coordinates: here } }],
	};
	if (map.getSource("me")) return map.getSource("me").setData(data);
	map.addSource("me", { type: "geojson", data });
	map.addLayer({
		id: "me",
		type: "circle",
		source: "me",
		paint: {
			"circle-radius": 7,
			"circle-color": "#1a73e8",
			"circle-stroke-width": 3,
			"circle-stroke-color": "#fff",
		},
	});
}

const next = computed(() => nextStop.value);
function badge(s) {
	const bg = s.done_status === "Done" ? "#6b7280" : state.route.color || "#0072B2";
	return { background: bg, color: textOn(bg) };
}
const dayLabel = computed(() =>
	!state.route || state.route.date === isoDay(new Date()) ? "Today" : fmtDay(state.route.date)
);
const links = computed(() => (next.value ? navLinks(next.value.lat, next.value.lng) : []));
const label = (s) => s.job?.customer_name || s.job_id;
const failedText = (f) =>
	f.method === "update_stop_status"
		? f.args.status
		: f.method === "add_proof"
		? f.args.kind === "photo"
			? "Photo"
			: "Signature"
		: `Running ${f.args.minutes} min late`;

function logout() {
	const n = state.pending;
	if (
		n &&
		!window.confirm(
			`${n} update${
				n > 1 ? "s are" : " is"
			} not sent yet. They stay on this phone and are sent when you sign in again. Sign out?`
		)
	)
		return;
	tr.logout();
}
const statusText = {
	"On the way": "On the way",
	Arrived: "Arrived",
	Done: "Done",
	"Could not do": "Could not do",
};
</script>

<template>
	<TechShell
		:title="state.route ? `${dayLabel} · ${doneCount} of ${jobStops.length} done` : 'My route'"
	>
		<template #actions>
			<span
				v-if="state.offline"
				class="rounded-full bg-rw-amber-soft px-2 py-0.5 text-xs text-rw-amber-ink"
				>Offline</span
			>
			<span
				v-if="state.pending"
				class="rounded-full bg-rw-blue-soft px-2 py-0.5 text-xs text-rw-blue-ink"
				>{{ state.pending }} to sync</span
			>
			<button
				class="grid h-9 w-9 place-items-center rounded-full text-rw-ink-2 hover:bg-rw-surface-2"
				aria-label="Sign out"
				title="Sign out"
				@click="logout"
			>
				<Icon name="logout" :size="18" />
			</button>
		</template>

		<div
			v-if="state.failed.length"
			class="bg-rw-red-soft px-4 py-2 text-sm text-rw-red-ink"
			role="alert"
		>
			<div class="flex items-center gap-3">
				<Icon name="alert" /> {{ state.failed.length }} update{{
					state.failed.length > 1 ? "s were" : " was"
				}}
				not accepted. Tell dispatch.
				<button
					class="ml-auto shrink-0 text-xs font-medium underline"
					:aria-expanded="showFailed"
					@click="showFailed = !showFailed"
				>
					{{ showFailed ? "Hide" : "Show" }}
				</button>
			</div>
			<ul v-if="showFailed" class="mt-2 space-y-1.5">
				<li
					v-for="f in state.failed"
					:key="f.id"
					class="flex items-start gap-2 rounded-lg bg-rw-surface px-3 py-2 text-rw-ink"
				>
					<span class="min-w-0 flex-1"
						><span class="block font-medium">{{ f.label }} · {{ failedText(f) }}</span
						><span class="block text-xs text-rw-ink-3">{{ f.error }}</span></span
					>
					<button
						class="shrink-0 text-xs text-rw-ink-2 underline"
						:aria-label="`Dismiss the update for ${f.label}`"
						@click="tr.dismissFailed(f.id)"
					>
						Dismiss
					</button>
				</li>
			</ul>
		</div>

		<div
			v-if="state.route?.changed"
			class="flex items-center gap-3 bg-rw-amber-soft px-4 py-2 text-sm text-rw-amber-ink"
			role="alert"
		>
			<Icon name="alert" /> Dispatch sent you this route. Check the stops.
			<button
				class="ml-auto rounded-md bg-rw-amber-ink px-3 py-1 text-xs font-medium text-rw-amber-soft"
				aria-label="I have checked the new route"
				@click="tr.acknowledge"
			>
				OK
			</button>
		</div>

		<div v-if="state.loading && !state.route" class="p-6 text-center text-sm text-rw-ink-3">
			Loading your route…
		</div>
		<div v-else-if="!state.route" class="m-auto max-w-sm p-8 text-center">
			<Icon name="route" :size="28" class="mx-auto mb-2 text-rw-ink-3" />
			<h2 class="font-semibold">No route today</h2>
			<p class="mt-1 text-sm text-rw-ink-3">
				{{
					state.error ||
					"Your dispatcher has not published a route for you yet. This page updates by itself."
				}}
			</p>
		</div>

		<template v-else>
			<div class="relative h-[38vh] min-h-[220px]">
				<div ref="el" class="absolute inset-0" />
			</div>

			<section
				v-if="next"
				class="-mt-4 relative rounded-t-2xl bg-rw-surface p-4 shadow-[0_-8px_24px_rgba(0,0,0,.12)]"
			>
				<p class="text-xs font-semibold uppercase tracking-wide text-rw-ink-3">
					Next stop
				</p>
				<h2 class="mt-0.5 text-xl font-semibold">{{ label(next) }}</h2>
				<p class="text-sm text-rw-ink-2">{{ next.job?.address_text }}</p>
				<p class="mt-1 text-sm">
					<Icon name="clock" :size="14" class="mr-1 inline" />Arrive
					{{ fmtTime(next.arrive) }} · {{ fmtDuration(next.drive_min) }} ·
					{{ fmtDist(next.km) }}
					<span v-if="next.job?.window_from" class="text-rw-ink-3">
						· window {{ fmtTime(next.job.window_from) }}–{{
							fmtTime(next.job.window_to)
						}}</span
					>
				</p>
				<div class="mt-3 grid grid-cols-2 gap-2">
					<button
						class="col-span-2 flex h-12 items-center justify-center gap-2 rounded-xl bg-rw-accent font-medium text-white"
						:aria-expanded="navOpen"
						@click="navOpen = !navOpen"
					>
						<Icon name="navigation" /> Navigate
					</button>
					<a
						v-if="next.job?.contact_phone"
						:href="`tel:${next.job.contact_phone}`"
						class="flex h-12 items-center justify-center gap-2 rounded-xl border border-rw-border font-medium"
						><Icon name="phone" /> Call</a
					>
					<router-link
						:to="`/tech/stop/${next.seq}`"
						class="flex h-12 items-center justify-center rounded-xl border border-rw-border font-medium"
						:class="next.job?.contact_phone ? '' : 'col-span-2'"
						>Details</router-link
					>
				</div>
				<div v-if="navOpen" class="mt-2 flex gap-2">
					<a
						v-for="l in links"
						:key="l.label"
						:href="l.href"
						target="_blank"
						rel="noopener"
						class="flex-1 rounded-lg border border-rw-border py-2 text-center text-sm"
						>{{ l.label }}</a
					>
				</div>
				<div class="mt-2 flex gap-2">
					<button
						v-if="!['On the way', 'Arrived'].includes(next.done_status)"
						class="flex-1 rounded-xl bg-green-700 py-3 font-medium text-white"
						@click="tr.setStatus(next.seq, 'On the way')"
					>
						On my way
					</button>
					<button
						v-if="next.done_status === 'On the way'"
						class="flex-1 rounded-xl bg-green-700 py-3 font-medium text-white"
						@click="tr.setStatus(next.seq, 'Arrived')"
					>
						I have arrived
					</button>
					<router-link
						v-if="next.done_status === 'Arrived'"
						:to="`/tech/stop/${next.seq}`"
						class="flex-1 rounded-xl bg-green-700 py-3 text-center font-medium text-white"
						>Finish job</router-link
					>
				</div>
			</section>
			<section v-else class="m-4 rounded-2xl bg-rw-surface p-6 text-center">
				<Icon name="check" :size="28" class="mx-auto mb-2 text-rw-green-ink" />
				<h2 class="text-lg font-semibold">All done for today</h2>
				<p class="text-sm text-rw-ink-3">Thank you. Drive safely home.</p>
			</section>

			<ol class="space-y-1.5 p-3" aria-label="All stops">
				<li v-for="(s, i) in jobStops" :key="s.seq">
					<router-link
						:to="`/tech/stop/${s.seq}`"
						class="flex items-center gap-3 rounded-xl bg-rw-surface px-3 py-2.5"
						:class="
							['Done', 'Could not do'].includes(s.done_status) ? 'opacity-55' : ''
						"
					>
						<span
							class="grid h-7 w-7 shrink-0 place-items-center rounded-full text-xs font-semibold"
							:style="badge(s)"
						>
							<Icon
								v-if="s.done_status === 'Done'"
								name="check"
								:size="14"
							/><template v-else>{{ i + 1 }}</template>
						</span>
						<span class="min-w-0 flex-1"
							><span class="block truncate text-sm font-medium">{{ label(s) }}</span
							><span class="block truncate text-xs text-rw-ink-3"
								>{{ fmtTime(s.arrive) }} · {{ s.job?.address_text }}</span
							></span
						>
						<span v-if="s.done_status" class="text-xs text-rw-ink-3">{{
							statusText[s.done_status]
						}}</span>
						<Icon v-else name="chevron-right" class="text-rw-ink-3" />
					</router-link>
				</li>
			</ol>
		</template>
	</TechShell>
</template>
