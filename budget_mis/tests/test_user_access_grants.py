"""Finance user access grant types (utils.get_user_access_scope): by Unit,
by Cost Center + Location Code mapping, by Number Card and by inherited user.
All master data here is fake and rolled back by the test framework."""

import frappe
from frappe.tests import IntegrationTestCase

from budget_mis import utils
from budget_mis.tests._helpers import make_user

LEAD_A = "uatest-lead-a@example.com"
LEAD_B = "uatest-lead-b@example.com"
MANAGER = "uatest-manager@example.com"
HEAD = "uatest-head@example.com"
CARD_USER = "uatest-card@example.com"
UNIT_USER = "uatest-unit@example.com"


def _force_insert(data, name):
	"""Insert with a fixed name. Child rows get fixed names too, under
	in_import, because the local naming-series counters are out of sync."""
	data = dict(data)
	for key, value in data.items():
		if isinstance(value, list):
			data[key] = [{**row, "name": f"UAT-{name}-{key}-{i}"} for i, row in enumerate(value)]
	doc = frappe.get_doc(data)
	doc.flags.name_set = True
	doc.name = name
	doc.flags.ignore_mandatory = True
	doc.flags.ignore_links = True
	doc.flags.ignore_permissions = True
	doc.flags.ignore_validate = True
	in_import = frappe.flags.in_import
	frappe.flags.in_import = True
	try:
		doc.insert()
	finally:
		frappe.flags.in_import = in_import
	return doc


def _access(user, name, **tables):
	return _force_insert({"doctype": "Finance user access", "user": user, **tables}, name)


