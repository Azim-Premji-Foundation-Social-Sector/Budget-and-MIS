<template>
	<!-- Header bar, same design as the Janadhikara app: brand (when there's
  no sidebar) and the breadcrumb trail on the left; search, theme toggle,
  the assistant and the account menu on the right. The breadcrumb trail is
  derived fresh from the current route + pageTitle on every render. -->
	<div
		class="relative z-10 flex h-11 flex-shrink-0 items-center gap-4 border-b border-outline-gray-1 bg-surface-white px-5"
	>
		<div class="flex min-w-0 flex-1 items-center gap-2">
			<!-- No module open -> AppLayout.vue doesn't mount the sidebar, so the
      logo and app name (normally in the sidebar header) ride here instead.
      A plain link to Home. -->
			<router-link
				v-if="!activeModule"
				:to="{ name: 'Home' }"
				class="flex min-w-0 flex-shrink-0 items-center gap-2.5 rounded-lg px-2 py-1.5 duration-150 ease-in-out hover:bg-surface-gray-1"
				aria-label="Home"
			>
				<img
					v-if="typeof logo === 'string'"
					:src="logo"
					class="h-7 max-w-[7rem] flex-shrink-0 object-contain object-left"
					alt="Logo"
				/>
				<span class="navbar-brand-bold navbar-brand-title truncate text-ink-gray-8">{{
					appTitle
				}}</span>
			</router-link>
			<span
				v-if="!activeModule && route.name !== 'Home'"
				class="h-6 w-px flex-shrink-0 bg-outline-gray-3"
			/>
			<!-- Breadcrumb trail: ancestors muted (darken on hover), current page
      in strong gray, a light "/" between them. Not shown on Home. -->
			<nav
				v-if="route.name !== 'Home' && breadcrumbItems.length > 1"
				class="navbar-crumbs flex min-w-0 items-center font-medium"
			>
				<template v-for="(crumb, idx) in breadcrumbItems" :key="idx">
					<span
						v-if="idx > 0"
						class="mx-1 flex-shrink-0 text-ink-gray-4"
						aria-hidden="true"
						>/</span
					>
					<!-- Every step is a link. The current page (last step) links to
          itself - e.g. back to a list's first page or the guide's index -
          and keeps the strong colour. -->
					<router-link
						:to="crumb.route || route.fullPath"
						class="inline-flex min-w-0 items-center rounded px-0.5 py-1"
						:class="
							idx < breadcrumbItems.length - 1
								? 'flex-shrink-0 text-ink-gray-5 hover:text-ink-gray-7'
								: 'text-ink-gray-9 hover:text-ink-gray-7'
						"
						:aria-current="idx === breadcrumbItems.length - 1 ? 'page' : undefined"
					>
						<LucideIcon
							v-if="crumb.home"
							name="house"
							class="relative -top-px mr-1 h-4 w-4 flex-shrink-0"
						/>
						<span class="truncate">{{ crumb.label }}</span>
					</router-link>
				</template>
			</nav>
		</div>

		<div class="flex flex-shrink-0 items-center gap-2">
			<!-- Opens the Cmd/Ctrl+K command palette (it also listens for the
      shortcut itself). -->
			<Button
				variant="ghost"
				size="sm"
				icon="lucide-search"
				tooltip="Search"
				aria-label="Search"
				@click="openCommandPalette"
			/>
			<!-- Frappe Flow: opens Flow's own chat panel.
      Only shown when Frappe loaded Flow's launcher for this user (see
      data/flow.js). Ctrl/Cmd+I toggles the same panel. -->
			<AppTooltip v-if="flowAvailable" :text="`${botName} · Ctrl+I`">
				<button
					type="button"
					class="flow-btn flex items-center gap-1.5 rounded-full border border-outline-gray-2 bg-surface-gray-1 py-1 pl-1.5 pr-2.5 text-ink-gray-8 duration-150 ease-in-out hover:border-outline-gray-3 hover:bg-surface-gray-2"
					:aria-label="`Open ${botName}`"
					@click="openFlow"
				>
					<span
						class="flex h-6 w-6 items-center justify-center rounded-full bg-gray-900 text-white dark:bg-gray-100 dark:text-gray-900"
					>
						<LucideIcon name="sparkles" class="flow-sparkle h-3.5 w-3.5" />
					</span>
					<span :key="botName" class="flow-label text-sm font-medium">{{
						botName
					}}</span>
				</button>
			</AppTooltip>
			<!-- AI assistant shortcut, only when the admin has enabled it. -->
			<AppTooltip v-if="assistantConfigResource.data?.enabled" :text="`Ask ${botName}`">
				<button
					type="button"
					class="assistant-nav-trigger relative flex items-center gap-1.5 rounded-full border border-outline-gray-2 bg-surface-gray-1 py-1 pl-1.5 pr-2.5 text-ink-gray-8 duration-150 ease-in-out hover:border-outline-gray-3 hover:bg-surface-gray-2"
					:aria-label="`Ask ${botName}`"
					@click="toggleAssistant"
				>
					<span
						class="assistant-nav-badge relative flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full bg-gray-100 dark:bg-gray-800"
					>
						<AuditorIcon class="assistant-nav-icon relative h-3.5 w-3.5" />
					</span>
					<span class="text-sm font-medium">{{ botName }}</span>
				</button>
			</AppTooltip>
			<!-- Modules: every module, grouped as they were on the old Home page
      (data/moduleMenu.js). Home itself is the Explore view now. -->
			<Button
				variant="ghost"
				size="sm"
				tooltip="Menu"
				aria-label="Menu"
				:aria-expanded="modulesOpen"
				@click="modulesOpen = true"
			>
				<LucideIcon name="menu" class="h-4 w-4" />
			</Button>
		</div>
		<!-- Menu: a right-hand side panel. Account and close on top, all modules in one list with a divider between groups, and Reload / Clear
      Cache / Logout pinned at the bottom. Click outside, Esc or a module
      closes it. -->
		<Teleport to="body">
			<Transition name="modules-panel">
				<div
					v-if="modulesOpen"
					class="fixed inset-0 z-50 flex justify-end"
					@keydown.esc="modulesOpen = false"
				>
					<div class="absolute inset-0 bg-black/30" @click="modulesOpen = false" />
					<aside
						class="modules-panel-body relative z-10 flex h-full w-[26rem] max-w-[92vw] flex-col border-l border-outline-gray-1 bg-surface-white shadow-xl"
						role="dialog"
						aria-label="Menu"
					>
						<div class="flex flex-shrink-0 items-center gap-3 px-4 py-3">
							<Avatar
								:image="avatarUrl"
								:label="userName"
								size="lg"
								class="flex-shrink-0"
							/>
							<div class="min-w-0 flex-1">
								<p class="truncate text-sm font-semibold text-ink-gray-9">
									{{ userName }}
								</p>
								<p class="truncate text-xs text-ink-gray-5">
									{{ userEmail }}
								</p>
							</div>
							<Button
								variant="ghost"
								size="sm"
								aria-label="Close"
								@click="modulesOpen = false"
							>
								<LucideIcon name="x" class="h-4 w-4" />
							</Button>
						</div>

						<div
							class="min-h-0 flex-1 overflow-y-auto border-t border-outline-gray-1 p-2"
						>
							<!-- Dashboard (the Home page) first, then the module groups. -->
							<button
								type="button"
								class="menu-row flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left text-sm"
								:class="
									route.name === 'Home'
										? 'menu-row-active'
										: 'text-ink-gray-8 hover:bg-surface-gray-2'
								"
								:aria-current="route.name === 'Home' ? 'page' : undefined"
								@click="goHome"
							>
								<LucideIcon name="house" class="h-4 w-4 flex-shrink-0" />
								<span class="min-w-0 flex-1 truncate">Dashboard</span>
							</button>
							<template v-for="(g, gi) in moduleGroups" :key="g.key">
								<div
									class="mx-3 my-2 border-t border-outline-gray-2"
									role="separator"
								/>
								<div
									class="px-3 pb-1 pt-1.5 text-xs font-medium uppercase tracking-wide text-ink-gray-5"
								>
									{{ g.label }}
								</div>
								<button
									v-for="i in g.items"
									:key="i.key"
									type="button"
									class="menu-row flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left text-sm"
									:class="
										i.isActive?.()
											? 'menu-row-active'
											: 'text-ink-gray-8 hover:bg-surface-gray-2'
									"
									:aria-current="i.isActive?.() ? 'page' : undefined"
									@click="openModule(i)"
								>
									<LucideIcon
										:name="i.icon || 'layout-grid'"
										class="h-4 w-4 flex-shrink-0"
									/>
									<span class="min-w-0 flex-1 truncate">{{ i.label }}</span>
								</button>
							</template>
						</div>

						<div
							class="flex flex-shrink-0 items-center gap-1 border-t border-outline-gray-1 px-3 py-2 pb-[calc(0.5rem+env(safe-area-inset-bottom))]"
						>
							<button
								v-for="a in accountActions"
								:key="a.label"
								type="button"
								class="flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-sm text-ink-gray-7 duration-150 ease-in-out hover:bg-surface-gray-2"
								:class="a.label === 'Logout' ? 'ml-auto' : ''"
								@click="runAccountAction(a)"
							>
								<LucideIcon :name="a.icon" class="h-4 w-4" />
								{{ a.label }}
							</button>
						</div>
					</aside>
				</div>
			</Transition>
		</Teleport>
	</div>

	<ProfileSettingsModal v-model="profileModalOpen" />

	<AppCommandPalette @select="handleCommandSelect" />
