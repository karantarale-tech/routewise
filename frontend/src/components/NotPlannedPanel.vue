<script setup>
import { computed } from "vue";
import { PRIORITY_STYLE, REASONS } from "@/lib/colors";
import DragList from "./DragList.vue";
import Icon from "./Icon.vue";

const props = defineProps({ items: Array, jobs: Object, colors: Object, readonly: Boolean });
const emit = defineEmits(["open-job", "put", "drop", "fix"]);

const groups = computed(() => {
	const g = {};
	for (const n of props.items || []) (g[n.reason || "DOES_NOT_FIT"] ||= []).push(n);
	return Object.entries(g).sort((a, b) => b[1].length - a[1].length);
});
</script>

<template>
	<div class="flex h-full flex-col">
		<div class="flex items-center justify-between px-3 py-2">
			<h2 class="text-sm font-semibold">
				Not planned
				<span class="ml-1 rounded-full bg-rw-surface-3 px-2 py-0.5 text-xs">{{
					items.length
				}}</span>
			</h2>
		</div>
		<div
			v-if="!items.length"
			class="mx-3 mt-2 rounded-xl border border-dashed border-rw-border p-4 text-center text-sm text-rw-ink-3"
		>
			<Icon name="check" :size="20" class="mx-auto mb-1 text-rw-green-ink" />
			Every job has a place.
		</div>
		<div class="min-h-0 flex-1 space-y-3 overflow-y-auto px-2 pb-3">
			<section v-for="[reason, rows] in groups" :key="reason">
				<h3 class="px-1 pb-1 text-xs font-semibold uppercase tracking-wide text-rw-ink-3">
					{{ REASONS[reason] || reason }} · {{ rows.length }}
				</h3>
				<DragList
					:pull="'clone'"
					:put="false"
					:sort="false"
					:disabled="readonly"
					class="space-y-1.5"
					@drop="emit('drop', $event)"
				>
					<article
						v-for="n in rows"
						:key="n.job"
						:data-job="n.job"
						class="rounded-lg border border-rw-border bg-rw-surface p-2 text-xs"
					>
						<div class="flex items-center gap-2">
							<span
								data-handle
								class="cursor-grab text-rw-ink-3"
								title="Drag onto a technician"
								><Icon name="list" :size="14"
							/></span>
							<button
								class="min-w-0 flex-1 truncate text-left font-medium"
								@click="emit('open-job', n.job)"
							>
								{{ jobs[n.job]?.customer_name || n.job }}
							</button>
							<span
								:class="PRIORITY_STYLE[jobs[n.job]?.priority]?.cls"
								class="text-xs font-semibold"
								>{{ jobs[n.job]?.priority }}</span
							>
						</div>
						<p class="mt-1 text-rw-ink-2">{{ n.detail }}</p>
						<div class="mt-1.5 flex gap-1.5">
							<button
								v-if="n.hint_technician && !readonly"
								class="rounded-md bg-rw-accent px-2 py-1 font-medium text-white hover:opacity-90"
								@click="emit('put', n)"
							>
								Put it there · {{ n.hint_technician }} (+{{ n.hint_extra_min }}
								min)
							</button>
							<button
								v-if="n.reason === 'NO_PIN'"
								class="rounded-md border border-rw-border px-2 py-1 hover:bg-rw-surface-2"
								@click="emit('fix', n)"
							>
								Fix address
							</button>
						</div>
					</article>
				</DragList>
			</section>
		</div>
	</div>
</template>
