# Copyright (c) 2025, Augustin Moses and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from budget_mis.api.response_crypto import whitelist
from budget_mis.utils import get_user_access_scope, require_system_manager_on_direct_call


class Financeuseraccess(Document):
	def validate(self):
		self._dedupe("units", "unit")
		self._dedupe("number_cards", "number_card")
		self._dedupe("inherit_from_users", "user")
		for row in self.inherit_from_users:
			if row.user and row.user == self.user:
				frappe.throw(f"Row {row.idx}: a user cannot inherit access from themselves.")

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
	}
