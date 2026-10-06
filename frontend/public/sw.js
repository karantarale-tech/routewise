// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

/* RouteWise service worker: keeps the app shell and the last route available offline. */
const SHELL = 'rw-shell-v1';
const DATA = 'rw-data-v1';

self.addEventListener('install', (e) => {
	e.waitUntil(caches.open(SHELL).then((c) => c.addAll(['/routewise/tech'])).catch(() => {}));
	self.skipWaiting();
});

self.addEventListener('activate', (e) => {
	e.waitUntil(
		caches.keys().then((keys) => Promise.all(keys.filter((k) => ![SHELL, DATA].includes(k)).map((k) => caches.delete(k)))).then(() => self.clients.claim()),
	);
});

self.addEventListener('fetch', (e) => {
	const req = e.request;
	if (req.method !== 'GET') return;
	const url = new URL(req.url);
	if (url.origin !== location.origin) return;
	// Built files never change under the same name: cache first.
	if (url.pathname.startsWith('/assets/routewise/frontend/')) return e.respondWith(cacheFirst(req));
	// The app pages: network first, fall back to the last copy.
	if (url.pathname.startsWith('/routewise')) return e.respondWith(networkFirst(req, SHELL));
	// Route data for the technician.
	if (url.pathname.includes('routewise.api.tech.get_my_route')) return e.respondWith(networkFirst(req, DATA));
});

async function cacheFirst(req) {
	const hit = await caches.match(req);
	if (hit) return hit;
	const res = await fetch(req);
	if (res.ok) (await caches.open(SHELL)).put(req, res.clone());
	return res;
}

async function networkFirst(req, name) {
	try {
		const res = await fetch(req);
		if (res.ok) (await caches.open(name)).put(req, res.clone());
		return res;
	} catch (err) {
		const hit = await caches.match(req);
		if (hit) return hit;
		throw err;
	}
}
