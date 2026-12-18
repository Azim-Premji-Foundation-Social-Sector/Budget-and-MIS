"""Budget import template generation/download - serves both the legacy
"Budget Import Template" Desk Page
(budget_mis/main/page/import_template/import_template.js) and its Vue port
(frontend/src/pages/BudgetImportTemplate.vue). Replaces
budget_mis.api.export_reports's start_budget_template_generation /
generate_budget_template / download_generated_template.

Template rows come from get_template_rows: every (Unit, Cost Center, Location
Code) pair the user's access grants give (utils.get_user_template_pairs -
Mapping, Unit, Number Card and inherited users), not just the Mapping table.
A request's entity_data only selects among those rows. The
per-user "is the file ready yet" flag still lives in frappe.cache() under
the same budget_template_{user} key (a 1-hour TTL, matching the long-running
enqueue job that writes it), and start_budget_template_generation still
enqueues generate_budget_template by its own dotted path - that string has
been updated to point here instead of budget_mis.api.export_reports.

is_import_template_admin is new (the legacy Desk JS re-checked "System
Manager" in frappe.get_roles() inline instead of calling a shared helper,
and never exposed the result to its own frontend at all - it only used it
server-side-equivalent, client-side, by comparing against hardcoded role
lists); the Vue page needs it as an explicit boolean to decide whether to
render the multi-user/admin view (global search, expand-all, one card per
user) or the single-user view, without re-deriving role logic in the
frontend.

has_import_template_linked is also new, fixing a real bug carried over from
the legacy page: its own pre-download check called frappe.client.get_value
on "Finance user access", a doctype whose only read permission is granted
to System Manager (confirmed via this doctype's own permissions) - so that
check throws frappe.PermissionError for every non-admin "Finance Unit
Coordinator" user, the exact audience the check exists for. This wrapper
reads the field the same way get_user_mappings/generate_budget_template
already do (frappe.get_doc, no permission check on the child doctype
itself), but still enforces that a non-admin can only ever ask about their
own user - the one thing frappe.client.get_value's blanket PermissionError
accidentally also prevented, so this keeps that boundary deliberately
instead of dropping it along with the bug.
"""

import tempfile

import frappe
import xlsxwriter
from frappe.utils import nowdate

from budget_mis.api.financial_year import current_financial_year
from budget_mis.api.response_crypto import whitelist
from budget_mis.utils import get_user_template_pairs, is_finance_admin


def _template_access_doc(user):
	"""The user's Finance user access doc that carries their Import Template
	(a user can have several docs; the oldest one with a template wins)."""
	for doc in frappe.get_all(
		"Finance user access",
		filters={"user": user},
		fields=["name", "import_template_id", "allow_edit_template"],
		order_by="creation asc",
	):
		if doc.import_template_id:
			return doc
	return None


def get_template_rows(user, full_name=None, memo=None):
	"""One dict per (Unit, Cost Center, Location Code) block the user's
	template lists, built from ALL their access grants (Mapping, Unit,
	Number Card, inherited users - see utils.get_user_template_pairs), not
	just the Mapping table. Same keys get_user_mappings has always returned:
	cost_center / location_code are ERP codes, *_id are doc names."""
	pairs = get_user_template_pairs(user, memo)
	if not pairs:
		return []

	units = {u for u, _cc, _loc in pairs}
	ccs = {cc for _u, cc, _loc in pairs}
	locs = {loc for _u, _cc, loc in pairs}
	unit_info = {
		str(r.name): r
		for r in frappe.get_all(
			"Unit", filters={"name": ["in", list(units)]}, fields=["name", "unit_decription"]
		)
	}
	cc_info = {
		str(r.name): r
		for r in frappe.get_all(
			"Cost Center", filters={"name": ["in", list(ccs)]}, fields=["name", "cost_center", "cc_descr"]
		)
	}
	loc_info = {
		str(r.name): r
		for r in frappe.get_all(
			"Location Code",
			filters={"name": ["in", list(locs)]},
			fields=["name", "location_code", "decription", "state"],
		)
	}

	rows = []
	for unit, cc, loc in pairs:
		u = unit_info.get(unit) or {}
		c = cc_info.get(cc) or {}
		lc = loc_info.get(loc) or {}
		rows.append(
			{
				"full_name": full_name or user,
				"user": user,
				"unit": unit,
				"unit_description": u.get("unit_decription") or "",
				"cost_center": str(c.get("cost_center") or ""),
				"cost_center_description": c.get("cc_descr") or "",
				"cost_center_id": cc,
				"location_code_id": loc,
				"location_code": str(lc.get("location_code") or ""),
				"location_description": lc.get("decription") or "",
				"state": lc.get("state") or "",
			}
		)
	rows.sort(
		key=lambda r: (
			r["unit"],
			r["cost_center"],
			r["location_code"],
			r["cost_center_id"],
			r["location_code_id"],
		)
	)
	return rows


