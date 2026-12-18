// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

export default defineConfig(async () => {
	const { default: frappeui } = await import("frappe-ui/vite");
	return {
		plugins: [
			frappeui({
				frappeProxy: {
					port: 8000,
					source: "^/(app|desk|login|api|assets|files|private|track)",
				},
				jinjaBootData: true,
				lucideIcons: true,
				buildConfig: {
					indexHtmlPath: "../routewise/www/routewise.html",
					emptyOutDir: true,
					sourcemap: false,
				},
			}),
			vue(),
			swVersion(),
		],
		build: {
			chunkSizeWarningLimit: 2000,
			outDir: "../routewise/public/frontend",
			emptyOutDir: true,
			target: "es2020",
			rollupOptions: {
				output: {
					// Many nginx setups have no MIME type for .mjs and serve it as octet-stream.
					// A browser refuses that as a worker, so the map draws no tiles. Ship .js.
					assetFileNames: (asset) =>
						(asset.names?.[0] ?? asset.name ?? "").endsWith(".mjs")
							? "assets/[name]-[hash].js"
							: "assets/[name]-[hash][extname]",
				},
			},
		},
		resolve: {
			alias: {
				"@": path.resolve(__dirname, "src"),
				"tailwind.config.js": path.resolve(__dirname, "tailwind.config.js"),
			},
		},
		server: { allowedHosts: true },
	};
});

// The service worker names its caches after the build, so a new build drops the old cached files.
// The version is a hash of the built file names, which change whenever the content changes.
function swVersion() {
	let version = "";
	return {
		name: "routewise-sw-version",
		apply: "build",
		generateBundle(_, bundle) {
			version = createHash("sha256")
				.update(Object.keys(bundle).sort().join("\n"))
				.digest("hex")
				.slice(0, 12);
		},
		closeBundle() {
			const file = path.resolve(__dirname, "../routewise/public/frontend/sw.js");
			if (!version || !fs.existsSync(file)) return;
			fs.writeFileSync(file, fs.readFileSync(file, "utf8").replace("__RW_BUILD__", version));
		},
	};
}
