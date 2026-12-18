import functools

import frappe

from budget_mis.api.response_crypto import (
	encrypted_response_if_direct_call,
	entrypoint,
	is_direct_http_call,
	require_login,
)


def guest_api(func=None, *, methods=None):
	"""Whitelist a method (registered allow_guest so Frappe dispatches to it), with
	login enforced and the response AES-GCM encrypted on direct HTTP calls.

	require_login() rejects guest callers on every request - there is no
	testing/bypass mode.

	Many of these endpoints call each other directly as plain Python
	functions (not via HTTP), so encryption only applies when this call is
	the actual HTTP dispatch (encrypted_response_if_direct_call) — otherwise
	an internal caller would receive an encrypted envelope instead of the
	real data it expects to read.
	"""

	def decorate(func):
		@functools.wraps(func)
		def wrapper(*args, **kwargs):
			require_login()
			return func(*args, **kwargs)

		kw = {"allow_guest": True}
		if methods:
			kw["methods"] = methods
		return frappe.whitelist(**kw)(entrypoint(encrypted_response_if_direct_call(wrapper)))

	if func is None:
		return decorate
	return decorate(func)


def require_system_manager_on_direct_call(fn):
	"""For admin-only pages: throw unless the caller is a System Manager,
	when the HTTP request was sent to fn itself. Internal Python calls
	(fn reached from another function) are left alone, like the other
	is_direct_http_call checks."""
	if is_direct_http_call(fn) and "System Manager" not in frappe.get_roles():
		frappe.throw("You are not permitted to access this.", frappe.PermissionError)


def is_finance_admin(user=None):
	"""Whether user (default: current session user) sees all units unscoped."""
	roles = frappe.get_roles(user or frappe.session.user)
	return "System Manager" in roles or "Finance MIS Admin" in roles


# ---------------------------------------------------------------------------
# User access scope
#
# A user's access is the union of four kinds of grant on their Finance user
# access doc(s):
#   1. units               - every Cost Center (set_id) and Location Code
#                            (unit) of each Unit, resolved live
#   2. mapping             - explicit Cost Center + Location Code rows
#   3. number_cards        - every row of each Overview number cards settings
#                            card (Card Mapping cards followed recursively),
#                            honouring each row's reference_for flag
#   4. inherit_from_users  - everything those users can access, followed
#                            transitively (cycles ignored)
#
# The result is five flat sets (units, cost_center, location_code,
# cost_center_erp, location_code_erp), which the get_allowed_* functions
# below return. NOTE: they are independent sets, not (cost center, location)
# pairs - granting (CC-A, Loc-X) and (CC-B, Loc-Y) also lets CC-A + Loc-Y
# through any filter that checks the sets separately. Pre-existing behaviour,
# tracked as a follow-up.
#
# Cached per user in Redis; clear_user_access_scope_cache (hooks.py
# doc_events) drops every user's entry whenever any input changes - an
# inherited user's or a card's change affects other users too.
# ---------------------------------------------------------------------------

_ACCESS_SCOPE_CACHE_PREFIX = "budget_mis:user_access_scope:"
_ACCESS_SCOPE_TTL_SEC = 600
_SCOPE_FIELDS = ("unit", "cost_center", "location_code", "cost_center_erp", "location_code_erp")


def clear_user_access_scope_cache(doc=None, method=None, *args, **kwargs):
	"""doc_events target (hooks.py) for every doctype the access scope is
	built from. Clears all users, not just doc.user: through inheritance,
	number cards and Unit membership, one change can affect anyone."""
	frappe.cache().delete_keys(_ACCESS_SCOPE_CACHE_PREFIX)


def get_user_access_scope(user=None):
	"""The given user's (default: session user) effective access as
	{field: set()} for each of _SCOPE_FIELDS. None for admins (unscoped)."""
	user = user or frappe.session.user
	if is_finance_admin(user):
		return None
	key = f"{_ACCESS_SCOPE_CACHE_PREFIX}{user}"
	cached = frappe.cache().get_value(key)
	if cached is None:
		cached = {f: sorted(v) for f, v in _resolve_access_scope(user).items()}
		frappe.cache().set_value(key, cached, expires_in_sec=_ACCESS_SCOPE_TTL_SEC)
	# Fresh sets every call: callers may mutate what they get back.
	return {f: set(cached.get(f) or ()) for f in _SCOPE_FIELDS}


