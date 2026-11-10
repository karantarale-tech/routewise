// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// A phone photo is several megabytes. Shrink it to a JPEG that uploads on a weak signal.
const MAX_SIDE = 1280;

export async function shrink(file) {
	const image = await createImageBitmap(file);
	const scale = Math.min(1, MAX_SIDE / Math.max(image.width, image.height));
	const canvas = document.createElement('canvas');
	canvas.width = Math.round(image.width * scale);
	canvas.height = Math.round(image.height * scale);
	canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
	return canvas.toDataURL('image/jpeg', 0.72);
}