def _check_user_arg(user):
	"""A non-admin may only act on their own user."""
	current_user = frappe.session.user
	user = user or current_user
	if user != current_user and not is_finance_admin(current_user):
		frappe.throw("You do not have access to this user's data.", frappe.PermissionError)
	return user


# Exposes is_finance_admin() as a boolean the Vue page can branch on directly, instead of re-deriving the admin role check client-side the way the legacy Desk page's JS used to.
@whitelist()
def is_import_template_admin():
	return bool(is_finance_admin())


@whitelist()
def has_import_template_linked(user: str | None = None):
	user = _check_user_arg(user)
	return bool(_template_access_doc(user))


@whitelist(methods=["POST"])
def start_budget_template_generation(user: str | None = None, entity_data: str | dict | list | None = None):
	# The page sends the card's user: an admin can generate another user's
	# template. This argument used to be missing, so Frappe dropped it and
	# the job ran for the admin while the page polled the other user's key.
	user = _check_user_arg(user)

	# Clear any previous generation's cache entry synchronously, before
	# enqueueing the new job - otherwise a still-live entry from an earlier
	# request (the cache key is the same for every generation this user
	# starts, with a 1-hour TTL) gets served instantly to the FIRST poll of
	# THIS request, even though the new job hasn't started yet. The frontend
	# then treats that stale file as "ready" and downloads old/wrong data
	# with zero polling delay - confirmed live: start_budget_template_
	# generation and the very next download_generated_template call landed
	# in the same second, with no matching generate_budget_template entry
	# in the worker log yet, because what actually got served was a leftover
	# cache entry from an earlier generation, not this one.
	frappe.cache().delete_value(f"budget_template_{user}")

	frappe.enqueue(
		"budget_mis.api.budget_import_template.generate_budget_template",
		queue="long",
		timeout=1800,
		# One generation per user at a time: a double-click (or a retry while
		# the first is still running) would otherwise queue a second 30-min
		# job for the same user, racing on the same cache key.
		job_id=f"budget_template_{user}",
		deduplicate=True,
		user=user,
		entity_data=entity_data,
	)

	return {"status": "started"}


