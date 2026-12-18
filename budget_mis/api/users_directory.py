"""Users & Access > Users: the people directory page (frontend
pages/UsersDirectory.vue). One call returns every account with its roles,
status, last login and a summary of the report data it can see."""

import frappe
from frappe import _
from frappe.permissions import AUTOMATIC_ROLES

from budget_mis.utils import get_user_access_scope, guest_api

# Roles that grant every unit (same list as utils.is_finance_admin, checked
# against the roles already loaded instead of one query per user).
ADMIN_ROLES = ("System Manager", "Finance MIS Admin")


@guest_api
def get_users_directory():
	"""Every user except Guest, newest first. System Manager only, on every
	call: the list exposes other people's emails and access."""
	if "System Manager" not in frappe.get_roles():
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	users = frappe.get_all(
		"User",
		filters={"name": ["!=", "Guest"]},
		fields=[
			"name",
			"full_name",
			"email",
			"user_image",
			"enabled",
			"user_type",
			"last_login",
			"last_active",
			"creation",
		],
		order_by="creation desc",
	)

	roles_by_user = {}
	for row in frappe.get_all(
		"Has Role",
		filters={"parenttype": "User", "role": ["not in", AUTOMATIC_ROLES]},
		fields=["parent", "role"],
	):
		roles_by_user.setdefault(row.parent, []).append(row.role)

	access_docs = {}
	for row in frappe.get_all("Finance user access", fields=["name", "user"]):
		if row.user:
			access_docs.setdefault(row.user, []).append(row.name)

	unit_labels = dict(frappe.get_all("Unit", fields=["name", "unit_decription"], as_list=True))

	out = []
	for u in users:
		roles = sorted(roles_by_user.get(u.name, []), key=_role_order)
		out.append(
			{
				"name": u.name,
				"full_name": u.full_name or u.name,
				"email": u.email or u.name,
				"user_image": u.user_image,
				"enabled": bool(u.enabled),
				"user_type": u.user_type,
				"last_login": u.last_login,
				"last_active": u.last_active,
				"created": u.creation,
				"roles": roles,
				"access": _access_summary(u.name, roles, unit_labels),
				"access_docs": access_docs.get(u.name, []),
			}
		)
	return out


def _role_order(role):
	"""The roles this app is about first (admin, then Finance ones), then the
	rest alphabetically, so the list's first two chips are the useful ones."""
	if role in ADMIN_ROLES:
		return (0, role)
	if "Finance" in role or "Budget" in role or "MIS" in role:
		return (1, role)
	return (2, role)


def _access_summary(user, roles, unit_labels):
	"""What report data the user can see: everything (admin roles), or the
	units / cost centers / location codes their Finance user access grants
	resolve to (utils.get_user_access_scope, which is Redis-cached)."""
	if user == "Administrator" or any(r in ADMIN_ROLES for r in roles):
		return {"all": True}
	scope = get_user_access_scope(user) or {}
	units = sorted(scope.get("unit") or ())
	return {
		"all": False,
		"units": [{"name": n, "label": unit_labels.get(n) or n} for n in units],
		"cost_centers": len(scope.get("cost_center") or ()),
		"location_codes": len(scope.get("location_code") or ()),
	}
