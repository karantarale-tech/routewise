<script setup>
import { toast } from "frappe-ui";
import { computed, inject, reactive, ref } from "vue";
import Field from "@/components/Field.vue";
import Icon from "@/components/Icon.vue";
import { call } from "@/lib/api";
import { toSec } from "@/lib/time";
import { useSetup } from "@/stores/setup";
import StepFrame from "./StepFrame.vue";

const nav = inject("nav");
const { settings, state, refresh, when } = useSetup();

const MODES = [
	{
		id: "Off",
		title: "No traffic",
		text: "Drives take free-flow time. Plans can be too hopeful at rush hour.",
	},
	{
		id: "Manual",
		title: "I set the slow-downs",
		text: "Type the busy hours and how much slower drives are. No account needed.",
	},
	{
		id: "HERE typical traffic",
		title: "HERE typical traffic",
		text: "HERE gives typical traffic for every hour of the working day. You need a free HERE key.",
	},
	{
		id: "Google typical traffic",
		title: "Google typical traffic",
		text: "Google gives typical traffic for every hour of the working day. It needs a Google key with billing. One update uses about 350 matrix elements.",
	},
];
const hhmm = (t) => {
	const [h, m] = String(t || "0:0").split(":");
	return `${h.padStart(2, "0")}:${(m || "00").padStart(2, "0")}`;
};
const fromState = () =>
	(state.data.traffic?.periods || []).map((p) => ({
		from: hhmm(p.from),
		to: hhmm(p.to),
		factor: p.factor,
		source: p.source,
	}));

const form = reactive({
	mode: settings.value.traffic_mode || "Off",
	step: String(settings.value.traffic_step_min || 60),
	weekdays: (settings.value.traffic_weekdays_only ?? 1) === 1,
	key: "",
});
const rows = ref(fromState());
const busy = ref(false),
	updating = ref(false),
	result = ref(null);
const updatedOn = computed(() => state.data.traffic?.updated_on);
const isHere = computed(() => form.mode === "HERE typical traffic");
const isGoogle = computed(() => form.mode === "Google typical traffic");
const provider = computed(() => (isGoogle.value ? "Google" : "HERE"));
const keySaved = computed(() =>
	isGoogle.value ? settings.value.google_key_set : settings.value.traffic_key_set
);
const keyHint = computed(() =>
	isGoogle.value ? settings.value.google_key_hint : settings.value.traffic_key_hint
);

// One row must end after it starts, and a slow-down is between 1 and 3 times.
const problem = computed(() => {
	if (form.mode !== "Manual") return "";
	for (const r of rows.value) {
		if (!r.from || !r.to || toSec(r.to) <= toSec(r.from))
			return "Each period must end after it starts.";
		if (!(r.factor >= 1 && r.factor <= 3))
			return "A slow-down is between 1 and 3. For example, 1.3 means 30 % longer.";
	}
	return "";
});

const rush = () => {
	rows.value = [
		{ from: "07:00", to: "09:00", factor: 1.3 },
		{ from: "16:00", to: "18:30", factor: 1.4 },
	];
};
const addRow = () => rows.value.push({ from: "12:00", to: "14:00", factor: 1.2 });

const payload = () => ({
	mode: form.mode,
	step: form.step,
	weekdays_only: form.weekdays ? 1 : 0,
	key: form.key,
	periods:
		form.mode === "Manual"
			? rows.value.map((r) => ({
					from: `${r.from}:00`,
					to: `${r.to}:00`,
					factor: Number(r.factor),
			  }))
			: undefined,
});

async function update() {
	updating.value = true;
	result.value = null;
	try {
		await call("routewise.api.traffic.save_traffic", { ...payload(), periods: undefined });
		result.value = await call("routewise.api.traffic.update_traffic", { key: "" });
		form.key = "";
		await refresh();
		if (result.value.ok) rows.value = fromState();
	} catch (e) {
		result.value = { ok: false, message: e.message };
	} finally {
		updating.value = false;
	}
}
async function next() {
	busy.value = true;
	try {
		await call("routewise.api.traffic.save_traffic", payload());
		await refresh();
		nav.next();
	} catch (e) {
		toast.error(e.message);
	} finally {
		busy.value = false;
	}
}

