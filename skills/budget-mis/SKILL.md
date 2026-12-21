---
name: budget-mis
description: Read before calling any Budget MIS tool. Says which tool answers which question and with which arguments (get_actuals_summary, get_budget_summary, get_actuals_by_group, get_actuals_by_line_item, get_monthly_mis_summary, get_data_freshness, chart_actuals, create_report), what each returns, and how budget, actuals, utilisation, Operating Units, Units, Cost Centers, Locations, heads and Monthly MIS fit together. Use for any question about budget, spend, utilisation, a unit or Operating Unit, a head, Monthly MIS, a chart or report, data freshness, access, or why two figures differ.
---

# Budget MIS: tools, data and how to answer

### 1. Pick the tool from the question

| The user asks | Call | Never |
|---|---|---|
| Spent, actuals, utilisation, "how much is left", budget up to a month | `get_actuals_summary` | `get_budget_summary` |
| Full-year (annual, sanctioned) budget, budget by head | `get_budget_summary` | `get_actuals_summary` |
| Compare or rank Units, Operating Units or heads; "which unit spent most" | `get_actuals_by_group` | one `get_actuals_summary` per unit |
| What drives a head, which lines are over or under budget, a Sub Head or Type of Expense | `get_actuals_by_line_item` | `search_records` |
| Monthly MIS, an area (health, education, university, livelihoods, enablers), a campus or a MIS row | `get_monthly_mis_summary` | `get_actuals_summary` |
| A chart, graph, visual or report | `create_report`; if it returns `allowed: false`, `chart_actuals` | typing a chart yourself |
| "Is the data up to date", actuals that look low or zero | `get_data_freshness` | guessing |
| A figure smaller than expected, "why can't I see X" | `get_my_access` | another tool to get round it |
| Is this name an Operating Unit | `list_operating_units` | passing it as `unit` |
| What an Operating Unit covers | `resolve_operating_unit` | |
| Today's date, or a month other than "so far" | `get_today` | |

Call the tool straight away when the question names what it needs; do not call `get_today` or `list_operating_units` first by habit.

### 2. Arguments

Every argument is optional unless marked. Leave out what the user did not say: the defaults are the ones the user means.

| Argument | Pass | Default when left out |
|---|---|---|
| `financial_year` | `"2026-27"`. "Last year" is the year before the current one, e.g. `"2025-26"`. | the current financial year |
| `month` | a full English month name: `"November"`, never `"Nov"`, `"11"` or a date. Figures run year to date, April through that month. | the last completed month ("so far", "this year", "to date") |
| `unit` | Unit code(s), comma-separated: `"APU"`, `"APU,APPI"` | every unit the user can see |
| `operating_unit` | an Operating Unit's title or name from `list_operating_units`: `"Azim Premji School"` | none |
| `cost_center` | Cost Center code(s) exactly as given, comma-separated: `"111100"` | none |
| `location_code` | Location code(s) exactly as given, comma-separated: `"1001"` | none |

- Pass `unit` OR `operating_unit`, never both. A name of words (a school, a programme, a campus) is an Operating Unit; a short capital code like `APU` is a Unit. Unsure: call `list_operating_units`.
- An Operating Unit name that does not match fails with "not a known Operating Unit": call `list_operating_units`, pick the closest title, and call again once.
- `cost_center` and `location_code` work alone or with `unit`.

Tool-specific arguments:

- `get_actuals_by_group(by=...)`, `chart_actuals(by=...)`, `create_report(by=...)`: `by` is required and is exactly `"unit"`, `"operating_unit"` or `"head"`. These three take `month` and `financial_year` but no `unit` or `operating_unit`: to limit them to some names, `chart_actuals` and `create_report` take `names`, a list like `["APU", "APPI"]` (Unit codes when `by="unit"`, Operating Unit titles when `by="operating_unit"`).
- `chart_actuals` / `create_report`: `metric` is `"budget_vs_actual"` (default) or `"utilization"` (US spelling). `create_report` also needs `title`, e.g. `"Budget vs Actual - APU, APPI"`.
- `get_actuals_by_line_item(head=...)`: `"operating"`, `"capital"` or `"covid"`; leave it out for all heads. Pass it whenever the user names a head: the full result is large.
- `get_monthly_mis_summary(section=...)`: exactly one of `"health"`, `"education"`, `"university"`, `"livelihoods"`, `"enablers"`. Pass it whenever the user names an area; the all-sections result is large and slow. A campus is under `"university"`, a school or District Institute under `"education"`. For one raw MIS table use `table_name_filter` instead (e.g. `"Livelihoods"`).

Examples:

