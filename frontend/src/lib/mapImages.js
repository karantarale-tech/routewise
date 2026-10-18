// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// Marker images drawn on a canvas, so stop numbers need no map fonts.
const SIZE = 44; // drawn at 2x, shown at 22 px

function canvas(draw) {
	const c = document.createElement('canvas');
	c.width = c.height = SIZE;
	draw(c.getContext('2d'));
	return c.getContext('2d').getImageData(0, 0, SIZE, SIZE);
}

function textColor(hex) {
	const [r, g, b] = [1, 3, 5].map((i) => {
		const c = parseInt(hex.slice(i, i + 2), 16) / 255;
		return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
	});
	return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.3 ? '#111' : '#fff';
}

function disc(ctx, fill, ring = '#fff', lineWidth = 3) {
	ctx.beginPath();
	ctx.arc(SIZE / 2, SIZE / 2, SIZE / 2 - 3, 0, Math.PI * 2);
	ctx.fillStyle = fill;
	ctx.fill();
	ctx.lineWidth = lineWidth;
	ctx.strokeStyle = ring;
	ctx.stroke();
}

function label(ctx, text, color = '#fff', px = 20) {
	ctx.fillStyle = color;
	ctx.font = `700 ${px}px Inter, system-ui, sans-serif`;
	ctx.textAlign = 'center';
	ctx.textBaseline = 'middle';
	ctx.fillText(text, SIZE / 2, SIZE / 2 + 1);
}

export const stopImage = (color, n, locked) =>
	canvas((ctx) => {
		disc(ctx, color, locked ? '#111' : '#fff', locked ? 4 : 3);
		label(ctx, String(n), textColor(color), n > 9 ? 17 : 20);
	});

export const plannedLessImage = () =>
	canvas((ctx) => {
		disc(ctx, '#8a8f98', '#d63a2f', 4);
		label(ctx, '!', '#fff', 22);
	});

export const depotImage = () =>
	canvas((ctx) => {
		ctx.fillStyle = '#1f2933';
		ctx.strokeStyle = '#fff';
		ctx.lineWidth = 3;
		ctx.beginPath();
		ctx.roundRect(5, 5, SIZE - 10, SIZE - 10, 8);
		ctx.fill();
		ctx.stroke();
		label(ctx, 'D', '#fff', 20);
	});

export const homeImage = (color = '#1f2933') =>
	canvas((ctx) => {
		ctx.fillStyle = color;
		ctx.strokeStyle = '#fff';
		ctx.lineWidth = 3;
		ctx.beginPath();
		ctx.moveTo(SIZE / 2, 5);
		ctx.lineTo(SIZE - 5, 22);
		ctx.lineTo(SIZE - 9, 22);
		ctx.lineTo(SIZE - 9, SIZE - 6);
		ctx.lineTo(9, SIZE - 6);
		ctx.lineTo(9, 22);
		ctx.lineTo(5, 22);
		ctx.closePath();
		ctx.fill();
		ctx.stroke();
	});

export const arrowImage = () =>
	canvas((ctx) => {
		ctx.fillStyle = '#fff';
		ctx.strokeStyle = 'rgba(0,0,0,.45)';
		ctx.lineWidth = 2;
		ctx.beginPath();
		ctx.moveTo(14, 12);
		ctx.lineTo(30, 22);
		ctx.lineTo(14, 32);
		ctx.lineTo(19, 22);
		ctx.closePath();
		ctx.stroke();
		ctx.fill();
	});

export const imageOptions = { pixelRatio: 2 };
