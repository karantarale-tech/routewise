# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Starter skills and job types by industry, applied by the setup wizard."""

TEMPLATES = {
	"HVAC": {
		"skills": ["Heating", "Cooling", "Ventilation", "Refrigerant handling"],
		"job_types": [
			("AC repair", 90, ["Cooling"]),
			("Furnace service", 75, ["Heating"]),
			("Duct cleaning", 120, ["Ventilation"]),
		],
	},
	"Plumbing": {
		"skills": ["Plumbing", "Drain cleaning", "Water heaters", "Gas fitting"],
		"job_types": [
			("Leak repair", 60, ["Plumbing"]),
			("Drain unblock", 45, ["Drain cleaning"]),
			("Water heater install", 150, ["Water heaters"]),
		],
	},
	"Electrical": {
		"skills": ["Electrical", "Wiring", "Solar", "Lighting"],
		"job_types": [
			("Fault finding", 75, ["Electrical"]),
			("Rewiring", 180, ["Wiring"]),
			("Lighting install", 90, ["Lighting"]),
		],
	},
	"Appliance repair": {
		"skills": ["Washing machines", "Refrigerators", "Ovens", "Dishwashers"],
		"job_types": [
			("Washer repair", 60, ["Washing machines"]),
			("Fridge repair", 75, ["Refrigerators"]),
			("Oven repair", 60, ["Ovens"]),
		],
	},
	"Pest control": {
		"skills": ["Pest control", "Fumigation", "Rodent control"],
		"job_types": [
			("General treatment", 45, ["Pest control"]),
			("Fumigation", 120, ["Fumigation"]),
			("Rodent visit", 40, ["Rodent control"]),
		],
	},
	"Facilities": {
		"skills": ["General maintenance", "Painting", "Carpentry", "Security systems"],
		"job_types": [
			("Maintenance visit", 60, ["General maintenance"]),
			("Repaint", 180, ["Painting"]),
			("Door repair", 60, ["Carpentry"]),
		],
	},
	"Blank": {"skills": [], "job_types": []},
}
