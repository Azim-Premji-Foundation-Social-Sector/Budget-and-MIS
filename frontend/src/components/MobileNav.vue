<template>
	<!-- Phone bottom bar: Home, Modules, Budi, Search, Profile. Search opens the same
  command palette as the desktop top bar (every page and every Settings &
  Master Data list), so it also replaces the old Menu drawer. -->
	<!-- Floating capsule: inset from the edges and the home indicator, translucent
  so the page scrolls underneath it (MobileShell pads <main> to clear it). -->
	<nav
		class="floating-nav fixed inset-x-3 bottom-[calc(env(safe-area-inset-bottom)+0.5rem)] z-30 flex items-stretch justify-around gap-0.5 rounded-full p-1 dark:!border-white/10 dark:!bg-gray-800/70 dark:!shadow-[0_8px_24px_rgb(0_0_0/0.5)] dark:motion-reduce:!bg-gray-800"
		aria-label="Primary"
	>
		<router-link
			:to="{ name: 'Home' }"
			class="nav-item"
			:class="route.name === 'Home' && !anyOpen ? ACTIVE : IDLE"
		>
			<LucideIcon name="house" class="h-5 w-5" />
			Home
		</router-link>

		<!-- Modules: every module, grouped as on the old Home page
		(data/moduleMenu.js). Home itself is the Explore view now. -->
		<button
			v-if="moduleGroups.length"
			type="button"
			class="nav-item"
			:class="showModules ? ACTIVE : IDLE"
			@click="showModules = true"
		>
			<LucideIcon name="layout-grid" class="h-5 w-5" />
			Modules
		</button>

		<!-- Budi via Frappe Flow (same availability check as the desktop top
		bar's button): opens Flow's own chat panel. -->
		<button
			v-if="flowAvailable"
			type="button"
			class="nav-item assistant-nav-item"
			:class="IDLE"
			@click="openFlow"
		>
			<span class="assistant-nav-badge relative flex h-5 w-5 items-center justify-center">
				<LucideIcon name="sparkles" class="h-5 w-5" />
			</span>
			{{ botName }}
		</button>

		<button
			v-else-if="assistantConfigResource.data?.enabled"
			type="button"
			class="nav-item assistant-nav-item"
			:class="assistantState.visible ? ACTIVE : IDLE"
			@click="toggleAssistant"
		>
			<span class="assistant-nav-badge relative flex h-5 w-5 items-center justify-center">
				<AuditorIcon class="h-5 w-5" />
			</span>
			{{ botName }}
		</button>

		<button
			type="button"
			class="nav-item"
			:class="showCommandPalette ? ACTIVE : IDLE"
			@click="openCommandPalette"
		>
			<LucideIcon name="search" class="h-5 w-5" />
			Search
		</button>

		<button
			type="button"
			class="nav-item"
			:class="showProfile ? ACTIVE : IDLE"
			@click="showProfile = true"
		>
			<Avatar :image="avatarUrl" :label="userName" size="xs" class="!h-5 !w-5" />
			Profile
		</button>
	</nav>

	<!-- Modules sheet: the same grouped-sheet look as Profile below. -->
	<Transition name="sheet-overlay">
		<div
			v-if="showModules"
			class="fixed inset-0 z-40 bg-black/30 backdrop-blur-sm"
			@click.self="showModules = false"
		>
			<Transition name="sheet" appear>
				<div
					v-if="showModules"
					class="absolute inset-x-0 bottom-0 max-h-[92dvh] overflow-y-auto overscroll-contain rounded-t-[1.75rem] bg-gray-100 px-4 pb-[calc(env(safe-area-inset-bottom)+1rem)] pt-2.5 shadow-2xl dark:bg-gray-900"
					role="dialog"
					aria-label="Modules"
				>
					<div
						class="mx-auto mb-3 h-1.5 w-10 rounded-full bg-gray-300 dark:bg-gray-700"
					/>
					<section v-for="g in moduleGroups" :key="g.key" class="mt-4 first:mt-0">
						<p
							class="px-3 pb-1.5 text-xs font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400"
						>
							{{ g.label }}
						</p>
						<div class="overflow-hidden rounded-2xl bg-white dark:bg-gray-800">
							<template v-for="(item, i) in g.items" :key="item.key">
								<div v-if="i" class="ml-14 h-px bg-gray-100 dark:bg-gray-700" />
								<button
									type="button"
									class="sheet-row flex w-full items-center gap-3 px-3 py-2.5 text-left text-sm text-gray-900 dark:text-gray-100"
									@click="runModule(item)"
								>
									<span
										class="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg bg-gray-500 text-white"
									>
										<LucideIcon
											:name="item.icon || 'layout-grid'"
											class="h-[1.0625rem] w-[1.0625rem]"
										/>
									</span>
									<span class="min-w-0 flex-1">
										<span class="block">{{ item.label }}</span>
										<span
											v-if="MODULE_BLURBS[item.name]"
											class="block truncate text-xs text-gray-500 dark:text-gray-400"
											>{{ MODULE_BLURBS[item.name] }}</span
										>
									</span>
									<LucideIcon
										:name="item.external ? 'external-link' : 'chevron-right'"
										class="h-4 w-4 text-gray-300 dark:text-gray-600"
									/>
								</button>
							</template>
						</div>
					</section>
				</div>
			</Transition>
		</div>
	</Transition>

	<!-- Profile sheet: an iOS-Settings-style grouped sheet. A profile card on
	top, then inset grouped lists with tinted icon tiles, and Logout as its
	own separate card at the bottom. -->
	<Transition name="sheet-overlay">
		<div
			v-if="showProfile"
			class="fixed inset-0 z-40 bg-black/30 backdrop-blur-sm"
			@click.self="showProfile = false"
		>
			<Transition name="sheet" appear>
				<div
					v-if="showProfile"
					class="absolute inset-x-0 bottom-0 max-h-[92dvh] overflow-y-auto overscroll-contain rounded-t-[1.75rem] bg-gray-100 px-4 pb-[calc(env(safe-area-inset-bottom)+1rem)] pt-2.5 shadow-2xl dark:bg-gray-900"
					role="dialog"
					aria-label="Profile"
				>
					<div
						class="mx-auto mb-4 h-1.5 w-10 rounded-full bg-gray-300 dark:bg-gray-700"
					/>

					<!-- Profile card -->
					<div
						class="flex flex-col items-center rounded-2xl bg-white px-4 pb-4 pt-5 text-center dark:bg-gray-800"
					>
						<Avatar
							:image="avatarUrl"
							:label="userName"
							size="3xl"
							class="ring-4 ring-gray-100 dark:ring-gray-800"
						/>
						<p
							class="sheet-name mt-3 max-w-full truncate text-gray-900 dark:text-gray-100"
						>
							{{ userName }}
						</p>
						<p
							v-if="session.user"
							class="max-w-full truncate text-xs text-gray-500 dark:text-gray-400"
						>
							{{ session.user }}
						</p>
					</div>

					<!-- Grouped lists -->
					<div
						v-for="(group, gi) in profileGroups"
						:key="gi"
						class="mt-4 overflow-hidden rounded-2xl bg-white dark:bg-gray-800"
					>
						<template v-for="(item, i) in group" :key="item.label">
							<div v-if="i" class="ml-14 h-px bg-gray-100 dark:bg-gray-700" />
							<button
								type="button"
								class="sheet-row flex w-full items-center gap-3 px-3 py-2.5 text-left text-sm text-gray-900 dark:text-gray-100"
								@click="run(item)"
							>
								<span
									class="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg text-white"
									:class="item.tint"
								>
									<LucideIcon
										:name="item.icon"
										class="h-[1.0625rem] w-[1.0625rem]"
									/>
								</span>
								<span class="flex-1">{{ item.label }}</span>
								<LucideIcon
									name="chevron-right"
									class="h-4 w-4 text-gray-300 dark:text-gray-600"
								/>
							</button>
						</template>
					</div>

					<!-- Logout, its own card -->
					<div class="mt-4 overflow-hidden rounded-2xl bg-white dark:bg-gray-800">
						<button
							type="button"
							class="sheet-row flex w-full items-center justify-center gap-2 px-3 py-3 text-sm font-semibold text-red-600 dark:text-red-400"
							@click="run(logoutItem)"
						>
							<LucideIcon name="log-out" class="h-[1.0625rem] w-[1.0625rem]" />
							Logout
						</button>
					</div>
				</div>
			</Transition>
		</div>
	</Transition>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useRoute } from "vue-router";