</template>

<style scoped>
/* Flow button: gentle entrance, sparkle twinkle, label fades in when the name loads/changes */
.flow-btn {
	animation: flow-pop 0.35s cubic-bezier(0.34, 1.56, 0.64, 1) both;
}
@media (hover: hover) and (pointer: fine) {
	.flow-btn:hover .flow-sparkle {
		animation: flow-twinkle 0.7s ease-in-out;
	}
}
.flow-label {
	display: inline-block;
	animation: flow-label-in 0.3s ease-out both;
}
@keyframes flow-pop {
	from {
		opacity: 0;
		transform: scale(0.85);
	}
	to {
		opacity: 1;
		transform: scale(1);
	}
}
@keyframes flow-twinkle {
	0%,
	100% {
		transform: rotate(0) scale(1);
	}
	40% {
		transform: rotate(18deg) scale(1.25);
	}
	70% {
		transform: rotate(-10deg) scale(1.1);
	}
}
@keyframes flow-label-in {
	from {
		opacity: 0;
		transform: translateX(-4px);
	}
	to {
		opacity: 1;
		transform: translateX(0);
	}
}
@media (prefers-reduced-motion: reduce) {
	.flow-btn,
	.flow-label,
	.flow-btn:hover .flow-sparkle {
		animation: none;
	}
}
/* Breadcrumb trail at 14px, matching Janadhikara's header (set here
rather than via text-base, which index.css tightens for chrome text). */
.navbar-crumbs {
	font-size: 0.8125rem;
	line-height: 1.25rem;
}

