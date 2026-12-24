<!--
  Users & Access > Users: a people directory in place of the generic record
  list (DoctypeListSwitch.vue picks this page for the User doctype, so the
  route, breadcrumbs and sidebar stay the generic ones and the generic form
  still opens a user for editing).

  One call (api/users_directory.get_users_directory, System Manager only)
  returns every account with its roles, status, last login and the report
  data it can see. Search everything and the Name, Email and Role filters work on
  that list in the browser. Users show as cards (photo or initials, name,
  email, date added); a card opens a side panel with the details. Add user
  opens a quick form (components/users/NewUserDialog.vue).
-->
<template>
	<AppLayout>
		<PageHeader description="Everyone who can sign in, their roles and the data they can see.">
			<template #title>
				<h1 class="text-lg font-semibold text-ink-gray-9">Users</h1>
			</template>
			<template #actions>
				<Button :loading="loading" aria-label="Reload" @click="load">
					<template #icon><FeatherIcon name="refresh-cw" class="h-4 w-4" /></template>
				</Button>
				<Button variant="solid" @click="addUser">
					<template #prefix><FeatherIcon name="plus" class="h-4 w-4" /></template>
					Add user
				</Button>
			</template>
		</PageHeader>

		<ErrorMessage v-if="error" :message="error" class="mb-4" />

		<div class="mb-3 flex flex-wrap items-center gap-2">
			<div class="ud-ctl ud-ctl-wide">
				<TextInput
					v-model="search"
					type="search"
					placeholder="Search everything"
					aria-label="Search everything"
				>
					<template #prefix>
						<FeatherIcon name="search" class="h-4 w-4 text-ink-gray-5" />
					</template>
				</TextInput>
			</div>
			<div class="ud-ctl">
				<TextInput v-model="nameFilter" type="text" placeholder="Name" aria-label="Name">
					<template #prefix>
						<FeatherIcon name="user" class="h-4 w-4 text-ink-gray-5" />
					</template>
				</TextInput>
			</div>
			<!-- Email: a Link to User, like a Desk link filter. Picks one user
			from the list already loaded (no extra request). -->
			<div class="ud-ctl ud-link">
				<Combobox
					open-on-focus
					open-on-click
					:options="emailOptions"
					placeholder="Email"
					:model-value="emailFilter"
					@update:model-value="(v) => (emailFilter = v || '')"
				/>
			</div>
			<div class="ud-ctl">
				<FormControl
					v-model="roleFilter"
					type="select"
					class="[&_[data-slot=trigger]]:w-full"
					:options="roleOptions"
				/>
			</div>
			<!-- Field / operator / value filters on any User field, the same
			editor as the other list views; applied on the server. -->
			<Popover
				v-model:show="showFilterPopover"
				placement="bottom-start"
				:hide-on-blur="false"
			>
				<template #target="{ togglePopover }">
					<Button @click="togglePopover">
						<template #prefix><FeatherIcon name="filter" class="h-4 w-4" /></template>
						Filter
						<template v-if="fieldFilterCount" #suffix>
							<span
								class="flex h-4 min-w-4 items-center justify-center rounded-full bg-surface-gray-7 px-1 text-xs text-ink-white"
							>
								{{ fieldFilterCount }}
							</span>
						</template>
					</Button>
				</template>
				<template #body-main>
					<div class="w-[26rem] max-w-[90vw] p-3">
						<FilterEditor
							:fields="userFields"
							:model-value="fieldFilters"
							@update:model-value="applyFieldFilters"
						/>
					</div>
				</template>
			</Popover>
			<Button v-if="isFiltered" variant="ghost" @click="clearFilters">Clear</Button>
		</div>

		<!-- Cards -->
		<div v-if="!users" class="ud-grid">
			<div v-for="i in 6" :key="i" class="ud-card">
				<Skeleton width="3.5rem" height="3.5rem" />
				<div class="flex-1 space-y-2">
					<Skeleton width="55%" height="0.8rem" />
					<Skeleton width="75%" height="0.7rem" />
					<Skeleton width="40%" height="0.7rem" />
				</div>
			</div>
		</div>

		<p v-else-if="!filtered.length" class="px-4 py-10 text-center text-p-sm text-ink-gray-5">
			No users match.
		</p>

		<div v-else class="ud-grid">
			<button
				v-for="u in filtered"
				:key="u.name"
				type="button"
				class="ud-card"
				:class="{ disabled: !u.enabled, current: selected?.name === u.name }"
				@click="open(u)"
			>
				<span class="ud-photo">
					<img v-if="u.user_image" :src="u.user_image" alt="" loading="lazy" />
					<span v-else>{{ initials(u.full_name) }}</span>
				</span>
				<span class="min-w-0 flex-1">
					<span class="ud-name block truncate text-base font-medium text-ink-gray-9">
						{{ u.full_name }}
					</span>
					<span class="block truncate text-sm text-ink-gray-6">{{ u.email }}</span>
					<span class="ud-added block truncate">Added {{ formatDay(u.created) }}</span>
				</span>
				<Badge
					class="ud-flag"
					variant="subtle"
					:theme="u.enabled ? 'green' : 'gray'"
					:label="u.enabled ? 'Active' : 'Disabled'"
				/>
			</button>
		</div>

		<!-- Side panel -->
		<Teleport to="body">
			<Transition name="ud-fade">
				<div v-if="selected" class="ud-backdrop" @click="close" />
			</Transition>
			<Transition name="ud-slide">
				<aside
					v-if="selected"
					class="ud-panel"
					role="dialog"
					aria-modal="true"
					:aria-label="selected.full_name"
				>
					<div class="flex items-start gap-3 border-b border-outline-gray-1 p-5">
						<Avatar
							:image="selected.user_image"
							:label="selected.full_name"
							size="2xl"
						/>
						<div class="min-w-0 flex-1">
							<h2 class="truncate text-xl font-semibold text-ink-gray-9">
								{{ selected.full_name }}
							</h2>
							<p class="truncate text-base text-ink-gray-5">{{ selected.email }}</p>
							<p class="mt-1.5 flex items-center gap-1.5 text-sm text-ink-gray-7">
								<span
									class="ud-dot"
									:class="{ off: !selected.enabled }"
									aria-hidden="true"
								/>
								{{ selected.enabled ? "Active" : "Disabled" }} ·
								{{ selected.user_type }}
							</p>
						</div>
						<Button variant="ghost" aria-label="Close" @click="close">
							<template #icon><FeatherIcon name="x" class="h-4 w-4" /></template>
						</Button>
					</div>

					<div class="flex-1 space-y-6 overflow-y-auto p-5">
						<section>
							<h3 class="ud-section">Roles</h3>
							<div v-if="selected.roles.length" class="flex flex-wrap gap-1.5">
								<span v-for="r in selected.roles" :key="r" class="ud-chip">{{
									r
								}}</span>
							</div>
							<p v-else class="text-base text-ink-gray-5">No roles assigned.</p>
						</section>

						<section>
							<h3 class="ud-section">Data access</h3>
							<p v-if="selected.access.all" class="text-base text-ink-gray-8">
								All data. Their role sees every unit.
							</p>
							<template v-else-if="hasAccess(selected)">
								<p class="mb-2 text-base text-ink-gray-8">
									{{ accessText(selected) }}
								</p>
								<ul class="ud-units">
									<li v-for="unit in selected.access.units" :key="unit.name">
										<span class="truncate">{{ unit.label }}</span>
										<span class="shrink-0 text-ink-gray-5">{{
											unit.name
										}}</span>
									</li>
								</ul>
							</template>
							<p v-else class="text-base text-ink-gray-8">
								No data yet. Reports will show nothing until access is given.
							</p>

							<div v-if="!selected.access.all" class="mt-3 flex flex-wrap gap-2">
								<Button
									v-for="doc in selected.access_docs"
									:key="doc"
									@click="openAccess(doc)"
								>
									<template #prefix>
										<FeatherIcon name="user-check" class="h-4 w-4" />
									</template>
									Finance User Access {{ doc }}
								</Button>
								<Button v-if="!selected.access_docs.length" @click="newAccess">
									<template #prefix
										><FeatherIcon name="plus" class="h-4 w-4"
									/></template>
									Give access
								</Button>
							</div>
						</section>

						<section>
							<h3 class="ud-section">Activity</h3>
							<dl class="ud-facts">
								<dt>Last login</dt>
								<dd>{{ formatDate(selected.last_login) }}</dd>
								<dt>Last active</dt>
								<dd>{{ formatDate(selected.last_active) }}</dd>
								<dt>Created</dt>
								<dd>{{ formatDate(selected.created) }}</dd>
							</dl>
						</section>
					</div>

					<div class="flex gap-2 border-t border-outline-gray-1 p-4">
						<Button variant="solid" class="flex-1" @click="editUser(selected)">
							<template #prefix
								><FeatherIcon name="edit-2" class="h-4 w-4"
							/></template>
							Edit user
						</Button>
						<Button @click="openInDesk(selected)">
							<template #prefix>
								<FeatherIcon name="external-link" class="h-4 w-4" />
							</template>
							Desk
						</Button>
					</div>
				</aside>
			</Transition>
		</Teleport>

		<NewUserDialog
			v-if="dialogMounted"
			v-model="showNewUser"
			@created="onCreated"
			@full-form="openFullForm"
		/>
	</AppLayout>