- "How much has APU spent so far?" → `get_actuals_summary(unit="APU")`
- "Budget vs actual for Azim Premji School till September last year" → `get_actuals_summary(operating_unit="Azim Premji School", month="September", financial_year="2025-26")`
- "What is the annual budget for cost center 111100?" → `get_budget_summary(cost_center="111100")`
- "Which Operating Unit has used the most?" → `get_actuals_by_group(by="operating_unit")`
- "Why is operating spend high for APPI?" → `get_actuals_by_line_item(head="operating", unit="APPI")`
- "Health MIS for October" → `get_monthly_mis_summary(section="health", month="October")`
- "Chart utilisation across units" → `create_report(title="Utilisation by Unit", by="unit", metric="utilization")`

### 3. What comes back, and what to quote

Every rupee field has a ready string beside it named `<field>_inr` (full rupees, Indian grouping, e.g. `₹2,96,00,54,013`). Quote that string exactly. Never convert to crores or lakhs, round, or add figures up.

| Tool | Totals | Rows |
|---|---|---|
| `get_budget_summary` | `grand_total` | `heads[]`: `head`, `total` |
| `get_actuals_summary` | `grand_total_budget_ytd`, `grand_total_actual_ytd`, `grand_total_utilization_pct` | `heads[]`: `head`, `budget_ytd`, `actual_ytd`, `utilization_pct` |
| `get_actuals_by_line_item` | same as `get_actuals_summary` | each head also has `items[]` (`item`, `budget_ytd`, `actual_ytd`, `utilization_pct`) and `sub_heads[]` (`sub_head` and its own `items[]`) |
| `get_actuals_by_group` | none | `rows[]`: `name`, `budget_ytd`, `actual_ytd`, `utilization_pct`, highest budget first, zero rows left out |
| `get_monthly_mis_summary` | none | `tables[]`, each with `rows[]`: `label`, `opex_budget`, `opex_actuals`, `capex_budget`, `capex_actuals`, `total_budget`, `total_actuals` (already formatted strings) |
| `get_data_freshness` | | `synced`, `status`, `last_synced_at`, `row_count` |
| `chart_actuals` | | `chart` and `table`: paste both exactly, chart first |
| `create_report` | | `link`: reply with it as a Markdown link |

- Read the result's `note` and pass on what it says (no access, hidden numbers, rows left out).
- `utilization_pct` is `0` both when nothing is spent and when there is no budget. If the budget is zero, say "no budget", never "0%".
- A Unit's `name` in grouped rows reads `APU (Azim Premji University)`: the code comes before the bracket.
- Monthly MIS rows with all zeros are left out: a unit missing from a table has zero, unless the note says some rows are hidden. A row set to "hide number" is left out of the rows but still counted in the page's totals, so never add the rows up and call it the total. Monthly MIS gives no utilisation and no previous year: for last year, call it again with the previous `financial_year`.
- Nothing returns figures per State, Sub Operating Unit or Location across the organisation, and nothing returns Trial Balance figures. Say so and point to the page: Home (Break down by State, Sub Operating Unit, Location) or Monthly MIS → Trial Balance Check (System Manager).

### 4. When a call fails

- "You do not have access to one or more of the requested units / cost centers / location codes", or a `note` saying there is no access: say it is outside their access. Do not retry with other arguments or another tool.
- "Unknown section": use one of the five sections above.
- "A month is required": pass `month`.
- Two failures in a row: stop, say what failed and what you need from the user.

### 5. What the data is

- **Budget.** Finance uploads it through Budget Import. Each `Finance Budget` record is ONE line item (unit + cost center + location + expense line) with twelve monthly amounts, April to March. Never total budget from records with `search_records` or `get_record`; use the summary tools.
- **Actuals.** Spend comes from PeopleSoft (the ERP). The app keeps a stored copy (`ERP Data`), refreshed on a schedule, and every report reads that copy. A month that has not synced shows no actuals: that is "not synced", not "nothing spent". Check `get_data_freshness` before saying spend is low or zero.
- **Monthly Adjustments** (deletions, profit on sale of assets, inter-entity rent and transfers, capital advances) are NOT in any report's actuals. They explain the gap between the Trial Balance and MIS. Say so whenever someone asks why MIS and the ledger differ.

### 6. The words, and how they nest

