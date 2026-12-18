<script setup>
import maplibregl from "@/lib/maplibre";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { BasemapAttribution, basemap, styleFor, transformRequest } from "@/lib/basemap";
import { PRIORITY_STYLE } from "@/lib/colors";
import { bounds, distanceToLine } from "@/lib/geo";
import {
	arrowImage,
	depotImage,
	homeImage,
	imageOptions,
	plannedLessImage,
	stopImage,
} from "@/lib/mapImages";
import { decode } from "@/lib/polyline";
import { fmtTime } from "@/lib/time";
import { dark } from "@/lib/theme";

const props = defineProps({
	routes: Array,
	unplanned: Array,
	colors: Object,
	technicians: Array,
	depot: Array,
	focusTech: String,
	openJob: String,
	hoverJob: String,
	positions: Array,
	roadSource: String,
	attribution: String,
	bestPosition: Function,
});
const emit = defineEmits(["open-job", "hover-job", "drop", "select", "focus-tech"]);

const el = ref(null);
const tooltip = ref(null);
const dragInfo = ref(null); // {job, x, y, tech, preview}
const box = ref(null);
let map,
	loaded = false,
	paths = {},
	popup;

onMounted(async () => {
	const style = await styleFor(dark.value);
	if (!el.value) return;
	map = new maplibregl.Map({
		container: el.value,
		style,
		center: [0, 20],
		zoom: 2,
		attributionControl: false,
		transformRequest,
		boxZoom: false,
	});
	map.addControl(new BasemapAttribution(), "bottom-right"); // first, so it is the lowest in the corner
	map.addControl(new maplibregl.NavigationControl({ visualizePitch: false }), "bottom-right");
	map.on("style.load", () => {
		loaded = true;
		addImages();
		addSources();
		sync();
	});
	// Draws a numbered stop marker before the map needs it. The styleimagemissing event is too late in MapLibre 6.
	map.setMissingStyleImageResolver((id) => makeStopImage(id));
	bindEvents();
	popup = new maplibregl.Popup({
		closeButton: false,
		closeOnClick: false,
		offset: 14,
		className: "rw-tip",
	});
});
onBeforeUnmount(() => map?.remove());

const restyle = async () => {
	if (map) map.setStyle(await styleFor(dark.value));
};
watch([dark, () => basemap.version], restyle);
watch(
	() => [
		props.routes,
		props.unplanned,
		props.colors,
		props.focusTech,
		props.openJob,
		props.depot,
		props.technicians,
	],
	() => loaded && sync(),
	{ deep: true }
);
watch(
	() => props.positions,
	() => loaded && setData("scrub", scrubFeatures())
);
watch(
	() => props.openJob,
	(j) => {
		if (j) flyToJob(j);
	}
);
// Another depot is another area: show it.
watch(
	() => props.depot?.join(),
	() => {
		fitted = false;
		if (loaded) sync();
	}
);

