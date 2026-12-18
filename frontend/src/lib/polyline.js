// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// Encoded polyline (precision 6) -> [[lng, lat], ...] for MapLibre.
export function decode(text, precision = 6) {
	const factor = 10 ** precision;
	const out = [];
	let i = 0,
		lat = 0,
		lng = 0;
	while (i < text.length) {
		for (const axis of [0, 1]) {
			let result = 0,
				shift = 0,
				byte;
			do {
				byte = text.charCodeAt(i++) - 63;
				result |= (byte & 0x1f) << shift;
				shift += 5;
			} while (byte >= 0x20);
			const delta = result & 1 ? ~(result >> 1) : result >> 1;
			if (axis === 0) lat += delta;
			else lng += delta;
		}
		out.push([lng / factor, lat / factor]);
	}
	return out;
}