/* frappe-ui's Tailwind preset bundles its own font-weight into every
text-size utility (text-sm here included - see its tailwind/plugin.js
fontSize scale), so a plain `font-bold`/`font-semibold` utility loses to
the same-specificity `text-sm` utility sitting right next to it in the
compiled stylesheet (same issue already worked around this way on the
login page - see Login.vue's own .login-app-name). A dedicated class
sidesteps that cascade-order fight entirely. */
.navbar-brand-bold {
	font-weight: 700;
}

/* The app name is the primary brand label on this bar - a plain text-sm/
text-base utility class here would now resolve to index.css's own tightened
0.8125rem density step, same as every other secondary bit of chrome text,
reading as too thin/small next to the "Budi" AI-assistant label at the same
visual position on an adjacent page. Sized explicitly instead of riding
whatever the shared text-sm/text-base step happens to be. */
.account-name {
	font-size: 0.8125rem;
	font-weight: 600;
	line-height: 1.25rem;
}
.account-first-name {
	font-size: 0.8125rem;
	font-weight: 500;
}

.navbar-brand-title {
	font-size: 0.8125rem;
}

/* A breathing ring around the badge circle PLUS a gentle pulse on the
icon glyph itself - the first pass (ring alone) was too subtle to notice
in a quick glance at the navbar, so this pairs it with a second, slower
cue on the icon so the shortcut reads as "alive" even if the ring's own
expand-and-fade is missed. */
.assistant-nav-badge::after {
	content: "";
	position: absolute;
	inset: -3px;
	border-radius: 9999px;
	background: linear-gradient(135deg, #818cf8, #c084fc, #f472b6);
	animation: assistant-nav-ping 1.8s ease-out infinite;
	pointer-events: none;
}

.assistant-nav-icon {
	animation: assistant-nav-pulse 1.8s ease-in-out infinite;
}

@keyframes assistant-nav-ping {
	0% {
		opacity: 0.6;
		transform: scale(1);
	}
	100% {
		opacity: 0;
		transform: scale(1.9);
	}
}

@keyframes assistant-nav-pulse {
	0%,
	100% {
		transform: scale(1);
	}
	50% {
		transform: scale(1.15);
	}
}

@media (prefers-reduced-motion: reduce) {
	.assistant-nav-badge::after,
	.assistant-nav-icon {
		animation: none;
	}
}
.modules-panel-enter-active,
.modules-panel-leave-active {
	transition: opacity 0.18s ease;
}
.modules-panel-enter-active .modules-panel-body,
.modules-panel-leave-active .modules-panel-body {
	transition: transform 0.18s ease;
}
.modules-panel-enter-from,
.modules-panel-leave-to {
	opacity: 0;
}
.modules-panel-enter-from .modules-panel-body,
.modules-panel-leave-to .modules-panel-body {
	transform: translateX(100%);
}
/* The page you are on in the menu: a soft accent fill and a bar on the left. */
.menu-row {
	position: relative;
	transition: background-color 0.15s ease;
}
.menu-row-active {
	background: var(--surface-blue-1, #eff6ff);
	color: var(--ink-blue-3, #1d4ed8);
	font-weight: 600;
}
.menu-row-active::before {
	content: "";
	position: absolute;
	left: 0;
	top: 20%;
	bottom: 20%;
	width: 3px;
	border-radius: 0 3px 3px 0;
	background: currentColor;
}
</style>

<script setup>
import { computed, defineAsyncComponent, h, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { Avatar, Button } from "frappe-ui";
import LucideIcon from "@/components/LucideIcon.vue";
import AppTooltip from "@/components/AppTooltip.vue";
import AuditorIcon from "@/components/AuditorIcon.vue";
import AppCommandPalette from "@/components/AppCommandPalette.vue";
import { pageTitle } from "@/data/pageTitle";
import { brandingResource, defaultAppIcon } from "@/data/branding";
import { activeModule } from "@/data/activeModule";
import { findModuleByRoute, findModuleByPageRoute, isSidebarModule } from "@/data/modules";
import { session, logoutResource } from "@/data/session";
import { openCommandPalette } from "@/data/commandPalette";
import { assistantConfigResource, toggleAssistant } from "@/data/aiAssistant";
import { useGravatarUrl } from "@/utils/gravatar";
import { appConfigResource } from "@/data/appConfig";
import { flowAvailable, openFlow } from "@/data/flow";
import { useModuleMenu } from "@/data/moduleMenu";
import { profileModalOpen } from "@/data/profileModal";

const route = useRoute();
const router = useRouter();

// ProfileSettingsModal (and the Settings doctype panel / DynamicField /
// LinkField it drags in underneath) only ever renders once opened (its
// Dialog is v-model gated) - deferring the import the same way AppLayout.vue
// defers AiAssistant keeps that whole subtree out of the shared shell chunk
// until a user actually opens Settings.
const ProfileSettingsModal = defineAsyncComponent(() =>
	import("@/components/ProfileSettingsModal.vue")
);

// userGuideContent.js is ~60kB of guide text/body content that only the
// User Guide page itself actually needs - TopNavbar previously imported it
// statically just for this one topic-title lookup, which dragged the whole
// module into AppLayout's chunk (loaded on every single page, not just
// /user-guide). A dynamic import keeps it out of the app shell and only
// fetches it when a user guide topic route is actually open.
const guideTopicTitle = ref("");
watch(
	() => (route.name === "UserGuide" ? route.params.topicId : null),
	async (topicId) => {
		if (!topicId) {
			guideTopicTitle.value = "";
			return;
		}
		const { GUIDE_SECTIONS } = await import("@/data/userGuideContent");
		guideTopicTitle.value = GUIDE_SECTIONS.find((s) => s.id === topicId)?.title || "";
	},
	{ immediate: true }
);

function handleCommandSelect(item) {
	if (item.onClick) {
		item.onClick();
	} else if (item.to) {
		router.push(item.to);
	}
}

// Same fallback precedence every other logo spot in the app uses - see
// AppSidebar.vue's own header computed for the identical pattern.
const logo = computed(() => brandingResource.data?.app_logo || defaultAppIcon.value);
const appTitle = computed(() => brandingResource.data?.app_title || "Budget MIS");
const botName = computed(() => assistantConfigResource.data?.bot_name || "Assistant");

// Falls back to a computed Gravatar when Frappe's own user_image isn't
// set - Avatar.vue's existing onError-to-initials fallback still covers
// the case where the email has no Gravatar either (that request itself
// 404s instead of serving Gravatar's mystery-person placeholder).
const userEmail = computed(() => session.user);
const gravatarUrl = useGravatarUrl(userEmail);
const avatarUrl = computed(() => session.user_image || gravatarUrl.value);

const userName = computed(() => session.full_name || session.user || "");
// Administrator's email is its own name - shown only once.
const showEmail = computed(() => !!session.user && session.user !== userName.value);
const firstName = computed(() => userName.value.split(" ")[0]);
// "Administrator access" badge: whoever may edit Master Settings (System
// Manager). Fetched once; get_app_config is cheap and not cache-keyed.
const isAdmin = computed(() => !!appConfigResource.data?.can_manage_settings);
onMounted(() => {
	if (!appConfigResource.data && !appConfigResource.loading) appConfigResource.fetch();
});

// The Modules menu: one group per section, each module with its own icon.
const { groups: moduleGroups } = useModuleMenu();
const modulesOpen = ref(false);
const goHome = () => {
	modulesOpen.value = false;
	router.push({ name: "Home" });
};
const openModule = (item) => {
	modulesOpen.value = false;
	item.onClick();
};
watch(
	() => route.fullPath,
	() => (modulesOpen.value = false)
);
onMounted(() => {
	window.addEventListener("keydown", (e) => {
		if (e.key === "Escape") modulesOpen.value = false;
	});
});

// Account and app actions shown at the bottom of the menu panel.
const accountActions = [
	{ label: "Reload", icon: "rotate-cw", onClick: () => window.location.reload() },
	{ label: "Logout", icon: "log-out", onClick: () => logoutResource.submit() },
];
const runAccountAction = (a) => {
	if (!a.keepOpen) modulesOpen.value = false;
	a.onClick();
};

// Static label per named route, for anything that doesn't set pageTitle
// itself (DoctypeList/DoctypeForm set it dynamically once their record/
// doctype metadata loads - see data/pageTitle.js) - mirrors MobileShell.vue's
// own ROUTE_LABELS map so desktop and mobile always agree on a page's title.
const ROUTE_LABELS = {
	Home: "Home",
	BudgetSummary: "Budget Summary",
	FoundationConsolidated: "Foundation - Consolidated Budget",
	MonthlyMis: "Monthly MIS",
	ErpActuals: "ERP Actuals",
	BudgetVsActual: "Budget vs Actual",
};
const title = computed(() => pageTitle.value || ROUTE_LABELS[route.name] || route.name || "");

// Breadcrumb trail, one step per level like Janadhikara's: Home, then the
// module (for a sidebar module such as Settings & Master Data), then the
// list, then the record. Every step but the last links to its own page.
// Always derived fresh from the route + pageTitle (never cached).
const home = { label: "Home", route: { name: "Home" }, home: true };

// A sidebar module has no page of its own - its step opens the module's
// first item, the same place its Home tile opens.
function moduleStep(mod) {
	if (!mod || !isSidebarModule(mod)) return null;
	const first = mod.doctypes?.[0];
	if (!first) return { label: mod.label };
	return {
		label: mod.label,
		route: first.page_route
			? { name: first.page_route }
			: { name: "DoctypeList", params: { doctypeRoute: first.route } },
	};
}

const breadcrumbItems = computed(() => {
	if (route.name === "Home") return [home];

	if (
		route.name === "DoctypeList" ||
		route.name === "DoctypeForm" ||
		route.name === "DoctypeNew"
	) {
		const doctypeRoute = route.params.doctypeRoute;
		const item = findModuleByRoute(doctypeRoute);
		// The sidebar's label for this list, else the DocType name.
		const listLabel =
			item?.label || route.meta.resolvedDoctype || item?.doctype_name || doctypeRoute;
		const trail = [home];
		const mod = moduleStep(item?.module);
		if (mod) trail.push(mod);
		const listRoute = { name: "DoctypeList", params: { doctypeRoute } };
		if (route.name === "DoctypeList") {
			trail.push({ label: listLabel, route: listRoute });
			return trail;
		}
		trail.push({ label: listLabel, route: listRoute });
		trail.push({
			label:
				route.name === "DoctypeNew"
					? `New ${listLabel}`
					: pageTitle.value || route.params.name,
		});
		return trail;
	}

	// /user-guide/:topicId - Home / User Guide / topic.
	if (route.name === "UserGuide" && route.params.topicId) {
		return [
			home,
			{ label: "User Guide", route: { name: "UserGuide" } },
			{ label: guideTopicTitle.value || route.params.topicId },
		];
	}

	// A page (Budget Summary, Monthly MIS, ...). Inside a sidebar module it
	// gets the module step too: Home / module / page.
	const pageItem = findModuleByPageRoute(route.name);
	const mod = moduleStep(pageItem?.module);
	return mod ? [home, mod, { label: title.value }] : [home, { label: title.value }];
});
</script>

<style>
/* The account menu is portaled out of this component, so these rules
can't be scoped. frappe-ui fixes every group-label row at h-7 (28px);
the account header is taller, so let that one row size itself (it
otherwise overflowed onto the items below), and give the menu a fixed,
comfortable width so the header fits inside its padding. */
[data-slot="group-label"]:has(> .account-header),
[data-slot="group-label"]:has(.account-header) {
	height: auto;
	padding: 0 0 0.25rem;
}
.dropdown-content:has(.account-header) {
	width: 16.5rem;
}
</style>
