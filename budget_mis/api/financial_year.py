"""Keeps Master Settings.current_financial_year in step with the calendar."""

import frappe


def financial_year_for(date) -> str:
	"""The financial year runs 1 April to 31 March, e.g. "2026-27"."""
	start = date.year if date.month >= 4 else date.year - 1
	return f"{start}-{str(start + 1)[-2:]}"


def update_current_financial_year():
	"""Daily job. Sets the current financial year from today's date.
	If no Financial Year List record has that name yet, it logs an error and
	keeps the old value, so reports do not point at a year that does not exist."""
	year = financial_year_for(frappe.utils.getdate())
	if frappe.db.get_single_value("Master Settings", "current_financial_year") == year:
		return
	if not frappe.db.exists("Financial Year List", year):
		frappe.log_error(
			title="Current financial year not updated",
			message=f"Financial Year List has no record named {year}. Add it, and the daily job will set it.",
		)
		return
	frappe.db.set_single_value("Master Settings", "current_financial_year", year)
