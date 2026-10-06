// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { FrappeUI, setConfig } from 'frappe-ui';
import { createApp } from 'vue';
import App from './App.vue';
import './index.css';
import { initSocket } from './lib/socket';
import router from './router';

const app = createApp(App);
app.use(router);
app.use(FrappeUI, { socketio: false });
app.config.globalProperties.$socket = initSocket();
setConfig('systemTimezone', window.system_timezone || null);
app.mount('#app');

// Offline support for the technician app
if ('serviceWorker' in navigator) {
	navigator.serviceWorker.register('/routewise/sw.js', { scope: '/routewise/' }).catch(() => {});
}
