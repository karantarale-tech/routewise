<script setup>
import maplibregl from 'maplibre-gl';
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import Icon from '@/components/Icon.vue';
import { boot } from '@/lib/boot';
import { bounds } from '@/lib/geo';
import { navLinks } from '@/lib/navigate';
import { decode } from '@/lib/polyline';
import { dark } from '@/lib/theme';
import { fmtDay, fmtDist, fmtDuration, fmtTime, isoDay } from '@/lib/time';
import { useTechRoute } from '@/stores/techRoute';
import TechShell from './TechShell.vue';

const tr = useTechRoute();
const { state, jobStops, nextStop, doneCount } = tr;
const el = ref(null);
const navOpen = ref(false);
let map, here = null, watchId;

onMounted(async () => {
	tr.start();
	await tr.load();
	map = new maplibregl.Map({ container: el.value, style: dark.value ? boot.map.dark : boot.map.light, center: [0, 20], zoom: 2, attributionControl: { compact: true } });
	map.on('style.load', draw);
	if (navigator.geolocation) watchId = navigator.geolocation.watchPosition((p) => { here = [p.coords.longitude, p.coords.latitude]; drawHere(); }, () => {}, { enableHighAccuracy: true });
});
onBeforeUnmount(() => { map?.remove(); if (watchId) navigator.geolocation.clearWatch(watchId); });
watch(() => state.route, () => map?.isStyleLoaded() && draw(), { deep: true });
watch(dark, () => map?.setStyle(dark.value ? boot.map.dark : boot.map.light));

function draw() {
	const r = state.route;
	if (!r || !map) return;
	const lines = r.stops.slice(1).filter((s) => s.shape).map((s) => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: decode(s.shape) } }));
	const pts = r.stops.filter((s) => s.type === 'Job').map((s, i) => ({ type: 'Feature', properties: { n: i + 1, done: ['Done', 'Could not do'].includes(s.done_status) ? 1 : 0, next: s === nextStop.value ? 1 : 0 }, geometry: { type: 'Point', coordinates: [s.lng, s.lat] } }));
	for (const [id, data] of [['r-line', lines], ['r-pts', pts]]) {
		const src = map.getSource(id);
		if (src) src.setData({ type: 'FeatureCollection', features: data });
		else map.addSource(id, { type: 'geojson', data: { type: 'FeatureCollection', features: data } });
	}
	const color = r.color || '#0072B2';
	if (!map.getLayer('r-casing')) map.addLayer({ id: 'r-casing', type: 'line', source: 'r-line', paint: { 'line-color': '#fff', 'line-width': 9 }, layout: { 'line-cap': 'round', 'line-join': 'round' } });
	if (!map.getLayer('r-line')) map.addLayer({ id: 'r-line', type: 'line', source: 'r-line', paint: { 'line-color': color, 'line-width': 5 }, layout: { 'line-cap': 'round', 'line-join': 'round' } });
	if (!map.getLayer('r-pts')) map.addLayer({ id: 'r-pts', type: 'circle', source: 'r-pts', paint: { 'circle-radius': ['case', ['==', ['get', 'next'], 1], 13, 10], 'circle-color': ['case', ['==', ['get', 'done'], 1], '#8a8f98', color], 'circle-stroke-width': 3, 'circle-stroke-color': '#fff' } });
	const all = r.stops.map((s) => [s.lng, s.lat]).filter((p) => p[0]);
	map.resize();
	if (all.length) map.fitBounds(bounds(all), { padding: 40, maxZoom: 15, duration: 0 });
}

function drawHere() {
	if (!map || !here) return;
	const data = { type: 'FeatureCollection', features: [{ type: 'Feature', geometry: { type: 'Point', coordinates: here } }] };
	if (map.getSource('me')) return map.getSource('me').setData(data);
	map.addSource('me', { type: 'geojson', data });
	map.addLayer({ id: 'me', type: 'circle', source: 'me', paint: { 'circle-radius': 7, 'circle-color': '#1a73e8', 'circle-stroke-width': 3, 'circle-stroke-color': '#fff' } });
}

const next = computed(() => nextStop.value);
const dayLabel = computed(() => (!state.route || state.route.date === isoDay(new Date()) ? 'Today' : fmtDay(state.route.date)));
const links = computed(() => (next.value ? navLinks(next.value.lat, next.value.lng) : []));
const label = (s) => s.job?.customer_name || s.job_id;
const statusText = { 'On the way': 'On the way', Arrived: 'Arrived', Done: 'Done', 'Could not do': 'Could not do' };
</script>

