<script setup>
import { DataSet } from 'vis-data/standalone';
import { Timeline } from 'vis-timeline/standalone';
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { toSec } from '@/lib/time';

const props = defineProps({
	date: String, routes: Array, technicians: Array, colors: Object, jobs: Object, openJob: String, scrubSec: Number,
});
const emit = defineEmits(['open-job', 'move', 'scrub']);

const el = ref(null);
let timeline, items, groups, ready = false;

const day = () => new Date(`${props.date}T00:00:00`);
const at = (sec) => new Date(day().getTime() + sec * 1000);
const secOf = (d) => Math.round((d.getTime() - day().getTime()) / 1000);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

onMounted(() => {
	items = new DataSet();
	groups = new DataSet();
	timeline = new Timeline(el.value, items, groups, {
		orientation: { axis: 'top' }, stack: false, margin: { item: 4 }, zoomMin: 20 * 60 * 1000, zoomMax: 24 * 3600 * 1000,
		editable: { updateTime: true, updateGroup: true, add: false, remove: false, overrideItems: false },
		snap: (d) => new Date(Math.round(d.getTime() / 300000) * 300000), // 5 min
		selectable: true, multiselect: false, groupHeightMode: 'fixed', verticalScroll: true, maxHeight: '100%',
		onMoving: (item, cb) => cb(item.className?.includes('job') ? item : null),
		onMove: (item, cb) => { cb(null); handleMove(item); }, // the plan reload redraws the item
		tooltip: { followMouse: true, overflowMethod: 'cap' },
	});
	timeline.on('select', ({ items: ids }) => { const id = ids[0]; if (id?.startsWith('job:')) emit('open-job', id.slice(4)); });
	timeline.on('timechange', (e) => emit('scrub', secOf(e.time)));
	ready = true;
	render();
});
onBeforeUnmount(() => timeline?.destroy());
watch(() => [props.routes, props.technicians, props.colors, props.date], render, { deep: true });
watch(() => props.openJob, (j) => ready && timeline.setSelection(j ? [`job:${j}`] : []));
watch(() => props.scrubSec, (s) => {
	if (!ready) return;
	if (s == null) { try { timeline.removeCustomTime('scrub'); } catch (e) { /* not set */ } return; }
	try { timeline.setCustomTime(at(s), 'scrub'); } catch (e) { timeline.addCustomTime(at(s), 'scrub'); }
});

function render() {
	if (!ready) return;
	const techs = [...(props.technicians || [])].sort((a, b) => a.name.localeCompare(b.name));
	groups.clear();
	groups.add(techs.map((t) => ({ id: t.name, content: `<span style="display:inline-block;width:9px;height:9px;border-radius:9px;background:${props.colors[t.name] || '#888'};margin-right:6px"></span>${esc(t.technician_name || t.name)}` })));
	items.clear();
	items.add(buildItems());
	const all = items.get();
	if (all.length) timeline.setWindow(new Date(Math.min(...all.map((i) => +i.start)) - 30 * 60000), new Date(Math.max(...all.map((i) => +i.end)) + 30 * 60000), { animation: false });
}

function buildItems() {
	const out = [];
	for (const r of props.routes || []) {
		const color = props.colors[r.technician] || '#0072B2';
		let n = 0, prev = null;
		for (const s of r.stops) {
			if (prev && s.type !== 'Break') {
				const from = toSec(prev.finish), to = toSec(s.arrive);
				if (to > from) out.push({ id: `drive:${r.name}:${s.seq}`, group: r.technician, start: at(from), end: at(to), className: 'drive', editable: false, content: '', title: `Drive ${s.drive_min} min` });
			}
			if (s.type === 'Job') {
				n += 1;
				const j = props.jobs[s.job] || {};
				const late = s.warnings?.includes('WINDOW');
				out.push({
					id: `job:${s.job}`, group: r.technician, start: at(toSec(s.start)), end: at(toSec(s.finish)),
					className: `job${late ? ' late' : ''}`, style: `background:${color};color:#fff;border-color:${color}`,
					content: `${s.locked ? '🔒 ' : ''}${n}. ${esc(j.customer_name || s.job)}`,
					title: `${esc(s.job)} · ${esc(j.customer_name || '')}<br>${s.arrive.slice(0, 5)}–${s.finish.slice(0, 5)}`,
				});
			} else if (s.type === 'Break') {
				out.push({ id: `brk:${r.name}:${s.seq}`, group: r.technician, start: at(toSec(s.start)), end: at(toSec(s.finish)), className: 'brk', editable: false, content: '☕', title: 'Break' });
			}
			if (s.type !== 'Break') prev = s;
		}
		if (r.shift_end) out.push({ id: `shift:${r.name}`, group: r.technician, start: at(toSec(r.shift_end)), end: at(toSec(r.shift_end) + 60), type: 'background', className: 'bg-red-400/30', editable: false });
	}
	return out;
}

// Where does a dragged job go? Position = number of that technician's other jobs that start earlier.
function handleMove(item) {
	const job = item.id.slice(4);
	const start = secOf(item.start);
	const route = (props.routes || []).find((r) => r.technician === item.group);
	const before = (route?.stops || []).filter((s) => s.type === 'Job' && s.job !== job && toSec(s.start) < start).length;
	emit('move', { job, tech: item.group, position: before });
}
</script>

<template>
	<div ref="el" class="h-full w-full" />
</template>
