---
name: budget-mis
description: How the Foundation's budget and actuals are recorded, grouped and reported in Budget MIS, and how to answer questions about them correctly. Use for any question about budget, actual spend, utilisation, Operating Units, units, heads, Monthly MIS, Budget vs Actuals, Trial Balance or why two figures differ.
---

# Budget MIS: data, reports and how to answer

### 1. What the data is

Two halves meet in every figure.

- **Budget.** Finance uploads it through Budget Import. Each `Finance Budget` record is ONE line item (unit + cost center + location + expense line) with twelve monthly amounts (`Finance Budget Amounts`, April to March). A year's budget is the sum of many records: never total it yourself from records; use the summary tools.
- **Actuals.** Spend comes from PeopleSoft (the ERP). The app keeps a stored copy (`ERP Data`), refreshed on a schedule, and every report reads that copy. A month that has not synced shows no actuals: that is "not synced", not "nothing spent". Check `get_data_freshness` before saying spend is low or zero.

**Monthly Adjustments** (deletions, profit on sale of assets, inter-entity rent and transfers, capital advances) are NOT in report actuals. They only explain the gap between the Trial Balance and MIS. Say so whenever someone asks why MIS and the ledger differ.

### 2. The words, and how they nest

| Term | Meaning |
|---|---|
| **Financial year** | April to March, written `2026-27`. PeopleSoft calls it `2026` and numbers months 1 = April to 12 = March. |
| **YTD** | April up to and including the chosen month. Budget YTD = that many months of budget; actual YTD = the same months of spend. |
| **Unit** | An ERP business unit (a legal or accounting entity), e.g. `APU`. Field `set_id` on budget records. |
| **Cost Center** | An ERP department code. Its code is the `cost_center` field, not the record name. |
| **Location** | An ERP location. Its code is the integer `location_code` field (description field is spelled `decription`). |
| **Operating Unit** | A named group of Unit + Cost Center + Location combinations (e.g. "Azim Premji School", "Education Programmes"). Defined in Overview number cards settings. Never pass one as a Unit. |
| **Sub Operating Unit** | A breakdown of an Operating Unit, from Monthly MIS's break-up tables (District Institutes, Azim Premji Schools, University campuses, Health, Enablers, Livelihoods) or the sub-item cards under the Operating Unit. Where there is none, it is the Operating Unit itself. |
| **State** | From Monthly MIS's state tables. Spend that belongs to no state (central work, Core School and the like) is **"Non State based"**: it exists so totals tally, it is not a state. One location can sit under more than one state, so never give a location's state. |
| **Head / Sub Head / Type of Expense** | The expense tree. Heads: CAPITAL EXPENSES, OPERATING EXPENSES, COVID SUPPORT. Operating sub heads include Program, Partner (Grants), People, Travel, Student Support, Other Operating and Medical. Type of Expense is the line under a sub head (e.g. "Travel - Domestic"). |
| **GL code** | A ledger account. Each one maps to a Head, Sub Head and Type of Expense. **A GL code with no mapping is left out of every report**: if a total looks short, unmapped GL codes are one cause. |

How spend becomes a report line: ERP row (unit, GL code, cost center code, location code, month, amount) → GL code gives Head / Sub Head / Type → the cost center and location codes match the master records → the Overview number cards settings put the combination on a card and an Operating Unit. A combination on no card does not appear on Monthly MIS (Combination Reconciliation lists those, for System Managers).

### 3. Which report answers what

| Question | Report (page) | Tool |
|---|---|---|
| Full-year budget, phasing by month or quarter | Budget Summary | `get_budget_summary` |
| Spend so far, utilisation, budget vs actual to a month | Budget vs Actuals, Home | `get_actuals_summary` |
| Compare or rank units or Operating Units | Home (cards and tables) | `get_actuals_by_group` |
| What drives a head, which lines are over or under | Budget vs Actuals drill-down | `get_actuals_by_line_item` |
| The monthly management report, this year against last | Monthly MIS | `get_monthly_mis_summary` (pass `section` for an area) |
| Ledger (Trial Balance) vs MIS differences | Monthly MIS → Trial Balance Check (System Manager) | explain; adjustments usually account for it |
| Is the data current | ERP data sync | `get_data_freshness` |

Never answer a spend question with the full-year budget tool, or the reverse.

