// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { io } from "socket.io-client";
import { reactive } from "vue";

let socket = null;
// connected: false while realtime is down. Screens show that live updates are paused.
export const socketState = reactive({ connected: true });

export function initSocket() {
	const { hostname, port, protocol, origin } = window.location;
	// The development server serves the socket on its own port. Behind nginx it is on the same origin.
	// The server says which case this is (dev_server); an older server does not, so a port means development.
	const direct = window.dev_server ?? !!port;
	const url = direct
		? `${protocol}//${hostname}:${window.socketio_port || 9000}/${window.site_name}`
		: `${origin}/${window.site_name}`;
	// No limit on reconnection attempts: after a long outage realtime must come back by itself.
	socket = io(url, { withCredentials: true });
	socket.on("connect", () => (socketState.connected = true));
	socket.on("disconnect", () => (socketState.connected = false));
	socket.on("connect_error", () => (socketState.connected = false));
	return socket;
}

export const useSocket = () => socket;
