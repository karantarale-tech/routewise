<script setup>
import { Button } from "frappe-ui";
import { inject } from "vue";

defineProps({
	title: String,
	intro: String,
	nextLabel: { type: String, default: "Next" },
	nextDisabled: Boolean,
	busy: Boolean,
	hideBack: Boolean,
	hideNext: Boolean,
});
const emit = defineEmits(["next"]);
const nav = inject("nav");
</script>

<template>
	<div class="min-w-0">
		<h2 class="text-2xl font-semibold tracking-tight">{{ title }}</h2>
		<p v-if="intro" class="mt-1 text-sm text-rw-ink-2">{{ intro }}</p>
		<div class="mt-6 space-y-5"><slot /></div>
		<div class="mt-8 flex items-center justify-between border-t border-rw-border pt-4">
			<Button v-if="!hideBack && nav.index.value > 0" variant="ghost" @click="nav.back()"
				>Back</Button
			>
			<span v-else />
			<div class="flex gap-2">
				<slot name="actions" />
				<Button
					v-if="!hideNext"
					variant="solid"
					class="rw-primary"
					:loading="busy"
					:disabled="nextDisabled"
					@click="emit('next')"
					>{{ nextLabel }}</Button
				>
			</div>
		</div>
	</div>
</template>