import { Avatar } from "frappe-ui";
import LucideIcon from "@/components/LucideIcon.vue";
import AuditorIcon from "@/components/AuditorIcon.vue";
import { assistantState, assistantConfigResource, toggleAssistant } from "@/data/aiAssistant";
import { showCommandPalette, openCommandPalette } from "@/data/commandPalette";
import { session, logoutResource } from "@/data/session";
import { clearFrontendCache } from "@/data/clearCache";
import { openProfileSettings } from "@/data/profileModal";
import { appConfigResource } from "@/data/appConfig";
import { useGravatarUrl } from "@/utils/gravatar";
import { flowAvailable, openFlow } from "@/data/flow";
import { MODULE_BLURBS, useModuleMenu } from "@/data/moduleMenu";

const route = useRoute();
const showProfile = ref(false);
const showModules = ref(false);
const { groups: moduleGroups } = useModuleMenu();
function runModule(item) {
	showModules.value = false;
	item.onClick();
}

// Colours as Tailwind classes (dark mode included) rather than
// :global(.dark) rules in this scoped style block, which Vite's SFC
// compiler has mis-compiled before (see AppSidebar.vue).
const IDLE = "text-gray-600 dark:text-gray-400";
const ACTIVE = "font-semibold text-gray-900 bg-black/[0.06] dark:text-gray-100 dark:bg-white/10";