</template>

<script setup>
import {
	computed,
	defineAsyncComponent,
	onBeforeUnmount,
	onMounted,
	ref,
	shallowRef,
	watch,
} from "vue";
import { useRoute, useRouter } from "vue-router";
import {
	Avatar,
	Badge,
	Button,
	Combobox,
	ErrorMessage,
	FeatherIcon,
	FormControl,
	Popover,
	TextInput,
} from "frappe-ui";
import FilterEditor from "@/components/FilterEditor.vue";
import { useFormFields, useMeta } from "@/data/useMeta";
import AppLayout from "@/layouts/AppLayout.vue";
import PageHeader from "@/components/PageHeader.vue";
import Skeleton from "@/components/Skeleton.vue";
import { setPageTitle } from "@/data/pageTitle";
import { findModuleByDoctype } from "@/data/modules";
import { call } from "@/data/decrypt";

const NewUserDialog = defineAsyncComponent(() => import("@/components/users/NewUserDialog.vue"));

defineProps({ doctype: { type: String, default: "User" } });

const route = useRoute();
const router = useRouter();
setPageTitle("Users");

const users = shallowRef(null);
const loading = ref(false);
const error = ref("");

// Filter popover: User fields from the doctype meta, filters as
// {fieldname: value | [operator, value]}; a change reloads the list.
const userFields = useFormFields(useMeta("User"));
const fieldFilters = ref({});
const showFilterPopover = ref(false);
const fieldFilterCount = computed(() => Object.keys(fieldFilters.value).length);
function applyFieldFilters(filters) {
	fieldFilters.value = filters || {};
	showFilterPopover.value = false;
	load();
}