def generate_budget_template(user=None, entity_data=None):
	user = user or frappe.session.user

	# ── Parse entity_data ─────────────────────────────────
	if entity_data and isinstance(entity_data, str):
		entity_data = frappe.parse_json(entity_data)

	if isinstance(entity_data, dict):
		entity_data = [entity_data]

	# ── Template + rows from the user's full access ────────
	access = _template_access_doc(user)
	if not access:
		return

	allow_edit = access.allow_edit_template or 0
	import_template = frappe.get_doc("Import Templates", access.import_template_id)
	template_items = import_template.import_template_item_list
	financial_year = current_financial_year()

	mappings = get_template_rows(user)
	if entity_data:
		# The selection only picks among the user's own rows: rows come from
		# the server, never from the request, so a hand-made entity_data
		# cannot add a Cost Center / Location the user was not granted.
		wanted = {
			(str(e.get("cost_center_id") or ""), str(e.get("location_code_id") or ""))
			for e in entity_data
			if isinstance(e, dict)
		}
		mappings = [m for m in mappings if (m["cost_center_id"], m["location_code_id"]) in wanted]

	def get_field(key, mapping):
		return mapping.get(key) or ""

	# ── Create Excel ──────────────────────────────────────
	tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
	tmp.close()  # delete=False keeps the file; xlsxwriter reopens it by name

	workbook = xlsxwriter.Workbook(tmp.name)
	worksheet = workbook.add_worksheet("Finance Budget Import")

	header_format = workbook.add_format({"bold": True, "locked": True})

	if allow_edit:
		locked = workbook.add_format({"locked": False})
		unlocked = workbook.add_format({"locked": False, "num_format": "0.00"})
	else:
		locked = workbook.add_format({"locked": True})
		unlocked = workbook.add_format({"locked": False, "num_format": "0.00"})

	headers = [
		"Entity / Unit",
		"Entity / Unit Description",
		"Cost Center",
		"Cost Center(Original)",
		"Cost Center Description",
		"Location code",
		"Location code(Original)",
		"Location Description",
		"State",
		"Financial year",
		"Uploaded By",
		"Type of expense ID (Budget Amounts)",
		"Head of expense (Budget Amounts)",
		"Sub head of expense (Budget Amounts)",
		"Type of expense (Budget Amounts)",
		"April (Budget Amounts)",
		"May (Budget Amounts)",
		"June (Budget Amounts)",
		"July (Budget Amounts)",
		"August (Budget Amounts)",
		"September (Budget Amounts)",
		"October (Budget Amounts)",
		"November (Budget Amounts)",
		"December (Budget Amounts)",
		"January (Budget Amounts)",
		"February (Budget Amounts)",
		"March (Budget Amounts)",
		"Quarter 1 Total Amount (Budget Amounts)",
		"Quarter 2 Total Amount (Budget Amounts)",
		"Quarter 3 Total Amount (Budget Amounts)",
		"Quarter 4 Total Amount (Budget Amounts)",
		"Year Total Amount (Budget Amounts)",
	]

	col_widths = [len(h) for h in headers]

	for col, header in enumerate(headers):
		worksheet.write(0, col, header, header_format)

	worksheet.freeze_panes(1, 0)

	row_index = 1

	for mapping in mappings:
		first_row = True

		for item in template_items:
			if first_row:
				parent_values = [
					get_field("unit", mapping),
					get_field("unit_description", mapping),
					get_field("cost_center_id", mapping),
					get_field("cost_center", mapping),
					get_field("cost_center_description", mapping),
					get_field("location_code_id", mapping),
					get_field("location_code", mapping),
					get_field("location_description", mapping),
					get_field("state", mapping),
					financial_year,
					user,
				]
				first_row = False
			else:
				parent_values = [""] * 11

			row = [
				*parent_values,
				item.type_of_expense_id,
				item.head_of_expense,
				item.sub_head_of_expense,
				item.type_of_expense,
			]

			for col, val in enumerate(row):
				# write_string: write() would turn a request-supplied "=..." into a live formula
				if isinstance(val, str):
					worksheet.write_string(row_index, col, val, locked)
				else:
					worksheet.write(row_index, col, val, locked)
				if val:
					col_widths[col] = max(col_widths[col], len(str(val)))

			# Editable monthly fields
			for col in range(15, 27):
				worksheet.write(row_index, col, 0, unlocked)

			r = row_index + 1
			worksheet.write_formula(row_index, 27, f"=SUM(P{r}:R{r})")
			worksheet.write_formula(row_index, 28, f"=SUM(S{r}:U{r})")
			worksheet.write_formula(row_index, 29, f"=SUM(V{r}:X{r})")
			worksheet.write_formula(row_index, 30, f"=SUM(Y{r}:AA{r})")
			worksheet.write_formula(row_index, 31, f"=SUM(AB{r}:AE{r})")

			row_index += 1

	if not allow_edit:
		worksheet.protect("[REDACTED-PASSWORD]")

	for i, width in enumerate(col_widths):
		worksheet.set_column(i, i, width + 3)

	workbook.close()

	frappe.cache().set_value(f"budget_template_{user}", tmp.name, expires_in_sec=3600)


@whitelist()
def download_generated_template(user: str | None = None):
	# Must accept and use the SAME `user` the frontend passes as a query
	# param (confirmed: frontend/src/data/budgetImportTemplate.js always
	# sends ?user=<targetEmail>) - not just frappe.session.user, which is
	# whoever is CURRENTLY LOGGED IN, not necessarily the person whose
	# template was generated. An admin browsing another user's card (e.g.
	# "Budi" downloading "Salary and Benefit"'s template) kicks off
	# generation keyed by that target user's email
	# (start_budget_template_generation/generate_budget_template both take
	# an explicit `user` arg and write to frappe.cache() under
	# budget_template_{user}), but this function was reading
	# frappe.session.user instead - looking up budget_template_{admin's own
	# email}, a cache key that was never written to, so it polled "still
	# processing" forever even after the real file had already finished
	# generating under the other key. Falls back to frappe.session.user only
	# when no user param is given (the self-service case, where they're the
	# same anyway) rather than requiring every call site to pass it.
	#
	# Same cross-user access rule as has_import_template_linked: a non-admin
	# can only ever ask about their own user.
	user = _check_user_arg(user)

	path = frappe.cache().get_value(f"budget_template_{user}")

	if not path:
		return {"status": "processing"}

	with open(path, "rb") as f:
		frappe.response["filename"] = f"Budget_mis_Import_{nowdate()}.xlsx"
		frappe.response["filecontent"] = f.read()
		frappe.response["type"] = "download"
