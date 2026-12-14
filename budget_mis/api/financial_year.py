"""The current financial year, worked out from today's date."""

import frappe


def financial_year_for(date) -> str:
	"""The financial year runs 1 April to 31 March, e.g. "2026-27"."""
	start = date.year if date.month >= 4 else date.year - 1
	return f"{start}-{str(start + 1)[-2:]}"


def current_financial_year() -> str:
	return financial_year_for(frappe.utils.getdate())
