// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { boot } from "./boot";

// "08:05:00" -> seconds. Accepts "H:MM:SS" and "HH:MM".
export function toSec(t) {
	if (!t) return 0;
	const [h = 0, m = 0, s = 0] = String(t).split(":").map(Number);
	return h * 3600 + m * 60 + Math.floor(s);
}

export function fmtTime(t) {
	const sec = typeof t === "number" ? t : toSec(t);
	const h = Math.floor(sec / 3600) % 24;
	const m = Math.floor((sec % 3600) / 60);
	if (boot.time24) return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
	return `${h % 12 || 12}:${String(m).padStart(2, "0")} ${h < 12 ? "AM" : "PM"}`;
}

export function fmtDuration(min) {
	min = Math.round(min || 0);
	if (min < 60) return `${min} min`;
	return `${Math.floor(min / 60)} h ${String(min % 60).padStart(2, "0")}`;
}

export function fmtDist(km) {
	return boot.units === "mi"
		? `${(km * 0.621371).toFixed(1)} mi`
		: `${Number(km || 0).toFixed(1)} km`;
}

export const isoDay = (d) => {
	const z = new Date(d.getTime() - d.getTimezoneOffset() * 60000);
	return z.toISOString().slice(0, 10);
};

export function addDays(iso, n) {
	const d = new Date(`${iso}T12:00:00`);
	d.setDate(d.getDate() + n);
	return isoDay(d);
}

// The Monday of the week that holds this day
export function mondayOf(iso) {
	const d = new Date(`${iso}T12:00:00`);
	return addDays(iso, -((d.getDay() + 6) % 7));
}

export function fmtDay(iso, opts = { weekday: "short", day: "numeric", month: "short" }) {
	return new Date(`${iso}T12:00:00`).toLocaleDateString(undefined, opts);
}
