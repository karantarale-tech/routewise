# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Proof of service: photos and a signature from the technician app, kept as private files on the Service Job."""

import base64
import binascii
import re

import frappe
from frappe import _

KINDS = ("photo", "signature")
MAX_BYTES = 3 * 1024 * 1024
MAX_PHOTOS = 8
MAGIC = {b"\xff\xd8\xff": "jpg", b"\x89PNG\r\n\x1a\n": "png"}


def save(job, kind, data, key, signed_by=""):
	"""Attach one image to the job. `key` comes from the app, so a retry after a lost signal adds nothing twice."""
	if kind not in KINDS:
		frappe.throw(_("Unknown kind of proof."))
	if not re.fullmatch(r"[A-Za-z0-9]{6,32}", key or ""):
		frappe.throw(_("The proof has no valid key."))
	content, ext = _image(data)
	file_name = f"{kind}-{job}-{key}.{ext}"
	if _exists(job, file_name):
		return {"ok": True, "repeat": True}
	if kind == "photo" and counts([job]).get(job, {}).get("photos", 0) >= MAX_PHOTOS:
		frappe.throw(_("A job can have {0} photos at most.").format(MAX_PHOTOS))
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": file_name,
			"attached_to_doctype": "Service Job",
			"attached_to_name": job,
			"is_private": 1,
			"content": content,
		}
	).insert(ignore_permissions=True)
	if kind == "signature":
		values = {"signature": file.file_url, "signed_by": (signed_by or "").strip()[:140]}
		frappe.db.set_value("Service Job", job, values, update_modified=False)
	return {"ok": True}


def counts(jobs):
	"""{job: {"photos": n, "signed": bool}} for many jobs in one query."""
	rows = frappe.get_all(
		"File",
		{"attached_to_doctype": "Service Job", "attached_to_name": ["in", jobs or [""]]},
		["attached_to_name", "file_name"],
	)
	out = {}
	for r in rows:
		entry = out.setdefault(r.attached_to_name, {"photos": 0, "signed": False})
		if (r.file_name or "").startswith("photo-"):
			entry["photos"] += 1
		elif (r.file_name or "").startswith("signature-"):
			entry["signed"] = True
	return out


def _exists(job, file_name):
	return frappe.db.exists(
		"File", {"attached_to_doctype": "Service Job", "attached_to_name": job, "file_name": file_name}
	)


def _image(data):
	"""Bytes and extension from a data URL or plain base64. Only JPEG and PNG, checked by their first bytes."""
	if not isinstance(data, str) or len(data) > MAX_BYTES * 4 // 3 + 200:
		frappe.throw(_("The picture is too large."))
	try:
		content = base64.b64decode(data.split(",", 1)[-1], validate=True)
	except (binascii.Error, ValueError):
		frappe.throw(_("The picture could not be read."))
	ext = next((e for magic, e in MAGIC.items() if content.startswith(magic)), None)
	if not ext:
		frappe.throw(_("Only JPEG and PNG pictures are accepted."))
	return content, ext
