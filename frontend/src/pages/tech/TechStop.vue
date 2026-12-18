<script setup>
import { toast } from "frappe-ui";
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import Icon from "@/components/Icon.vue";
import SignaturePad from "@/components/SignaturePad.vue";
import { shrink } from "@/lib/photo";
import { navLinks } from "@/lib/navigate";
import { fmtTime } from "@/lib/time";
import { useTechRoute } from "@/stores/techRoute";
import TechShell from "./TechShell.vue";

const props = defineProps({ seq: String });
const router = useRouter();
const tr = useTechRoute();
const stop = computed(() => tr.stops.value.find((s) => String(s.seq) === props.seq));
const job = computed(() => stop.value?.job || {});
const note = ref("");
const reason = ref("");
const late = ref(0);
const REASONS = [
	"Customer not home",
	"Cannot access the site",
	"Missing parts",
	"Needs another visit",
	"Other",
];

// Opened straight from a link or a reload: the route is not loaded yet
onMounted(tr.ensure);

const proof = computed(() => stop.value?.proof || { photos: 0, signed: false });
const signing = ref(false);
const signature = ref("");
const signedBy = ref("");

async function addPhoto(e) {
	const file = e.target.files?.[0];
	e.target.value = "";
	if (!file) return;
	try {
		await tr.addProof(props.seq, "photo", await shrink(file));
	} catch (err) {
		toast.error("That picture could not be read.");
	}
}

async function finish(status) {
	if (status === "Could not do" && !reason.value) return toast.error("Pick a reason first.");
	if (status === "Done" && signature.value)
		await tr.addProof(props.seq, "signature", signature.value, signedBy.value);
	await tr.setStatus(
		props.seq,
		status,
		status === "Could not do" ? `${reason.value}. ${note.value}`.trim() : note.value
	);
	router.replace("/tech");
}
async function sendLate(min) {
	late.value = min;
	// The update waits in the queue without signal, like a status change
	const sent = await tr.runningLate(props.seq, min);
	if (sent) toast.success(`Dispatch knows you are ${min} min late.`);
	else toast.info(`Saved. Dispatch is told you are ${min} min late when the update is sent.`);
}
</script>

