<script setup>
import { toast } from 'frappe-ui';
import { inject, onMounted, reactive, ref } from 'vue';
import { call } from '@/lib/api';
import { useSetup } from '@/stores/setup';
import Icon from '@/components/Icon.vue';
import StepFrame from './StepFrame.vue';

const nav = inject('nav');
const { state, load, save, counts } = useSetup();
const rows = ref([]);
const employees = ref([]);
const busy = ref(false);
const blank = () => reactive({ name: '', email: '', depot: state.depots[0]?.name || '', skills: [], start_from: 'Depot', vehicle_type: '', employee: '' });

onMounted(async () => { employees.value = await call('routewise.api.setup.employees_to_import', {}, { get: true }).catch(() => []); if (!counts.value.technicians) rows.value.push(blank()); });

function importEmployee(e) {
	const row = blank();
	Object.assign(row, { name: e.employee_name, email: e.user_id || '', employee: e.name });
	rows.value.push(row);
	employees.value = employees.value.filter((x) => x.name !== e.name);
}
const toggle = (row, s) => (row.skills.includes(s) ? row.skills.splice(row.skills.indexOf(s), 1) : row.skills.push(s));

async function create() {
	const valid = rows.value.filter((r) => r.name.trim());
	if (!valid.length) return nav.next();
	busy.value = true;
	try {
		await call('routewise.api.setup.create_technicians', { rows: valid });
		toast.success(`${valid.length} technician${valid.length > 1 ? 's' : ''} added.${valid.some((r) => r.email) ? ' Invitations were sent.' : ''}`);
		rows.value = [];
		await load();
		await save({}, 'extras');
		nav.next();
	} catch (e) { toast.error(e.message); } finally { busy.value = false; }
}
const input = 'w-full rounded-lg border border-outline-gray-3 bg-surface-white px-2.5 py-1.5 text-sm';
</script>

<template>
	<StepFrame title="Technicians" intro="Add the people who go out to jobs. Give each one an email so they get a login for the phone app." next-label="Save and continue" :busy="busy" :next-disabled="!rows.some((r) => r.name.trim()) && !counts.technicians" @next="create">
		<p v-if="counts.technicians" class="rounded-lg bg-green-50 px-3 py-2 text-sm text-green-800">{{ counts.technicians }} technician{{ counts.technicians > 1 ? 's' : '' }} already added. Add more below, or continue.</p>
		<div v-if="employees.length" class="rounded-xl border border-outline-gray-2 p-3">
			<h3 class="mb-2 text-sm font-semibold">Import from Employees</h3>
			<div class="flex max-h-28 flex-wrap gap-1.5 overflow-auto">
				<button v-for="e in employees" :key="e.name" class="rounded-full border border-outline-gray-3 px-2.5 py-1 text-xs hover:bg-surface-gray-2" @click="importEmployee(e)">+ {{ e.employee_name }}</button>
			</div>
		</div>
		<div class="space-y-3">
			<article v-for="(r, i) in rows" :key="i" class="space-y-3 rounded-xl border border-outline-gray-2 p-3">
				<div class="grid gap-2 sm:grid-cols-2">
					<input v-model="r.name" placeholder="Full name" aria-label="Name" :class="input" />
					<input v-model="r.email" type="email" placeholder="Login email (optional)" aria-label="Login email" :class="input" />
					<select v-model="r.depot" aria-label="Depot" :class="input"><option v-for="d in state.depots" :key="d.name" :value="d.name">{{ d.name }}</option></select>
					<select v-model="r.start_from" aria-label="Day starts at" :class="input"><option value="Depot">Starts and ends at the depot</option><option value="Home">Starts and ends at home</option></select>
					<select v-if="state.vehicleTypes.length" v-model="r.vehicle_type" aria-label="Vehicle type" :class="input"><option value="">No vehicle type</option><option v-for="v in state.vehicleTypes" :key="v" :value="v">{{ v }}</option></select>
				</div>
				<div class="flex flex-wrap gap-1.5" role="group" aria-label="Skills">
					<button v-for="s in state.skills" :key="s" type="button" class="rounded-full border px-2.5 py-1 text-xs" :class="r.skills.includes(s) ? 'border-[#0072B2] bg-blue-50 text-blue-900' : 'border-outline-gray-3'" :aria-pressed="r.skills.includes(s)" @click="toggle(r, s)">{{ s }}</button>
				</div>
				<button class="text-xs text-ink-gray-5 hover:text-red-700" @click="rows.splice(i, 1)"><Icon name="trash" :size="12" class="mr-1 inline" />Remove</button>
			</article>
		</div>
		<button class="rounded-lg border border-dashed border-outline-gray-3 px-3 py-2 text-sm hover:bg-surface-gray-2" @click="rows.push(blank())"><Icon name="plus" :size="14" class="mr-1 inline" />Add a technician</button>
		<p class="text-xs text-ink-gray-5">Home addresses can be added later on each technician in Desk. Until then, the depot is used.</p>
	</StepFrame>
</template>