def _resolve_access_scope(user):
	"""Uncached build of get_user_access_scope. Ignores the user's roles:
	inheriting from an admin gives their configured grants, not admin."""
	scope = {f: set() for f in _SCOPE_FIELDS}
	unit_members = {}
	card_rows = {}
	_collect_user_grants(user, scope, set(), unit_members, card_rows)
	return scope


def _collect_user_grants(user, scope, visited_users, unit_members, card_rows):
	if not user or user in visited_users:
		return
	visited_users.add(user)

	for name in frappe.get_all("Finance user access", filters={"user": user}, pluck="name"):
		doc = frappe.get_doc("Finance user access", name)

		# Same rule as a card row: a row with a Unit but no Cost Center (or
		# no Location Code) grants all of that Unit's.
		for row in doc.mapping:
			_add_card_row(scope, row, unit_members)

		for row in doc.get("units") or []:
			if row.unit:
				_add_whole_unit(scope, row.unit, unit_members, budget=True, actual=True)

		for row in doc.get("number_cards") or []:
			if row.number_card:
				for card_row in _number_card_rows(row.number_card, card_rows):
					_add_card_row(scope, card_row, unit_members)

		for row in doc.get("inherit_from_users") or []:
			_collect_user_grants(row.user, scope, visited_users, unit_members, card_rows)


def _get_unit_members(unit, unit_members):
	"""{"cost_centers": [(name, erp)], "locations": [(name, erp)]} for a
	Unit, memoised for one resolve."""
	if unit not in unit_members:
		unit_members[unit] = {
			"cost_centers": [
				(r.name, r.cost_center)
				for r in frappe.get_all(
					"Cost Center", filters={"set_id": unit}, fields=["name", "cost_center"]
				)
			],
			"locations": [
				(r.name, r.location_code)
				for r in frappe.get_all(
					"Location Code", filters={"unit": unit}, fields=["name", "location_code"]
				)
			],
		}
	return unit_members[unit]


def _add_pairs(scope, pairs, name_field, erp_field, budget, actual):
	# str(): Cost Center / Location Code are autoincrement, so get_all returns
	# int names while Link fields (mapping rows, request params) hold strings.
	for name, erp in pairs:
		if budget and name:
			scope[name_field].add(str(name))
		if actual and erp:
			scope[erp_field].add(str(erp))


def _add_whole_unit(scope, unit, unit_members, budget, actual):
	scope["unit"].add(unit)
	members = _get_unit_members(unit, unit_members)
	_add_pairs(scope, members["cost_centers"], "cost_center", "cost_center_erp", budget, actual)
	_add_pairs(scope, members["locations"], "location_code", "location_code_erp", budget, actual)


def _add_card_row(scope, row, unit_members):
	"""One card grouping row. reference_for decides the side: doc names for
	Budget, ERP codes for Actual. A row with no Cost Center (or no Location
	Code) matches any of the Unit's on the card, so it grants all of them."""
	ref = (row.get("reference_for") or "Both").strip()
	budget = ref in ("Budget", "Both")
	actual = ref in ("Actual", "Both")
	unit = row.get("unit")
	if unit:
		scope["unit"].add(unit)

	if row.get("cost_center"):
		_add_pairs(
			scope,
			[(row.cost_center, row.get("cost_center_erp"))],
			"cost_center",
			"cost_center_erp",
			budget,
			actual,
		)
	elif unit:
		_add_pairs(
			scope,
			_get_unit_members(unit, unit_members)["cost_centers"],
			"cost_center",
			"cost_center_erp",
			budget,
			actual,
		)

	if row.get("location_code"):
		_add_pairs(
			scope,
			[(row.location_code, row.get("location_code_erp"))],
			"location_code",
			"location_code_erp",
			budget,
			actual,
		)
	elif unit:
		_add_pairs(
			scope,
			_get_unit_members(unit, unit_members)["locations"],
			"location_code",
			"location_code_erp",
			budget,
			actual,
		)


