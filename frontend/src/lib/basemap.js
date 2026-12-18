// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// The base map: free OpenFreeMap by default, or Google's map tiles when the Settings ask for them.
//
// Google's terms do not allow caching or proxying tiles, so the browser loads them straight from Google and the
// HTTP cache rules are followed. The browser counts the tile requests and reports them, so the server can stop
// Google at the monthly limit. When it stops, every map falls back to OpenFreeMap by itself.
import { reactive } from "vue";
import { call } from "@/lib/api";
import { boot } from "@/lib/boot";

const HOST = "https://tile.googleapis.com/";
const REPORT_AFTER_MS = 20000;
const RENEW_BEFORE_MS = 24 * 3600 * 1000;

export const basemap = reactive({
	config: boot.map,
	version: 0,
	copyright: "",
	notice: boot.map.notice || "",
	exhausted: false,
	session: null,
});

export const usingGoogle = () => !!basemap.config.google && !basemap.exhausted;
const osm = (dark) => (dark ? basemap.config.dark : basemap.config.light);

// ---------- sessions ----------
const DARK_STYLE = [
	{ elementType: "geometry", stylers: [{ color: "#242f3e" }] },
	{ elementType: "labels.text.stroke", stylers: [{ color: "#242f3e" }] },
	{ elementType: "labels.text.fill", stylers: [{ color: "#9aa5b5" }] },
	{
		featureType: "administrative.locality",
		elementType: "labels.text.fill",
		stylers: [{ color: "#d59563" }],
	},
	{ featureType: "poi", elementType: "labels.text.fill", stylers: [{ color: "#d59563" }] },
	{ featureType: "poi.park", elementType: "geometry", stylers: [{ color: "#263c3f" }] },
	{ featureType: "poi.park", elementType: "labels.text.fill", stylers: [{ color: "#6b9a76" }] },
	{ featureType: "road", elementType: "geometry", stylers: [{ color: "#38414e" }] },
	{ featureType: "road", elementType: "geometry.stroke", stylers: [{ color: "#212a37" }] },
	{ featureType: "road", elementType: "labels.text.fill", stylers: [{ color: "#9ca5b3" }] },
	{ featureType: "road.highway", elementType: "geometry", stylers: [{ color: "#746855" }] },
	{
		featureType: "road.highway",
		elementType: "geometry.stroke",
		stylers: [{ color: "#1f2835" }],
	},
	{
		featureType: "road.highway",
		elementType: "labels.text.fill",
		stylers: [{ color: "#f3d19c" }],
	},
	{ featureType: "transit", elementType: "geometry", stylers: [{ color: "#2f3948" }] },
	{ featureType: "water", elementType: "geometry", stylers: [{ color: "#17263c" }] },
	{ featureType: "water", elementType: "labels.text.fill", stylers: [{ color: "#515c6d" }] },
];

// Hybrid and terrain are a base layer plus the road layer
const SESSION_TYPES = {
	roadmap: { mapType: "roadmap" },
	satellite: { mapType: "satellite" },
	hybrid: { mapType: "satellite", layerTypes: ["layerRoadmap"] },
	terrain: { mapType: "terrain", layerTypes: ["layerRoadmap"] },
};

const storeKey = (g, dark) => `rw:gsession:${g.key.slice(-8)}:${g.mapType}:${dark ? 1 : 0}`;
const read = (k) => {
	try {
		return JSON.parse(localStorage.getItem(k));
	} catch (e) {
		return null;
	}
};
const write = (k, v) => {
	try {
		localStorage.setItem(k, JSON.stringify(v));
	} catch (e) {
		/* storage can be blocked: a new session is made next time */
	}
};

async function newSession(g, dark) {
	const body = {
		...(SESSION_TYPES[g.mapType] || SESSION_TYPES.roadmap),
		language: g.language,
		region: g.region,
	};
	if (dark && g.mapType === "roadmap") body.styles = DARK_STYLE;
	const res = await fetch(`${HOST}v1/createSession?key=${encodeURIComponent(g.key)}`, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(body),
	});
	const data = await res.json().catch(() => ({}));
	if (!res.ok) throw new Error(data.error?.message || `Google answered ${res.status}`);
	return { token: data.session, expires: Number(data.expiry) * 1000 };
}

// A session lasts about two weeks, so it is kept and reused until a day before it ends.
async function session(g, dark) {
	const k = storeKey(g, dark);
	const kept = read(k);
	if (kept && kept.expires - Date.now() > RENEW_BEFORE_MS) return kept;
	const fresh = await newSession(g, dark);
	write(k, fresh);
	return fresh;
}