const botName = computed(() => assistantConfigResource.data?.bot_name || "Budi");
const anyOpen = computed(
	() =>
		assistantState.visible ||
		showCommandPalette.value ||
		showProfile.value ||
		showModules.value
);

const userName = computed(() => session.full_name || session.user || "");
const showEmail = computed(() => !!session.user && session.user !== userName.value);
const userEmail = computed(() => session.user);
const gravatarUrl = useGravatarUrl(userEmail);
const avatarUrl = computed(() => session.user_image || gravatarUrl.value);
const isAdmin = computed(() => !!appConfigResource.data?.can_manage_settings);

// Installed as an app (own window): Go to Desk would pull the window out
// of the app, so it's left out there.
const isStandalone =
	typeof window !== "undefined" &&
	(window.matchMedia?.("(display-mode: standalone)").matches ||
		window.navigator.standalone === true);

const profileGroups = computed(() => {
	const groups = [
		[
			{
				label: botName.value,
				icon: "sparkles",
				tint: "bg-violet-500",
				onClick: openFlow,
				hidden: !flowAvailable.value,
			},
			{
				label: "Profile Settings",
				icon: "user",
				tint: "bg-blue-500",
				onClick: openProfileSettings,
			},
			{
				label: "Go to Desk",
				icon: "layout-grid",
				tint: "bg-gray-500",
				onClick: () => window.open("/app", "_self"),
				hidden: isStandalone,
			},
		],
		[
			{
				label: "Reload",
				icon: "rotate-cw",
				tint: "bg-green-500",
				onClick: () => window.location.reload(),
			},
			{
				label: "Clear Cache",
				icon: "trash-2",
				tint: "bg-orange-500",
				onClick: clearFrontendCache,
			},
		],
	];
	return groups.map((g) => g.filter((i) => !i.hidden)).filter((g) => g.length);
});

