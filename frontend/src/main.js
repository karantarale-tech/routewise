// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { FrappeUI, setConfig } from "frappe-ui";
import { createApp } from "vue";
import App from "./App.vue";
import "./index.css";
import { initSocket } from "./lib/socket";
import router from "./router";

const app = createApp(App);
app.use(router);
app.use(FrappeUI, { socketio: false });
app.config.globalProperties.$socket = initSocket();
setConfig("systemTimezone", window.system_timezone || null);
app.mount("#app");

// Offline support for the technician app
if ("serviceWorker" in navigator) {
	forgetOtherUser();
	navigator.serviceWorker.register("/routewise/sw.js", { scope: "/routewise/" }).catch(() => {});
}

// The offline copy of the app page holds the boot data of the user who loaded it. When someone else
// signs in on this device, drop that copy and keep one of this user's page instead.
async function forgetOtherUser() {
	try {
		if (!window.caches || localStorage.getItem("rw_user") === window.user) return;
		await Promise.all(
			(await caches.keys()).filter((k) => k.startsWith("rw-")).map((k) => caches.delete(k))
		);
		localStorage.setItem("rw_user", window.user);
		await fetch("/routewise/tech", {
			headers: { Accept: "text/html" },
			credentials: "same-origin",
		});
	} catch (e) {
		/* offline or storage blocked: nothing to do */
	}
}