// ---------- the style a map is created with ----------
export async function styleFor(dark) {
	if (!usingGoogle()) return osm(dark);
	const g = basemap.config.google;
	try {
		const s = await session(g, dark);
		basemap.session = { token: s.token, key: g.key };
		return {
			version: 8,
			sources: {
				gmap: {
					type: "raster",
					tiles: [
						`${HOST}v1/2dtiles/{z}/{x}/{y}?session=${s.token}&key=${encodeURIComponent(
							g.key
						)}`,
					],
					tileSize: 256,
					maxzoom: 20,
				},
			},
			layers: [{ id: "gmap", type: "raster", source: "gmap" }],
		};
	} catch (e) {
		giveUp(`The Google map could not load (${e.message}). The free map is shown.`);
		return osm(dark);
	}
}

function giveUp(message) {
	basemap.exhausted = true;
	basemap.notice = message;
	basemap.session = null;
	basemap.version += 1; // every map watches this and switches to the free style
}

// ---------- counting ----------
let pending = 0,
	timer = null;
const count = (n = 1) => {
	pending += n;
	if (!timer) timer = setTimeout(flush, REPORT_AFTER_MS);
};
async function flush() {
	timer = null;
	const n = pending;
	pending = 0;
	if (!n) return;
	try {
		const r = await call("routewise.api.maps.report_tiles", { count: n });
		if (!r.allowed) giveUp("The monthly Google map limit is reached. The free map is shown.");
	} catch (e) {
		pending += n; // try again with the next report
	}
}
document.addEventListener(
	"visibilitychange",
	() => document.visibilityState === "hidden" && flush()
);

export const transformRequest = (url) => {
	if (url.startsWith(`${HOST}v1/2dtiles`)) count();
	return { url };
};

// ---------- settings changed on the setup page ----------
export async function reload() {
	basemap.config = await call("routewise.api.maps.get_map_config", {}, { get: true });
	basemap.notice = basemap.config.notice || "";
	basemap.exhausted = false;
	basemap.version += 1;
}

// One tile and one session: proves the key, the Map Tiles API and the website restriction work from this browser.
export async function testGoogle(g) {
	try {
		const s = await newSession({ ...g, mapType: "roadmap" }, false);
		const res = await fetch(
			`${HOST}v1/2dtiles/0/0/0?session=${s.token}&key=${encodeURIComponent(g.key)}`
		);
		count();
		if (!res.ok) throw new Error(`Google answered ${res.status} for a tile`);
		return { ok: true };
	} catch (e) {
		return {
			ok: false,
			message: `${e.message}. Check that the Map Tiles API is on for this key, and that the key allows this website address.`,
		};
	}
}

// ---------- attribution ----------
// Google asks for its logo (or the words Google Maps) and the data copyright, in full, not covered by anything.
// MapLibre's own attribution is switched off and this control stands in for it, for both kinds of map.
export class BasemapAttribution {
	onAdd(map) {
		this.map = map;
		this.el = document.createElement("div");
		this.el.className = "maplibregl-ctrl rw-attrib";
		this.draw();
		this.onMove = () => {
			clearTimeout(this.t);
			this.t = setTimeout(() => this.refresh(), 900);
		};
		map.on("moveend", this.onMove);
		return this.el;
	}

	onRemove() {
		clearTimeout(this.t);
		this.map.off("moveend", this.onMove);
		this.el.remove();
	}

	draw() {
		this.el.replaceChildren();
		if (!usingGoogle()) {
			const link = (href, text) => {
				const a = document.createElement("a");
				a.href = href;
				a.target = "_blank";
				a.rel = "noopener";
				a.textContent = text;
				return a;
			};
			this.el.append(
				link("https://openfreemap.org", "OpenFreeMap"),
				" © ",
				link("https://www.openmaptiles.org/", "OpenMapTiles"),
				" Data from ",
				link("https://www.openstreetmap.org/copyright", "OpenStreetMap")
			);
			return;
		}
		const logo = basemap.config.google.logo;
		if (logo) {
			const img = document.createElement("img");
			img.src = logo;
			img.alt = "Google Maps";
			img.onerror = () => {
				img.replaceWith(this.text());
			};
			this.el.append(img);
		} else this.el.append(this.text());
		this.el.append(document.createTextNode(basemap.copyright || "Map data © Google"));
	}

	text() {
		const b = document.createElement("strong");
		b.textContent = "Google Maps";
		return b;
	}

	async refresh() {
		const s = basemap.session;
		if (!usingGoogle() || !s) return this.draw();
		const b = this.map.getBounds();
		const q = new URLSearchParams({
			session: s.token,
			key: s.key,
			zoom: String(Math.round(this.map.getZoom())),
			north: b.getNorth().toFixed(4),
			south: b.getSouth().toFixed(4),
			east: b.getEast().toFixed(4),
			west: b.getWest().toFixed(4),
		});
		try {
			const res = await fetch(`${HOST}tile/v1/viewport?${q}`);
			count();
			if (res.ok) basemap.copyright = (await res.json()).copyright || "";
		} catch (e) {
			/* keep the last copyright text */
		}
		this.draw();
	}
}
