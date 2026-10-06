# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Encoded polyline (precision 6) used for route shapes."""


def encode(points, precision=6):
	"""points: [(lat, lng)] -> string."""
	factor, last, out = 10**precision, (0, 0), []
	for lat, lng in points:
		cur = (round(lat * factor), round(lng * factor))
		for delta in (cur[0] - last[0], cur[1] - last[1]):
			out.append(_encode_value(delta))
		last = cur
	return "".join(out)


def decode(text, precision=6):
	"""string -> [(lat, lng)]."""
	factor, i, lat, lng, out = 10**precision, 0, 0, 0, []
	while i < len(text):
		dlat, i = _decode_value(text, i)
		dlng, i = _decode_value(text, i)
		lat, lng = lat + dlat, lng + dlng
		out.append((lat / factor, lng / factor))
	return out


def _encode_value(value):
	value = ~(value << 1) if value < 0 else value << 1
	chars = []
	while value >= 0x20:
		chars.append(chr((0x20 | (value & 0x1F)) + 63))
		value >>= 5
	chars.append(chr(value + 63))
	return "".join(chars)


def _decode_value(text, i):
	result = shift = 0
	while True:
		byte = ord(text[i]) - 63
		i += 1
		result |= (byte & 0x1F) << shift
		shift += 5
		if byte < 0x20:
			break
	return (~(result >> 1) if result & 1 else result >> 1), i