// Only the latest request may write the list (filters can change while an
// earlier load is still in flight).
let loadSeq = 0;
async function load() {
	const seq = ++loadSeq;
	loading.value = true;
	error.value = "";
	try {
		const filters = Object.keys(fieldFilters.value).length
			? JSON.stringify(fieldFilters.value)
			: undefined;
		const list = await call("budget_mis.api.users_directory.get_users_directory", {
			filters,
		});
		if (seq !== loadSeq) return;
		users.value = list;
		if (selected.value) {
			selected.value = users.value.find((u) => u.name === selected.value.name) || null;
		}
	} catch (e) {
		if (seq !== loadSeq) return;
		error.value = e?.messages?.[0] || e?.message || "Could not load users.";
		if (!users.value) users.value = [];
	} finally {
		if (seq === loadSeq) loading.value = false;
	}
}
onMounted(load);

// ── Filters ──
const search = ref("");
const nameFilter = ref("");
const emailFilter = ref("");
const roleFilter = ref("");

const hasAccess = (u) =>
	u.access.all ||
	u.access.units.length > 0 ||
	u.access.cost_centers > 0 ||
	u.access.location_codes > 0;

const roleOptions = computed(() => {
	const roles = new Set();
	for (const u of users.value || []) u.roles.forEach((r) => roles.add(r));
	return [
		{ label: "All roles", value: "" },
		...[...roles].sort().map((r) => ({ label: r, value: r })),
	];
});