const logoutItem = { onClick: () => logoutResource.submit() };

function run(item) {
	showProfile.value = false;
	item.onClick();
}

onMounted(() => {
	if (!appConfigResource.data && !appConfigResource.loading) appConfigResource.fetch();
});

// Navigating or opening the assistant / search closes the profile sheet.
watch(
	() => route.fullPath,
	() => {
		showProfile.value = false;
		showModules.value = false;
	}
);
watch(
	() => assistantState.visible,
	(open) => {
		if (open) showProfile.value = showModules.value = false;
	}
);
watch(showCommandPalette, (open) => {
	if (open) showProfile.value = showModules.value = false;
});
</script>

<style scoped>
.floating-nav {
	background: rgb(255 255 255 / 0.72);
	-webkit-backdrop-filter: blur(20px) saturate(180%);
	backdrop-filter: blur(20px) saturate(180%);
	border: 1px solid rgb(255 255 255 / 0.6);
	box-shadow: 0 8px 24px rgb(0 0 0 / 0.12), 0 1px 3px rgb(0 0 0 / 0.08);
}
@media (prefers-reduced-transparency: reduce) {
	.floating-nav {
		background: #fff;
		-webkit-backdrop-filter: none;
		backdrop-filter: none;
	}
}

.nav-item {
	display: flex;
	flex: 1 1 0%;
	min-width: 0;
	min-height: 2.75rem;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 0.125rem;
	border-radius: 9999px;
	font-size: 0.75rem;
	line-height: 1rem;
	transition: color 0.15s ease, background-color 0.2s ease, transform 0.1s ease-out;
	touch-action: manipulation;
	-webkit-tap-highlight-color: transparent;
	user-select: none;
	-webkit-user-select: none;
}
/* Respond on press, not release. */
.nav-item:active {
	transform: scale(0.94);
}

.sheet-name {
	font-size: 1rem;
	font-weight: 600;
	line-height: 1.375rem;
}

.sheet-overlay-enter-active,
.sheet-overlay-leave-active {
	transition: opacity 0.2s ease;
}
.sheet-overlay-enter-from,
.sheet-overlay-leave-to {
	opacity: 0;
}
.sheet-enter-active,
.sheet-leave-active {
	transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1);
}
.sheet-row {
	touch-action: manipulation;
	user-select: none;
	-webkit-user-select: none;
	transition: background-color 100ms ease-out;
}
.sheet-row:active {
	background-color: rgb(0 0 0 / 0.05);
}
.sheet-enter-from,
.sheet-leave-to {
	transform: translateY(100%);
}

/* Budi's icon breathes softly to invite a tap (not a hard blink, which
reads as an error). */
.assistant-nav-item .assistant-nav-badge {
	animation: assistant-nav-breathe 2.4s ease-in-out infinite;
}
.assistant-nav-badge::after {
	content: "";
	position: absolute;
	inset: -3px;
	border-radius: 9999px;
	border: 1.5px solid #6366f1;
	animation: assistant-nav-ping 2.4s ease-out infinite;
	pointer-events: none;
}
@keyframes assistant-nav-breathe {
	0%,
	100% {
		transform: scale(1);
	}
	50% {
		transform: scale(1.12);
	}
}
@keyframes assistant-nav-ping {
	0% {
		opacity: 0.6;
		transform: scale(1);
	}
	100% {
		opacity: 0;
		transform: scale(1.5);
	}
}
@media (prefers-reduced-motion: reduce) {
	.assistant-nav-badge,
	.assistant-nav-badge::after,
	.nav-item,
	.sheet-enter-active,
	.sheet-leave-active {
		animation: none;
		transition: none;
	}
}
</style>
