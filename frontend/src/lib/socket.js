// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { io } from 'socket.io-client';

let socket = null;

export function initSocket() {
	const { hostname, port } = window.location;
	// With a port (dev) talk to the socket server directly; behind nginx use the same origin.
	const url = port
		? `${window.location.protocol}//${hostname}:${window.socketio_port || 9000}/${window.site_name}`
		: `${window.location.protocol}//${hostname}/${window.site_name}`;
	socket = io(url, { withCredentials: true, reconnectionAttempts: 8 });
	return socket;
}

export const useSocket = () => socket;
