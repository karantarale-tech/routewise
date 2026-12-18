<script setup>
// A box to sign in with a finger or a mouse. Always dark ink on white, so the saved picture reads anywhere.
import { onMounted, ref } from "vue";

const emit = defineEmits(["change"]);
const canvas = ref(null);
const empty = ref(true);
let ctx,
	drawing = false;

onMounted(() => {
	const c = canvas.value,
		ratio = window.devicePixelRatio || 1;
	c.width = c.clientWidth * ratio;
	c.height = c.clientHeight * ratio;
	ctx = c.getContext("2d");
	ctx.scale(ratio, ratio);
	ctx.lineWidth = 2.2;
	ctx.lineCap = ctx.lineJoin = "round";
	ctx.strokeStyle = "#14171c";
	wipe();
});

const point = (e) => {
	const r = canvas.value.getBoundingClientRect();
	return [e.clientX - r.left, e.clientY - r.top];
};

function down(e) {
	drawing = true;
	canvas.value.setPointerCapture(e.pointerId);
	ctx.beginPath();
	ctx.moveTo(...point(e));
}
function move(e) {
	if (!drawing) return;
	ctx.lineTo(...point(e));
	ctx.stroke();
	empty.value = false;
}
function up() {
	if (!drawing) return;
	drawing = false;
	emit("change", empty.value ? "" : canvas.value.toDataURL("image/png"));
}
function wipe() {
	ctx.fillStyle = "#fff";
	ctx.fillRect(0, 0, canvas.value.width, canvas.value.height);
	empty.value = true;
	emit("change", "");
}
</script>

<template>
	<div class="relative">
		<canvas
			ref="canvas"
			class="block h-36 w-full touch-none rounded-lg border border-rw-border bg-white"
			role="img"
			aria-label="Signature box"
			@pointerdown.prevent="down"
			@pointermove.prevent="move"
			@pointerup="up"
			@pointercancel="up"
		/>
		<span
			v-if="empty"
			class="pointer-events-none absolute inset-0 grid place-items-center text-sm text-neutral-500"
			>Sign here</span
		>
		<button
			v-else
			type="button"
			class="absolute right-2 top-2 rounded-md bg-white px-2 py-1 text-xs font-medium text-neutral-700 ring-1 ring-neutral-300"
			@click="wipe"
		>
			Clear
		</button>
	</div>
</template>
