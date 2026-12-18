<script setup>
import { toast } from "frappe-ui";
import { inject, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { call } from "@/lib/api";
import Icon from "@/components/Icon.vue";
import StepFrame from "./StepFrame.vue";

const router = useRouter();
const nav = inject("nav");
const checks = ref([]);
const error = ref("");

onMounted(check);
async function check() {
	error.value = "";
	try {
		checks.value = await call("routewise.api.health.health_check", {}, { get: true });
	} catch (e) {
		error.value = e.message;
	}
}

async function finish() {
	try {
		await call("routewise.api.setup.complete");
		toast.success("Setup complete.");
		router.push("/dispatch");
	} catch (e) {
		toast.error(e.message);
	}
}
const fix = (c) => (c.fix.startsWith("/") ? c.fix : null);
</script>

<template>
	<StepFrame
		title="You are ready"
		intro="A quick check of your setup. Amber items will not stop you, but they affect the plan."
		next-label="Plan your first day"
		@next="finish"
	>
		<p v-if="error" class="mb-3 flex items-center gap-3 text-sm text-rw-red-ink" role="alert">
			The check could not run: {{ error }}
			<button class="text-xs text-rw-accent-text underline" @click="check">Retry</button>
		</p>
		<ul class="divide-y divide-rw-border rounded-xl border border-rw-border">
			<li v-for="c in checks" :key="c.id" class="flex items-start gap-3 px-3 py-2.5">
				<span
					class="mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full text-white"
					:class="c.status === 'ok' ? 'bg-green-700' : 'bg-amber-500'"
					><Icon :name="c.status === 'ok' ? 'check' : 'alert'" :size="12"
				/></span>
				<span class="min-w-0 flex-1"
					><span class="block text-sm font-medium">{{ c.label }}</span
					><span v-if="c.message" class="block text-xs text-rw-ink-2">{{
						c.message
					}}</span></span
				>
				<a
					v-if="c.status !== 'ok' && fix(c)"
					:href="c.fix"
					target="_blank"
					class="text-xs text-rw-accent-text underline"
					>Fix</a
				>
				<button
					v-else-if="c.status !== 'ok'"
					class="text-xs text-rw-accent-text underline"
					@click="nav.go(c.fix.split('/')[1])"
				>
					Fix
				</button>
			</li>
		</ul>
	</StepFrame>
</template>
