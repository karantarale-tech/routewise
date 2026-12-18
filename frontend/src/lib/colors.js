// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// Colour-blind-safe palette, readable on light and dark maps.
export const PALETTE = [
	"#0072B2",
	"#E69F00",
	"#009E73",
	"#D55E00",
	"#CC79A7",
	"#56B4E9",
	"#8E6C8A",
	"#278050",
	"#B8860B",
	"#C0392B",
	"#5D6D7E",
	"#1ABC9C",
];

// Black or white text, whichever reads better on this background colour (WCAG relative luminance)
export function textOn(hex) {
	const [r, g, b] = [1, 3, 5].map((i) => {
		const c = parseInt(hex.slice(i, i + 2), 16) / 255;
		return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
	});
	const L = 0.2126 * r + 0.7152 * g + 0.0722 * b;
	const onBlack = (L + 0.05) / 0.0556; // contrast of #111111 on this colour
	const onWhite = 1.05 / (L + 0.05);
	return onBlack > onWhite ? "#111111" : "#ffffff";
}

export const colorFor = (index, own) => own || PALETTE[index % PALETTE.length];

export const PRIORITY_STYLE = {
	Low: { label: "Low", cls: "text-rw-ink-3" },
	Normal: { label: "Normal", cls: "text-rw-ink-2" },
	High: { label: "High", cls: "text-rw-amber-ink" },
	Urgent: { label: "Urgent", cls: "text-rw-red-ink" },
};

// Plain words for reason codes, shown in the Not planned panel.
export const REASONS = {
	NO_PIN: "No map pin",
	ALREADY_STARTED: "Started with someone not on this plan",
	NO_SKILL: "No technician has the skill",
	NO_VEHICLE: "No matching vehicle",
	NO_ROAD: "No road to this job",
	OUTSIDE_HOURS: "Outside working hours",
	DOES_NOT_FIT: "Does not fit",
	DOES_NOT_FIT_HORIZON: "No room before the due date",
	NOBODY_WORKING: "Nobody works on its days",
	NOT_WORTH_IT: "Fits, but costs extra driving",
	UNASSIGNED: "Removed from the plan",
	NEW: "Not planned yet",
};
