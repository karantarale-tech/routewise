<script setup>
import { DataSet } from "vis-data/standalone";
import { Timeline } from "vis-timeline/standalone";
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import { textOn } from "@/lib/colors";
import { fmtTime, toSec } from "@/lib/time";

const props = defineProps({
	date: String,
	plan: String,
	routes: Array,
	technicians: Array,
	colors: Object,
	jobs: Object,
	openJob: String,
	scrubSec: Number,
	traffic: { type: Array, default: () => [] },
});
const emit = defineEmits(["open-job", "move", "scrub", "focus"]);

const el = ref(null);
let timeline,
	items,
	groups,
	ready = false,
	fittedFor = "";

const day = () => new Date(`${props.date}T00:00:00`);
const at = (sec) => new Date(day().getTime() + sec * 1000);
const secOf = (d) => Math.round((d.getTime() - day().getTime()) / 1000);
const esc = (s) =>
	String(s ?? "").replace(
		/[&<>"]/g,
		(c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])
	);
// vis-timeline strips class and style from HTML strings, so rows and bars are built as real elements.
function node(tag, cls, text) {
	const e = document.createElement(tag);
	if (cls) e.className = cls;
	if (text != null) e.textContent = text;
	return e;
}
function lockIcon() {
	const svg = new DOMParser().parseFromString(
		'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M7 11V7a5 5 0 0 1 10 0v4M5 11h14v10H5z"/></svg>',
		"image/svg+xml"
	).documentElement;
	svg.setAttribute("class", "tl-lock");
	return svg;
}
function rowLabel(color, name, count) {
	const wrap = node("div", "tl-name");
	const dot = node("i");
	dot.style.background = color;
	wrap.append(dot, node("span", "tl-n", name), node("em", "", String(count)));
	return wrap;
}
function jobBar(n, name, locked) {
	const wrap = node("div", "tl-job");
	if (locked) wrap.append(lockIcon());
	wrap.append(node("b", "tl-seq", String(n)), node("span", "tl-txt", name));
	return wrap;
}

onMounted(() => {
	items = new DataSet();
	groups = new DataSet();
	timeline = new Timeline(el.value, items, groups, {
		orientation: { axis: "top" },
		stack: false,
		margin: { item: { horizontal: 0, vertical: 8 }, axis: 4 },
		zoomMin: 20 * 60 * 1000,
		zoomMax: 24 * 3600 * 1000,
		zoomKey: "ctrlKey",
		horizontalScroll: false,
		showMajorLabels: false,
		showCurrentTime: false,
		timeAxis: { scale: "hour", step: 1 },
		groupOrder: "order",
		editable: {
			updateTime: true,
			updateGroup: true,
			add: false,
			remove: false,
			overrideItems: false,
		},
		snap: (d) => new Date(Math.round(d.getTime() / 300000) * 300000), // 5 min
		selectable: true,
		multiselect: false,
		groupHeightMode: "fixed",
		verticalScroll: true,
		height: "100%",
		onMoving: (item, cb) => cb(item.className?.includes("job") ? item : null),
		onMove: (item, cb) => {
			cb(null);
			handleMove(item);
		}, // the plan reload redraws the item
		tooltip: { followMouse: true, overflowMethod: "cap" },
	});
	timeline.on("select", ({ items: ids }) => {
		const id = ids[0];
		if (id?.startsWith("job:")) emit("open-job", id.slice(4));
	});
	timeline.on("timechange", (e) => emit("scrub", secOf(e.time)));
	timeline.on("click", (p) => {
		if (p.what === "group-label" && p.group) emit("focus", p.group);
	});
	ready = true;
	render();
	setTimeout(() => el.value?.querySelector(".vis-left")?.setAttribute("tabindex", "0"), 0); // keyboard access to the lane names
});
onBeforeUnmount(() => timeline?.destroy());
watch(() => [props.routes, props.technicians, props.colors, props.date, props.traffic], render, {
	deep: true,
});
watch(
	() => props.openJob,
	(j) => ready && timeline.setSelection(j ? [`job:${j}`] : [])
);
watch(
	() => props.scrubSec,
	(s) => {
		if (!ready) return;
		if (s == null) {
			try {
				timeline.removeCustomTime("scrub");
			} catch (e) {
				/* not set */
			}
			return;
		}
		try {
			timeline.setCustomTime(at(s), "scrub");
		} catch (e) {
			timeline.addCustomTime(at(s), "scrub");
		}
	}
);

const jobCount = (tech) =>
	(props.routes || []).find((r) => r.technician === tech)?.stops.filter((s) => s.type === "Job")
		.length || 0;

