# Copyright (c) 2025, Augustin Moses and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from budget_mis.api.response_crypto import whitelist
from budget_mis.utils import get_user_access_scope, require_system_manager_on_direct_call

# Each grant table has a checkbox that shows it on the form.
GRANT_TABLES = {
	"grant_by_mapping": "mapping",
	"grant_by_unit": "units",
	"grant_by_number_card": "number_cards",
	"grant_by_user": "inherit_from_users",
}


class Financeuseraccess(Document):
	def validate(self):
		self._sync_grant_checks()
		self._dedupe("units", "unit")
		self._dedupe("number_cards", "number_card")
		self._dedupe("inherit_from_users", "user")
		for row in self.inherit_from_users:
			if row.user and row.user == self.user:
				frappe.throw(f"Row {row.idx}: a user cannot inherit access from themselves.")

	def _sync_grant_checks(self):
		"""Unticking a grant type and saving removes that table's rows, so a
		hidden table never gives access. Rows that arrive with the box unticked
		(a new record from code or an import, or one saved before the boxes
		existed) tick it instead, so they show."""
		before = self.get_doc_before_save()
		for check, table in GRANT_TABLES.items():
			if self.get(check) or not self.get(table):
				continue
			# Unticked by this save: the saved version had it ticked.
			if before is not None and before.get(check):
				self.set(table, [])
			else:
				self.set(check, 1)

	def _dedupe(self, table, field):
		seen = set()
		kept = []
		for row in self.get(table) or []:
			value = row.get(field)
			if not value or value in seen:
				continue
			seen.add(value)
			kept.append(row)
		if len(kept) != len(self.get(table) or []):
			self.set(table, kept)
			for i, row in enumerate(kept, 1):
				row.idx = i


@whitelist()
def get_effective_access(user):
	"""Desk "Effective Access" button: what `user` can access after Unit,
	Mapping, Number Card and inherited-user grants are combined. System
	Manager only (the same role that can edit Finance user access)."""
	require_system_manager_on_direct_call(get_effective_access)
	scope = get_user_access_scope(user)
	if scope is None:
		return {"unrestricted": True}

	units = sorted(scope["unit"])
	descriptions = (
		dict(
			frappe.get_all(
				"Unit", filters={"name": ["in", units]}, fields=["name", "unit_decription"], as_list=True
			)
		)
		if units
		else {}
	)
	return {
		"unrestricted": False,
		"units": [{"unit": u, "description": descriptions.get(u) or ""} for u in units],
		"counts": {field: len(values) for field, values in scope.items()},
		"details": {
			"cost_center": _budget_rows(
				"Cost Center", scope["cost_center"], "cost_center", "cc_descr", "set_id"
			),
			"location_code": _budget_rows(
				"Location Code", scope["location_code"], "location_code", "decription", "unit"
			),
			"cost_center_erp": _erp_rows(
				"Cost Center", scope["cost_center_erp"], "cost_center", "cc_descr", "set_id"
			),
			"location_code_erp": _erp_rows(
				"Location Code", scope["location_code_erp"], "location_code", "decription", "unit"
			),
		},
	}


def _budget_rows(doctype, names, code_field, descr_field, unit_field):
	"""Drill-down rows for budget-side scope values, which are doc names
	(autoincrement ints, held as strings in the scope)."""
	if not names:
		return []
	docs = frappe.get_all(
		doctype,
		filters={"name": ["in", list(names)]},
		fields=["name", f"{code_field} as code", f"{descr_field} as description", f"{unit_field} as unit"],
	)
	found = {str(d.name) for d in docs}
	rows = [
		{"name": str(d.name), "code": d.code or "", "description": d.description or "", "unit": d.unit or ""}
		for d in docs
	]
	# A grant can point at a record deleted since: show it rather than hide it.
	rows += [{"name": n, "code": "", "description": "(not found)", "unit": ""} for n in names - found]
	return sorted(rows, key=lambda r: (r["unit"], r["code"], r["name"]))


def _erp_rows(doctype, codes, code_field, descr_field, unit_field):
	"""Drill-down rows for actuals-side scope values, which are ERP codes. One
	code can sit on several records (e.g. the same location in two Units), so
	descriptions and Units are merged per code."""
	if not codes:
		return []
	merged = {c: {"descriptions": set(), "units": set()} for c in codes}
	for d in frappe.get_all(
		doctype,
		filters={code_field: ["in", list(codes)]},
		fields=[f"{code_field} as code", f"{descr_field} as description", f"{unit_field} as unit"],
	):
		entry = merged.get(str(d.code))
		if entry is None:
			continue
		if d.description:
			entry["descriptions"].add(d.description)
		if d.unit:
			entry["units"].add(d.unit)
	return [
		{
			"code": code,
			"description": ", ".join(sorted(v["descriptions"])),
			"unit": ", ".join(sorted(v["units"])),
		}
		for code, v in sorted(merged.items())
	]
