<!--
  Users > Add user: a quick form like Desk's User quick entry (email, name,
  role profile, welcome email), plus roles picked by hand when no role
  profile is used. "Edit full form" hands over to the generic User form.
  api/users_directory.create_user re-checks System Manager and the roles.
-->
<template>
	<Dialog v-model="show" :options="{ size: 'lg', title: 'New User' }">
		<template #body-content>
			<form class="flex flex-col gap-4" @submit.prevent="save">
				<FormControl
					ref="emailInput"
					v-model="form.email"
					label="Email *"
					type="email"
					placeholder="name@example.com"
					autocomplete="off"
				/>
				<div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
					<FormControl v-model="form.first_name" label="First name *" type="text" />
					<FormControl v-model="form.last_name" label="Last name" type="text" />
				</div>

				<div v-if="options.role_profiles.length">
					<div class="nu-label">Role profiles</div>
					<div class="flex flex-wrap gap-1.5">
						<button
							v-for="rp in options.role_profiles"
							:key="rp"
							type="button"
							class="nu-chip"
							:class="{ on: form.role_profiles.includes(rp) }"
							:aria-pressed="form.role_profiles.includes(rp)"
							@click="toggle(form.role_profiles, rp)"
						>
							{{ rp }}
						</button>
					</div>
				</div>

				<div v-if="!form.role_profiles.length">
					<div class="nu-label flex items-center justify-between">
						<span>Roles</span>
						<span v-if="form.roles.length" class="text-ink-gray-5">
							{{ form.roles.length }} selected
						</span>
					</div>
					<TextInput
						v-model="roleSearch"
						type="text"
						placeholder="Search roles"
						class="mb-2"
					>
						<template #prefix>
							<FeatherIcon name="search" class="h-4 w-4 text-ink-gray-5" />
						</template>
					</TextInput>
					<div class="nu-roles">
						<p v-if="loadingOptions" class="px-3 py-2 text-p-sm text-ink-gray-5">
							Loading roles…
						</p>
						<p
							v-else-if="!visibleRoles.length"
							class="px-3 py-2 text-p-sm text-ink-gray-5"
						>
							No roles match.
						</p>
						<label v-for="r in visibleRoles" :key="r" class="nu-role">
							<input
								type="checkbox"
								class="rounded"
								:checked="form.roles.includes(r)"
								@change="toggle(form.roles, r)"
							/>
							<span class="truncate">{{ r }}</span>
						</label>
					</div>
				</div>
				<p v-else class="text-p-sm text-ink-gray-5">
					Roles come from the chosen role profiles.
				</p>

				<FormControl
					v-model="form.send_welcome_email"
					type="checkbox"
					label="Send welcome email"
				/>

				<ErrorMessage v-if="error" :message="error" />
				<button type="submit" class="hidden" aria-hidden="true" tabindex="-1" />
			</form>
		</template>
		<template #actions>
			<div class="flex items-center justify-between gap-2">
				<Button variant="ghost" @click="openFullForm">
					<template #prefix><FeatherIcon name="edit-2" class="h-4 w-4" /></template>
					Edit full form
				</Button>
				<Button variant="solid" :loading="saving" @click="save">Save</Button>
			</div>
		</template>
	</Dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from "vue";
import {
	Button,
	Dialog,
	ErrorMessage,
	FeatherIcon,
	FormControl,
	TextInput,
	toast,
} from "frappe-ui";
import { call } from "@/data/decrypt";

const props = defineProps({ modelValue: { type: Boolean, default: false } });
const emit = defineEmits(["update:modelValue", "created", "full-form"]);

const show = computed({
	get: () => props.modelValue,
	set: (v) => emit("update:modelValue", v),
});

const blank = () => ({
	email: "",
	first_name: "",
	last_name: "",
	roles: [],
	role_profiles: [],
	send_welcome_email: true,
});
const form = reactive(blank());
const error = ref("");
const saving = ref(false);
const roleSearch = ref("");

