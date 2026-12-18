// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// Small geometry helpers (no dependency): position along a line, nearest point, bounds.
const R = 6371000;
const rad = (d) => (d * Math.PI) / 180;

export function dist([lng1, lat1], [lng2, lat2]) {
	const dp = rad(lat2 - lat1),
		dl = rad(lng2 - lng1);
	const h =
		Math.sin(dp / 2) ** 2 + Math.cos(rad(lat1)) * Math.cos(rad(lat2)) * Math.sin(dl / 2) ** 2;
	return 2 * R * Math.asin(Math.sqrt(h));
}

// Point at fraction f (0..1) of the line's length.
export function along(line, f) {
	if (line.length < 2) return line[0];
	const lengths = line.slice(1).map((p, i) => dist(line[i], p));
	let target = lengths.reduce((a, b) => a + b, 0) * Math.min(Math.max(f, 0), 1);
	for (let i = 0; i < lengths.length; i++) {
		if (target <= lengths[i] || i === lengths.length - 1) {
			const t = lengths[i] ? target / lengths[i] : 0;
			return [
				line[i][0] + (line[i + 1][0] - line[i][0]) * t,
				line[i][1] + (line[i + 1][1] - line[i][1]) * t,
			];
		}
		target -= lengths[i];
	}
}

// Shortest distance in metres from a point to a line (sampled per segment).
export function distanceToLine(point, line) {
	let best = Infinity;
	for (let i = 0; i < line.length - 1; i++) {
		const [a, b] = [line[i], line[i + 1]];
		for (const t of [0, 0.25, 0.5, 0.75, 1]) {
			best = Math.min(
				best,
				dist(point, [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t])
			);
		}
	}
	return best;
}

export function bounds(points) {
	const lngs = points.map((p) => p[0]),
		lats = points.map((p) => p[1]);
	return [
		[Math.min(...lngs), Math.min(...lats)],
		[Math.max(...lngs), Math.max(...lats)],
	];
}
