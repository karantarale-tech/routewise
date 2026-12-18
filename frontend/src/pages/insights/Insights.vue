<script setup>
// Planned against actual for a range of days. Numbers come from published routes only.
import { computed, onMounted, reactive, ref } from "vue";
import { call } from "@/lib/api";
import { boot } from "@/lib/boot";
import { addDays, fmtDay, fmtDist, fmtDuration, isoDay } from "@/lib/time";

const RANGES = [
	{ days: 7, label: "7 days" },
	{ days: 30, label: "30 days" },
	{ days: 90, label: "90 days" },
];
const state = reactive({ days: 30, depot: "", depots: [], data: null, loading: true, error: "" });
const hover = ref(null);

onMounted(async () => {
	state.depots = await call("routewise.api.board.depots", {}, { get: true }).catch(() => []);
	load();
});

async function load() {
	state.loading = true;
	state.error = "";
	const end = isoDay(new Date());
	try {
		state.data = await call(
			"routewise.api.insights.summary",
			{ start: addDays(end, 1 - state.days), end, depot: state.depot || undefined },
			{ get: true }
		);
	} catch (e) {
		state.error = e.message;
	} finally {
		state.loading = false;
	}
}

const totals = computed(() => state.data?.totals);
const pct = (v) => (v == null ? "–" : `${v}%`);
const tiles = computed(() => {
	const t = totals.value;
	if (!t) return [];
	return [
		{
			label: "Jobs done",
			value: `${t.done}`,
			note: `of ${t.jobs} published · ${pct(t.completion_pct)}`,
		},
		{
			label: "On time",
			value: pct(t.on_time_pct),
			note: t.timed
				? `${t.timed} arrival${t.timed === 1 ? "" : "s"} recorded`
				: "No arrivals recorded yet",
		},
		{
			label: "Could not do",
			value: `${t.failed}`,
			note: t.jobs ? `${Math.round((100 * t.failed) / t.jobs)}% of jobs` : "",
		},
		{
			label: "Driving per job",
			value: fmtDuration(t.drive_min_per_job),
			note: `${fmtDist(t.drive_km)} in total`,
		},
		{ label: "Jobs per route", value: `${t.jobs_per_route}`, note: `${t.routes} routes` },
		{ label: "Overtime", value: fmtDuration(t.overtime_min), note: "planned" },
	];
});
// Every day of the range, also the days without a route, so the chart reads as a calendar.
const days = computed(() => {
	if (!state.data) return [];
	const known = Object.fromEntries(state.data.days.map((d) => [d.date, d]));
	const out = [];
	for (let day = state.data.start; day <= state.data.end; day = addDays(day, 1))
		out.push(known[day] || { date: day, jobs: 0, done: 0, failed: 0 });
	return out;
});
const peak = computed(() => Math.max(1, ...days.value.map((d) => d.jobs)));
const technicians = computed(() =>
	[...(state.data?.technicians || [])].sort((a, b) => b.jobs - a.jobs)
);
const empty = computed(() => !state.loading && !state.error && !totals.value?.jobs);
</script>

