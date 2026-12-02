# HW7: Where Did 2024 Growth Come From?

MIS3060 Business Intelligence with AI, Villanova University

## Structure
```
hw07/
├── README.md                 this file
├── design_plan.md            Part A design plan
├── design/                   wireframes; prototypes/ = Claude visual options
├── scripts/
│   ├── 00_make_extract.py    builds data/growth_extract.csv
│   └── 01_reconcile_kpis.py  Power BI vs pandas reconciliation
├── data/
│   ├── raw/                  source CSVs (same files as Assignment 6)
│   ├── growth_extract.csv    year x tier x region extract (75 rows)
│   └── README.md             column definitions (balance vs flow)
├── dashboard/                hw07.pbix, page1.png, page2.png
├── reports/                  powerbi_values.csv, kpi_reconciliation.csv
└── claude/                   design critique log, before/after screenshots
```

## How to run
From the `hw07` folder, on a Mac:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pandas
python scripts/00_make_extract.py
python scripts/01_reconcile_kpis.py
```

## Known issue: KPI cards
The **card visual renders completely blank** in the version of Power BI Desktop available in Apporto (it shows "Update available"). The fields are in the card and nothing filters them to blank, yet no number appears. The same measures display correctly in a Table visual and in Table/DAX query view. I've seen the same behavior in earlier assignments.

**To see the KPI values:** open `dashboard/hw07.pbix` and use **Table view** (or DAX query view with `reports/powerbi_values_query.dax`), with year = 2024. The values are:

| Page | KPI | 2024 value |
|---|---|---|
| 1 | Ending AUM (vs LY: AUM YoY %) | $12,729,572,079 (+19.6% vs $10,644,971,737) |
| 1 | Net Flows | $77,513,055 |
| 1 | Market Change | $2,007,087,287 |
| 1 | Organic Growth Rate | 0.7% |
| 2 (UHNW) | Ending AUM | $9,647,598,427 |
| 2 (UHNW) | Ending Clients | 244 |
| 2 (UHNW) | Avg AUM per Client | $39,539,338 |
| 2 (UHNW) | Fee Yield (bps) | 36.1 |
| 2 (UHNW) | AUM-Weighted Alpha / Alpha Signal | 1.4% / In line |

All of these are reconciled to pandas in `reports/kpi_reconciliation.csv` (43/43 match).

## Claude Code review: `scripts/00_make_extract.py`
Claude Desktop drafted the script and Claude Code reviewed it. Claude Code found no bugs in the joins or aggregation (keys are unique, merges are enforced many-to-one, there is one snapshot per client per month, and Deposit − Withdrawal signing is correct). It flagged six issues:

| # | Finding | Decision | What changed |
|---|---|---|---|
| 1 | `market_change` includes balances of clients who joined or left, not just performance. | **Accept** (I verified it) | Added to `data/README.md`: new clients added ~$1.06B (2021) and ~$1.13B (2022), and 175 departures removed ~$400M in 2023. **2024 has no joiners or leavers**, so the 2024 split is clean. This also goes in the Page 1 caveat and the executive summary limitation. |
| 2 | Post-departure transactions are included in net flows. | **Keep as is, documented** | Assignment 6's flow definition included them and reconciled to Power BI. Noted in `data/README.md`. |
| 3 | The balance is dated Dec 1 while flows run to Dec 31. | **Keep as is, documented** | Power BI's `Ending AUM` uses the same Dec 1 snapshot, so changing this would break the match. Noted in `data/README.md`. |
| 4 | A Power BI measure built on `LASTDATE` would return blank on 12-31. | **No change needed** | My `Ending AUM` measure uses the latest snapshot date in the filter context (as in Assignment 6), which reconciled to pandas. |
| 5 | The row-count check could never fail, because it compared the extract to itself. | **Accept** | The script now checks against fixed values: 75 rows, years 2020–2024, 3 tiers, 5 regions. |
| 6 | A flow cell with no snapshot row would be dropped silently. | **Accept** | The script now raises an error if any net-flow cell falls outside the snapshot grid. Doesn't happen with this data. |

**Where Claude Code was slightly off:** it quoted ~$1.04B of new-client money "in 2020", but 2020 is the first year, has no prior balance, and so has no `market_change`. The year-over-year figures I checked are ~$1.06B (2021) and ~$1.13B (2022).

## Claude Code review: `scripts/01_reconcile_kpis.py`
Claude Desktop drafted the script by extending my Assignment 6 reconciliation (same Slice/Measures structure, output columns and tolerances; new region dimension, Net Flows, Market Change, and the extract check). Claude Code reviewed it. It found no bugs affecting the run (43/43 KPIs and 32/32 extract rows match) and confirmed the measures mirror the DAX, including AUM-Weighted Alpha picking its last date before excluding suspect rows. It flagged checks that could pass when they shouldn't:

| # | Finding | Decision | What changed |
|---|---|---|---|
| 1 | Blank vs. blank counted as a match, so a mistyped tier label on both sides would make all five Page 2 cards "match". | **Accept** | Every in-scope 2024 KPI must now be non-blank; a blank on either side fails (new status `blank`). |
| 2 | The extract check never checked its row count, so a missing tier or region would just shrink it. | **Accept** | It now requires exactly 32 rows (3 tiers + 5 regions × 4 measures) with no missing values. |
| 3 | Extra Power BI rows (e.g. a new or blank region) only printed a warning; fee and transaction rows without a tier or region could silently drop out. | **Accept** | Extra rows now fail the run; fee and transaction rows without a tier or region raise an error; tiers and regions must each add up to the firm total. |
| 4 | The extract check compared only to the Power BI value and covered less than the docstring said. | **Adapt** | It now compares to both the Power BI and the pandas values. I kept the scope at 2024 tiers and regions (what the assignment asks) and corrected the docstring to say so. |
| 5 | `AUM YoY %` in pandas returns blank when Ending AUM is blank, while the DAX `DIVIDE(...)` returns −1. | **Reject (Claude Code was wrong for HW7)** | It checked my HW6 formula. The HW7 `AUM YoY %` has `IF(NOT ISBLANK(Cur) && NOT ISBLANK(LY), ...)`, so it also returns blank, and pandas matches. |
| 6 | Market Change's DAX isn't written down anywhere to check against. | **Accept** | Added `dashboard/measures.md` with every HW7 measure as written in Power BI. |

I tested the new guards by blanking one Page 2 value and adding a fake blank-region row to a copy of `powerbi_values.csv`. Both were flagged as failures, and restoring the file brought the run back to 43/43.

## Extract check
`scripts/01_reconcile_kpis.py` sums the 2024 rows of `data/growth_extract.csv` to each client tier and each region, for Ending AUM, Ending AUM LY, Net Flows and Market Change, and compares them with the matching rows of `reports/kpi_reconciliation.csv`.

**Result: 32 of 32 rows match** both the Power BI value and the pandas value (largest difference $0.0000; tolerance $0.01). So the prototype extract, the pandas rebuild and the Power BI measures all agree on the 2024 split by tier and by region.

The reconciliation itself: **43 of 43** required 2024 KPIs match (every Page 1 KPI at firm level, the flows/market split for each tier and region, and the Page 2 cards for UHNW). Power BI values were read with the DAX query in `reports/powerbi_values_query.dax`.

## Filter audit
I checked the Filters pane for every visual, both pages, and "Filters on all pages", and reviewed every edited interaction.

### Report level (Filters on all pages)
None.

### Page 1: Growth Drivers
| Source | Filter | Effect | Visible to the reader? |
|---|---|---|---|
| Page-level filters | None | | |
| Visual-level filters | None besides each visual's own fields (shown as "is (All)", no effect) | None | n/a |
| Year slicer (`dim_date[year]`) | Saved on **2024** | Filters every Page 1 visual | Yes: the slicer is on the page and the waterfall title names the year |
| Risk-profile slicer (`dim_client[risk_profile]`) | Saved on **All** | None while on All; filters every Page 1 visual when a profile is picked | Yes: the slicer is on the page |
| `Growth Component` table | Not related to any table | Slicers don't filter it directly; the waterfall's values come from `Growth Amount`, which uses Net Flows and Market Change, so they still respond to the slicers | Yes: the waterfall changes with the slicers |

**Edited interactions**
| When the reader clicks… | Waterfall | Tier chart | Region chart |
|---|---|---|---|
| a bar in the **tier chart** | **Filter** | n/a | **Filter** |
| a bar in the **region chart** | **Filter** | **None** | n/a |

Interactions only change numbers after a click, and the clicked bar stays selected, so the reader can see the selection. Clicking a region doesn't filter the tier chart, so the tier comparison stays complete.

### Page 2: Segment Detail
| Source | Filter | Effect | Visible to the reader? |
|---|---|---|---|
| Drill-through (page level) | `dim_client[client_tier]` = the tier clicked on Page 1 | Filters every Page 2 visual to that tier | Yes: the subtitle names the tier |
| Keep all filters = On | Carries the year and risk-profile selections from Page 1 | Filters every Page 2 visual | Year: yes (subtitle). Risk profile: **was not shown; fixed** (see below) |
| Top 10 table, visual level | `Client` Top N = 10 by Ending AUM | Limits the table to 10 rows | Yes: the table title says "Top 10 clients by Ending AUM" |
| Line chart, visual level | None besides its own fields | None | n/a |

**Gap found and fixed:** a risk-profile selection on Page 1 carried into Page 2 through *Keep all filters*, but nothing on Page 2 said so, so the numbers could change without the reader knowing. I changed `Segment Subtitle` to name the risk profile whenever one is selected.

**Conclusion:** after that fix, no filter or interaction changes a number without the reader being able to see why.