class TestUserAccessGrants(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		for u in (LEAD_A, LEAD_B, MANAGER, HEAD, CARD_USER, UNIT_USER):
			make_user(u)

		for unit in ("UAT-U1", "UAT-U2"):
			_force_insert({"doctype": "Unit", "unit_decription": unit}, unit)
		for name, unit, erp in (
			("990001", "UAT-U1", "9001"),
			("990002", "UAT-U1", "9002"),
			("990003", "UAT-U2", "9003"),
		):
			_force_insert({"doctype": "Cost Center", "set_id": unit, "cost_center": erp}, name)
		for name, unit, erp in (
			("990101", "UAT-U1", "8001"),
			("990102", "UAT-U1", "8002"),
			("990103", "UAT-U2", "8003"),
		):
			_force_insert({"doctype": "Location Code", "unit": unit, "location_code": erp}, name)

		def row(cc, loc, ref="Both", unit="UAT-U1"):
			ccs = {"990001": "9001", "990002": "9002", "990003": "9003"}
			locs = {"990101": "8001", "990102": "8002", "990103": "8003"}
			return {
				"unit": unit,
				"cost_center": cc,
				"cost_center_erp": ccs.get(cc),
				"location_code": loc,
				"location_code_erp": locs.get(loc),
				"reference_for": ref,
			}

		# Leaf card: one Both row, one Budget-only row, one Actual-only row.
		_force_insert(
			{
				"doctype": "Overview number cards settings",
				"number_card_title": "UAT Leaf",
				"type": "Define by Cost Centre and Location Code",
				"cost_centre_and_location_code_grouping": [
					row("990001", "990101"),
					row("990002", "990102", ref="Budget"),
					row("990003", "990103", ref="Actual", unit="UAT-U2"),
				],
			},
			"990201",
		)
		# Leaf card with a row that names no location: any location of the unit.
		_force_insert(
			{
				"doctype": "Overview number cards settings",
				"number_card_title": "UAT Open",
				"type": "Define by Cost Centre and Location Code",
				"cost_centre_and_location_code_grouping": [row("990003", None, unit="UAT-U2")],
			},
			"990202",
		)
		# Card Mapping parent that points at the open card and at itself (cycle).
		_force_insert(
			{
				"doctype": "Overview number cards settings",
				"number_card_title": "UAT Parent",
				"type": "Define by Card Mapping",
				"sub_items": [{"sub_setting": "990202"}, {"sub_setting": "990203"}],
			},
			"990203",
		)

		_access(UNIT_USER, "UAT-FUA-UNIT", units=[{"unit": "UAT-U1"}])
		_access(CARD_USER, "UAT-FUA-CARD", number_cards=[{"number_card": "990201"}])
		_access(
			LEAD_A,
			"UAT-FUA-LEAD-A",
			mapping=[
				{
					"unit": "UAT-U1",
					"cost_center": "990001",
					"cost_center_erp": "9001",
					"location_code": "990101",
					"location_code_erp": "8001",
				}
			],
		)
		_access(LEAD_B, "UAT-FUA-LEAD-B", number_cards=[{"number_card": "990203"}])
		_access(MANAGER, "UAT-FUA-MANAGER", inherit_from_users=[{"user": LEAD_A}, {"user": LEAD_B}])
		# HEAD -> MANAGER -> leads; MANAGER also back to HEAD would be a cycle,
		# exercised by test_inheritance_cycle_is_ignored.
		_access(HEAD, "UAT-FUA-HEAD", inherit_from_users=[{"user": MANAGER}])

	def setUp(self):
		utils.clear_user_access_scope_cache()

	def tearDown(self):
		frappe.set_user("Administrator")
		utils.clear_user_access_scope_cache()

	def test_by_unit_grants_every_cost_center_and_location(self):
		scope = utils.get_user_access_scope(UNIT_USER)
		self.assertEqual(scope["unit"], {"UAT-U1"})
		self.assertEqual(scope["cost_center"], {"990001", "990002"})
		self.assertEqual(scope["location_code"], {"990101", "990102"})
		self.assertEqual(scope["cost_center_erp"], {"9001", "9002"})
		self.assertEqual(scope["location_code_erp"], {"8001", "8002"})

	def test_by_unit_is_live(self):
		self.assertNotIn("990009", utils.get_user_access_scope(UNIT_USER)["cost_center"])
		# Inserting a Cost Center fires the cache-clearing hook.
		_force_insert({"doctype": "Cost Center", "set_id": "UAT-U1", "cost_center": "9009"}, "990009")
		self.assertIn("990009", utils.get_user_access_scope(UNIT_USER)["cost_center"])

	def test_by_number_card_respects_reference_for(self):
		scope = utils.get_user_access_scope(CARD_USER)
		self.assertEqual(scope["unit"], {"UAT-U1", "UAT-U2"})
		# Budget side: Both + Budget-only rows.
		self.assertEqual(scope["cost_center"], {"990001", "990002"})
		self.assertEqual(scope["location_code"], {"990101", "990102"})
		# Actual side: Both + Actual-only rows.
		self.assertEqual(scope["cost_center_erp"], {"9001", "9003"})
		self.assertEqual(scope["location_code_erp"], {"8001", "8003"})

	def test_card_mapping_recurses_and_open_row_grants_unit_locations(self):
		scope = utils.get_user_access_scope(LEAD_B)
		self.assertEqual(scope["cost_center"], {"990003"})
		self.assertEqual(scope["location_code"], {"990103"})
		self.assertEqual(scope["location_code_erp"], {"8003"})

	def test_inherit_is_union_of_tagged_users(self):
		scope = utils.get_user_access_scope(MANAGER)
		self.assertEqual(scope["cost_center"], {"990001", "990003"})
		self.assertEqual(scope["location_code"], {"990101", "990103"})
		self.assertEqual(scope["unit"], {"UAT-U1", "UAT-U2"})

	def test_inherit_is_transitive(self):
		self.assertEqual(utils.get_user_access_scope(HEAD), utils.get_user_access_scope(MANAGER))

	def test_inheritance_cycle_is_ignored(self):
		doc = frappe.get_doc("Finance user access", "UAT-FUA-LEAD-A")
		doc.append("inherit_from_users", {"user": HEAD})
		doc.flags.ignore_permissions = doc.flags.ignore_links = True
		doc.save()
		scope = utils.get_user_access_scope(HEAD)
		self.assertEqual(scope["cost_center"], {"990001", "990003"})
		self.assertEqual(utils.get_user_access_scope(LEAD_A), scope)

	def test_saving_access_clears_other_users_cache(self):
		before = utils.get_user_access_scope(MANAGER)
		self.assertNotIn("990002", before["cost_center"])
		doc = frappe.get_doc("Finance user access", "UAT-FUA-LEAD-A")
		doc.append("units", {"unit": "UAT-U1"})
		doc.flags.ignore_permissions = doc.flags.ignore_links = True
		doc.save()
		self.assertIn("990002", utils.get_user_access_scope(MANAGER)["cost_center"])

	def test_get_allowed_functions_use_scope(self):
		frappe.set_user(MANAGER)
		self.assertEqual(utils.get_allowed_units(), {"UAT-U1", "UAT-U2"})
		self.assertEqual(utils.get_allowed_cost_centers_erp(), {"9001", "9003"})
		utils.get_allowed_units().add("MUTATED")
		self.assertNotIn("MUTATED", utils.get_allowed_units())

	def test_user_without_grants_is_empty_not_none(self):
		make_user("uatest-nothing@example.com")
		scope = utils.get_user_access_scope("uatest-nothing@example.com")
		self.assertIsNotNone(scope)
		self.assertTrue(all(v == set() for v in scope.values()))

	def test_cannot_inherit_from_self(self):
		doc = frappe.get_doc("Finance user access", "UAT-FUA-MANAGER")
		doc.append("inherit_from_users", {"user": MANAGER})
		doc.flags.ignore_permissions = doc.flags.ignore_links = True
		self.assertRaises(frappe.ValidationError, doc.save)

	def test_duplicate_grant_rows_are_dropped(self):
		doc = frappe.get_doc("Finance user access", "UAT-FUA-MANAGER")
		doc.append("inherit_from_users", {"user": LEAD_A})
		doc.flags.ignore_permissions = doc.flags.ignore_links = True
		doc.save()
		self.assertEqual([r.user for r in doc.inherit_from_users], [LEAD_A, LEAD_B])

	# --- Budget import template pairs (utils.get_user_template_pairs) ---

	def _budget(self, name, unit, cc, loc):
		_force_insert(
			{"doctype": "Finance Budget", "set_id": unit, "cost_center": cc, "location_code": loc}, name
		)

	def test_template_unit_grant_lists_pairs_in_use_only(self):
		# UAT-U1 has 2 x 2 possible pairs; only LEAD_A's mapping pair is in use.
		self.assertEqual(utils.get_user_template_pairs(UNIT_USER), {("UAT-U1", "990001", "990101")})
		self._budget("UAT-FB-1", "UAT-U1", "990002", "990102")
		self.assertEqual(
			utils.get_user_template_pairs(UNIT_USER),
			{("UAT-U1", "990001", "990101"), ("UAT-U1", "990002", "990102")},
		)

	def test_template_pair_in_use_must_belong_to_unit(self):
		# 990103 is a UAT-U2 location: the upload would reject it under UAT-U1.
		self._budget("UAT-FB-2", "UAT-U1", "990002", "990103")
		self.assertNotIn(("UAT-U1", "990002", "990103"), utils.get_user_template_pairs(UNIT_USER))

	def test_template_card_rows_skip_actual_only(self):
		self.assertEqual(
			utils.get_user_template_pairs(CARD_USER),
			{("UAT-U1", "990001", "990101"), ("UAT-U1", "990002", "990102")},
		)

	def test_template_open_card_row_and_inheritance(self):
		self.assertEqual(utils.get_user_template_pairs(LEAD_B), set())
		self._budget("UAT-FB-3", "UAT-U2", "990003", "990103")
		self.assertEqual(utils.get_user_template_pairs(LEAD_B), {("UAT-U2", "990003", "990103")})
		self.assertEqual(
			utils.get_user_template_pairs(HEAD),
			{("UAT-U1", "990001", "990101"), ("UAT-U2", "990003", "990103")},
		)

	def test_template_rows_and_user_mappings(self):
		from budget_mis.api.budget_import_template import get_template_rows
		from budget_mis.api.filter_options import get_user_mappings

		rows = {r["cost_center_id"]: r for r in get_template_rows(MANAGER)}
		row = rows["990001"]
		self.assertEqual(
			(row["unit"], row["cost_center"], row["location_code_id"], row["location_code"]),
			("UAT-U1", "9001", "990101", "8001"),
		)
		frappe.set_user(MANAGER)
		mappings = get_user_mappings()
		self.assertEqual({r["user"] for r in mappings}, {MANAGER})
		self.assertEqual({r["cost_center_id"] for r in mappings}, set(rows))

	def test_template_other_user_needs_admin(self):
		from budget_mis.api.budget_import_template import has_import_template_linked

		frappe.set_user(MANAGER)
		self.assertRaises(frappe.PermissionError, has_import_template_linked, LEAD_A)
		self.assertFalse(has_import_template_linked())


class TestOperatingUnitOptions(IntegrationTestCase):
	"""get_theme / get_theme_mappings list an Operating Unit only when one of
	its rows overlaps the user's Cost Center + Location grants, not merely
	their Unit."""

	USER = "uatest-ou@example.com"

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		make_user(cls.USER)
		_force_insert({"doctype": "Unit", "unit_decription": "UAT-OU"}, "UAT-OU")

		def card(name, title, cc, cc_erp, loc, loc_erp):
			_force_insert(
				{
					"doctype": "Overview number cards settings",
					"number_card_title": title,
					"type": "Define by Cost Centre and Location Code",
					"combination_table_settings": [{"table_name": "Operating Unit Filter Option"}],
					"cost_centre_and_location_code_grouping": [
						{
							"unit": "UAT-OU",
							"cost_center": cc,
							"cost_center_erp": cc_erp,
							"location_code": loc,
							"location_code_erp": loc_erp,
							"reference_for": "Both",
						}
					],
				},
				name,
			)

		card("990301", "UAT OU Mine", "990311", "9311", "990321", "8321")
		card("990302", "UAT OU Same Unit Only", "990312", "9312", "990322", "8322")
		# Parent made of both: all of the user's overlap is in "Mine", which
		# is an option itself, so the parent adds nothing and is hidden.
		_force_insert(
			{
				"doctype": "Overview number cards settings",
				"number_card_title": "UAT OU Parent",
				"type": "Define by Card Mapping",
				"combination_table_settings": [{"table_name": "Operating Unit Filter Option"}],
				"sub_items": [{"sub_setting": "990301"}, {"sub_setting": "990302"}],
			},
			"990303",
		)
		_access(
			cls.USER,
			"UAT-FUA-OU",
			mapping=[
				{
					"unit": "UAT-OU",
					"cost_center": "990311",
					"cost_center_erp": "9311",
					"location_code": "990321",
					"location_code_erp": "8321",
				}
			],
		)

	def setUp(self):
		utils.clear_user_access_scope_cache()
		frappe.set_user(self.USER)

	def tearDown(self):
		frappe.set_user("Administrator")
		utils.clear_user_access_scope_cache()

	def test_only_overlapping_operating_units_are_listed(self):
		from budget_mis.api.filter_options import get_theme

		titles = {t["number_card_title"] for t in get_theme()}
		self.assertIn("UAT OU Mine", titles)
		self.assertNotIn("UAT OU Same Unit Only", titles)

	def test_non_overlapping_card_maps_to_nothing(self):
		from budget_mis.api.filter_options import get_theme_mappings

		self.assertEqual(get_theme_mappings("990302")["units"], [])
		mine = get_theme_mappings("990301")
		self.assertEqual([u["value"] for u in mine["units"]], ["UAT-OU"])
		self.assertEqual([c["value"] for c in mine["cost_centers"] if c["value"]], ["990311"])

	def test_parent_hidden_when_one_option_child_holds_all_access(self):
		from budget_mis.api.filter_options import get_theme

		self.assertNotIn("UAT OU Parent", {t["number_card_title"] for t in get_theme()})

	def test_parent_shown_when_access_spans_children(self):
		from budget_mis.api.filter_options import get_theme

		frappe.set_user("Administrator")
		doc = frappe.get_doc("Finance user access", "UAT-FUA-OU")
		doc.append(
			"mapping",
			{
				"unit": "UAT-OU",
				"cost_center": "990312",
				"cost_center_erp": "9312",
				"location_code": "990322",
				"location_code_erp": "8322",
			},
		)
		doc.flags.ignore_permissions = doc.flags.ignore_links = True
		doc.save()
		frappe.set_user(self.USER)
		titles = {t["number_card_title"] for t in get_theme()}
		self.assertTrue({"UAT OU Parent", "UAT OU Mine", "UAT OU Same Unit Only"} <= titles)


class TestNarrowToUserAccess(IntegrationTestCase):
	"""utils.narrow_to_user_access: report filters are cut down to the user's
	own Cost Centers / Locations, not just their Units."""

	USER = "uatest-narrow@example.com"

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		make_user(cls.USER)
		_access(
			cls.USER,
			"UAT-FUA-NARROW",
			mapping=[
				{
					"unit": "UAT-N",
					"cost_center": "990411",
					"cost_center_erp": "9411",
					"location_code": "990421",
					"location_code_erp": "8421",
				}
			],
		)

	def setUp(self):
		utils.clear_user_access_scope_cache()

	def tearDown(self):
		frappe.set_user("Administrator")
		utils.clear_user_access_scope_cache()

	def test_admin_unchanged(self):
		self.assertEqual(utils.narrow_to_user_access("1,2", None, "x", None), ("1,2", None, "x", None))

	def test_nothing_requested_means_all_allowed(self):
		frappe.set_user(self.USER)
		self.assertEqual(utils.narrow_to_user_access(), ("990411", "990421", "9411", "8421"))

	def test_foreign_values_dropped(self):
		frappe.set_user(self.USER)
		cc, loc, cc_erp, loc_erp = utils.narrow_to_user_access("990411,123", "999", ["9411", "1"], "")
		self.assertEqual((cc, cc_erp, loc_erp), ("990411", "9411", "8421"))
		# Only foreign values requested: matches nothing, never "" (= any).
		self.assertEqual(loc, utils.NO_ACCESS)

	def test_unit_only_mapping_row_grants_whole_unit(self):
		frappe.set_user("Administrator")
		_force_insert({"doctype": "Cost Center", "set_id": "UAT-N2", "cost_center": "9412"}, "990412")
		doc = frappe.get_doc("Finance user access", "UAT-FUA-NARROW")
		doc.append("mapping", {"unit": "UAT-N2"})
		doc.flags.ignore_permissions = doc.flags.ignore_links = True
		doc.save()
		self.assertIn("990412", utils.get_user_access_scope(self.USER)["cost_center"])