// Search everything: name, email, roles, status, user type and the units
// the user can see. Every word typed must match somewhere.
const searchIndex = new WeakMap();
function searchText(u) {
	let text = searchIndex.get(u);
	if (text === undefined) {
		text = [
			u.full_name,
			u.email,
			u.user_type,
			u.enabled ? "active" : "disabled",
			accessText(u),
			...u.roles,
			...(u.access.units || []).flatMap((unit) => [unit.name, unit.label]),
		]
			.join(" ")
			.toLowerCase();
		searchIndex.set(u, text);
	}
	return text;
}

const emailOptions = computed(() => [
	{ label: "All emails", value: "" },
	...(users.value || [])
		.map((u) => ({ label: u.email, value: u.name }))
		.sort((a, b) => a.label.localeCompare(b.label)),
]);

const filtered = computed(() => {
	const words = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
	const name = nameFilter.value.trim().toLowerCase();
	return (users.value || []).filter(
		(u) =>
			(!roleFilter.value || u.roles.includes(roleFilter.value)) &&
			(!name || u.full_name.toLowerCase().includes(name)) &&
			(!emailFilter.value || u.name === emailFilter.value) &&
			words.every((w) => searchText(u).includes(w))
	);
});

const isFiltered = computed(
	() =>
		!!(
			search.value ||
			nameFilter.value ||
			emailFilter.value ||
			roleFilter.value ||
			fieldFilterCount.value
		)
);
function clearFilters() {
	search.value = "";
	if (fieldFilterCount.value) applyFieldFilters({});
	nameFilter.value = "";
	emailFilter.value = "";
	roleFilter.value = "";
}

// ── Text helpers ──
function plural(n, word) {
	return `${n} ${word}${n === 1 ? "" : "s"}`;
}
function accessText(u) {
	if (u.access.all) return "All data";
	if (!hasAccess(u)) return "No access";
	const parts = [];
	if (u.access.units.length) parts.push(plural(u.access.units.length, "unit"));
	if (u.access.cost_centers) parts.push(plural(u.access.cost_centers, "cost center"));
	return parts.join(" · ");
}
function parseDate(s) {
	return new Date(String(s).replace(" ", "T"));
}
function timeAgo(s) {
	const seconds = Math.floor((Date.now() - parseDate(s).getTime()) / 1000);
	if (seconds < 60) return "Just now";
	const minutes = Math.floor(seconds / 60);
	if (minutes < 60) return `${minutes}m ago`;
	const hours = Math.floor(minutes / 60);
	if (hours < 24) return `${hours}h ago`;
	const days = Math.floor(hours / 24);
	if (days < 30) return `${days}d ago`;
	const months = Math.floor(days / 30);
	if (months < 12) return `${months}mo ago`;
	return `${Math.floor(months / 12)}y ago`;
}
function formatDay(s) {
	if (!s) return "";
	return parseDate(s).toLocaleDateString(undefined, {
		day: "numeric",
		month: "long",
		year: "numeric",
	});
}
function initials(name) {
	const parts = String(name || "")
		.trim()
		.split(/\s+/)
		.filter(Boolean);
	return (
		((parts[0]?.[0] || "") + (parts.length > 1 ? parts.at(-1)[0] : "")).toUpperCase() || "?"
	);
}
function formatDate(s) {
	if (!s) return "Never";
	return parseDate(s).toLocaleString(undefined, {
		day: "numeric",
		month: "short",
		year: "numeric",
		hour: "numeric",
		minute: "2-digit",
	});
}