<template>
	<div class="h-full overflow-y-auto">
		<div class="mx-auto flex max-w-5xl flex-col gap-8 px-4 py-6">
			<header class="flex flex-wrap items-center gap-3">
				<h1 class="mr-auto text-xl font-semibold tracking-tight">Insights</h1>
				<select
					v-if="state.depots.length > 1"
					v-model="state.depot"
					class="h-9 rounded-md border px-2 text-sm"
					aria-label="Depot"
					@change="load"
				>
					<option value="">All depots</option>
					<option v-for="d in state.depots" :key="d.name" :value="d.name">
						{{ d.name }}
					</option>
				</select>
				<div class="flex rounded-md bg-rw-surface-2 p-0.5" role="group" aria-label="Range">
					<button
						v-for="r in RANGES"
						:key="r.days"
						class="rounded px-3 py-1.5 text-sm"
						:class="
							state.days === r.days
								? 'bg-rw-surface font-medium text-rw-ink shadow-sm'
								: 'text-rw-ink-2'
						"
						:aria-pressed="state.days === r.days"
						@click="
							state.days = r.days;
							load();
						"
					>
						{{ r.label }}
					</button>
				</div>
			</header>

			<p
				v-if="state.error"
				class="rounded-lg bg-rw-red-soft px-4 py-3 text-sm text-rw-red-ink"
				role="alert"
			>
				{{ state.error }}
			</p>
			<div v-else-if="empty" class="py-16 text-center">
				<h2 class="text-base font-semibold">Nothing published in this range</h2>
				<p class="mx-auto mt-1 max-w-sm text-sm text-rw-ink-2">
					Insights count the routes you publish and what technicians record in the app.
				</p>
				<router-link
					to="/dispatch"
					class="mt-4 inline-block rounded-md bg-rw-accent px-4 py-2 text-sm font-medium text-white"
					>Open Dispatch</router-link
				>
			</div>

			<template v-else-if="totals">
				<dl
					class="grid grid-cols-2 gap-x-6 gap-y-6 sm:grid-cols-3 lg:grid-cols-6"
					:class="state.loading ? 'opacity-60' : ''"
				>
					<div v-for="t in tiles" :key="t.label">
						<dt class="text-xs font-medium text-rw-ink-3">{{ t.label }}</dt>
						<dd class="mt-1 text-2xl font-semibold tabular-nums tracking-tight">
							{{ t.value }}
						</dd>
						<dd class="mt-0.5 text-xs text-rw-ink-3">{{ t.note }}</dd>
					</div>
				</dl>

				<section aria-labelledby="by-day">
					<div class="flex items-baseline gap-4">
						<h2 id="by-day" class="text-sm font-semibold">Jobs per day</h2>
						<span class="flex items-center gap-1.5 text-xs text-rw-ink-3"
							><i
								class="inline-block h-2.5 w-2.5 rounded-sm bg-rw-accent"
							/>Done</span
						>
						<span class="flex items-center gap-1.5 text-xs text-rw-ink-3"
							><i
								class="inline-block h-2.5 w-2.5 rounded-sm bg-rw-surface-3"
							/>Published</span
						>
						<span
							v-if="hover"
							class="ml-auto text-xs tabular-nums text-rw-ink-2"
							aria-live="polite"
							>{{ fmtDay(hover.date) }} · {{ hover.done }} of
							{{ hover.jobs }} done<template v-if="hover.failed">
								· {{ hover.failed }} could not do</template
							></span
						>
					</div>
					<div
						class="mt-3 flex h-32 items-end gap-0.5 border-b border-rw-border"
						@mouseleave="hover = null"
					>
						<button
							v-for="d in days"
							:key="d.date"
							class="relative h-full min-w-0 flex-1 focus-visible:outline-offset-0"
							:aria-label="`${fmtDay(d.date)}: ${d.done} of ${d.jobs} jobs done`"
							@mouseenter="hover = d"
							@focus="hover = d"
							@blur="hover = null"
						>
							<span
								class="absolute inset-x-0 bottom-0 mx-auto max-w-6 rounded-t bg-rw-surface-3"
								:style="{ height: `${(100 * d.jobs) / peak}%` }"
							/>
							<span
								class="absolute inset-x-0 bottom-0 mx-auto max-w-6 rounded-t bg-rw-accent"
								:style="{ height: `${(100 * d.done) / peak}%` }"
							/>
						</button>
					</div>
					<div class="mt-1 flex justify-between text-xs text-rw-ink-3">
						<span>{{ days.length ? fmtDay(days[0].date) : "" }}</span
						><span>{{
							days.length > 1 ? fmtDay(days[days.length - 1].date) : ""
						}}</span>
					</div>
				</section>

				<section aria-labelledby="by-tech">
					<h2 id="by-tech" class="text-sm font-semibold">Technicians</h2>
					<div class="mt-2 overflow-x-auto">
						<table class="w-full min-w-[36rem] text-sm">
							<thead>
								<tr
									class="border-b border-rw-border text-left text-xs text-rw-ink-3"
								>
									<th class="py-2 pr-3 font-medium">Technician</th>
									<th class="px-3 py-2 text-right font-medium">Routes</th>
									<th class="px-3 py-2 text-right font-medium">Jobs</th>
									<th class="px-3 py-2 text-right font-medium">Done</th>
									<th class="px-3 py-2 text-right font-medium">Could not do</th>
									<th class="px-3 py-2 text-right font-medium">On time</th>
									<th class="px-3 py-2 text-right font-medium">Driving</th>
									<th class="py-2 pl-3 text-right font-medium">
										{{ boot.units === "mi" ? "Miles" : "Km" }}
									</th>
								</tr>
							</thead>
							<tbody class="tabular-nums">
								<tr
									v-for="t in technicians"
									:key="t.technician"
									class="border-b border-rw-surface-3"
								>
									<th scope="row" class="py-2.5 pr-3 text-left font-medium">
										{{ t.technician }}
									</th>
									<td class="px-3 text-right">{{ t.routes }}</td>
									<td class="px-3 text-right">{{ t.jobs }}</td>
									<td class="px-3 text-right">{{ t.done }}</td>
									<td class="px-3 text-right">{{ t.failed }}</td>
									<td class="px-3 text-right">{{ pct(t.on_time_pct) }}</td>
									<td class="px-3 text-right">{{ fmtDuration(t.drive_min) }}</td>
									<td class="pl-3 text-right">
										{{ fmtDist(t.drive_km).replace(/ (km|mi)$/, "") }}
									</td>
								</tr>
							</tbody>
						</table>
					</div>
					<p class="mt-3 text-xs text-rw-ink-3">
						On time: the technician tapped "I have arrived" no more than 15 minutes
						after the planned arrival.
					</p>
				</section>
			</template>
			<p v-else class="py-16 text-center text-sm text-rw-ink-3">Loading…</p>
		</div>
	</div>
</template>
