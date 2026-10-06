// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// Minimal Frappe client. Methods are whitelisted functions, called as /api/method/<path>.
export class ApiError extends Error {
	constructor(message, status) {
		super(message);
		this.status = status;
	}
}

export async function call(method, args = {}, { get = false } = {}) {
	const url = `/api/method/${method}`;
	const headers = { Accept: 'application/json', 'X-Frappe-CSRF-Token': window.csrf_token || '' };
	let res;
	try {
		res = get
			? await fetch(`${url}?${query(args)}`, { headers, credentials: 'same-origin' })
			: await fetch(url, {
					method: 'POST',
					headers: { ...headers, 'Content-Type': 'application/json' },
					body: JSON.stringify(args),
					credentials: 'same-origin',
				});
	} catch (err) {
		throw new ApiError('You seem to be offline.', 0);
	}
	const body = await res.json().catch(() => ({}));
	if (!res.ok) throw new ApiError(serverMessage(body) || `Request failed (${res.status})`, res.status);
	return body.message;
}

function query(args) {
	const p = new URLSearchParams();
	for (const [k, v] of Object.entries(args)) {
		if (v === undefined || v === null) continue;
		p.set(k, typeof v === 'object' ? JSON.stringify(v) : v);
	}
	return p.toString();
}

function serverMessage(body) {
	try {
		const msgs = JSON.parse(body._server_messages || '[]');
		if (msgs.length) return stripHtml(JSON.parse(msgs[0]).message);
	} catch (e) {
		/* fall through */
	}
	return body.exception ? String(body.exception).split(':').slice(1).join(':').trim() : '';
}

const stripHtml = (s) => String(s).replace(/<[^>]*>/g, '');
