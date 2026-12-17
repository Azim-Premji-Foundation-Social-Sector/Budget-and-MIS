// Copyright (c) 2026, Augustin Moses and contributors
// For license information, please see license.txt

frappe.ui.form.on("Overview number cards settings", {
	setup(frm) {
		// Grouping rows: Unit is filled from the chosen Cost Center, so once a
		// Cost Center is picked, only offer Location Codes of that same Unit.
		// Unfiltered while the row has no Unit yet.
		frm.set_query(
			"location_code",
			"cost_centre_and_location_code_grouping",
			function (doc, cdt, cdn) {
				const row = locals[cdt][cdn];
				return row.unit ? { filters: { unit: row.unit } } : {};
			}
		);
	},
});