// A strip from 05:00 to 21:00 that shows the slow-down at every time of day
const FROM = 5 * 3600,
	SPAN = 16 * 3600;
const pct = (t) => Math.min(100, Math.max(0, ((toSec(t) - FROM) / SPAN) * 100));
const tone = (f) =>
	f < 1.1
		? "bg-rw-green-soft text-rw-green-ink"
		: f < 1.3
		? "bg-rw-amber-soft text-rw-amber-ink"
		: "bg-rw-red-soft text-rw-red-ink";
const bars = computed(() =>
	rows.value
		.filter((r) => r.from && r.to && toSec(r.to) > toSec(r.from))
		.map((r) => ({ ...r, left: pct(r.from), width: pct(r.to) - pct(r.from) }))
);
const ticks = [5, 8, 11, 14, 17, 20];
const input = "rounded-lg border border-rw-border bg-rw-surface px-2.5 py-1.5 text-sm";
</script>

<template>
	<StepFrame
		title="Traffic"
		intro="Road services give free-flow times. Traffic slows drives at busy times, so a plan is not too hopeful."
		:busy="busy"
		:next-disabled="!!problem"
		@next="next"
	>
		<fieldset class="space-y-2">
			<legend class="sr-only">Traffic</legend>
			<label
				v-for="m in MODES"
				:key="m.id"
				class="flex cursor-pointer gap-3 rounded-xl border p-3 transition"
				:class="
					form.mode === m.id
						? 'border-rw-accent bg-rw-blue-soft'
						: 'border-rw-border hover:bg-rw-surface-2'
				"
			>
				<input
					v-model="form.mode"
					type="radio"
					name="traffic"
					:value="m.id"
					class="mt-1"
				/>
				<span
					><span class="block text-sm font-medium">{{ m.title }}</span
					><span class="block text-xs text-rw-ink-2">{{ m.text }}</span></span
				>
			</label>
		</fieldset>

		<template v-if="isHere || isGoogle">
			<Field
				:label="`${provider} API key`"
				for="prov-key"
				:hint="
					keySaved && !form.key
						? `A key is saved (${keyHint}). Leave this empty to keep it.`
						: isGoogle
						? 'The same Google key as for the road service. The Routes API must be switched on, and billing must be on for the project.'
						: 'Free key from platform.here.com. Matrix Routing must be allowed for it.'
				"
			>
				<input
					id="prov-key"
					v-model="form.key"
					type="password"
					autocomplete="off"
					:placeholder="keySaved ? keyHint : ''"
					:class="input"
					class="w-full"
				/>
			</Field>
			<div class="grid grid-cols-2 items-end gap-3">
				<Field
					label="Time step"
					for="step"
					hint="HERE is asked once per step. Smaller is more exact and uses more of your transactions."
				>
					<select id="step" v-model="form.step" :class="input" class="w-full">
						<option value="30">30 minutes</option>
						<option value="60">60 minutes</option>
						<option value="120">120 minutes</option>
					</select>
				</Field>
				<div class="pb-6">
					<button
						class="rounded-lg bg-rw-surface-3 px-3 py-2 text-sm font-medium hover:bg-rw-surface-3"
						:disabled="updating || (!form.key && !keySaved)"
						@click="update"
					>
						{{ updating ? `Asking ${provider}…` : `Update from ${provider}` }}
					</button>
				</div>
			</div>
			<p v-if="result && !result.ok" class="text-sm text-rw-red-ink">{{ result.message }}</p>
			<p v-else-if="result?.ok" class="flex items-center gap-1.5 text-sm text-rw-green-ink">
				<Icon name="check" /> Got typical traffic for {{ result.periods.length }} periods
				({{ result.requests }} {{ provider }} requests).
			</p>
			<p v-else-if="updatedOn" class="text-xs text-rw-ink-3">
				Last updated {{ when(updatedOn) }}. RouteWise updates it again on the 1st of each
				month.
			</p>
			<p v-else class="text-xs text-rw-ink-3">
				Not updated yet. Press Update from {{ provider }} after you enter the key.
			</p>
		</template>

		<template v-if="form.mode !== 'Off'">
			<label class="flex items-center gap-2 text-sm"
				><input v-model="form.weekdays" type="checkbox" /> Weekdays only
				<span class="text-xs text-rw-ink-3"
					>(weekends are planned at free flow)</span
				></label
			>

			<div>
				<div class="mb-1 flex items-center justify-between text-sm font-medium">
					Slow-down by time of day
					<span v-if="form.mode === 'Manual'" class="flex gap-3 text-xs font-normal">
						<button class="text-rw-accent-text underline" @click="rush">
							Use typical rush hours
						</button>
						<button class="text-rw-accent-text underline" @click="addRow">
							Add a period
						</button>
					</span>
				</div>
				<div
					class="relative h-9 overflow-hidden rounded-lg bg-rw-surface-2"
					role="img"
					:aria-label="
						bars.length
							? `Slow-downs: ${bars
									.map((b) => `${b.from} to ${b.to} times ${b.factor}`)
									.join(', ')}`
							: 'No slow-downs set'
					"
				>
					<div
						v-for="(b, i) in bars"
						:key="i"
						class="absolute inset-y-0 grid place-items-center overflow-hidden text-xs font-semibold"
						:class="tone(b.factor)"
						:style="{ left: b.left + '%', width: b.width + '%' }"
					>
						{{
							b.width > 7 ? `×${Number(b.factor).toFixed(2).replace(/0$/, "")}` : ""
						}}
					</div>
				</div>
				<div class="relative mt-1 h-4 text-[11px] text-rw-ink-3">
					<span
						v-for="t in ticks"
						:key="t"
						class="absolute -translate-x-1/2"
						:style="{ left: ((t * 3600 - FROM) / SPAN) * 100 + '%' }"
						>{{ String(t).padStart(2, "0") }}:00</span
					>
				</div>
				<p class="mt-1 text-xs text-rw-ink-3">
					Times with no slow-down are planned at free flow.
				</p>
			</div>

			<ul v-if="rows.length" class="space-y-2">
				<li v-for="(r, i) in rows" :key="i" class="flex items-center gap-2 text-sm">
					<template v-if="form.mode === 'Manual'">
						<input v-model="r.from" type="time" :class="input" aria-label="From" /> to
						<input v-model="r.to" type="time" :class="input" aria-label="To" />
						<span class="text-rw-ink-3">×</span
						><input
							v-model.number="r.factor"
							type="number"
							step="0.05"
							min="1"
							max="3"
							:class="input"
							class="w-20"
							aria-label="Slow-down"
						/>
						<button
							class="ml-auto text-xs text-rw-ink-3 hover:text-rw-red-ink"
							:aria-label="`Remove the period from ${r.from}`"
							@click="rows.splice(i, 1)"
						>
							Remove
						</button>
					</template>
					<template v-else
						><span class="tabular-nums">{{ r.from }} – {{ r.to }}</span
						><span class="font-medium">×{{ r.factor }}</span
						><span class="ml-auto text-xs text-rw-ink-3">{{
							r.source
						}}</span></template
					>
				</li>
			</ul>
			<p v-if="problem" class="text-sm text-rw-red-ink">{{ problem }}</p>
			<p class="text-xs text-rw-ink-3">
				This is typical traffic, not live traffic. It cannot know about today's accident.
			</p>
		</template>
	</StepFrame>
</template>
