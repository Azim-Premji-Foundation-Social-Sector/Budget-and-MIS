// Copyright (c) 2025, Augustin Moses and contributors
// For license information, please see license.txt

frappe.ui.form.on("Finance user access", {
	setup: function (frm) {
		// In the Mapping table, only offer Location Codes that belong to the
		// row's selected Unit. With no Unit chosen, list all (unfiltered).
		frm.set_query("location_code", "mapping", function (doc, cdt, cdn) {
			const row = locals[cdt][cdn];
			return row.unit ? { filters: { unit: row.unit } } : {};
		});

		// Same for Cost Centers (linked to a Unit via set_id).
		frm.set_query("cost_center", "mapping", function (doc, cdt, cdn) {
			const row = locals[cdt][cdn];
			return row.unit ? { filters: { set_id: row.unit } } : {};
		});
	},

	refresh: function (frm) {
		if (frm.is_new() || !frm.doc.user) return;
		frm.add_custom_button(__("Effective Access"), () => show_effective_access(frm));
	},

	import_template_id: function (frm) {
		if (frm.doc.import_template_id) {
			frm.clear_table("useraccess_child_table");
			frappe.call({
				method: "frappe.client.get",
				args: {
					doctype: "Import Templates",
					name: frm.doc.import_template_id,
				},
				callback: function (r) {
					if (r.message) {
						let template = r.message;
						template.import_template_item_list.forEach(function (row) {
							let child = frm.add_child("use_template_item_list");
							child.type_of_expense_id = row.type_of_expense_id;
							child.sequence_id = row.sequence_id;
							child.type_of_expense = row.type_of_expense;
							child.sub_head_of_expense = row.sub_head_of_expense;
							child.head_of_expense = row.head_of_expense;
							child.actuals_type_of_expenses = row.actuals_type_of_expenses;
						});
						frm.refresh_field("use_template_item_list");
					}
				},
			});
		}
	},
});

// What this user can actually see once Unit, Mapping, Number Card and
// inherited-user grants are combined (saved values only). Each row opens to
// list the records behind its count.
function show_effective_access(frm) {
	frappe.call({
		method: "budget_mis.master.doctype.finance_user_access.finance_user_access.get_effective_access",
		args: { user: frm.doc.user },
		callback: function (r) {
			const data = r.message || {};
			frappe.msgprint({
				title: __("Effective Access: {0}", [frm.doc.user]),
				message: `<style>${EFFECTIVE_ACCESS_CSS}</style><div class="ea">${effective_access_body(
					data
				)}</div>`,
				wide: true,
			});
		},
	});
}

const ea_esc = (v) => frappe.utils.escape_html(v == null ? "" : String(v));

function effective_access_body(data) {
	if (data.unrestricted) {
		return `<p class="ea-note">${__(
			"This user is a Finance admin and can see everything."
		)}</p>`;
	}
	const c = data.counts || {};
	const d = data.details || {};
	const units = data.units || [];
	if (!units.length) {
		return `<div class="ea-empty">${__("No access granted.")}</div>`;
	}

	const budgetCols = [
		{ field: "code", label: __("Code"), cls: "ea-num" },
		{ field: "description", label: __("Description") },
		{ field: "unit", label: __("Unit") },
		{ field: "name", label: __("ID"), cls: "ea-num ea-muted ea-right" },
	];
	const erpCols = [
		{ field: "code", label: __("ERP Code"), cls: "ea-num" },
		{ field: "description", label: __("Description") },
		{ field: "unit", label: __("Unit") },
	];

	const chips = units
		.map(
			(u) =>
				`<span class="ea-chip"><b>${ea_esc(u.unit)}</b>${
					u.description ? `<span>${ea_esc(u.description)}</span>` : ""
				}</span>`
		)
		.join("");

	return `
		<p class="ea-note">${__("Based on saved values. Save first to include unsaved changes.")}</p>
		<div class="ea-heading">${__("Units")} <span class="ea-count">${c.unit || 0}</span></div>
		<div class="ea-chips">${chips}</div>
		${effective_access_group(__("Budget"), [
			[__("Cost Centers"), c.cost_center, d.cost_center, budgetCols],
			[__("Location Codes"), c.location_code, d.location_code, budgetCols],
		])}
		${effective_access_group(__("Actuals (ERP)"), [
			[__("Cost Centers"), c.cost_center_erp, d.cost_center_erp, erpCols],
			[__("Location Codes"), c.location_code_erp, d.location_code_erp, erpCols],
		])}`;
}

function effective_access_group(title, sections) {
	return `<div class="ea-heading">${ea_esc(title)}</div>
		<div class="ea-list">${sections
			.map(([label, count, rows, cols]) =>
				effective_access_section(label, count, rows, cols)
			)
			.join("")}</div>`;
}

