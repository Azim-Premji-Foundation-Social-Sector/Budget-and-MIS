import frappe


def execute():
	"""Copy App Title and App Logo from Master Settings to Website Settings,
	unless Website Settings already has its own. Then set the current
	financial year from today's date."""
	rows = dict(
		frappe.db.sql(
			"""select field, value from tabSingles
			where doctype = 'Master Settings' and field in ('app_title', 'app_logo')"""
		)
	)
	title, logo = rows.get("app_title"), rows.get("app_logo")
	current_name = frappe.db.get_single_value("Website Settings", "app_name")
	if title and (not current_name or current_name == "Frappe"):
		frappe.db.set_single_value("Website Settings", "app_name", title)
	if logo and not frappe.db.get_single_value("Website Settings", "app_logo"):
		frappe.db.set_single_value("Website Settings", "app_logo", logo)

	from budget_mis.api.financial_year import update_current_financial_year

	update_current_financial_year()
