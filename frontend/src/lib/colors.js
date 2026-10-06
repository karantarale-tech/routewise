// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// Colour-blind-safe palette, readable on light and dark maps.
export const PALETTE = [
	'#0072B2', '#E69F00', '#009E73', '#D55E00', '#CC79A7', '#56B4E9',
	'#8E6C8A', '#2E8B57', '#B8860B', '#C0392B', '#5D6D7E', '#1ABC9C',
];

export const colorFor = (index, own) => own || PALETTE[index % PALETTE.length];

export const PRIORITY_STYLE = {
	Low: { label: 'Low', cls: 'text-ink-gray-5' },
	Normal: { label: 'Normal', cls: 'text-ink-gray-7' },
	High: { label: 'High', cls: 'text-ink-amber-3' },
	Urgent: { label: 'Urgent', cls: 'text-ink-red-3' },
};

// Plain words for reason codes, shown in the Not planned panel.
export const REASONS = {
	NO_PIN: 'No map pin',
	NO_SKILL: 'No technician has the skill',
	NO_VEHICLE: 'No matching vehicle',
	NO_ROAD: 'No road to this job',
	OUTSIDE_HOURS: 'Outside working hours',
	DOES_NOT_FIT: 'Does not fit',
	NOT_WORTH_IT: 'Fits, but costs extra driving',
	UNASSIGNED: 'Removed from the plan',
	NEW: 'Not planned yet',
};
