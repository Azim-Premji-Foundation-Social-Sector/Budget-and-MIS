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
def get_users_directory(filters: str | dict | None = None):
	"""Every user except Guest, newest first. System Manager only, on every
	call: the list exposes other people's emails and access.

	`filters` is the page's Filter popover (FilterEditor.vue): User fields as
	{fieldname: value | [operator, value]}, applied by frappe.get_all, which
	checks the field names."""
	if "System Manager" not in frappe.get_roles():
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	filters = frappe.parse_json(filters) if isinstance(filters, str) else filters
	if filters is not None and not isinstance(filters, dict):
		frappe.throw(_("Filters must be an object of field: value"))
	conditions = [["User", "name", "!=", "Guest"]]
	valid_columns = set(frappe.get_meta("User").get_valid_columns())
	for field, value in (filters or {}).items():
		if field not in valid_columns:
			frappe.throw(_("Cannot filter Users by {0}").format(field))
		op, val = value if isinstance(value, list) and len(value) == 2 else ("=", value)
		conditions.append(["User", field, op, val])

	users = frappe.get_all(
		"User",
		filters=conditions,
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


def _require_system_manager():
	if "System Manager" not in frappe.get_roles():
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _assignable_roles():
	"""Roles a new user can be given from the quick form: every enabled role
	except the automatic ones (Guest, All, ...) and Administrator."""
	return frappe.get_all(
		"Role",
		filters={
			"disabled": 0,
			"name": ["not in", (*AUTOMATIC_ROLES, "Administrator")],
		},
		pluck="name",
		order_by="name asc",
	)


@guest_api
def get_new_user_options():
	"""Choices for the Add user quick form: roles and role profiles."""
	_require_system_manager()
	return {
		"roles": sorted(_assignable_roles(), key=_role_order),
		"role_profiles": frappe.get_all("Role Profile", pluck="name", order_by="name asc"),
	}


@guest_api(methods=["POST"])
def create_user(
	email: str,
	first_name: str,
	last_name: str | None = None,
	roles: str | list | None = None,
	role_profiles: str | list | None = None,
	send_welcome_email: int | bool = 1,
):
	"""The Add user quick form, like Desk's User quick entry: email, name,
	role profiles (or roles) and the welcome email. System Manager only."""
	_require_system_manager()

	email = (email or "").strip().lower()
	first_name = (first_name or "").strip()
	if not first_name:
		frappe.throw(_("First name is required"))
	frappe.utils.validate_email_address(email, throw=True)
	if frappe.db.exists("User", email):
		frappe.throw(_("A user with email {0} already exists").format(email), frappe.DuplicateEntryError)

	roles = frappe.parse_json(roles) if isinstance(roles, str) else roles or []
	role_profiles = (
		frappe.parse_json(role_profiles) if isinstance(role_profiles, str) else role_profiles or []
	)
	allowed_roles = set(_assignable_roles())
	bad = [r for r in roles if r not in allowed_roles]
	if bad:
		frappe.throw(_("Unknown or protected roles: {0}").format(", ".join(bad)))
	for rp in role_profiles:
		if not frappe.db.exists("Role Profile", rp):
			frappe.throw(_("Role Profile {0} not found").format(rp))

	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": first_name,
			"last_name": (last_name or "").strip() or None,
			"send_welcome_email": 1 if frappe.utils.cint(send_welcome_email) else 0,
			# A role profile replaces the roles on save (User.populate_role_profile_roles),
			# so roles picked by hand only apply when no profile is chosen.
			"role_profiles": [{"role_profile": rp} for rp in role_profiles],
			"roles": [] if role_profiles else [{"role": r} for r in roles],
		}
	)
	user.insert()
	return {"name": user.name, "full_name": user.full_name}