// ── Side panel ──
const selected = shallowRef(null);
function open(u) {
	selected.value = u;
}
function close() {
	selected.value = null;
}
function onKey(e) {
	if (e.key === "Escape" && selected.value) close();
}
onMounted(() => window.addEventListener("keydown", onKey));
onBeforeUnmount(() => window.removeEventListener("keydown", onKey));
watch(
	() => route.fullPath,
	() => close()
);

// ── Navigation ──
const accessRoute = computed(() => findModuleByDoctype("Finance user access")?.route);
// Add user: the quick form (loaded the first time it opens); "Edit full
// form" in it goes on to the generic User form.
const showNewUser = ref(false);
const dialogMounted = ref(false);
function addUser() {
	dialogMounted.value = true;
	showNewUser.value = true;
}
async function onCreated(user) {
	await load();
	const created = users.value?.find((u) => u.name === user.name);
	if (created) open(created);
}
function openFullForm() {
	router.push({ name: "DoctypeNew", params: { doctypeRoute: route.params.doctypeRoute } });
}
function editUser(u) {
	router.push({
		name: "DoctypeForm",
		params: { doctypeRoute: route.params.doctypeRoute, name: u.name },
	});
}
function openInDesk(u) {
	window.open(`/app/user/${encodeURIComponent(u.name)}`, "_blank", "noopener");
}
function openAccess(name) {
	if (accessRoute.value)
		router.push({ name: "DoctypeForm", params: { doctypeRoute: accessRoute.value, name } });
	else window.open(`/app/finance-user-access/${encodeURIComponent(name)}`, "_blank", "noopener");
}
function newAccess() {
	if (accessRoute.value)
		router.push({ name: "DoctypeNew", params: { doctypeRoute: accessRoute.value } });
	else window.open("/app/finance-user-access/new", "_blank", "noopener");
}
</script>

