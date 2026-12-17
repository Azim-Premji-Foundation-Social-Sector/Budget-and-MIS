import { ref } from "vue";

// Desktop sidebar state shared by DesktopSidebar.vue (which draws it) and
// TopNavbar.vue (which sizes its logo block to the same width, so the
// breadcrumbs start on the page content's left edge).
export const SIDEBAR_RAIL_WIDTH = "3.5rem";

// Open width in px: dragged by the handle on the sidebar's right edge between
// MIN and MAX, double-click resets; remembered per browser.
export const SIDEBAR_MIN_W = 220;
export const SIDEBAR_MAX_W = 400;
export const SIDEBAR_DEFAULT_W = 280;
const WIDTH_KEY = "budget-sidebar-width";

const clamp = (w) => Math.min(SIDEBAR_MAX_W, Math.max(SIDEBAR_MIN_W, Math.round(w)));
function readWidth() {
	try {
		const v = Number(localStorage.getItem(WIDTH_KEY));
		return v ? clamp(v) : SIDEBAR_DEFAULT_W;
	} catch {
		return SIDEBAR_DEFAULT_W;
	}
}
export const sidebarWidth = ref(readWidth());
export function setSidebarWidth(w, save = true) {
	sidebarWidth.value = clamp(w);
	if (!save) return;
	try {
		localStorage.setItem(WIDTH_KEY, String(sidebarWidth.value));
	} catch {
		// Storage blocked (private mode): the width lasts for this page only.
	}
}

// Always starts collapsed to the icon rail on page load (by request); the
// Expand button opens it until the next reload. Not persisted on purpose.
export const sidebarCollapsed = ref(true);
export function toggleSidebar() {
	sidebarCollapsed.value = !sidebarCollapsed.value;
}

// True while the mouse rests on the collapsed rail: DesktopSidebar draws it
// open (pushing the page) and TopNavbar widens its logo block to match.
export const sidebarHover = ref(false);