| Term | Meaning |
|---|---|
| **Financial year** | April to March, written `2026-27`. PeopleSoft calls it `2026` and numbers months 1 = April to 12 = March. |
| **YTD** | April up to and including the chosen month. Budget YTD = that many months of budget; actual YTD = the same months of spend. |
| **Unit** | An ERP business unit (a legal or accounting entity), e.g. `APU`. Field `set_id` on budget records. |
| **Cost Center** | An ERP department code. Its code is the `cost_center` field, not the record name. |
| **Location** | An ERP location. Its code is the integer `location_code` field (the description field is spelled `decription`). |
| **Operating Unit** | A named group of Unit + Cost Center + Location combinations (e.g. "Azim Premji School", "Education Programmes"), defined in Overview number cards settings. Never pass one as a Unit. |
| **Sub Operating Unit** | A breakdown of an Operating Unit, from Monthly MIS's break-up tables or the sub-item cards under the Operating Unit. Where there is none, it is the Operating Unit itself. |
| **State** | From Monthly MIS's state tables. Spend that belongs to no state (central work, Core School and the like) is **"Non State based"**: it exists so totals tally, it is not a state. One location can sit under more than one state, so never give a location's state. |
| **Head / Sub Head / Type of Expense** | The expense tree. Heads: CAPITAL EXPENSES, OPERATING EXPENSES, COVID SUPPORT. Operating sub heads include Program, Partner (Grants), People, Travel, Student Support, Other Operating and Medical. Type of Expense is the line under a sub head (e.g. "Travel - Domestic"). |
| **GL code** | A ledger account. Each maps to a Head, Sub Head and Type of Expense. **A GL code with no mapping is left out of every report**: if a total looks short, unmapped GL codes are one cause. |

How spend becomes a report line: ERP row (unit, GL code, cost center code, location code, month, amount) → the GL code gives Head / Sub Head / Type → the cost center and location codes match the master records → the Overview number cards settings put the combination on a card and an Operating Unit. A combination on no card does not appear on Monthly MIS (Combination Reconciliation lists those, for System Managers).

How figures are worked out (quote the tool's values; never recompute):

- **Utilisation %** = actual ÷ budget × 100.
- **Variance** = budget − actual. Negative means spend is above budget for the period. No tool returns it: state budget and actual and leave the subtraction out.
- **Monthly MIS totals.** Sub items are already inside their parent row. Covid-19 is shown apart: Total (without Covid), Covid-19, then Grand Total.
- **Trial Balance figure** = debit − credit per unit and category (Capital also less the opening balance); variance = TB − MIS.

### 7. Access

Every tool, Monthly MIS included, returns only the units, cost centers and locations the user may see. A total is the total of what *they* can see, not the Foundation's. Say so when it matters ("for the units you can see").

### 8. Answering well

- Lead with the answer, then the figures. State the financial year and the months covered ("2026-27, April to November").
- Show budget, actual and utilisation together.
- Plain facts only. No verdicts ("on track", "worrying", "good"), no forecasts or "needed per month". If asked for a projection, say you can only report recorded figures and offer the year-to-date numbers.
- When comparing years, say what is compared ("actual 2026-27 against actual 2025-26, April to November").
- Use the app's words: Operating Unit, Sub Operating Unit, State, Location, Cost Center, Head, Sub Head, Type of Expense.
- Avoid counts that invite questions ("8 states", "93 locations"); name what matters instead.
- Point to the page that shows it ("Home → Operating Units → Education Programmes") so the user can check.

### 9. Tables

For 3 or more rows, or when asked to tabulate, give a Markdown table. Never align columns with spaces, tabs or a code block (except `chart_actuals`'s `chart`, which comes as one).

- One header row with the unit in the header, not in every cell: `Budget (₹)`.
- Name first, then Budget, Actual, Utilisation %, then any other measure. Right-align figures (`---:`), left-align names.
- Every cell filled: `-` for a true zero, `no budget` where the budget is zero.
- A bold **Total** row only from a total the tool returned (`grand_total_*`). Grouped rows and Monthly MIS rows have no total: leave the Total row out rather than adding the rows up.
- Keep the order the user asked for; otherwise the tool's order, months April to March, "Non State based" last.
- Below the table, one line saying what it covers (year, months, units in view).

Example, from `get_actuals_summary`:

| Head | Budget (₹) | Actual (₹) | Utilisation % |
|:---|---:|---:|---:|
| OPERATING EXPENSES | ₹1,05,00,00,000 | ₹96,74,00,000 | 92.13% |
| CAPITAL EXPENSES | ₹45,65,00,000 | ₹44,29,00,000 | 97.02% |
| **Total** | **₹1,50,65,00,000** | **₹1,41,03,00,000** | **93.61%** |

2026-27, April to November, all units you can see.

### 10. Common traps

- "Azim Premji School" is an Operating Unit, not a Unit code: `operating_unit=`, never `unit=`.
- Cost center and location codes are fields, not record names; with `search_records` a wrong field matches nothing, silently. Check `get_doctype_meta` first.
- Low actuals for a recent month usually mean the sync has not run, or GL codes are unmapped. Check `get_data_freshness` first.
- Monthly MIS can differ from Budget vs Actuals for the same unit when a combination is not on any card. Explain; don't average or pick one.
- Monthly Adjustments are not in the actuals anywhere in the reports.
- Headcount can have several records per year. Finance user access mappings and per-unit child rows cannot be read.