// Roles and role profiles: fetched the first time the dialog opens.
const options = reactive({ roles: [], role_profiles: [] });
const loadingOptions = ref(false);
let optionsLoaded = false;
async function loadOptions() {
	if (optionsLoaded) return;
	loadingOptions.value = true;
	try {
		Object.assign(options, await call("budget_mis.api.users_directory.get_new_user_options"));
		optionsLoaded = true;
	} catch (e) {
		error.value = e?.messages?.[0] || e?.message || "Could not load roles.";
	} finally {
		loadingOptions.value = false;
	}
}

watch(
	show,
	(open) => {
		if (!open) return;
		Object.assign(form, blank());
		error.value = "";
		roleSearch.value = "";
		loadOptions();
	},
	{ immediate: true }
);

const visibleRoles = computed(() => {
	const q = roleSearch.value.trim().toLowerCase();
	return q ? options.roles.filter((r) => r.toLowerCase().includes(q)) : options.roles;
});

function toggle(list, value) {
	const i = list.indexOf(value);
	if (i === -1) list.push(value);
	else list.splice(i, 1);
}

// Name from the email ("asha.rao@..." -> Asha / Rao) while the name fields
// are still untouched, as a starting point.
watch(
	() => form.email,
	(email, prev) => {
		const guess = (e) =>
			String(e || "")
				.split("@")[0]
				.split(/[._-]+/)
				.filter(Boolean)
				.map((p) => p.charAt(0).toUpperCase() + p.slice(1));
		const [pf = "", ...pl] = guess(prev);
		if (form.first_name === pf && form.last_name === pl.join(" ")) {
			const [f = "", ...l] = guess(email);
			form.first_name = f;
			form.last_name = l.join(" ");
		}
	}
);

async function save() {
	if (saving.value) return;
	error.value = "";
	if (!form.email.trim()) return (error.value = "Email is required.");
	if (!form.first_name.trim()) return (error.value = "First name is required.");
	saving.value = true;
	try {
		const user = await call("budget_mis.api.users_directory.create_user", {
			email: form.email,
			first_name: form.first_name,
			last_name: form.last_name,
			roles: form.roles,
			role_profiles: form.role_profiles,
			send_welcome_email: form.send_welcome_email ? 1 : 0,
		});
		toast.success(`${user.full_name || user.name} added`);
		show.value = false;
		emit("created", user);
	} catch (e) {
		error.value = e?.messages?.[0] || e?.message || "Could not create the user.";
	} finally {
		saving.value = false;
	}
}

function openFullForm() {
	show.value = false;
	emit("full-form", { ...form });
}
</script>

<style scoped>
.nu-label {
	margin-bottom: 6px;
	font-size: 12px;
	color: var(--ink-gray-6, #5c5c5c);
}
.nu-chip {
	border: 1px solid var(--outline-gray-2, #e2e2e2);
	border-radius: 999px;
	padding: 3px 10px;
	font-size: 13px;
	color: var(--ink-gray-8, #383838);
	transition: background-color 120ms ease;
}
.nu-chip:hover {
	background: var(--surface-gray-1, #f8f8f8);
}
.nu-chip.on {
	border-color: var(--ink-gray-9, #171717);
	background: var(--ink-gray-9, #171717);
	color: var(--surface-white, #fff);
}
.nu-roles {
	max-height: 200px;
	overflow-y: auto;
	border: 1px solid var(--outline-gray-1, #ededed);
	border-radius: 8px;
	padding: 4px 0;
}
.nu-role {
	display: flex;
	align-items: center;
	gap: 8px;
	padding: 5px 12px;
	font-size: 13px;
	color: var(--ink-gray-8, #383838);
	cursor: pointer;
}
.nu-role:hover {
	background: var(--surface-gray-1, #f8f8f8);
}
</style>
