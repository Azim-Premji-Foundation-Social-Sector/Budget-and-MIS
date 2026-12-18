<!--
  Users & Access > Users: a people directory in place of the generic record
  list (DoctypeListSwitch.vue picks this page for the User doctype, so the
  route, breadcrumbs and sidebar stay the generic ones and the generic form
  still opens a user for editing).

  One call (api/users_directory.get_users_directory, System Manager only)
  returns every account with its roles, status, last login and the report
  data it can see. Search, the summary tiles and the Role filter all work on
  that list in the browser. A row opens a side panel with the details.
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

		<!-- Summary tiles: each one is also a filter -->
		<div class="ud-tiles mb-4" role="group" aria-label="Show">
			<button
				v-for="t in tiles"
				:key="t.key"
				type="button"
				class="ud-tile"
				:class="{ selected: view === t.key }"
				:aria-pressed="view === t.key"
				@click="view = t.key"
			>
				<span class="ud-tile-label">{{ t.label }}</span>
				<span class="ud-tile-value">
					<template v-if="users">{{ t.count }}</template>
					<Skeleton v-else width="2rem" height="1.25rem" />
				</span>
			</button>
		</div>

		<div class="mb-3 flex flex-wrap items-center gap-2">
			<div class="min-w-0 flex-1 sm:max-w-xs">
				<TextInput v-model="search" type="text" placeholder="Search name or email">
					<template #prefix>
						<FeatherIcon name="search" class="h-4 w-4 text-ink-gray-5" />
					</template>
				</TextInput>
			</div>
			<div class="w-44">
				<FormControl
					v-model="roleFilter"
					type="select"
					class="[&_[data-slot=trigger]]:w-full"
					:options="roleOptions"
				/>
			</div>
			<Button v-if="isFiltered" variant="ghost" @click="clearFilters">Clear</Button>
		</div>

		<!-- List -->
		<div class="ud-list">
			<div class="ud-head" aria-hidden="true">
				<span>User</span>
				<span>Roles</span>
				<span>Data access</span>
				<span>Last login</span>
				<span>Status</span>
			</div>

			<template v-if="!users">
				<div v-for="i in 5" :key="i" class="ud-row">
					<div class="flex items-center gap-3">
						<Skeleton width="2rem" height="2rem" />
						<div class="flex-1 space-y-1.5">
							<Skeleton width="60%" height="0.8rem" />
							<Skeleton width="40%" height="0.7rem" />
						</div>
					</div>
				</div>
			</template>

			<p
				v-else-if="!filtered.length"
				class="px-4 py-10 text-center text-p-sm text-ink-gray-5"
			>
				No users match.
			</p>

			<button
				v-for="u in filtered"
				v-else
				:key="u.name"
				type="button"
				class="ud-row"
				:class="{ disabled: !u.enabled, current: selected?.name === u.name }"
				@click="open(u)"
			>
				<span class="ud-person">
					<Avatar :image="u.user_image" :label="u.full_name" size="lg" />
					<span class="min-w-0">
						<span class="block truncate text-base font-medium text-ink-gray-9">
							{{ u.full_name }}
						</span>
						<span class="block truncate text-sm text-ink-gray-5">{{ u.email }}</span>
					</span>
				</span>
				<span class="ud-roles">
					<span v-for="r in u.roles.slice(0, 2)" :key="r" class="ud-chip">{{ r }}</span>
					<span v-if="u.roles.length > 2" class="ud-chip muted">
						+{{ u.roles.length - 2 }}
					</span>
					<span v-if="!u.roles.length" class="text-sm text-ink-gray-4">No roles</span>
				</span>
				<span class="ud-access">
					<span class="ud-cell-label">Data access</span>
					{{ accessText(u) }}
				</span>
				<span class="ud-login">
					<span class="ud-cell-label">Last login</span>
					{{ u.last_login ? timeAgo(u.last_login) : "Never" }}
				</span>
				<span class="ud-status">
					<span class="ud-dot" :class="{ off: !u.enabled }" aria-hidden="true" />
					{{ u.enabled ? "Active" : "Disabled" }}
				</span>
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
	</AppLayout>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { Avatar, Button, ErrorMessage, FeatherIcon, FormControl, TextInput } from "frappe-ui";
import AppLayout from "@/layouts/AppLayout.vue";
import PageHeader from "@/components/PageHeader.vue";
import Skeleton from "@/components/Skeleton.vue";
import { setPageTitle } from "@/data/pageTitle";
import { findModuleByDoctype } from "@/data/modules";
import { call } from "@/data/decrypt";

defineProps({ doctype: { type: String, default: "User" } });

const route = useRoute();
const router = useRouter();
setPageTitle("Users");

const users = shallowRef(null);
const loading = ref(false);
const error = ref("");

async function load() {
	loading.value = true;
	error.value = "";
	try {
		users.value = await call("budget_mis.api.users_directory.get_users_directory");
		if (selected.value) {
			selected.value = users.value.find((u) => u.name === selected.value.name) || null;
		}
	} catch (e) {
		error.value = e?.messages?.[0] || e?.message || "Could not load users.";
		if (!users.value) users.value = [];
	} finally {
		loading.value = false;
	}
}
onMounted(load);

// ── Filters ──
const search = ref("");
const roleFilter = ref("");
const view = ref("all");

const isAdmin = (u) => u.access.all;
const hasAccess = (u) =>
	u.access.all ||
	u.access.units.length > 0 ||
	u.access.cost_centers > 0 ||
	u.access.location_codes > 0;

