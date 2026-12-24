"""Finance user access: tick the new "grant by" checkboxes on every record
whose table already has rows. The tables only show while their box is
ticked, and saving with a box unticked removes the rows."""

import frappe

GRANT_TABLES = {
	"grant_by_mapping": ("User mapping", "mapping"),
	"grant_by_unit": ("Unit Link", "units"),
	"grant_by_number_card": ("User Access Number Card", "number_cards"),
	"grant_by_user": ("User Access Inherit User", "inherit_from_users"),
}


def execute():
	for check, (child_doctype, table) in GRANT_TABLES.items():
		parents = frappe.get_all(
			child_doctype,
			filters={"parenttype": "Finance user access", "parentfield": table},
			pluck="parent",
			distinct=True,
		)
		for name in parents:
			frappe.db.set_value("Finance user access", name, check, 1, update_modified=False)
