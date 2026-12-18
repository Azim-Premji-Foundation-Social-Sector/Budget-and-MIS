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
// inherited-user grants are combined (saved values only).
function show_effective_access(frm) {
	frappe.call({
		method: "budget_mis.master.doctype.finance_user_access.finance_user_access.get_effective_access",
		args: { user: frm.doc.user },
		callback: function (r) {
			const data = r.message || {};
			let html;
			if (data.unrestricted) {
				html = `<p>${__("This user is a Finance admin and can see everything.")}</p>`;
			} else {
				const c = data.counts || {};
				const rows = (data.units || [])
					.map(
						(u) =>
							`<tr><td>${frappe.utils.escape_html(
								u.unit
							)}</td><td>${frappe.utils.escape_html(u.description)}</td></tr>`
					)
					.join("");
				html = `
					<p>${__("Based on saved values. Save first to include unsaved changes.")}</p>
					<table class="table table-bordered table-sm">
						<tr><th>${__("Units")}</th><td>${c.unit || 0}</td></tr>
						<tr><th>${__("Cost Centers (budget)")}</th><td>${c.cost_center || 0}</td></tr>
						<tr><th>${__("Location Codes (budget)")}</th><td>${c.location_code || 0}</td></tr>
						<tr><th>${__("Cost Centers (actuals, ERP)")}</th><td>${c.cost_center_erp || 0}</td></tr>
						<tr><th>${__("Location Codes (actuals, ERP)")}</th><td>${c.location_code_erp || 0}</td></tr>
					</table>
					${
						rows
							? `<table class="table table-bordered table-sm"><tr><th>${__(
									"Unit"
							  )}</th><th>${__("Description")}</th></tr>${rows}</table>`
							: `<p>${__("No access granted.")}</p>`
					}`;
			}
			frappe.msgprint({
				title: __("Effective Access: {0}", [frm.doc.user]),
				message: html,
				wide: true,
			});
		},
	});
}
