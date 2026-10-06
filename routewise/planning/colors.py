# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Technician colours: colour-blind-safe, readable on light and dark maps."""

PALETTE = [
	"#0072B2",
	"#E69F00",
	"#009E73",
	"#D55E00",
	"#CC79A7",
	"#56B4E9",
	"#8E6C8A",
	"#2E8B57",
	"#B8860B",
	"#C0392B",
	"#5D6D7E",
	"#1ABC9C",
]


def color_for(index, own=None):
	return own or PALETTE[index % len(PALETTE)]
