// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// MapLibre 6 is ESM only, and a bundler needs the URL of its worker file once.
import * as maplibregl from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";

maplibregl.setWorkerUrl(workerUrl);

export default maplibregl;
