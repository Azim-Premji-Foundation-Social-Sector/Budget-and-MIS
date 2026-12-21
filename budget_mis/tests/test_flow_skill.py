import re
import unittest
from pathlib import Path

from budget_mis.ai.flow import TOOLS
from budget_mis.ai.tools import MONTHLY_MIS_SECTIONS

SKILL = (Path(__file__).resolve().parents[2] / "skills" / "budget-mis" / "SKILL.md").read_text()
TOOL_PARAMETERS = {tool.name: set(tool.parameters.get("properties", {})) for tool in TOOLS}


class TestFlowSkill(unittest.TestCase):
	"""skills/budget-mis/SKILL.md names only tools and arguments the agent really has."""

	def test_named_tools_exist(self):
		named = set(re.findall(r"`((?:get|list|resolve|chart|create|search|run)_[a-z_]+)", SKILL))
		self.assertTrue(named)
		self.assertEqual(named - set(TOOL_PARAMETERS), set())

	def test_example_calls_use_real_arguments(self):
		calls = re.findall(r"`([a-z_]+)\(([^`]*)\)`", SKILL)
		self.assertTrue(calls)
		for name, arguments in calls:
			if name not in TOOL_PARAMETERS:
				continue
			for argument in re.findall(r"([a-z_]+)=", arguments):
				self.assertIn(argument, TOOL_PARAMETERS[name], f"{name}({argument}=...)")

	def test_monthly_mis_sections_match(self):
		for section in MONTHLY_MIS_SECTIONS:
			self.assertIn(f'`"{section}"`', SKILL)

	def test_group_by_values_match(self):
		for value in ("unit", "operating_unit", "head"):
			self.assertIn(f'`"{value}"`', SKILL)
