import { computed } from "vue";
import { useRoute } from "vue-router";
import { modulesResource, isSidebarModule } from "@/data/modules";
import { MODULE_GROUPS } from "@/data/moduleMenu";

// Where a direct module's destination lives, as a router location (or an
// external URL). Mirrors moduleMenu.js's openDirect.
function directTarget(direct, label) {
	if (direct.type === "Page")
		return {
			to: { name: direct.page_route, query: label ? { tileLabel: label } : undefined },
		};
	if (direct.type === "DocType")
		return { to: { name: "DoctypeList", params: { doctypeRoute: direct.route } } };
	if (direct.type === "URL") return { href: direct.url };
	return null;
}

/**
 * The signed-in user's navigation for the desktop sidebar: every module the
 * server returned (already role-filtered), in the same sections as the
 * Modules menu (MODULE_GROUPS). A "sidebar module" is an accordion folder
 * holding its pages/doctypes; a "direct" module is a single row.
 *
 * Returns `sections: [{ key, label, entries }]`, entry kinds being
 * `leaf` (router link), `external` (new-tab link) or `group` (folder).
 */
export function useNavEntries() {
	const route = useRoute();

	function leafActive(direct) {
		if (direct.type === "Page") return route.name === direct.page_route;
		if (direct.type === "DocType")
			return !!route.params.doctypeRoute && route.params.doctypeRoute === direct.route;
		return false;
	}

	function toItem(mod, item) {
		return item.page_route
			? {
					label: item.label || item.page_route,
					iconName: item.icon || mod.icon || "file-text",
					to: { name: item.page_route },
					isActive: route.name === item.page_route,
			  }
			: {
					label: item.label || item.doctype_name,
					iconName: item.icon || mod.icon || "file-text",
					to: { name: "DoctypeList", params: { doctypeRoute: item.route } },
					isActive:
						!!route.params.doctypeRoute && route.params.doctypeRoute === item.route,
			  };
	}

	function toEntry(mod) {
		if (isSidebarModule(mod)) {
			const items = (mod.doctypes || []).map((d) => toItem(mod, d));
			if (!items.length) return null;
			return {
				kind: "group",
				key: "mod-" + mod.name,
				label: mod.label,
				iconName: mod.icon || "folder",
				items,
				isActive: items.some((i) => i.isActive),
			};
		}
		const direct = mod.direct;
		if (!direct) return null;
		// The Dashboard is Home now (a separate row above the sections). A
		// role whose Dashboard opens Budget vs Actual already has that item.
		if (mod.name === "budget_dashboard") return null;
		const target = directTarget(direct, mod.label);
		if (!target) return null;
		return {
			kind: target.href ? "external" : "leaf",
			key: "direct-" + mod.name,
			label: mod.label,
			iconName: mod.icon || "layout-grid",
			isActive: leafActive(direct),
			...target,
		};
	}

	// A section marked `folder` (Reports) folds its single-page rows into one
	// accordion folder, the way a sidebar module's pages are grouped.
	function asFolder(g, entries) {
		const items = entries.filter((e) => e.kind === "leaf");
		if (items.length < 2 || items.length !== entries.length) return entries;
		return [
			{
				kind: "group",
				key: "section-" + g.key,
				label: g.label,
				iconName: g.folder.icon || "folder",
				items,
				isActive: items.some((i) => i.isActive),
			},
		];
	}

	const allSections = computed(() => {
		const mods = modulesResource.data || [];
		return MODULE_GROUPS.map((g) => {
			const entries = mods
				.filter((m) => g.modules.includes(m.name))
				.map(toEntry)
				.filter(Boolean);
			return {
				key: g.key,
				label: g.label,
				entries: g.folder ? asFolder(g, entries) : entries,
			};
		}).filter((s) => s.entries.length);
	});

	// Help (User Guide, Help & Support) is pinned above everything else.
	return {
		helpSection: computed(() => allSections.value.find((s) => s.key === "help") || null),
		sections: computed(() => allSections.value.filter((s) => s.key !== "help")),
	};
}
