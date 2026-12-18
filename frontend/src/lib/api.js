// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// Minimal Frappe client. Methods are whitelisted functions, called as /api/method/<path>.
export class ApiError extends Error {
	constructor(message, status, excType = "") {
		super(message);
		this.status = status;
		this.excType = excType;
		this.auth = false; // true when the session is gone: the request can work again after a new login
	}
}

const SESSION_ERRORS = ["SessionExpired", "CSRFTokenError"];

export async function call(method, args = {}, { get = false } = {}) {
	const url = `/api/method/${method}`;
	const headers = { Accept: "application/json", "X-Frappe-CSRF-Token": window.csrf_token || "" };
	let res;
	try {
		res = get
			? await fetch(`${url}?${query(args)}`, { headers, credentials: "same-origin" })
			: await fetch(url, {
					method: "POST",
					headers: { ...headers, "Content-Type": "application/json" },
					body: JSON.stringify(args),
					credentials: "same-origin",
			  });
	} catch (err) {
		throw new ApiError("You seem to be offline.", 0);
	}
	const body = await res.json().catch(() => ({}));
	if (res.ok) return body.message;
	const error = new ApiError(
		serverMessage(body) || `Request failed (${res.status})`,
		res.status,
		body.exc_type || ""
	);
	if (await sessionGone(error)) {
		error.auth = true;
		error.message = "Your session has ended. Sign in again.";
		toLogin();
	}
	throw error;
}

// A 401, an expired session or a stale CSRF token means: sign in again. A 403 is a real "not permitted"
// unless the session is gone, so ask the server who is logged in.
async function sessionGone(error) {
	if (error.status === 401 || SESSION_ERRORS.includes(error.excType)) return true;
	if (error.status !== 403) return false;
	try {
		const res = await fetch("/api/method/frappe.auth.get_logged_user", {
			headers: { Accept: "application/json" },
			credentials: "same-origin",
		});
		if (!res.ok) return [401, 403].includes(res.status);
		const user = (await res.json().catch(() => ({}))).message;
		return !user || user === "Guest" || (window.user && user !== window.user);
	} catch (err) {
		return false; // offline: nothing is known
	}
}

// Send the user to the login page, then back here. Once in 30 s, so a server that keeps refusing cannot loop.
export function toLogin(path = window.location.pathname + window.location.search) {
	if (window.location.pathname.startsWith("/login")) return;
	const last = Number(sessionStorage.getItem("rw_login_redirect") || 0);
	if (Date.now() - last < 30000) return;
	sessionStorage.setItem("rw_login_redirect", String(Date.now()));
	window.location.href = `/login?redirect-to=${encodeURIComponent(path)}`;
}

function query(args) {
	const p = new URLSearchParams();
	for (const [k, v] of Object.entries(args)) {
		if (v === undefined || v === null) continue;
		p.set(k, typeof v === "object" ? JSON.stringify(v) : v);
	}
	return p.toString();
}

function serverMessage(body) {
	try {
		const msgs = JSON.parse(body._server_messages || "[]");
		if (msgs.length) return stripHtml(JSON.parse(msgs[0]).message);
	} catch (e) {
		/* fall through */
	}
	return body.exception ? String(body.exception).split(":").slice(1).join(":").trim() : "";
}

const stripHtml = (s) => String(s).replace(/<[^>]*>/g, "");
