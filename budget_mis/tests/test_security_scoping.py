"""Permission-scoping tests (CLAUDE.md traps #3-#6): None vs [] vs subset,
row scoping, grouped-unit scoping and ERP-code scoping in get_theme_mappings."""

from unittest.mock import MagicMock, patch

import frappe
from frappe.tests import IntegrationTestCase

from budget_mis import utils
from budget_mis.api import filter_options, grouped_actuals, number_card_settings
from budget_mis.tests._helpers import fake_http_request, make_finance_access, make_user

RESTRICTED = "sectest-restricted@example.com"
NOACCESS = "sectest-noaccess@example.com"
FN = grouped_actuals.group_actuals_ytd
FN_PATH = "budget_mis.api.grouped_actuals.group_actuals_ytd"

ROWS = [
	{"business_unit": "UNIT-A", "v": 1},
	{"business_unit": "UNIT-B", "v": 2},
	{"business_unit": "UNIT-C", "v": 3},
]


class ScopingBase(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		make_user(RESTRICTED)
		make_user(NOACCESS)
		make_finance_access(
			RESTRICTED,
			[
				{"unit": "UNIT-A", "cost_center": "CC-A", "location_code": "LOC-A"},
				{"unit": "UNIT-B", "cost_center": "CC-B", "location_code": "LOC-B"},
			],
		)

	def tearDown(self):
		frappe.set_user("Administrator")


class TestAllowedSets(ScopingBase):
	def test_admin_is_none(self):
		frappe.set_user("Administrator")
		self.assertIsNone(utils.get_allowed_units())
		self.assertIsNone(utils.get_allowed_cost_centers())
		self.assertIsNone(utils.get_allowed_location_codes())

	def test_restricted_user_gets_set(self):
		frappe.set_user(RESTRICTED)
		self.assertEqual(utils.get_allowed_units(), {"UNIT-A", "UNIT-B"})
		self.assertEqual(utils.get_allowed_cost_centers(), {"CC-A", "CC-B"})
		self.assertEqual(utils.get_allowed_location_codes(), {"LOC-A", "LOC-B"})

	def test_no_access_is_empty_set_not_none(self):
		frappe.set_user(NOACCESS)
		for fn in (utils.get_allowed_units, utils.get_allowed_cost_centers, utils.get_allowed_location_codes):
			result = fn()
			self.assertIsNotNone(result)
			self.assertEqual(result, set())
			self.assertFalse(result is None)  # [] / set() must never read as "unrestricted"

	def test_explicit_user_argument(self):
		self.assertEqual(utils.get_allowed_units(RESTRICTED), {"UNIT-A", "UNIT-B"})
		self.assertEqual(utils.get_allowed_units(NOACCESS), set())

	def test_require_unit_access(self):
		frappe.set_user(RESTRICTED)
		utils.require_unit_access("UNIT-A,UNIT-B")
		with self.assertRaises(frappe.PermissionError):
			utils.require_unit_access("UNIT-A,UNIT-C")
		frappe.set_user(NOACCESS)
		with self.assertRaises(frappe.PermissionError):
			utils.require_unit_access("UNIT-A")


class TestScopeRowsToAllowedUnits(ScopingBase):
	def _scoped(self, user):
		frappe.set_user(user)
		with fake_http_request(path=f"/api/v2/method/{FN_PATH}"):
			return grouped_actuals._scope_rows_to_allowed_units(list(ROWS), FN)

	def test_admin_gets_all(self):
		self.assertEqual(self._scoped("Administrator"), ROWS)

	def test_restricted_gets_subset(self):
		self.assertEqual([r["business_unit"] for r in self._scoped(RESTRICTED)], ["UNIT-A", "UNIT-B"])

	def test_no_access_gets_empty(self):
		self.assertEqual(self._scoped(NOACCESS), [])

	def test_internal_call_is_not_rescoped(self):
		# no HTTP request: trusted internal caller keeps the full result
		frappe.set_user(NOACCESS)
		self.assertEqual(grouped_actuals._scope_rows_to_allowed_units(list(ROWS), FN), ROWS)


class TestScopeGroupsToUser(ScopingBase):
	GROUPS = [{"unit": "UNIT-A"}, {"unit": "UNIT-C"}, {"unit": None}, {}]  # noqa: RUF012
	FN = number_card_settings.get_combination_table_settings_test
	PATH = "budget_mis.api.number_card_settings.get_combination_table_settings_test"

	def _run(self, user, direct=True):
		frappe.set_user(user)
		if not direct:
			return number_card_settings._scope_groups_to_user(list(self.GROUPS), self.FN)
		with fake_http_request(path=f"/api/v2/method/{self.PATH}"):
			return number_card_settings._scope_groups_to_user(list(self.GROUPS), self.FN)

	def test_admin_unrestricted(self):
		self.assertEqual(self._run("Administrator"), self.GROUPS)

	def test_restricted_subset(self):
		self.assertEqual(self._run(RESTRICTED), [{"unit": "UNIT-A"}])

	def test_no_access_empty(self):
		self.assertEqual(self._run(NOACCESS), [])

	def test_internal_call_unscoped(self):
		self.assertEqual(self._run(NOACCESS, direct=False), self.GROUPS)


class TestThemeMappingsErpScoping(ScopingBase):
	"""get_theme_mappings must scope ERP-code-only (actuals-side) entries
	against the user's ERP-code lists, not the doc-name lists (trap #1/#6)."""

	GROUPS = [  # noqa: RUF012
		{
			"unit": "UNIT-A",
			"cost_centers": ["CC-A", "CC-OTHER"],
			"cost_centers_erp": ["ERP-CC-A", "ERP-CC-OTHER"],
			"locations": ["LOC-A", "LOC-OTHER"],
			"locations_erp": ["ERP-LOC-A", "ERP-LOC-OTHER"],
		},
		{
			"unit": "UNIT-C",  # not allowed at all
			"cost_centers": ["CC-C"],
			"cost_centers_erp": ["ERP-CC-C"],
			"locations": ["LOC-C"],
			"locations_erp": ["ERP-LOC-C"],
		},
	]

	def _call(self, admin, allowed):
		with (
			patch.object(filter_options, "resolve_grouped_units", return_value=self.GROUPS),
			patch.object(filter_options.frappe, "get_doc", return_value=MagicMock()),
			patch.object(filter_options, "is_finance_admin", return_value=admin),
			patch.object(filter_options, "get_allowed_units", return_value=allowed["units"]),
			patch.object(filter_options, "get_allowed_cost_centers", return_value=allowed["cc"]),
			patch.object(filter_options, "get_allowed_location_codes", return_value=allowed["loc"]),
			patch.object(filter_options, "get_allowed_cost_centers_erp", return_value=allowed["cc_erp"]),
			patch.object(filter_options, "get_allowed_location_codes_erp", return_value=allowed["loc_erp"]),
		):
			return filter_options.get_theme_mappings.__wrapped__.__wrapped__("THEME")

	def test_restricted_user_only_sees_own_codes(self):
		res = self._call(
			False,
			{
				"units": {"UNIT-A"},
				"cc": {"CC-A"},
				"loc": {"LOC-A"},
				"cc_erp": {"ERP-CC-A"},
				"loc_erp": {"ERP-LOC-A"},
			},
		)
		self.assertEqual([u["value"] for u in res["units"]], ["UNIT-A"])
		self.assertEqual([c["value"] for c in res["cost_centers"] if c["value"]], ["CC-A"])
		self.assertEqual(
			[c["erp_cost_center_value"] for c in res["cost_centers"] if c["erp_cost_center_value"]],
			["ERP-CC-A"],
		)
		self.assertEqual([c["value"] for c in res["location_codes"] if c["value"]], ["LOC-A"])
		self.assertEqual(
			[c["erp_loc_value"] for c in res["location_codes"] if c["erp_loc_value"]], ["ERP-LOC-A"]
		)

	def test_no_access_sees_nothing(self):
		res = self._call(
			False, {"units": set(), "cc": set(), "loc": set(), "cc_erp": set(), "loc_erp": set()}
		)
		self.assertEqual(res, {"units": [], "cost_centers": [], "location_codes": []})

	def test_admin_sees_everything_allowed_by_theme(self):
		res = self._call(True, {"units": None, "cc": None, "loc": None, "cc_erp": None, "loc_erp": None})
		self.assertEqual([u["value"] for u in res["units"]], ["UNIT-A", "UNIT-C"])
		self.assertEqual(
			sorted(c["erp_cost_center_value"] for c in res["cost_centers"] if c["erp_cost_center_value"]),
			["ERP-CC-A", "ERP-CC-C", "ERP-CC-OTHER"],
		)


class TestMcpRouteIsScoped(ScopingBase):
	"""Frappe's built-in MCP endpoint (/api/v2/mcp) replaces form_dict with the tool
	arguments (no `cmd`) and calls v2.handle_rpc_call itself, so the URL never names
	the method. The checks must still fire."""

	TB = "budget_mis.api.trial_balance.get_trial_balance_raw_from_erp"

	def _call_via_mcp(self, user, method, name="call_method"):
		from types import SimpleNamespace

		payload = {
			"jsonrpc": "2.0",
			"id": 1,
			"method": "tools/call",
			"params": {"name": name, "arguments": {"method": method, "args": {}}},
		}
		request = SimpleNamespace(
			path="/api/v2/mcp",
			method="POST",
			get_json=lambda **kw: payload,
		)
		old = getattr(frappe.local, "request", None)
		frappe.local.request = request
		frappe.set_user(user)
		try:
			from frappe.mcp.tools.methods import call_method

			return call_method(method, {"fiscal_year": "2025", "accounting_period": "1"})
		finally:
			frappe.local.request = old

	def test_is_direct_http_call_true_for_mcp_target(self):
		from budget_mis.api import trial_balance
		from budget_mis.api.response_crypto import is_direct_http_call

		payload = {"params": {"name": "call_method", "arguments": {"method": self.TB}}}
		from types import SimpleNamespace

		with fake_http_request(path="/api/v2/mcp"):
			frappe.local.request = SimpleNamespace(path="/api/v2/mcp", get_json=lambda **kw: payload)
			self.assertTrue(is_direct_http_call(trial_balance.get_trial_balance_raw_from_erp))
			self.assertFalse(is_direct_http_call(FN))  # other endpoint: not the target

	def test_unknown_mcp_target_fails_closed(self):
		from types import SimpleNamespace

		from budget_mis.api.response_crypto import is_direct_http_call

		with fake_http_request(path="/api/v2/mcp"):
			frappe.local.request = SimpleNamespace(path="/api/v2/mcp", get_json=lambda **kw: {})
			self.assertTrue(is_direct_http_call(FN))

	def test_call_method_tool_enforces_system_manager(self):
		with self.assertRaises(frappe.PermissionError):
			self._call_via_mcp(NOACCESS, self.TB)


class TestEntrypointFailsClosed(ScopingBase):
	"""is_direct_http_call must not depend on knowing the route: the first budget_mis
	endpoint entered during an HTTP request is the one the client asked for."""

	def _run(self, outer, inner_check):
		from types import SimpleNamespace

		from budget_mis.api.response_crypto import entrypoint

		seen = {}

		@entrypoint
		def inner():
			seen["inner"] = inner_check(inner)
			return 1

		@entrypoint
		def top():
			seen["top"] = inner_check(top)
			return inner()

		old = getattr(frappe.local, "request", None)
		# a route this app has never heard of: no cmd, unknown path
		frappe.local.request = SimpleNamespace(path="/api/v9/some/new/route")
		try:
			top() if outer else inner()
		finally:
			frappe.local.request = old
		return seen

	def test_first_endpoint_is_direct_on_unknown_route(self):
		from budget_mis.api.response_crypto import is_direct_http_call

		seen = self._run(True, is_direct_http_call)
		self.assertTrue(seen["top"])
		self.assertFalse(seen["inner"])  # internal call from top

	def test_no_http_request_is_never_direct(self):
		from budget_mis.api.response_crypto import is_direct_http_call

		old = getattr(frappe.local, "request", None)
		frappe.local.request = None
		try:
			seen = {}
			from budget_mis.api.response_crypto import entrypoint

			@entrypoint
			def f():
				seen["v"] = is_direct_http_call(f)

			f()
		finally:
			frappe.local.request = old
		self.assertFalse(seen["v"])

	def test_whitelist_wrapper_marks_entry_for_plain_endpoints(self):
		# an endpoint decorated with the app's whitelist() that calls a guest_api
		# function internally must NOT make that inner call look direct
		from types import SimpleNamespace

		from budget_mis.api.response_crypto import is_direct_http_call

		old = getattr(frappe.local, "request", None)
		frappe.local.request = SimpleNamespace(path="/api/v2/method/x")
		try:
			result = {}

			def probe():
				result["inner"] = is_direct_http_call(FN)

			outer = grouped_actuals.__dict__  # noqa: F841 - FN's module is importable
			from budget_mis.api import response_crypto as rc

			@rc.entrypoint
			def outer_endpoint():
				probe()

			outer_endpoint()
		finally:
			frappe.local.request = old
		self.assertFalse(result["inner"])


class TestFoundationExportsAreAdminOnly(ScopingBase):
	NAMES = (
		"export_ppt",
		"export_summary_inr",
		"export_headcount",
		"export_annual",
		"export_estimate",
		"export_budget_estimate",
		"export_all",
	)

	def test_non_admin_is_refused_over_http(self):
		from budget_mis.api import export_reports

		frappe.set_user(RESTRICTED)
		for name in self.NAMES:
			fn = getattr(export_reports, name)
			with fake_http_request(path=f"/api/v2/method/budget_mis.api.export_reports.{name}"):
				frappe.local.request.path = f"/api/v2/method/budget_mis.api.export_reports.{name}"
				with self.assertRaises(frappe.PermissionError, msg=name):
					import inspect

					fn(*([None] * len(inspect.signature(fn).parameters)))

	def test_export_is_stamped_with_provenance(self):
		import base64
		import io

		import openpyxl

		from budget_mis.api import export_reports

		frappe.set_user("Administrator")
		wb = openpyxl.Workbook()
		wb.active["A1"] = "x"
		data = export_reports._wb_to_b64(wb)
		ws = openpyxl.load_workbook(io.BytesIO(base64.b64decode(data))).active
		self.assertIn(
			"not independently verified", " ".join(str(c.value) for r in ws.iter_rows() for c in r if c.value)
		)


class TestBudgetVsActualExportRecomputes(ScopingBase):
	def test_export_ignores_client_figures_and_scopes_to_user(self):
		import base64
		import io
		from unittest.mock import patch

		import openpyxl

		from budget_mis.api import export_reports

		server_heads = [{"name": "REAL HEAD", "ytd": 10, "total_posted_amt_ytd": 5, "sub_heads": []}]
		fake = [{"name": "FORGED HEAD", "ytd": 999999, "total_posted_amt_ytd": 1}]
		frappe.set_user(RESTRICTED)
		with patch(
			"budget_mis.api.budget_vs_actual._combined_actuals_report", return_value=server_heads
		) as m:
			result = export_reports.export_budget_vs_actual(
				"2025-26", "March", unit="UNIT-A", heads_data=__import__("json").dumps(fake)
			)
		self.assertTrue(m.call_args.kwargs["scope"])  # always scoped
		ws = openpyxl.load_workbook(io.BytesIO(base64.b64decode(result["data"]))).active
		text = " ".join(str(c.value) for r in ws.iter_rows() for c in r if c.value)
		self.assertIn("REAL HEAD", text)
		self.assertNotIn("FORGED HEAD", text)

	def test_unit_outside_access_is_refused(self):
		from budget_mis.api import export_reports

		frappe.set_user(RESTRICTED)
		with self.assertRaises(frappe.PermissionError):
			export_reports.export_budget_vs_actual("2025-26", "March", unit="UNIT-C")
