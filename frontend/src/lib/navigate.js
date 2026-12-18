// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// Hand off to the phone's own navigation app (voice guidance lives there).
export function navLinks(lat, lng) {
	return [
		{
			label: "Google Maps",
			href: `https://www.google.com/maps/dir/?api=1&destination=${lat},${lng}&travelmode=driving`,
		},
		{ label: "Apple Maps", href: `https://maps.apple.com/?daddr=${lat},${lng}&dirflg=d` },
		{ label: "Waze", href: `https://waze.com/ul?ll=${lat},${lng}&navigate=yes` },
	];
}
