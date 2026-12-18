// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import frappeUIPreset from "frappe-ui/tailwind";

export default {
	presets: [frappeUIPreset],
	content: [
		"./index.html",
		"./src/**/*.{vue,js,ts}",
		"./node_modules/frappe-ui/src/components/**/*.{vue,js,ts}",
	],
	theme: {
		extend: {
			colors: {
				rw: {
					page: "var(--rw-page)",
					surface: "var(--rw-surface)",
					"surface-2": "var(--rw-surface-2)",
					"surface-3": "var(--rw-surface-3)",
					border: "var(--rw-border)",
					ink: "var(--rw-ink)",
					"ink-2": "var(--rw-ink-2)",
					"ink-3": "var(--rw-ink-3)",
					accent: "var(--rw-accent)",
					"accent-text": "var(--rw-accent-text)",
					"blue-soft": "var(--rw-blue-soft)",
					"blue-ink": "var(--rw-blue-ink)",
					"green-soft": "var(--rw-green-soft)",
					"green-ink": "var(--rw-green-ink)",
					"amber-soft": "var(--rw-amber-soft)",
					"amber-ink": "var(--rw-amber-ink)",
					"red-soft": "var(--rw-red-soft)",
					"red-ink": "var(--rw-red-ink)",
					inverse: "var(--rw-inverse)",
					"inverse-ink": "var(--rw-inverse-ink)",
					"inverse-link": "var(--rw-inverse-link)",
					"inverse-red": "var(--rw-inverse-red)",
					"inverse-green": "var(--rw-inverse-green)",
				},
			},
			boxShadow: { "rw-pop": "0 6px 24px rgba(0, 0, 0, 0.2)" },
		},
	},
	plugins: [],
};