### 4. How figures are worked out (quote the tool's values; never recompute)

- **Utilisation %** = actual ÷ budget × 100. When the budget is zero there is no utilisation: say "no budget", not 0% or infinity.
- **Variance** = budget − actual. Positive means spend is below budget for the period, negative means above. It is just a difference: neither is good or bad.
- **Full year used %** = actual YTD ÷ full-year budget.
- **Monthly MIS totals.** Sub items are already inside their parent row and are not added again. Covid-19 is shown apart: Total (without Covid), Covid-19, then Grand Total. A row set to "hide number" is blank on the page but still counts in the totals: if asked about one, say it is set not to display, not that it is zero.
- **Previous year** in Monthly MIS covers the same months of the previous year, actual against actual.
- **Trial Balance figure** = debit − credit per unit and category (Capital also less the opening balance); variance = TB − MIS.

### 5. Access

Every figure is limited to the units, cost centers and locations the user may see. A total is the total of what *they* can see, not the Foundation's. If a figure looks too small, or the user asks about a unit they cannot see, check `get_my_access` and say plainly that it is outside their access. Never try another route to reach it.

### 6. Answering well

- Lead with the answer, then the figures. State the financial year and the months covered ("2026-27, April to November").
- Show budget, actual and utilisation together; quote the tool's ready-formatted amounts exactly.
- Plain facts only. No verdicts ("on track", "worrying", "good"), no colour words, no forecasts or "needed per month". If asked for a projection, say you can only report recorded figures and offer the year-to-date numbers.
- Underspend and overspend are both just variance. Never call underspend a saving, prudence or a success, or overspend a problem, a risk or a failure; never use words like "only", "just", "already" or "still" that imply a judgement. Report the amount and the %; if the user wants reasons, give only what the data shows (e.g. a month not yet synced, a large line item) and say the rest is for the unit to explain.
- When comparing, say what is compared ("actual 2026-27 against actual 2025-26, April to November").
- Use the app's words: Operating Unit, Sub Operating Unit, State, Location, Cost Center, Head, Sub Head, Type of Expense.
- Avoid counts that invite questions ("8 states", "93 locations"); name what matters instead.
- Point to the page that shows it ("Home → Operating Units → Education Programmes") so the user can check.

### 6a. Tables

When asked to tabulate, or for 3 or more rows, give a proper Markdown table (the chat draws it with borders). Never align columns with spaces, tabs or a code block.

- One header row with short titles, and the unit in the header, not in every cell: `Budget (₹)`.
- First column is the name; figures follow in the order Budget, Actual, Utilisation %, then any other measure.
- Right-align figure columns (`---:` in the separator row); left-align names.
- One row per item, every cell filled: `-` for a true zero, `no budget` where utilisation can't be worked out.
- End with a **Total** row in bold, from the tool's own total, never one you added up.
- Keep the order the user asked for; otherwise highest budget first, months in calendar order, "Non State based" last.
- Below the table, one line saying what it covers (year, months, units in view).

Example:

| Operating Unit | Budget (₹ crore) | Actual (₹ crore) | Utilisation % |
|:---|---:|---:|---:|
| Education Programmes | 105.00 | 96.74 | 92% |
| Schools | 45.65 | 44.29 | 97% |
| **Total** | **150.65** | **141.03** | **94%** |

2026-27, April to November, all units you can see.

### 7. Common traps

- A name like "Azim Premji School" is an Operating Unit, not a Unit code.
- Cost center and location codes are fields, not record names; a wrong field matches nothing, silently.
- Low actuals for a recent month usually mean the sync has not run, or GL codes are unmapped. Check freshness first.
- Monthly MIS can differ from Budget vs Actuals for the same unit when a combination is not on any card. Explain; don't average or pick one.
- Monthly Adjustments are not in the actuals anywhere in the reports.
- Headcount can have several records per year; Finance user access and per-unit child rows cannot be read.

### 8. Totals and large numbers

- Wherever you print or offer a table, always show a total, unless a total would mean nothing (for example a column of percentages or a list of dates).
- For large amounts prefer lakhs or crores, chosen by size: 5600000 is better as 56 L, and 2030000000 as 203 crore. Pick one unit by looking at the whole table, use it for every figure in it, and name it in the header. Work from the exact values and round only when showing them.
