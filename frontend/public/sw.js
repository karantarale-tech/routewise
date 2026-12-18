// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

/* RouteWise service worker: keeps the app shell available offline.
   API answers are never cached here: the app keeps the route per user in IndexedDB, and a failed request
   must reach the app so it can show that it is offline. The page itself holds the user's boot data, so the
   app deletes these caches when another user signs in, and on sign-out. */
const VERSION = "__RW_BUILD__"; // replaced at build time (vite.config.js), so each build gets fresh caches
const SHELL = `rw-shell-${VERSION}`;

self.addEventListener("install", (e) => {
	e.waitUntil(
		caches
			.open(SHELL)
			.then((c) => c.addAll(["/routewise/tech"]))
			.catch(() => {})
	);
	self.skipWaiting();
});

self.addEventListener("activate", (e) => {
	e.waitUntil(
		caches
			.keys()
			.then((keys) =>
				Promise.all(keys.filter((k) => k !== SHELL).map((k) => caches.delete(k)))
			)
			.then(() => self.clients.claim())
	);
});

self.addEventListener("fetch", (e) => {
	const req = e.request;
	if (req.method !== "GET") return;
	const url = new URL(req.url);
	if (url.origin !== location.origin) return;
	// Built files with a hash in the name never change: cache first.
	if (url.pathname.startsWith("/assets/routewise/frontend/assets/"))
		return e.respondWith(cacheFirst(req));
	// Other files (manifest, icon) and the app pages: network first, fall back to the last copy.
	if (url.pathname.startsWith("/assets/routewise/frontend/"))
		return e.respondWith(networkFirst(req));
	if (url.pathname.startsWith("/routewise") && isPage(req))
		return e.respondWith(networkFirst(req));
});

async function cacheFirst(req) {
	const hit = await caches.match(req);
	if (hit) return hit;
	const res = await fetch(req);
	if (res.ok) (await caches.open(SHELL)).put(req, res.clone());
	return res;
}

async function networkFirst(req) {
	try {
		const res = await fetch(req);
		// A redirect (to the login page) is not the app page: do not keep it under the app's address
		if (res.ok && !res.redirected) (await caches.open(SHELL)).put(req, res.clone());
		return res;
	} catch (err) {
		// Every app address serves the same page: a stop opened offline uses the copy of the start page
		const hit =
			(await caches.match(req)) || (isPage(req) && (await caches.match("/routewise/tech")));
		if (hit) return hit;
		throw err;
	}
}

const isPage = (req) =>
	req.mode === "navigate" || (req.headers.get("Accept") || "").includes("text/html");
