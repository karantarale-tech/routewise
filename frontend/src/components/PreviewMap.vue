<script setup>
// Small map used by the setup page: shows depots, a test route, and lets the user click to place a pin.
import maplibregl from "@/lib/maplibre";
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import { BasemapAttribution, basemap, styleFor, transformRequest } from "@/lib/basemap";
import { bounds } from "@/lib/geo";
import { decode } from "@/lib/polyline";
import { dark } from "@/lib/theme";

const props = defineProps({
	points: { type: Array, default: () => [] },
	shape: String,
	pin: Array,
	pickable: Boolean,
});
const emit = defineEmits(["pick"]);
const el = ref(null);
let map,
	ready = false,
	pinMarker;

onMounted(async () => {
	const style = await styleFor(dark.value);
	if (!el.value) return;
	map = new maplibregl.Map({
		container: el.value,
		style,
		center: [0, 20],
		zoom: 1.5,
		attributionControl: false,
		transformRequest,
	});
	map.addControl(new BasemapAttribution(), "bottom-right");
	map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
	map.on("style.load", () => {
		ready = true;
		draw();
	});
	map.on(
		"click",
		(e) => props.pickable && emit("pick", { lat: e.lngLat.lat, lng: e.lngLat.lng })
	);
});
onBeforeUnmount(() => map?.remove());
watch([dark, () => basemap.version], async () => {
	if (map) map.setStyle(await styleFor(dark.value));
});
watch(
	() => [props.points, props.shape, props.pin],
	() => ready && draw(),
	{ deep: true }
);

function draw() {
	const dots = props.points.map(([lat, lng]) => ({
		type: "Feature",
		geometry: { type: "Point", coordinates: [lng, lat] },
	}));
	const line = props.shape
		? [{ type: "Feature", geometry: { type: "LineString", coordinates: decode(props.shape) } }]
		: [];
	set("pv-dots", dots);
	set("pv-line", line);
	if (!map.getLayer("pv-line"))
		map.addLayer({
			id: "pv-line",
			type: "line",
			source: "pv-line",
			paint: { "line-color": "#0072B2", "line-width": 5 },
			layout: { "line-cap": "round" },
		});
	if (!map.getLayer("pv-dots"))
		map.addLayer({
			id: "pv-dots",
			type: "circle",
			source: "pv-dots",
			paint: {
				"circle-radius": 8,
				"circle-color": "#1f2933",
				"circle-stroke-width": 3,
				"circle-stroke-color": "#fff",
			},
		});
	pinMarker?.remove();
	if (props.pin) {
		pinMarker = new maplibregl.Marker({ color: "#0072B2", draggable: props.pickable })
			.setLngLat([props.pin[1], props.pin[0]])
			.addTo(map);
		pinMarker.on("dragend", () => {
			const p = pinMarker.getLngLat();
			emit("pick", { lat: p.lat, lng: p.lng });
		});
	}
	const all = [
		...dots.map((d) => d.geometry.coordinates),
		...(line[0]?.geometry.coordinates || []),
		...(props.pin ? [[props.pin[1], props.pin[0]]] : []),
	];
	if (all.length === 1) map.flyTo({ center: all[0], zoom: 13 });
	else if (all.length) map.fitBounds(bounds(all), { padding: 60, maxZoom: 15, duration: 500 });
}
function set(id, features) {
	const data = { type: "FeatureCollection", features };
	if (map.getSource(id)) map.getSource(id).setData(data);
	else map.addSource(id, { type: "geojson", data });
}
</script>

<template>
	<!-- The map element keeps a fixed class: Vue must not rewrite the classes MapLibre adds to it. -->
	<div
		class="h-full w-full"
		:class="pickable ? 'cursor-crosshair' : ''"
		role="region"
		aria-label="Map preview"
	>
		<div ref="el" class="h-full w-full" />
	</div>
</template>