<template>
	<TechShell :title="job.customer_name || stop?.job_id || 'Stop'" back="/tech">
		<div
			v-if="!stop && (tr.state.loading || !tr.state.loaded)"
			class="p-6 text-center text-sm text-rw-ink-3"
		>
			Loading…
		</div>
		<div v-else-if="!stop" class="p-6 text-center text-sm text-rw-ink-3">
			This stop is no longer on your route.
		</div>
		<div v-else class="space-y-3 p-3">
			<section class="rounded-2xl bg-rw-surface p-4">
				<p class="text-sm text-rw-ink-2">{{ job.description }}</p>
				<dl class="mt-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm">
					<dt class="text-rw-ink-3">Address</dt>
					<dd>{{ job.address_text }}</dd>
					<dt class="text-rw-ink-3">Arrive</dt>
					<dd>
						{{ fmtTime(stop.arrive)
						}}<template v-if="job.window_from">
							(window {{ fmtTime(job.window_from) }}–{{
								fmtTime(job.window_to)
							}})</template
						>
					</dd>
					<dt class="text-rw-ink-3">Duration</dt>
					<dd>{{ job.duration_min }} min</dd>
					<dt class="text-rw-ink-3">Priority</dt>
					<dd>{{ job.priority }}</dd>
				</dl>
				<div class="mt-3 grid grid-cols-3 gap-2">
					<a
						v-for="l in navLinks(stop.lat, stop.lng)"
						:key="l.label"
						:href="l.href"
						target="_blank"
						rel="noopener"
						class="rounded-lg border border-rw-border py-2 text-center text-xs font-medium"
						>{{ l.label }}</a
					>
				</div>
				<div class="mt-2 flex gap-2">
					<a
						v-if="job.contact_phone"
						:href="`tel:${job.contact_phone}`"
						class="flex flex-1 items-center justify-center gap-2 rounded-xl border border-rw-border py-3 text-sm font-medium"
						><Icon name="phone" /> Call customer</a
					>
					<router-link
						:to="`/tech/directions/${stop.seq}`"
						class="flex flex-1 items-center justify-center gap-2 rounded-xl border border-rw-border py-3 text-sm font-medium"
						><Icon name="list" /> Directions</router-link
					>
				</div>
			</section>

			<section class="rounded-2xl bg-rw-surface p-4">
				<h2 class="text-sm font-semibold">Running late?</h2>
				<div class="mt-2 flex gap-2">
					<button
						v-for="m in [15, 30, 60]"
						:key="m"
						class="flex-1 rounded-lg border py-2 text-sm"
						:class="
							late === m ? 'border-rw-accent bg-rw-blue-soft' : 'border-rw-border'
						"
						@click="sendLate(m)"
					>
						{{ m }} min
					</button>
				</div>
			</section>

			<section class="rounded-2xl bg-rw-surface p-4">
				<label class="block text-sm font-semibold" for="note">Notes</label>
				<textarea
					id="note"
					v-model="note"
					rows="3"
					class="mt-1 w-full rounded-lg border border-rw-border bg-rw-surface p-2 text-sm"
					placeholder="What was done? Anything the office should know?"
				/>
				<div class="mt-3 flex gap-2">
					<label
						class="flex h-11 flex-1 cursor-pointer items-center justify-center gap-2 rounded-xl border border-rw-border text-sm font-medium"
					>
						<Icon name="camera" />
						{{
							proof.photos
								? `${proof.photos} photo${proof.photos > 1 ? "s" : ""} · add`
								: "Add photo"
						}}
						<input
							type="file"
							accept="image/*"
							capture="environment"
							class="sr-only"
							@change="addPhoto"
						/>
					</label>
					<button
						type="button"
						class="flex h-11 flex-1 items-center justify-center gap-2 rounded-xl border text-sm font-medium"
						:class="
							signature || proof.signed
								? 'border-rw-green-ink text-rw-green-ink'
								: 'border-rw-border'
						"
						:aria-expanded="signing"
						@click="signing = !signing"
					>
						<Icon :name="signature || proof.signed ? 'check' : 'pen'" />
						{{ signature || proof.signed ? "Signed" : "Signature" }}
					</button>
				</div>
				<div v-if="signing" class="mt-3 space-y-2">
					<input
						v-model="signedBy"
						type="text"
						maxlength="140"
						autocomplete="off"
						placeholder="Name of the person who signs"
						aria-label="Name of the person who signs"
						class="h-11 w-full rounded-lg border border-rw-border px-3 text-sm"
					/>
					<SignaturePad @change="(d) => (signature = d)" />
					<p class="text-xs text-rw-ink-3">The signature is saved when you tap Done.</p>
				</div>
				<div class="mt-3 grid grid-cols-2 gap-2">
					<button
						v-if="stop.done_status !== 'On the way' && stop.done_status !== 'Arrived'"
						class="col-span-2 rounded-xl bg-green-700 py-3 font-medium text-white"
						@click="tr.setStatus(stop.seq, 'On the way')"
					>
						On my way
					</button>
					<button
						v-if="stop.done_status === 'On the way'"
						class="col-span-2 rounded-xl bg-green-700 py-3 font-medium text-white"
						@click="tr.setStatus(stop.seq, 'Arrived')"
					>
						I have arrived
					</button>
					<button
						class="rounded-xl bg-rw-accent py-3 font-medium text-white"
						@click="finish('Done')"
					>
						Done
					</button>
					<button
						class="rounded-xl border border-rw-red-ink py-3 font-medium text-rw-red-ink"
						@click="
							reason = reason || ' ';
							$refs.reasons?.scrollIntoView?.();
						"
					>
						Could not do
					</button>
				</div>
				<div v-if="reason" ref="reasons" class="mt-3 space-y-1.5">
					<p class="text-sm font-medium">Why?</p>
					<button
						v-for="r in REASONS"
						:key="r"
						class="block w-full rounded-lg border px-3 py-2 text-left text-sm"
						:class="
							reason === r ? 'border-rw-red-ink bg-rw-red-soft' : 'border-rw-border'
						"
						@click="reason = r"
					>
						{{ r }}
					</button>
					<button
						class="mt-1 w-full rounded-xl bg-red-600 py-3 font-medium text-white disabled:opacity-40"
						:disabled="!reason.trim()"
						@click="finish('Could not do')"
					>
						Confirm
					</button>
				</div>
			</section>
		</div>
	</TechShell>
</template>
