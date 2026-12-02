# Executive Summary: Where Did 2024 Growth Come From?

*To: Managing Director, Wildcat Capital · Based on the verified 2024 values in `reports/kpi_reconciliation.csv`*

Wildcat Capital's AUM grew 19.6% in 2024, from $10.64B to $12.73B, an increase of $2.08B. Almost all of that came from markets, not new money. Market change added $2.01B (96% of the growth), while net flows added only $78M (4%), an organic growth rate of 0.7%.

UHNW clients drove the dollars. Their $1.57B of market change was 78% of the firm's total, yet only 0.5% of their growth came from new money. Retail is the exception: 51.6% of its growth ($44M of $86M) came from net flows, the only tier where new money outweighed markets. HNW sat in between at 6.0%.

Every region followed the firm's pattern, with net flows making up between 2.7% (West) and 4.4% (Northeast) of growth. The Northeast added the most AUM, $735M.

The takeaway: 2024's growth was market-driven, so a flat year for markets would leave little underlying growth, and Retail is our clearest source of organic growth.

One limitation: Market Change is a residual. It includes fees, other cash effects, and the balances of clients who join or leave, not just investment returns.


---

## How this was written
I gave Claude the verified 2024 values from `reports/kpi_reconciliation.csv` as numbers (not a screenshot) and asked for a 150–200-word executive summary answering the business question. I then edited the draft and checked numbers against the reconciliation below.

## Audit table
"Rec. row" = the `measure | slice` row in `reports/kpi_reconciliation.csv` (all matched Power BI and pandas within tolerance). Derived figures are simple arithmetic on those rows.

| # | Number or claim in the summary | Measure(s) | Rec. row(s) | Check | Status |
|---|---|---|---|---|---|
| 1 | AUM grew **19.6%** | AUM YoY % | AUM YoY % \| Year 2024 = 0.19583 | rounds to 19.6% | Correct |
| 2 | from **$10.64B** | Ending AUM LY | Ending AUM LY \| Year 2024 = 10,644,971,737.00 | | Correct |
| 3 | to **$12.73B** | Ending AUM | Ending AUM \| Year 2024 = 12,729,572,078.86 | | Correct |
| 4 | an increase of **$2.08B** | Ending AUM − Ending AUM LY | rows 2 and 3 | 12,729,572,078.86 − 10,644,971,737.00 = 2,084,600,341.86 | Correct (derived) |
| 5 | Market change added **$2.01B** | Market Change | Market Change \| Year 2024 = 2,007,087,286.60 | | Correct |
| 6 | **96%** of the growth | Market Change ÷ (Net Flows + Market Change) | Year 2024 rows | 2,007.09 ÷ 2,084.60 = 96.3% | Correct (derived) |
| 7 | net flows added only **$78M** | Net Flows | Net Flows \| Year 2024 = 77,513,055.26 | | Correct |
| 8 | (**4%**) | Net Flows ÷ growth | Year 2024 rows | 77.51 ÷ 2,084.60 = 3.7% | Correct (derived, rounded) |
| 9 | organic growth rate of **0.7%** | Organic Growth Rate | Organic Growth Rate \| Year 2024 = 0.00728 | | Correct |
| 10 | UHNW's **$1.57B** of market change | Market Change | Market Change \| Tier UHNW 2024 = 1,572,474,887.34 | | Correct |
| 11 | **78%** of the firm's total | UHNW ÷ firm Market Change | rows 5 and 10 | 1,572.47 ÷ 2,007.09 = 78.3% | Correct (derived) |
| 12 | only **0.5%** of UHNW growth from new money | Net Flows ÷ (Net Flows + Market Change) | Net Flows and Market Change \| Tier UHNW 2024 | 8.10 ÷ 1,580.58 = 0.51% | Correct (derived; matches the 0.51% shown in the tier chart's alt text) |
| 13 | Retail: **51.6%** of growth from net flows | same ratio | Net Flows and Market Change \| Tier Retail 2024 | 44.18 ÷ 85.66 = 51.58% | Correct (derived; matches the 51.58% chart label) |
| 14 | **$44M** of **$86M** | Net Flows; Net Flows + Market Change | Net Flows \| Tier Retail 2024 = 44,184,047.61; Market Change \| Tier Retail 2024 = 41,472,801.61 | 44.18 + 41.47 = 85.66 | Correct |
| 15 | the only tier where new money outweighed markets | Net Flows vs Market Change by tier | all Tier 2024 rows | Retail 44.18 > 41.47; HNW 25.23 < 393.14; UHNW 8.10 < 1,572.47 | Correct |
| 16 | HNW at **6.0%** | same ratio | Net Flows and Market Change \| Tier HNW 2024 | 25.23 ÷ 418.37 = 6.03% | Correct (derived) |
| 17 | every region followed the firm's pattern | Net Flows vs Market Change by region | all Region 2024 rows | market change > 95% of growth in all 5 regions | Correct |
| 18 | West **2.7%** | same ratio | Net Flows and Market Change \| Region West 2024 | 4.56 ÷ 171.83 = 2.65% | Correct (derived) |
| 19 | Northeast **4.4%** | same ratio | Net Flows and Market Change \| Region Northeast 2024 | 32.20 ÷ 735.28 = 4.38% | Correct (derived) |
| 20 | Northeast added the most AUM, **$735M** | Ending AUM − Ending AUM LY | Ending AUM and Ending AUM LY \| Region Northeast 2024 | 4,530.74 − 3,795.46 = 735.28; next largest is Mid-Atlantic at 620.98 | Correct (derived) |
| 21 | growth was market-driven; a flat market year would leave little underlying growth | interpretation of rows 6 and 9 | | 96% from markets; organic growth only 0.7% | Supported (judgment, not a measured value) |
| 22 | **Limitation:** Market Change is a residual including fees, other cash effects and client joins/leaves | Market Change definition | `data/README.md`; Page 1 caveat | No clients joined or left between Dec 2023 and Dec 2024, so in 2024 the residual is performance plus fees and other cash effects | Correct (stated limitation) |
