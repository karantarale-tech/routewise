<script setup>
defineProps({ label: String, hint: String, for: String });
</script>

<template>
	<div class="space-y-1">
		<label :for="$props.for" class="block text-sm font-medium text-ink-gray-8">{{ label }}</label>
		<slot />
		<p v-if="hint" class="text-xs text-ink-gray-5">{{ hint }}</p>
	</div>
</template>