function effective_access_section(label, count, rows, cols) {
	rows = rows || [];
	const summary = `<summary>
		<span class="ea-chevron">${frappe.utils.icon("chevron-right", "sm")}</span>
		<span class="ea-label">${ea_esc(label)}</span>
		<span class="ea-count">${ea_esc(count || 0)}</span>
	</summary>`;
	if (!rows.length) {
		return `<details class="ea-row" aria-disabled="true">${summary}<div class="ea-empty">${__(
			"None"
		)}</div></details>`;
	}
	return `<details class="ea-row">${summary}
		<div class="ea-scroll">
			<table class="ea-table">
				<thead><tr>${cols
					.map((col) => `<th class="${col.cls || ""}">${ea_esc(col.label)}</th>`)
					.join("")}</tr></thead>
				<tbody>${rows
					.map(
						(row) =>
							`<tr>${cols
								.map(
									(col) =>
										`<td class="${col.cls || ""}">${ea_esc(
											row[col.field]
										)}</td>`
								)
								.join("")}</tr>`
					)
					.join("")}</tbody>
			</table>
		</div>
	</details>`;
}

const EFFECTIVE_ACCESS_CSS = `
.ea { font-size: 13px; color: var(--text-color); }
.ea-note { color: var(--text-muted); font-size: 12px; margin: 0 0 16px; }
.ea-heading {
	display: flex; align-items: center; gap: 8px;
	font-size: 12px; font-weight: 600; color: var(--text-muted);
	margin: 20px 0 8px;
}
.ea-heading:first-of-type { margin-top: 0; }
.ea-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.ea-chip {
	display: inline-flex; align-items: baseline; gap: 6px;
	padding: 4px 10px; border-radius: 999px;
	background: var(--subtle-fg); color: var(--text-color);
}
.ea-chip b { font-weight: 600; }
.ea-chip span { color: var(--text-muted); }
.ea-list {
	border: 1px solid var(--border-color); border-radius: var(--border-radius-md, 8px);
	overflow: hidden;
}
.ea-row + .ea-row { border-top: 1px solid var(--border-color); }
.ea-row summary {
	display: flex; align-items: center; gap: 8px;
	padding: 10px 12px; cursor: pointer; list-style: none;
	user-select: none; transition: background-color 120ms ease-out;
}
.ea-row summary::-webkit-details-marker { display: none; }
.ea-row summary:hover { background: var(--subtle-fg); }
.ea-row summary:active { background: var(--surface-gray-3, var(--subtle-fg)); }
.ea-row summary:focus-visible { outline: 2px solid var(--primary); outline-offset: -2px; }
.ea-row[aria-disabled="true"] summary { cursor: default; }
.ea-row[aria-disabled="true"] .ea-chevron { visibility: hidden; }
.ea-chevron { display: inline-flex; color: var(--text-muted); transition: transform 200ms cubic-bezier(0.2, 0, 0, 1); }
.ea-row[open] .ea-chevron { transform: rotate(90deg); }
.ea-label { flex: 1; font-weight: 500; }
.ea-count {
	min-width: 24px; padding: 1px 8px; border-radius: 999px; text-align: center;
	background: var(--subtle-fg); color: var(--text-muted);
	font-size: 12px; font-weight: 600; font-variant-numeric: tabular-nums;
}
.ea-row[open] .ea-count { background: var(--bg-blue, var(--subtle-fg)); color: var(--text-on-blue, var(--text-color)); }
.ea-scroll { max-height: 280px; overflow: auto; border-top: 1px solid var(--border-color); }
.ea-table { width: 100%; border-collapse: collapse; }
.ea-table th {
	position: sticky; top: 0; z-index: 1;
	background: var(--fg-color); text-align: left;
	font-size: 12px; font-weight: 500; color: var(--text-muted);
	padding: 8px 12px; box-shadow: inset 0 -1px 0 var(--border-color);
}
.ea-table td { padding: 8px 12px; border-top: 1px solid var(--border-color); vertical-align: top; }
.ea-table tbody tr:first-child td { border-top: 0; }
.ea-table tbody tr:hover td { background: var(--subtle-fg); }
.ea-num { font-variant-numeric: tabular-nums; white-space: nowrap; }
.ea-muted { color: var(--text-muted); }
.ea-right { text-align: right !important; }
.ea-empty { padding: 4px 12px 12px 36px; color: var(--text-muted); }
@media (prefers-reduced-motion: reduce) {
	.ea-chevron, .ea-row summary { transition: none; }
}
`;