const VIEWS = {
	all: () => true,
	active: (u) => u.enabled,
	disabled: (u) => !u.enabled,
	admins: isAdmin,
	noaccess: (u) => u.enabled && !hasAccess(u),
};

const tiles = computed(() => {
	const list = users.value || [];
	const count = (key) => list.filter(VIEWS[key]).length;
	return [
		{ key: "all", label: "All users", count: list.length },
		{ key: "active", label: "Active", count: count("active") },
		{ key: "disabled", label: "Disabled", count: count("disabled") },
		{ key: "admins", label: "See all data", count: count("admins") },
		{ key: "noaccess", label: "No data access", count: count("noaccess") },
	];
});

const roleOptions = computed(() => {
	const roles = new Set();
	for (const u of users.value || []) u.roles.forEach((r) => roles.add(r));
	return [
		{ label: "All roles", value: "" },
		...[...roles].sort().map((r) => ({ label: r, value: r })),
	];
});

const filtered = computed(() => {
	const q = search.value.trim().toLowerCase();
	return (users.value || []).filter(
		(u) =>
			VIEWS[view.value](u) &&
			(!roleFilter.value || u.roles.includes(roleFilter.value)) &&
			(!q || u.full_name.toLowerCase().includes(q) || u.email.toLowerCase().includes(q))
	);
});

const isFiltered = computed(() => !!(search.value || roleFilter.value || view.value !== "all"));
function clearFilters() {
	search.value = "";
	roleFilter.value = "";
	view.value = "all";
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
function addUser() {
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
/* Neutral surfaces only; the chosen tile is solid accent (house rule: colour
only to tell neighbours apart). Motion is transform/opacity. */
.ud-tiles {
	display: grid;
	grid-template-columns: repeat(5, minmax(0, 1fr));
	gap: 8px;
}
.ud-tile {
	display: flex;
	flex-direction: column;
	align-items: flex-start;
	gap: 2px;
	border: 1px solid var(--outline-gray-1, #ededed);
	border-radius: 10px;
	background: var(--surface-white, #fff);
	padding: 10px 14px;
	text-align: left;
	transition: background-color 120ms ease, border-color 120ms ease;
}
.ud-tile:hover {
	background: var(--surface-gray-1, #f8f8f8);
}
.ud-tile.selected {
	border-color: var(--ink-gray-9, #171717);
	background: var(--ink-gray-9, #171717);
}
.ud-tile-label {
	font-size: 12px;
	color: var(--ink-gray-5, #7c7c7c);
}
.ud-tile-value {
	font-size: 20px;
	font-weight: 600;
	line-height: 1.3;
	color: var(--ink-gray-9, #171717);
	font-variant-numeric: tabular-nums;
}
.ud-tile.selected .ud-tile-label {
	color: color-mix(in srgb, var(--surface-white, #fff) 70%, transparent);
}
.ud-tile.selected .ud-tile-value {
	color: var(--surface-white, #fff);
}

.ud-list {
	overflow: hidden;
	border: 1px solid var(--outline-gray-1, #ededed);
	border-radius: 10px;
	background: var(--surface-white, #fff);
}
.ud-head,
.ud-row {
	display: grid;
	grid-template-columns: minmax(220px, 2.2fr) minmax(160px, 2fr) minmax(120px, 1.3fr) 100px 90px;
	align-items: center;
	gap: 16px;
	padding: 10px 16px;
}
.ud-head {
	border-bottom: 1px solid var(--outline-gray-1, #ededed);
	background: var(--surface-gray-1, #f8f8f8);
	font-size: 12px;
	color: var(--ink-gray-5, #7c7c7c);
}
.ud-row {
	width: 100%;
	border-bottom: 1px solid var(--outline-gray-1, #ededed);
	text-align: left;
	font-size: 13px;
	color: var(--ink-gray-8, #383838);
	transition: background-color 120ms ease;
}
.ud-row:last-child {
	border-bottom: 0;
}
button.ud-row:hover,
.ud-row.current {
	background: var(--surface-gray-1, #f8f8f8);
}
.ud-row.disabled .ud-person,
.ud-row.disabled .ud-roles {
	opacity: 0.55;
}
.ud-person {
	display: flex;
	min-width: 0;
	align-items: center;
	gap: 12px;
}
.ud-roles {
	display: flex;
	min-width: 0;
	flex-wrap: wrap;
	gap: 4px;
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
.ud-cell-label {
	display: none;
}
.ud-status {
	display: flex;
	align-items: center;
	gap: 6px;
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

/* Phones: tiles scroll sideways, rows become stacked cards */
@media (max-width: 767px) {
	.ud-tiles {
		display: flex;
		overflow-x: auto;
		scrollbar-width: none;
	}
	.ud-tile {
		min-width: 120px;
		flex-shrink: 0;
	}
	.ud-head {
		display: none;
	}
	.ud-row {
		grid-template-columns: 1fr auto;
		gap: 8px 12px;
		padding: 12px 14px;
	}
	.ud-person {
		grid-column: 1 / 2;
	}
	.ud-status {
		grid-column: 2 / 3;
		grid-row: 1;
	}
	.ud-roles,
	.ud-access,
	.ud-login {
		grid-column: 1 / -1;
		padding-left: 52px;
	}
	.ud-cell-label {
		display: inline;
		margin-right: 6px;
		color: var(--ink-gray-5, #7c7c7c);
	}
}
</style>