def _number_card_rows(card_name, card_rows, _visited=None):
	"""Raw cost_centre_and_location_code_grouping rows of a card, with
	"Define by Card Mapping" sub-cards followed recursively (same walk as
	number_card_settings.resolve_grouped_units, but keeping each row's
	empty fields and reference_for so _add_card_row can tell "not set"
	from "excluded by the flag"). Memoised per resolve; cycles skipped."""
	card_name = str(card_name)
	if card_name in card_rows:
		return card_rows[card_name]
	_visited = _visited or set()
	if card_name in _visited or not frappe.db.exists("Overview number cards settings", card_name):
		return []
	_visited = _visited | {card_name}

	doc = frappe.get_doc("Overview number cards settings", card_name)
	rows = []
	if doc.type == "Define by Card Mapping":
		for sub in doc.sub_items:
			if sub.sub_setting:
				rows.extend(_number_card_rows(sub.sub_setting, card_rows, _visited))
	else:
		for row in doc.cost_centre_and_location_code_grouping:
			if row.unit or row.cost_center or row.location_code:
				rows.append(
					frappe._dict(
						unit=row.unit,
						cost_center=row.cost_center,
						cost_center_erp=row.cost_center_erp,
						location_code=row.location_code,
						location_code_erp=row.location_code_erp,
						reference_for=row.reference_for,
					)
				)
	card_rows[card_name] = rows
	return rows


# ---------------------------------------------------------------------------
# Budget import template pairs
#
# The import template has one block per (Unit, Cost Center, Location Code),
# so it needs PAIRS, not the flat sets above. From the same four grants:
#   - a Mapping row or Number Card row naming both a Cost Center and a
#     Location Code gives that exact pair;
#   - a Unit grant, or a row naming only a Unit (or only one side), gives
#     the Unit's pairs "in use": pairs already on any user's Mapping rows or
#     on a Finance Budget record, whose Cost Center and Location Code both
#     belong to that Unit (so the upload's own scope check accepts them).
#     Every Cost Center x every Location would be thousands of blocks.
# Card rows marked reference_for "Actual" are skipped: the template is
# budget-side, and those rows grant no budget doc names.
# Roles are ignored, as in _resolve_access_scope: an admin's template still
# lists only what is configured for them.
# ---------------------------------------------------------------------------


def get_user_template_pairs(user, memo=None):
	"""Set of (unit, cost_center, location_code) doc-name tuples (strings)
	the user's budget import template should list. `memo` may be shared
	across several users in one request."""
	memo = {} if memo is None else memo
	pairs = set()
	_collect_template_pairs(user, pairs, set(), memo)
	return pairs


def _collect_template_pairs(user, pairs, visited_users, memo):
	if not user or user in visited_users:
		return
	visited_users.add(user)
	card_rows = memo.setdefault("card_rows", {})

	for name in frappe.get_all("Finance user access", filters={"user": user}, pluck="name"):
		doc = frappe.get_doc("Finance user access", name)

		for row in doc.mapping:
			_add_template_row(pairs, row.unit, row.cost_center, row.location_code, memo)

		for row in doc.get("units") or []:
			if row.unit:
				_add_template_row(pairs, row.unit, None, None, memo)

		for row in doc.get("number_cards") or []:
			if not row.number_card:
				continue
			for card_row in _number_card_rows(row.number_card, card_rows):
				if (card_row.get("reference_for") or "Both").strip() == "Actual":
					continue
				_add_template_row(pairs, card_row.unit, card_row.cost_center, card_row.location_code, memo)

		for row in doc.get("inherit_from_users") or []:
			_collect_template_pairs(row.user, pairs, visited_users, memo)


def _add_template_row(pairs, unit, cost_center, location_code, memo):
	cost_center = str(cost_center) if cost_center else None
	location_code = str(location_code) if location_code else None
	if cost_center and location_code:
		unit = unit or frappe.db.get_value("Cost Center", cost_center, "set_id")
		if unit:
			pairs.add((str(unit), cost_center, location_code))
		return
	if not unit:
		return
	for pair_cc, pair_loc in _unit_pairs_in_use(str(unit), memo):
		if cost_center and pair_cc != cost_center:
			continue
		if location_code and pair_loc != location_code:
			continue
		pairs.add((str(unit), pair_cc, pair_loc))


def _unit_pairs_in_use(unit, memo):
	"""(cost_center, location_code) pairs of `unit` seen on any Mapping row or
	Finance Budget record, limited to the Unit's own Cost Centers and
	Location Codes."""
	if "in_use" not in memo:
		rows = frappe.db.sql(
			"""
			select unit, cost_center, location_code from `tabUser mapping`
			where parenttype = 'Finance user access'
				and ifnull(unit, '') != '' and ifnull(cost_center, '') != ''
				and ifnull(location_code, '') != ''
			union
			select set_id, cost_center, location_code from `tabFinance Budget`
			where ifnull(set_id, '') != '' and ifnull(cost_center, '') != ''
				and ifnull(location_code, '') != ''
			"""
		)
		in_use = {}
		for u, cc, loc in rows:
			in_use.setdefault(str(u), set()).add((str(cc), str(loc)))
		memo["in_use"] = in_use
	members = _get_unit_members(unit, memo.setdefault("unit_members", {}))
	own_ccs = {str(name) for name, _erp in members["cost_centers"]}
	own_locs = {str(name) for name, _erp in members["locations"]}
	return {(cc, loc) for cc, loc in memo["in_use"].get(unit, ()) if cc in own_ccs and loc in own_locs}


