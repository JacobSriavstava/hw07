# data/

## `growth_extract.csv`

Built by `scripts/00_make_extract.py` with pandas from the source CSVs in `raw/` (the same files Assignment 6 reads). It is **not** exported from Power BI.

**Grain:** one row per **year × client tier × region**: 5 years (2020–2024) × 3 tiers (HNW, Retail, UHNW) × 5 regions = **75 rows**.
Region is `dim_advisor[region]`, reached through the fact table's `advisor_id` (the same relationship as the Power BI model).

| Column | Type | Meaning |
|---|---|---|
| `year` | key | Calendar year |
| `client_tier` | key | `dim_client[client_tier]` |
| `region` | key | `dim_advisor[region]` of the client's advisor |
| `ending_aum` | **balance** | Sum of `aum` on the December month-end snapshot of that year |
| `ending_aum_ly` | **balance** | `ending_aum` for the same tier and region one year earlier; blank in 2020 (first year) |
| `net_flows` | **flow** | Deposits − Withdrawals from `fact_transactions`, summed over the calendar year (same definition as the `Net Flows` measure) |
| `market_change` | **flow** | `ending_aum − ending_aum_ly − net_flows`; blank in 2020 |

### How to aggregate
- **Balances** are point-in-time snapshots. You can add them **across tiers and regions within one year**, but **never across years** (adding 2023 and 2024 Ending AUM double-counts the same money).
- **Flows** are totals for the year. You can add them across tiers, regions, **and** years.
- `market_change` is a residual, not pure market return. It includes:
  - investment performance,
  - fees and other cash movements that are not deposits or withdrawals,
  - **balances of clients who joined or left**. A new client's first balance is never recorded as a deposit, and a departed client's balance disappears without a withdrawal. New clients added about $1.06B (2021) and $1.13B (2022); 175 departed clients took about $400M out of 2023. **2024 has no joiners or leavers**, so the 2024 split is not affected.
- **Timing:** snapshots are dated the 1st of each month, so `ending_aum` is the balance on **Dec 1**, while `net_flows` runs through **Dec 31**. December's flows (a few $M a year) therefore land in that year's `market_change`. Power BI's `Ending AUM` uses the same Dec 1 snapshot, so the extract still matches it.
- `net_flows` **includes** transactions flagged `is_post_departure_txn = 1`, matching the Assignment 6 definition that reconciled to Power BI.

### Source files (`raw/`)
`fact_portfolio_snapshot.csv`, `fact_transactions.csv`, `fact_fees.csv`, `dim_client.csv`, `dim_advisor.csv`, `dim_date.csv`, `dim_security.csv`, `dim_benchmark.csv`
