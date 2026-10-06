// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// Values the server puts on `window` (see routewise/www/routewise.py).
export const boot = {
	user: window.user,
	fullname: window.user_fullname,
	roles: window.roles || [],
	isStaff: !!window.is_staff,
	isManager: !!window.is_manager,
	isTechnician: !!window.is_technician,
	setupComplete: !!window.setup_complete,
	defaultDepot: window.default_depot,
	map: window.map || {
		light: 'https://tiles.openfreemap.org/styles/positron',
		dark: 'https://tiles.openfreemap.org/styles/dark',
	},
	units: window.units || 'km',
	time24: (window.time_format || '24 h') === '24 h',
};
