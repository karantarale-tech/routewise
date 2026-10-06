// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import frappeUIPreset from 'frappe-ui/tailwind';

export default {
	presets: [frappeUIPreset],
	content: [
		'./index.html',
		'./src/**/*.{vue,js,ts}',
		'./node_modules/frappe-ui/src/components/**/*.{vue,js,ts}',
	],
	theme: { extend: {} },
	plugins: [],
};
