<script setup>
// A Sortable list shared by a technician's stops and the Not planned groups.
// The DOM is put back after every drop: Vue redraws from the reloaded plan, so they never disagree.
import Sortable from "sortablejs";
import { onBeforeUnmount, onMounted, ref } from "vue";

const props = defineProps({
	tech: String,
	pull: { default: true },
	put: { default: true },
	sort: { default: true },
	disabled: Boolean,
});
const emit = defineEmits(["drop"]);
const el = ref(null);
let sortable;

onMounted(() => {
	sortable = Sortable.create(el.value, {
		group: { name: "jobs", pull: props.pull, put: props.put },
		sort: props.sort,
		animation: 150,
		delay: 120,
		delayOnTouchOnly: true,
		draggable: "[data-job]",
		handle: "[data-handle]",
		ghostClass: "opacity-40",
		chosenClass: "ring-2",
		disabled: props.disabled,
		onEnd(evt) {
			const job = evt.item.dataset.job;
			const toTech = evt.to.dataset.tech || "";
			const toNotPlanned = evt.to.dataset.np === "1";
			const cloned = evt.pullMode === "clone";
			if (cloned) evt.item.remove();
			else evt.from.insertBefore(evt.item, evt.from.children[evt.oldIndex] || null);
			if (evt.from === evt.to && evt.oldIndex === evt.newIndex) return;
			emit("drop", { job, tech: toNotPlanned ? null : toTech, position: evt.newIndex });
		},
	});
});
onBeforeUnmount(() => sortable?.destroy());
</script>

<template>
	<div ref="el" :data-tech="tech || ''" :data-np="tech ? '0' : '1'" class="min-h-[8px]">
		<slot />
	</div>
</template>