NO_ACCESS = "__no_access__"


def _split_values(value):
	if not value:
		return []
	if isinstance(value, str):
		return [v.strip() for v in value.split(",") if v.strip()]
	return [str(v).strip() for v in value if v and str(v).strip()]


def narrow_to_user_access(cost_center=None, location_code=None, erp_cost_center=None, erp_location=None):
	"""Narrow a report request's Cost Center / Location Code filters (doc
	names, and their ERP-code forms) to what the session user was granted.
	Scoping by Unit alone let a user granted one Cost Center + Location see
	their whole Unit. For each filter: requested values are cut down to the
	allowed ones; nothing requested means all allowed ones. An empty result
	becomes NO_ACCESS, a value no record has, so that side matches nothing
	(never "" - reports read an empty filter as "match any").

	Returns the four values as comma-joined strings, unchanged for admins.
	Call it only on a direct HTTP call, before building any cache key."""
	values = (cost_center, location_code, erp_cost_center, erp_location)
	scope = get_user_access_scope()
	if scope is None:
		return values
	narrowed = []
	for value, field in zip(
		values, ("cost_center", "location_code", "cost_center_erp", "location_code_erp"), strict=True
	):
		allowed = scope[field]
		requested = _split_values(value)
		kept = [v for v in requested if v in allowed] if requested else sorted(allowed)
		narrowed.append(",".join(kept) if kept else NO_ACCESS)
	return tuple(narrowed)


def _get_allowed_values(user, field):
	scope = get_user_access_scope(user)
	return None if scope is None else scope[field]


def get_allowed_units(user=None):
	"""Units the given user (default: current session user) may access via
	their Finance user access grants (see get_user_access_scope). Returns
	None for admins, meaning "no restriction" — callers should treat None
	as unscoped access, and an empty set as no access at all."""
	return _get_allowed_values(user, "unit")


def get_allowed_cost_centers(user=None):
	"""Cost Center doc names the given user may access. Returns None for
	admins (unscoped), same convention as get_allowed_units."""
	return _get_allowed_values(user, "cost_center")


def get_allowed_location_codes(user=None):
	"""Location Code doc names the given user may access. Returns None for
	admins (unscoped), same convention as get_allowed_units."""
	return _get_allowed_values(user, "location_code")


def get_allowed_cost_centers_erp(user=None):
	"""ERP cost-center codes (Finance user access mapping row's own
	cost_center_erp, a fetch_from snapshot of the linked Cost Center doc's
	ERP code) the given user may access. Returns None for admins (unscoped).
	Needed alongside get_allowed_cost_centers because a mapping row's
	reference_for can be "Actual"-only, in which case resolve_grouped_units
	only ever carries the ERP-code form (cost_centers_erp), never the doc
	-name form (cost_centers) - scoping actuals-side data against doc names
	would silently miss those rows."""
	return _get_allowed_values(user, "cost_center_erp")


def get_allowed_location_codes_erp(user=None):
	"""ERP location codes (Finance user access mapping row's own
	location_code_erp) the given user may access. Returns None for admins
	(unscoped). See get_allowed_cost_centers_erp's docstring for why this
	ERP-code-keyed sibling of get_allowed_location_codes is needed."""
	return _get_allowed_values(user, "location_code_erp")


def require_unit_access(units):
	"""Throw a PermissionError unless the current user is allowed to see
	every unit in `units` (a string, comma-separated string, or iterable of
	unit names). No-ops for admins and when `units` is empty."""
	if not units:
		return

	if isinstance(units, str):
		requested = {u.strip() for u in units.split(",") if u.strip()}
	else:
		requested = {str(u).strip() for u in units if u}

	if not requested:
		return

	allowed = get_allowed_units()
	if allowed is None:
		return

	if not requested.issubset(allowed):
		frappe.throw(
			"You do not have access to one or more of the requested units.",
			frappe.PermissionError,
			title="Not Permitted",
		)