// With more rows than fit, vis-timeline starts at the last row. It has no public call to scroll up.
function showFirstRow() {
	timeline._setScrollTop?.(0);
	timeline._redraw?.();
}

function render() {
	if (!ready) return;
	const techs = [...(props.technicians || [])].sort((a, b) => a.name.localeCompare(b.name));
	groups.clear();
	const rows = techs.map((t, i) => ({
		id: t.name,
		order: i + 1,
		content: rowLabel(
			props.colors[t.name] || "#888",
			t.technician_name || t.name,
			jobCount(t.name)
		),
	}));
	groups.add(rows);
	items.clear();
	items.add(buildItems());
	// Fit and scroll to the top for a new day or plan only: a reload after an edit keeps the zoom and scroll
	const shown = items.get().filter((i) => i.id.startsWith("job:"));
	const key = `${props.date}|${props.plan || ""}`;
	if (!shown.length || fittedFor === key) return;
	fittedFor = key;
	setTimeout(showFirstRow, 250); // after vis-timeline has drawn the rows
	timeline.setWindow(
		new Date(Math.min(...shown.map((i) => +i.start)) - 30 * 60000),
		new Date(Math.max(...shown.map((i) => +i.end)) + 30 * 60000),
		{ animation: false }
	);
}

function buildItems() {
	const out = [];
	for (const r of props.routes || []) {
		const color = props.colors[r.technician] || "#0072B2";
		const shiftEnd = r.shift_end ? toSec(r.shift_end) : 0;
		if (shiftEnd)
			out.push({
				id: `shift:${r.name}`,
				group: r.technician,
				start: at(toSec(r.start_time)),
				end: at(shiftEnd),
				type: "background",
				className: "shift",
				editable: false,
			});
		if (shiftEnd && toSec(r.end_time) > shiftEnd)
			out.push({
				id: `ot:${r.name}`,
				group: r.technician,
				start: at(shiftEnd),
				end: at(toSec(r.end_time)),
				type: "background",
				className: "ot",
				editable: false,
			});
		(props.traffic || []).forEach(([from, to], i) =>
			out.push({
				id: `traffic:${r.name}:${i}`,
				group: r.technician,
				start: at(from),
				end: at(to),
				type: "background",
				className: "traffic",
				editable: false,
			})
		);
		let n = 0,
			prev = null;
		for (const s of r.stops) {
			if (prev && s.type !== "Break") {
				const from = toSec(prev.finish),
					to = toSec(s.arrive);
				if (to > from)
					out.push({
						id: `drive:${r.name}:${s.seq}`,
						group: r.technician,
						start: at(from),
						end: at(to),
						className: "drive",
						editable: false,
						content: node("div", "tl-line"),
						title: `Drive ${s.drive_min} min`,
					});
			}
			if (s.type === "Job") {
				n += 1;
				const j = props.jobs[s.job] || {};
				const name = j.customer_name || s.job;
				const late = s.warnings?.includes("WINDOW");
				out.push({
					id: `job:${s.job}`,
					group: r.technician,
					start: at(toSec(s.start)),
					end: at(toSec(s.finish)),
					className: `job${late ? " late" : ""}${
						["Done", "Could not do"].includes(s.done_status) ? " finished" : ""
					}`,
					style: `background:${color};color:${textOn(color)}`,
					content: jobBar(n, name, s.locked),
					title: `${esc(name)}<br>${esc(s.job)} · ${fmtTime(s.start)} – ${fmtTime(
						s.finish
					)}${late ? "<br>Misses its time window" : ""}${
						s.done_status ? `<br>${esc(s.done_status)}` : ""
					}`,
				});
			} else if (s.type === "Break") {
				out.push({
					id: `brk:${r.name}:${s.seq}`,
					group: r.technician,
					start: at(toSec(s.start)),
					end: at(toSec(s.finish)),
					className: "brk",
					editable: false,
					content: node("div", "tl-brk", "Break"),
					title: `Break ${fmtTime(s.start)} – ${fmtTime(s.finish)}`,
				});
			}
			if (s.type !== "Break") prev = s;
		}
	}
	return out;
}

// Where does a dragged job go? Position = number of that technician's other jobs that start earlier.
function handleMove(item) {
	const job = item.id.slice(4);
	const start = secOf(item.start);
	const route = (props.routes || []).find((r) => r.technician === item.group);
	const before = (route?.stops || []).filter(
		(s) => s.type === "Job" && s.job !== job && toSec(s.start) < start
	).length;
	emit("move", { job, tech: item.group, position: before });
}
</script>

<template>
	<div ref="el" class="h-full w-full" />
</template>