<style scoped>
/* Neutral surfaces only (house rule: colour only to tell neighbours
apart). Motion is transform/opacity. */
/* Stretch the Combobox to its column. Only widths: making the trigger
display:block broke its flex row and lifted the chevron off-centre. */
.ud-link :deep(> div) {
	display: block;
	width: 100%;
}
.ud-link :deep([data-slot="trigger"]) {
	width: 100%;
}
.ud-grid {
	display: grid;
	grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
	gap: 12px;
}
.ud-card {
	display: flex;
	min-width: 0;
	align-items: center;
	gap: 12px;
	border: 1px solid var(--outline-gray-1, #ededed);
	border-radius: 10px;
	background: var(--surface-white, #fff);
	padding: 12px;
	text-align: left;
	transition: background-color 120ms ease, border-color 120ms ease, transform 100ms ease-out;
}
/* Feedback on press, not on release */
.ud-card:active {
	transform: scale(0.985);
}
.ud-card:focus-visible {
	outline: 2px solid var(--outline-gray-4, #a5a5a5);
	outline-offset: 2px;
}
.ud-flag {
	align-self: flex-start;
	flex-shrink: 0;
}
.ud-added {
	margin-top: 2px;
	font-size: 12px;
	color: var(--ink-gray-5, #7c7c7c);
}
/* Filter bar: one height and width for every control, search a bit wider */
.ud-ctl {
	width: 12rem;
	min-width: 0;
}
.ud-ctl-wide {
	width: 16rem;
}
.ud-card:hover,
.ud-card.current {
	border-color: var(--outline-gray-2, #e2e2e2);
	background: var(--surface-gray-1, #f8f8f8);
}
.ud-card.disabled .ud-photo,
.ud-card.disabled .ud-name {
	opacity: 0.55;
}
.ud-photo {
	display: flex;
	width: 56px;
	height: 56px;
	flex-shrink: 0;
	align-items: center;
	justify-content: center;
	overflow: hidden;
	border-radius: 8px;
	background: var(--surface-gray-2, #f3f3f3);
	font-size: 20px;
	font-weight: 500;
	color: var(--ink-gray-6, #5c5c5c);
}
.ud-photo img {
	width: 100%;
	height: 100%;
	object-fit: cover;
}
.ud-chip {
	max-width: 100%;
	overflow: hidden;
	border-radius: 6px;
	background: var(--surface-gray-2, #f3f3f3);
	padding: 2px 8px;
	font-size: 12px;
	line-height: 18px;
	white-space: nowrap;
	text-overflow: ellipsis;
	color: var(--ink-gray-8, #383838);
}
.ud-chip.muted {
	color: var(--ink-gray-5, #7c7c7c);
}
.ud-dot {
	display: inline-block;
	width: 7px;
	height: 7px;
	flex-shrink: 0;
	border-radius: 999px;
	background: var(--ink-gray-9, #171717);
}
.ud-dot.off {
	background: transparent;
	box-shadow: inset 0 0 0 1.5px var(--ink-gray-4, #a5a5a5);
}

/* Side panel */
.ud-backdrop {
	position: fixed;
	inset: 0;
	z-index: 40;
	background: rgb(0 0 0 / 0.2);
}
.ud-panel {
	position: fixed;
	top: 0;
	right: 0;
	bottom: 0;
	z-index: 41;
	display: flex;
	width: min(420px, 100vw);
	flex-direction: column;
	border-left: 1px solid var(--outline-gray-1, #ededed);
	background: var(--surface-white, #fff);
	box-shadow: -8px 0 24px rgb(0 0 0 / 0.08);
}
.ud-section {
	margin-bottom: 8px;
	font-size: 12px;
	font-weight: 500;
	color: var(--ink-gray-5, #7c7c7c);
}
.ud-units {
	max-height: 260px;
	overflow-y: auto;
	border: 1px solid var(--outline-gray-1, #ededed);
	border-radius: 8px;
}
.ud-units li {
	display: flex;
	justify-content: space-between;
	gap: 12px;
	border-bottom: 1px solid var(--outline-gray-1, #ededed);
	padding: 7px 10px;
	font-size: 13px;
	color: var(--ink-gray-8, #383838);
}
.ud-units li:last-child {
	border-bottom: 0;
}
.ud-facts {
	display: grid;
	grid-template-columns: 96px 1fr;
	row-gap: 6px;
	font-size: 13px;
}
.ud-facts dt {
	color: var(--ink-gray-5, #7c7c7c);
}
.ud-facts dd {
	color: var(--ink-gray-8, #383838);
}

.ud-fade-enter-active,
.ud-fade-leave-active {
	transition: opacity 180ms ease;
}
.ud-fade-enter-from,
.ud-fade-leave-to {
	opacity: 0;
}
.ud-slide-enter-active,
.ud-slide-leave-active {
	transition: transform 220ms cubic-bezier(0.2, 0.8, 0.2, 1);
}
.ud-slide-enter-from,
.ud-slide-leave-to {
	transform: translateX(100%);
}
@media (prefers-reduced-motion: reduce) {
	.ud-slide-enter-active,
	.ud-slide-leave-active,
	.ud-fade-enter-active,
	.ud-fade-leave-active {
		transition: none;
	}
}

/* Phones: cards stack in one column */
@media (max-width: 767px) {
	.ud-grid {
		grid-template-columns: 1fr;
	}
	.ud-ctl {
		width: calc(50% - 4px);
	}
	.ud-ctl-wide {
		width: 100%;
	}
}
@media (prefers-reduced-motion: reduce) {
	.ud-card:active {
		transform: none;
	}
}
</style>