<template>
	<TechShell :title="`${dayLabel} · ${doneCount} of ${jobStops.length} done`">
		<template #actions>
			<span v-if="state.offline" class="rounded-full bg-amber-100 px-2 py-0.5 text-xs text-amber-800">Offline</span>
			<span v-if="state.pending" class="rounded-full bg-blue-100 px-2 py-0.5 text-xs text-blue-800">{{ state.pending }} to sync</span>
			<router-link to="/tech/load" class="grid h-9 w-9 place-items-center rounded-full hover:bg-surface-gray-2" aria-label="Load list"><Icon name="box" :size="18" /></router-link>
		</template>

		<div v-if="state.route?.changed" class="flex items-center gap-3 bg-amber-100 px-4 py-2 text-sm text-amber-900" role="alert">
			<Icon name="alert" /> Your route was changed.
			<button class="ml-auto rounded-md bg-amber-900 px-3 py-1 text-xs font-medium text-white" @click="tr.acknowledge">OK</button>
		</div>

		<div v-if="state.loading && !state.route" class="p-6 text-center text-sm text-ink-gray-5">Loading your route…</div>
		<div v-else-if="!state.route" class="m-auto max-w-sm p-8 text-center">
			<Icon name="route" :size="28" class="mx-auto mb-2 text-ink-gray-4" />
			<h2 class="font-semibold">No route today</h2>
			<p class="mt-1 text-sm text-ink-gray-5">{{ state.error || 'Your dispatcher has not published a route for you yet. This page updates by itself.' }}</p>
		</div>

		<template v-else>
			<div class="relative h-[38vh] min-h-[220px]"><div ref="el" class="absolute inset-0" /></div>

			<section v-if="next" class="-mt-4 relative rounded-t-2xl bg-surface-white p-4 shadow-[0_-8px_24px_rgba(0,0,0,.12)]">
				<p class="text-xs font-semibold uppercase tracking-wide text-ink-gray-5">Next stop</p>
				<h2 class="mt-0.5 text-xl font-semibold">{{ label(next) }}</h2>
				<p class="text-sm text-ink-gray-6">{{ next.job?.address_text }}</p>
				<p class="mt-1 text-sm"><Icon name="clock" :size="14" class="mr-1 inline" />Arrive {{ fmtTime(next.arrive) }} · {{ fmtDuration(next.drive_min) }} · {{ fmtDist(next.km) }}
					<span v-if="next.job?.window_from" class="text-ink-gray-5"> · window {{ fmtTime(next.job.window_from) }}–{{ fmtTime(next.job.window_to) }}</span></p>
				<div class="mt-3 grid grid-cols-2 gap-2">
					<button class="flex h-12 items-center justify-center gap-2 rounded-xl bg-[#0072B2] font-medium text-white" @click="navOpen = !navOpen"><Icon name="navigation" /> Navigate</button>
					<a v-if="next.job?.contact_phone" :href="`tel:${next.job.contact_phone}`" class="flex h-12 items-center justify-center gap-2 rounded-xl border border-outline-gray-3 font-medium"><Icon name="phone" /> Call</a>
					<router-link :to="`/tech/stop/${next.seq}`" class="flex h-12 items-center justify-center rounded-xl border border-outline-gray-3 font-medium" :class="next.job?.contact_phone ? '' : 'col-span-1'">Details</router-link>
				</div>
				<div v-if="navOpen" class="mt-2 flex gap-2">
					<a v-for="l in links" :key="l.label" :href="l.href" target="_blank" rel="noopener" class="flex-1 rounded-lg border border-outline-gray-3 py-2 text-center text-sm">{{ l.label }}</a>
				</div>
				<div class="mt-2 flex gap-2">
					<button v-if="!['On the way', 'Arrived'].includes(next.done_status)" class="flex-1 rounded-xl bg-green-600 py-3 font-medium text-white" @click="tr.setStatus(next.seq, 'On the way')">On my way</button>
					<button v-if="next.done_status === 'On the way'" class="flex-1 rounded-xl bg-green-600 py-3 font-medium text-white" @click="tr.setStatus(next.seq, 'Arrived')">I have arrived</button>
					<router-link v-if="next.done_status === 'Arrived'" :to="`/tech/stop/${next.seq}`" class="flex-1 rounded-xl bg-green-600 py-3 text-center font-medium text-white">Finish job</router-link>
				</div>
			</section>
			<section v-else class="m-4 rounded-2xl bg-surface-white p-6 text-center shadow-sm">
				<Icon name="check" :size="28" class="mx-auto mb-2 text-green-600" />
				<h2 class="text-lg font-semibold">All done for today</h2>
				<p class="text-sm text-ink-gray-5">Thank you. Drive safely home.</p>
			</section>

			<ol class="space-y-1.5 p-3" aria-label="All stops">
				<li v-for="(s, i) in jobStops" :key="s.seq">
					<router-link :to="`/tech/stop/${s.seq}`" class="flex items-center gap-3 rounded-xl bg-surface-white px-3 py-2.5 shadow-sm" :class="['Done', 'Could not do'].includes(s.done_status) ? 'opacity-55' : ''">
						<span class="grid h-7 w-7 shrink-0 place-items-center rounded-full text-xs font-semibold text-white" :style="{ background: s.done_status === 'Done' ? '#8a8f98' : state.route.color || '#0072B2' }">
							<Icon v-if="s.done_status === 'Done'" name="check" :size="14" /><template v-else>{{ i + 1 }}</template>
						</span>
						<span class="min-w-0 flex-1"><span class="block truncate text-sm font-medium">{{ label(s) }}</span><span class="block truncate text-xs text-ink-gray-5">{{ fmtTime(s.arrive) }} · {{ s.job?.address_text }}</span></span>
						<span v-if="s.done_status" class="text-[11px] text-ink-gray-5">{{ statusText[s.done_status] }}</span>
						<Icon v-else name="chevron-right" class="text-ink-gray-4" />
					</router-link>
				</li>
			</ol>
		</template>
	</TechShell>
</template>