// ---------- images ----------
function addImages() {
	for (const [id, img] of [
		["np", plannedLessImage()],
		["depot", depotImage()],
		["home", homeImage()],
		["arrow", arrowImage()],
	]) {
		if (!map.hasImage(id)) map.addImage(id, img, imageOptions);
	}
}
function makeStopImage(id) {
	const m = /^stop-(#[0-9a-fA-F]{6})-(\d+)-([01])$/.exec(id);
	if (m && !map.hasImage(id))
		map.addImage(id, stopImage(m[1], Number(m[2]), m[3] === "1"), imageOptions);
}

// ---------- sources and layers ----------
const empty = { type: "FeatureCollection", features: [] };
function addSources() {
	for (const id of ["routes", "stops", "unplanned", "places", "scrub", "ghost"]) {
		if (!map.getSource(id)) map.addSource(id, { type: "geojson", data: empty });
	}
	const dim = ["case", ["get", "dim"], 0.18, 1];
	layer({
		id: "route-casing",
		type: "line",
		source: "routes",
		layout: { "line-cap": "round", "line-join": "round" },
		paint: {
			"line-color": "#fff",
			"line-width": ["interpolate", ["linear"], ["zoom"], 8, 5, 15, 10],
			"line-opacity": ["case", ["get", "dim"], 0.1, 0.9],
		},
	});
	layer({
		id: "route-line",
		type: "line",
		source: "routes",
		filter: ["!", ["get", "estimated"]],
		layout: { "line-cap": "round", "line-join": "round" },
		paint: {
			"line-color": ["get", "color"],
			"line-width": ["interpolate", ["linear"], ["zoom"], 8, 3, 15, 6],
			"line-opacity": dim,
		},
	});
	layer({
		id: "route-line-est",
		type: "line",
		source: "routes",
		filter: ["get", "estimated"],
		paint: {
			"line-color": ["get", "color"],
			"line-width": 3,
			"line-dasharray": [2, 2],
			"line-opacity": dim,
		},
	});
	layer({
		id: "route-arrows",
		type: "symbol",
		source: "routes",
		layout: {
			"symbol-placement": "line",
			"symbol-spacing": 110,
			"icon-image": "arrow",
			"icon-size": 0.5,
			"icon-allow-overlap": true,
			"icon-rotation-alignment": "map",
		},
		paint: { "icon-opacity": ["case", ["get", "dim"], 0.1, 0.95] },
	});
	layer({
		id: "ghost-line",
		type: "line",
		source: "ghost",
		paint: { "line-color": "#0072B2", "line-width": 4, "line-dasharray": [1, 1.5] },
	});
	layer({
		id: "places",
		type: "symbol",
		source: "places",
		layout: { "icon-image": ["get", "icon"], "icon-size": 0.9, "icon-allow-overlap": true },
	});
	layer({
		id: "stops-ring",
		type: "circle",
		source: "stops",
		filter: ["==", ["get", "job"], ""],
		paint: {
			"circle-radius": 17,
			"circle-color": "rgba(0,0,0,0)",
			"circle-stroke-width": 3,
			"circle-stroke-color": "#0072B2",
		},
	});
	layer({
		id: "stops",
		type: "symbol",
		source: "stops",
		layout: { "icon-image": ["get", "img"], "icon-allow-overlap": true, "icon-size": 1 },
		paint: { "icon-opacity": ["case", ["get", "dim"], 0.3, 1] },
	});
	layer({
		id: "np",
		type: "symbol",
		source: "unplanned",
		layout: { "icon-image": "np", "icon-allow-overlap": true, "icon-size": 0.95 },
	});
	layer({
		id: "scrub",
		type: "circle",
		source: "scrub",
		paint: {
			"circle-radius": 7,
			"circle-color": ["get", "color"],
			"circle-stroke-width": 3,
			"circle-stroke-color": "#fff",
		},
	});
}
const layer = (def) => {
	if (!map.getLayer(def.id)) map.addLayer(def);
};
const setData = (id, features) =>
	map.getSource(id)?.setData({ type: "FeatureCollection", features });

function sync() {
	if (!map.getSource("routes")) return;
	buildPaths();
	setData("routes", routeFeatures());
	setData("stops", stopFeatures());
	setData("unplanned", unplannedFeatures());
	setData("places", placeFeatures());
	setData("scrub", scrubFeatures());
	map.setFilter("stops-ring", ["==", ["get", "job"], props.openJob || ""]);
	if (!fitted && (props.routes?.length || props.unplanned?.length || props.depot?.[0])) fit();
}

const isDim = (tech) => !!props.focusTech && props.focusTech !== tech;
function buildPaths() {
	paths = {};
	for (const r of props.routes || []) paths[r.technician] = routePath(r);
}
const routePath = (r) => r.stops.flatMap((s, i) => (i && s.shape ? decode(s.shape) : []));

function routeFeatures() {
	const out = [];
	for (const r of props.routes || []) {
		const color = props.colors[r.technician] || "#0072B2";
		for (const s of r.stops.slice(1)) {
			if (!s.shape) continue;
			const coords = decode(s.shape);
			out.push({
				type: "Feature",
				properties: {
					tech: r.technician,
					color,
					dim: isDim(r.technician),
					estimated: props.roadSource !== "Roads" && coords.length <= 2,
				},
				geometry: { type: "LineString", coordinates: coords },
			});
		}
	}
	return out;
}
function stopFeatures() {
	const out = [];
	for (const r of props.routes || []) {
		const color = props.colors[r.technician] || "#0072B2";
		let n = 0;
		for (const s of r.stops) {
			if (s.type !== "Job") continue;
			n += 1;
			out.push({
				type: "Feature",
				properties: {
					job: s.job,
					tech: r.technician,
					seq: n,
					locked: s.locked ? 1 : 0,
					color,
					dim: isDim(r.technician),
					img: `stop-${color}-${n}-${s.locked ? 1 : 0}`,
				},
				geometry: { type: "Point", coordinates: [s.lng, s.lat] },
			});
		}
	}
	return out;
}
const unplannedFeatures = () =>
	(props.unplanned || [])
		.filter((j) => j.latitude && j.longitude)
		.map((j) => ({
			type: "Feature",
			properties: { job: j.name },
			geometry: { type: "Point", coordinates: [j.longitude, j.latitude] },
		}));
function placeFeatures() {
	const out = [];
	if (props.depot?.[0])
		out.push({
			type: "Feature",
			properties: { icon: "depot" },
			geometry: { type: "Point", coordinates: [props.depot[1], props.depot[0]] },
		});
	for (const t of props.technicians || []) {
		if (t.start_from === "Home" && t.home_latitude)
			out.push({
				type: "Feature",
				properties: { icon: "home" },
				geometry: { type: "Point", coordinates: [t.home_longitude, t.home_latitude] },
			});
	}
	return out;
}
const scrubFeatures = () =>
	(props.positions || []).map((p) => ({
		type: "Feature",
		properties: { color: p.color },
		geometry: { type: "Point", coordinates: p.point },
	}));

// ---------- fit / fly ----------
let fitted = false;
function fit(tech) {
	const pts = [];
	for (const r of props.routes || [])
		if (!tech || r.technician === tech) for (const s of r.stops) pts.push([s.lng, s.lat]);
	if (!tech)
		for (const j of props.unplanned || [])
			if (j.longitude) pts.push([j.longitude, j.latitude]);
	if (props.depot?.[0] && !tech) pts.push([props.depot[1], props.depot[0]]);
	if (!pts.length) return;
	fitted = true;
	// A day without jobs shows the depot's area, not one street corner.
	map.fitBounds(bounds(pts), { padding: 70, maxZoom: pts.length > 1 ? 15 : 10, duration: 600 });
}
function flyToJob(id) {
	const s = (props.routes || []).flatMap((r) => r.stops).find((x) => x.job === id);
	const j = (props.unplanned || []).find((x) => x.name === id);
	const p = s ? [s.lng, s.lat] : j?.longitude ? [j.longitude, j.latitude] : null;
	if (p) map.flyTo({ center: p, zoom: Math.max(map.getZoom(), 13), duration: 500 });
}
// Never move the map under a pin that is being dragged.
watch(
	() => props.focusTech,
	(t) => loaded && !dragInfo.value && fit(t || undefined)
);
defineExpose({ fit, flyToJob, resize: () => map?.resize() });

// ---------- events ----------
const LAYERS = ["stops", "np"];
function bindEvents() {
	for (const id of LAYERS) {
		map.on("mouseenter", id, () => (map.getCanvas().style.cursor = "grab"));
		map.on("mouseleave", id, () => {
			map.getCanvas().style.cursor = "";
			popup.remove();
			emit("hover-job", "");
		});
		map.on("mousemove", id, (e) => hover(e));
		map.on("mousedown", id, (e) => startDrag(e));
	}
	map.on("mousedown", (e) => {
		if (e.originalEvent.shiftKey) startBox(e);
	});
	map.on("contextmenu", (e) => e.preventDefault());
}

function hover(e) {
	if (dragInfo.value) return;
	const f = e.features?.[0];
	if (!f) return;
	emit("hover-job", f.properties.job);
	const t = tooltip.value;
	t.textContent = f.properties.job;
	popup.setLngLat(f.geometry.coordinates).setDOMContent(t.cloneNode(true)).addTo(map);
}

// Drag a pin onto a route. A press without movement is a click.
function startDrag(e) {
	if (e.originalEvent.shiftKey || e.originalEvent.button !== 0) return;
	const f = e.features[0];
	const job = f.properties.job;
	const origin = e.point;
	let moved = false;
	map.dragPan.disable();
	const move = (ev) => {
		const pt = pointer(ev);
		if (!moved && Math.hypot(pt.x - origin.x, pt.y - origin.y) < 6) return;
		moved = true;
		dragInfo.value = { ...(dragInfo.value || {}), job, x: ev.clientX, y: ev.clientY };
		trackDrag(job, pt);
	};
	const up = () => {
		window.removeEventListener("mousemove", move);
		window.removeEventListener("mouseup", up);
		map.dragPan.enable();
		const d = dragInfo.value;
		dragInfo.value = null;
		setData("ghost", []);
		emit("focus-tech", props.focusTech);
		if (!moved) return emit("open-job", job);
		if (d?.tech && d.preview?.ok)
			emit("drop", { job, tech: d.tech, position: d.preview.position });
	};
	window.addEventListener("mousemove", move);
	window.addEventListener("mouseup", up);
}

const pointer = (ev) => {
	const r = map.getContainer().getBoundingClientRect();
	return { x: ev.clientX - r.left, y: ev.clientY - r.top };
};

let previewTimer;
function trackDrag(job, pt) {
	const ll = map.unproject([pt.x, pt.y]);
	const here = [ll.lng, ll.lat];
	const meters = (() => {
		const a = map.unproject([pt.x, pt.y]),
			b = map.unproject([pt.x + 40, pt.y]);
		return maplibregl.LngLat.convert(a).distanceTo(b);
	})();
	let best = null;
	for (const [tech, path] of Object.entries(paths)) {
		const d = distanceToLine(here, path);
		if (d < meters && (!best || d < best.d)) best = { tech, d };
	}
	const tech = best?.tech || "";
	dragInfo.value = {
		...dragInfo.value,
		tech,
		preview: tech === dragInfo.value.tech ? dragInfo.value.preview : null,
	};
	emit("focus-tech", tech || props.focusTech);
	clearTimeout(previewTimer);
	if (!tech) return setData("ghost", []);
	previewTimer = setTimeout(async () => {
		const r = await props.bestPosition(job, tech).catch(() => ({ ok: false }));
		if (dragInfo.value?.tech === tech) {
			dragInfo.value = { ...dragInfo.value, preview: r };
			drawGhost(job, tech, r);
		}
	}, 120);
}

function drawGhost(job, tech, r) {
	if (!r?.ok) return setData("ghost", []);
	const route = props.routes.find((x) => x.technician === tech);
	const stops = route ? route.stops.filter((s) => s.type !== "Break") : [];
	const jobs = stops.filter((s) => s.type === "Job" && s.job !== job);
	const prev = r.position === 0 ? stops[0] : jobs[r.position - 1];
	const next = jobs[r.position] || stops[stops.length - 1];
	const me =
		(props.unplanned || []).find((j) => j.name === job) ||
		(props.routes || []).flatMap((x) => x.stops).find((s) => s.job === job);
	const [lng, lat] = me?.longitude ? [me.longitude, me.latitude] : [me?.lng, me?.lat];
	if (!prev || !next || lng == null) return;
	setData("ghost", [
		{
			type: "Feature",
			properties: {},
			geometry: {
				type: "LineString",
				coordinates: [
					[prev.lng, prev.lat],
					[lng, lat],
					[next.lng, next.lat],
				],
			},
		},
	]);
}

// Shift + drag selects several jobs.
function startBox(e) {
	map.dragPan.disable();
	const start = e.point;
	const move = (ev) => {
		const p = pointer(ev);
		box.value = {
			x: Math.min(start.x, p.x),
			y: Math.min(start.y, p.y),
			w: Math.abs(p.x - start.x),
			h: Math.abs(p.y - start.y),
		};
	};
	const up = (ev) => {
		window.removeEventListener("mousemove", move);
		window.removeEventListener("mouseup", up);
		map.dragPan.enable();
		const p = pointer(ev);
		box.value = null;
		const feats = map.queryRenderedFeatures(
			[
				[Math.min(start.x, p.x), Math.min(start.y, p.y)],
				[Math.max(start.x, p.x), Math.max(start.y, p.y)],
			],
			{ layers: LAYERS }
		);
		emit("select", [...new Set(feats.map((f) => f.properties.job))]);
	};
	window.addEventListener("mousemove", move);
	window.addEventListener("mouseup", up);
}

const effect = computed(() => {
	const d = dragInfo.value;
	if (!d?.tech) return null;
	if (!d.preview) return { text: `Checking ${d.tech}…` };
	if (!d.preview.ok) return { bad: true, text: `${d.tech}: not possible` };
	return {
		text: `${d.tech}: ${d.preview.extra_min >= 0 ? "+" : ""}${
			d.preview.extra_min
		} min driving`,
	};
});
</script>

<template>
	<div class="relative h-full w-full overflow-hidden">
		<div
			ref="el"
			class="absolute inset-0"
			role="application"
			aria-label="Map of today's routes"
		/>
		<div ref="tooltip" class="hidden" />
		<div
			v-if="box"
			class="pointer-events-none absolute border-2 border-rw-accent bg-[color-mix(in_srgb,var(--rw-accent)_10%,transparent)]"
			:style="{
				left: box.x + 'px',
				top: box.y + 'px',
				width: box.w + 'px',
				height: box.h + 'px',
			}"
		/>
		<div
			v-if="dragInfo"
			class="pointer-events-none fixed z-50 -translate-x-1/2 -translate-y-[130%] rounded-full bg-rw-inverse px-3 py-1 text-xs font-medium text-rw-inverse-ink shadow-rw-pop"
			:style="{ left: dragInfo.x + 'px', top: dragInfo.y + 'px' }"
		>
			{{ dragInfo.job }}
			<span
				v-if="effect"
				:class="effect.bad ? 'text-rw-inverse-red' : 'text-rw-inverse-green'"
			>
				· {{ effect.text }}</span
			>
		</div>
		<div
			v-if="roadSource === 'Times only'"
			class="glass absolute left-1/2 top-14 z-10 max-w-[calc(100%-1.5rem)] -translate-x-1/2 rounded-4 px-3 py-1.5 text-xs text-rw-ink-2"
		>
			Travel times are real. Route lines are straight, because the road service gives times
			only.
		</div>
		<div
			v-if="basemap.notice"
			class="glass-amber absolute bottom-12 left-1/2 z-10 max-w-[calc(100%-1.5rem)] -translate-x-1/2 rounded-4 px-3 py-1.5 text-xs"
		>
			{{ basemap.notice }}
		</div>
		<div
			v-if="attribution"
			class="glass absolute bottom-9 left-3 z-10 rounded-3 px-2 py-0.5 text-[11px] text-rw-ink-2"
		>
			{{ attribution }}
		</div>
		<div
			v-if="roadSource === 'Partly estimated'"
			class="absolute left-1/2 top-14 z-10 max-w-[calc(100%-1.5rem)] -translate-x-1/2 glass-amber rounded-4 px-3 py-1.5 text-xs"
		>
			Some roads are drawn as estimates. Use the ... menu > Redraw roads when the road
			service is back.
		</div>
	</div>
</template>
