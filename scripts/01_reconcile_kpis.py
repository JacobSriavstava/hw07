"""
HW07 - Part D: Reconcile the HW7 dashboard KPIs against an independent pandas rebuild.

Extends the Assignment 6 script (hw06/scripts/01_reconcile_measures.py):
  * same Slice / Measures approach and the same DAX semantics
    (LASTNONBLANK-style "Ending" measures, LY = shift the month set back one year,
    DIVIDE returns blank on a blank or zero denominator);
  * same output columns and tolerances;
  * new: a region dimension (dim_advisor[region] via the fact table's advisor_id),
    Net Flows and Market Change as measures, and the extract check.

Steps
  1. Rebuild every reconciled KPI from the CSVs in data/raw (nothing on the pandas
     side reads powerbi_values.csv).
  2. Only then load reports/powerbi_values.csv and merge on measure + slice.
  3. Write reports/kpi_reconciliation.csv and print a summary.
  4. Extract check: sum the 2024 rows of data/growth_extract.csv to tier and to
     region and compare with the tier and region rows of kpi_reconciliation.csv
     (both the Power BI and the pandas value). Firm totals and 2020-2023 are not
     part of this check.

Guards added after the Claude Code review (see README.md):
  * every in-scope 2024 KPI must be non-blank (blank vs blank is a failure);
  * Power BI rows outside the expected scope fail the run instead of warning;
  * fact rows with no tier or region fail the run, and tiers and regions must each
    add up to the firm total;
  * the extract check must produce exactly 32 rows with no missing values.

Scope (all 2024): every Page 1 KPI at the firm level, the flows / market split for
each tier and each region, and the Page 2 cards for the UHNW tier.

Run from the hw07 folder:  python scripts/01_reconcile_kpis.py
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import pandas as pd

# --------------------------------------------------------------------------
# Paths (relative to this file)
# --------------------------------------------------------------------------
HW07_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = HW07_DIR / "data" / "raw"
EXTRACT_CSV = HW07_DIR / "data" / "growth_extract.csv"
REPORTS_DIR = HW07_DIR / "reports"
PBI_VALUES_CSV = REPORTS_DIR / "powerbi_values.csv"
OUTPUT_CSV = REPORTS_DIR / "kpi_reconciliation.csv"
OUTPUT_COLUMNS = ["measure", "slice", "powerbi_value", "pandas_value", "abs_diff", "match"]

# --------------------------------------------------------------------------
# Config (fixed on purpose to mirror the rows exported from Power BI)
# --------------------------------------------------------------------------
YEAR = 2024
TIERS = ["HNW", "Retail", "UHNW"]
REGIONS = ["Mid-Atlantic", "Midwest", "Northeast", "Southeast", "West"]
PAGE2_TIER = "UHNW"   # the one tier whose Page 2 cards are reconciled

# Same tolerances as Assignment 6.
CURRENCY_TOL = 0.01      # currency measures
COUNT_TOL = 0            # counts must match exactly
RATIO_TOL = 0.0001       # ratios, percentages, bps
TEXT_EXACT = None        # text measures: exact string match

TOLERANCES: dict[str, float | None] = {
    "Ending AUM": CURRENCY_TOL,
    "Ending AUM LY": CURRENCY_TOL,
    "AUM YoY %": RATIO_TOL,
    "Net Flows": CURRENCY_TOL,
    "Market Change": CURRENCY_TOL,
    "Organic Growth Rate": RATIO_TOL,
    "Ending Clients": COUNT_TOL,
    "Avg AUM per Client": CURRENCY_TOL,
    "Fee Yield (bps)": RATIO_TOL,
    "AUM-Weighted Alpha": RATIO_TOL,
    "Alpha Signal": TEXT_EXACT,
}

# Which measures are reconciled on which slices.
FIRM_MEASURES = ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Net Flows",
                 "Market Change", "Organic Growth Rate"]
SPLIT_MEASURES = ["Ending AUM", "Ending AUM LY", "Net Flows", "Market Change"]
PAGE2_MEASURES = ["Ending Clients", "Avg AUM per Client", "Fee Yield (bps)",
                  "AUM-Weighted Alpha", "Alpha Signal"]

ALPHA_UPPER = 0.02
ALPHA_LOWER = -0.02

BLANK = None  # DAX BLANK()


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------
def _month_start(dates: pd.Series) -> pd.Series:
    return dates.dt.to_period("M").dt.to_timestamp()


def _load_fact(file_name: str, columns: list[str], date_col: str,
               clients: pd.DataFrame, advisors: pd.DataFrame) -> pd.DataFrame:
    df = pd.read_csv(DATA_DIR / file_name, usecols=columns)
    df[date_col] = pd.to_datetime(df[date_col], format="%Y-%m-%d")
    df = df.rename(columns={date_col: "date"})
    df["month"] = _month_start(df["date"])
    # Relationships, as in the Power BI model (many-to-one):
    #   fact[client_id]  -> dim_client[client_id]   (tier)
    #   fact[advisor_id] -> dim_advisor[advisor_id] (region)
    df = df.merge(clients, on="client_id", how="left", validate="many_to_one")
    return df.merge(advisors, on="advisor_id", how="left", validate="many_to_one")


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    clients = pd.read_csv(DATA_DIR / "dim_client.csv", usecols=["client_id", "client_tier"])
    advisors = pd.read_csv(DATA_DIR / "dim_advisor.csv", usecols=["advisor_id", "region"])
    for name, df, key in [("dim_client", clients, "client_id"),
                          ("dim_advisor", advisors, "advisor_id")]:
        if df[key].duplicated().any():
            raise ValueError(f"{name}.{key} is not unique")

    snap = _load_fact(
        "fact_portfolio_snapshot.csv",
        ["snapshot_date", "client_id", "advisor_id", "aum", "active_alpha_ytd", "is_return_suspect"],
        "snapshot_date", clients, advisors,
    )
    fees = _load_fact("fact_fees.csv", ["fee_date", "client_id", "advisor_id", "amount"],
                      "fee_date", clients, advisors)
    txns = _load_fact(
        "fact_transactions.csv",
        ["txn_date", "client_id", "advisor_id", "amount", "txn_type"],
        "txn_date", clients, advisors,
    )
    return snap, fees, txns


# --------------------------------------------------------------------------
# Slices
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Slice:
    label: str
    months: frozenset          # month-start Timestamps in the filter context
    tier: str | None = None
    region: str | None = None

    def shifted(self, *, years: int = 0) -> "Slice":
        offset = pd.DateOffset(years=years)
        return Slice(self.label, frozenset(m - offset for m in self.months),
                     self.tier, self.region)

    def filter(self, df: pd.DataFrame) -> pd.DataFrame:
        mask = df["month"].isin(list(self.months))
        if self.tier is not None:
            mask &= df["client_tier"].eq(self.tier)
        if self.region is not None:
            mask &= df["region"].eq(self.region)
        return df.loc[mask]


def year_months(y: int) -> frozenset:
    return frozenset(pd.date_range(f"{y}-01-01", f"{y}-12-01", freq="MS"))


def build_slices() -> list[tuple[Slice, list[str]]]:
    """Each slice paired with the measures reconciled on it."""
    months = year_months(YEAR)
    plan = [(Slice(f"Year {YEAR}", months), FIRM_MEASURES)]
    for t in TIERS:
        measures = SPLIT_MEASURES + (PAGE2_MEASURES if t == PAGE2_TIER else [])
        plan.append((Slice(f"Tier {t} {YEAR}", months, tier=t), measures))
    for r in REGIONS:
        plan.append((Slice(f"Region {r} {YEAR}", months, region=r), SPLIT_MEASURES))
    return plan


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def divide(numerator, denominator):
    """DAX DIVIDE: blank if either side is blank or the denominator is 0."""
    if numerator is BLANK or denominator is BLANK or denominator == 0:
        return BLANK
    return numerator / denominator


def sum_or_blank(values: pd.Series):
    """DAX SUM over no rows returns BLANK, not 0."""
    return BLANK if values.empty else float(values.sum())


def rows_on_last_date(rows: pd.DataFrame) -> pd.DataFrame:
    if rows.empty:
        return rows
    return rows.loc[rows["date"].eq(rows["date"].max())]


# --------------------------------------------------------------------------
# Measures (mirror the DAX in hw07.pbix)
# --------------------------------------------------------------------------
class Measures:
    def __init__(self, snap: pd.DataFrame, fees: pd.DataFrame, txns: pd.DataFrame):
        self.snap = snap
        self.fees = fees
        self.txns = txns

    # --- AUM -------------------------------------------------------------
    def ending_aum(self, s: Slice):
        return sum_or_blank(rows_on_last_date(s.filter(self.snap))["aum"])

    def ending_aum_ly(self, s: Slice):
        return self.ending_aum(s.shifted(years=1))

    def aum_yoy_pct(self, s: Slice):
        cur, ly = self.ending_aum(s), self.ending_aum_ly(s)
        if cur is BLANK or ly is BLANK:
            return BLANK
        return divide(cur - ly, ly)

    def ending_clients(self, s: Slice):
        last = rows_on_last_date(s.filter(self.snap))
        return BLANK if last.empty else int(last["client_id"].nunique())

    def avg_aum_per_client(self, s: Slice):
        return divide(self.ending_aum(s), self.ending_clients(s))

    # --- Flows -----------------------------------------------------------
    def net_flows(self, s: Slice):
        """[Deposit] - [Withdraws]; BLANK - x = -x in DAX."""
        rows = s.filter(self.txns)
        deposits = sum_or_blank(rows.loc[rows["txn_type"].eq("Deposit"), "amount"])
        withdrawals = sum_or_blank(rows.loc[rows["txn_type"].eq("Withdrawal"), "amount"])
        if deposits is BLANK and withdrawals is BLANK:
            return BLANK
        return (deposits or 0.0) - (withdrawals or 0.0)

    def market_change(self, s: Slice):
        """IF(NOT ISBLANK([Ending AUM LY]), ([Ending AUM] - [Ending AUM LY]) - [Net Flows])."""
        ly = self.ending_aum_ly(s)
        if ly is BLANK:
            return BLANK
        return ((self.ending_aum(s) or 0.0) - ly) - (self.net_flows(s) or 0.0)

    def organic_growth_rate(self, s: Slice):
        return divide(self.net_flows(s), self.ending_aum_ly(s))

    # --- Fees ------------------------------------------------------------
    def fee_yield_bps(self, s: Slice):
        fee_total = sum_or_blank(s.filter(self.fees)["amount"])
        aum_total = sum_or_blank(s.filter(self.snap)["aum"])
        if fee_total is BLANK:
            return BLANK
        return divide(fee_total * 12 * 10_000, aum_total)

    # --- Alpha -----------------------------------------------------------
    def aum_weighted_alpha(self, s: Slice):
        # Last date is picked from ALL slice rows, before any exclusions.
        last = rows_on_last_date(s.filter(self.snap))
        keep = last.loc[last["is_return_suspect"].ne(1) & last["active_alpha_ytd"].notna()]
        if keep.empty:
            return BLANK
        weighted = float((keep["aum"] * keep["active_alpha_ytd"]).sum())
        return divide(weighted, float(keep["aum"].sum()))

    def alpha_signal(self, s: Slice):
        alpha = self.aum_weighted_alpha(s)
        if alpha is BLANK:
            return BLANK
        if alpha >= ALPHA_UPPER:
            return "Outperforming"
        if alpha <= ALPHA_LOWER:
            return "Lagging"
        return "In line"

    def registry(self) -> dict[str, Callable[[Slice], object]]:
        return {
            "Ending AUM": self.ending_aum,
            "Ending AUM LY": self.ending_aum_ly,
            "AUM YoY %": self.aum_yoy_pct,
            "Net Flows": self.net_flows,
            "Market Change": self.market_change,
            "Organic Growth Rate": self.organic_growth_rate,
            "Ending Clients": self.ending_clients,
            "Avg AUM per Client": self.avg_aum_per_client,
            "Fee Yield (bps)": self.fee_yield_bps,
            "AUM-Weighted Alpha": self.aum_weighted_alpha,
            "Alpha Signal": self.alpha_signal,
        }


def compute_pandas_values() -> pd.DataFrame:
    snap, fees, txns = load_data()
    for name, df in [("snapshot", snap), ("fee", fees), ("transaction", txns)]:
        unmatched = int(df[["client_tier", "region"]].isna().any(axis=1).sum())
        if unmatched:
            raise ValueError(f"{unmatched} {name} rows have no tier or region")

    registry = Measures(snap, fees, txns).registry()
    if set(registry) != set(TOLERANCES):
        raise ValueError(
            "TOLERANCES keys must match the measure registry. "
            f"Missing tolerance: {sorted(set(registry) - set(TOLERANCES))}; "
            f"unknown in TOLERANCES: {sorted(set(TOLERANCES) - set(registry))}"
        )

    records = [
        {"measure": name, "slice": s.label, "pandas_value": registry[name](s)}
        for s, names in build_slices()
        for name in names
    ]
    values = pd.DataFrame(records)
    check_additivity(values)
    return values


def check_additivity(values: pd.DataFrame) -> None:
    """Tiers and regions must each add up to the firm total (nothing silently dropped)."""
    lookup = values.set_index(["measure", "slice"])["pandas_value"]
    for measure in SPLIT_MEASURES:
        firm = lookup[(measure, f"Year {YEAR}")]
        for prefix, members in [("Tier", TIERS), ("Region", REGIONS)]:
            total = sum(lookup[(measure, f"{prefix} {m} {YEAR}")] for m in members)
            if abs(total - firm) > CURRENCY_TOL:
                raise ValueError(f"{measure}: {prefix.lower()}s sum to {total:,.2f}, "
                                 f"firm total is {firm:,.2f}")


# --------------------------------------------------------------------------
# Comparison (powerbi_values.csv is read only here)
# --------------------------------------------------------------------------
def parse_pbi_value(raw: str):
    text = str(raw).strip()
    if text == "":
        return BLANK
    try:
        return float(text)
    except ValueError:
        return text


def load_powerbi_values() -> pd.DataFrame:
    pbi = pd.read_csv(PBI_VALUES_CSV, dtype=str, keep_default_na=False)
    pbi["measure"] = pbi["measure"].str.strip()
    pbi["slice"] = pbi["slice"].str.strip()
    if pbi.duplicated(["measure", "slice"]).any():
        dupes = pbi.loc[pbi.duplicated(["measure", "slice"], keep=False), ["measure", "slice"]]
        raise ValueError(f"powerbi_values.csv has duplicate measure + slice rows:\n{dupes}")
    pbi["powerbi_value"] = pbi["value"].map(parse_pbi_value)
    return pbi[["measure", "slice", "powerbi_value"]]


def _is_blank(v) -> bool:
    return v is BLANK or (isinstance(v, float) and pd.isna(v))


def compare(measure: str, pbi_val, pd_val) -> tuple[float | None, bool]:
    pbi_blank, pd_blank = _is_blank(pbi_val), _is_blank(pd_val)
    if pbi_blank or pd_blank:
        # Every in-scope 2024 KPI should have a value, so a blank on either side
        # (including blank vs blank, e.g. a mistyped tier label) is a failure.
        return None, False
    tol = TOLERANCES.get(measure, RATIO_TOL)
    if tol is TEXT_EXACT or isinstance(pbi_val, str) or isinstance(pd_val, str):
        return None, str(pbi_val) == str(pd_val)
    diff = abs(float(pbi_val) - float(pd_val))
    return diff, diff <= tol


def reconcile(pandas_values: pd.DataFrame, pbi_values: pd.DataFrame) -> pd.DataFrame:
    """One row per expected (pandas) row, in pandas order.

    status is "match", "mismatch", or "missing_in_powerbi" (a required KPI that
    Power BI never exported, which counts as a failure).
    """
    merged = pandas_values.merge(pbi_values, on=["measure", "slice"], how="left", indicator=True)
    missing = merged["_merge"].eq("left_only")

    results = [
        (None, False) if miss else compare(m, a, b)
        for m, a, b, miss in zip(merged["measure"], merged["powerbi_value"],
                                 merged["pandas_value"], missing)
    ]
    merged["abs_diff"] = [r[0] for r in results]
    merged["match"] = pd.Series([r[1] for r in results], index=merged.index, dtype=bool)
    merged["status"] = "mismatch"
    merged.loc[merged["match"], "status"] = "match"
    merged.loc[missing, "status"] = "missing_in_powerbi"
    blank = ~missing & (merged["powerbi_value"].map(_is_blank) | merged["pandas_value"].map(_is_blank))
    merged.loc[blank, "status"] = "blank"
    return merged[["measure", "slice", "powerbi_value", "pandas_value",
                   "abs_diff", "match", "status"]]


def find_extra(pandas_values: pd.DataFrame, pbi_values: pd.DataFrame) -> list[tuple[str, str]]:
    """Power BI rows outside the expected scope, e.g. a new or blank region. These fail the run."""
    expected = set(zip(pandas_values["measure"], pandas_values["slice"]))
    extra = [k for k in zip(pbi_values["measure"], pbi_values["slice"]) if k not in expected]
    print(f"Power BI rows outside the expected scope: {len(extra)}")
    for m, s in extra:
        print(f"  - {m} | {s}")
    return extra


# --------------------------------------------------------------------------
# Extract check (Part D, item 3)
# --------------------------------------------------------------------------
def extract_check(recon: pd.DataFrame) -> pd.DataFrame:
    """Sum the 2024 extract rows to tier and to region; compare with the reconciliation."""
    ext = pd.read_csv(EXTRACT_CSV)
    ext = ext.loc[ext["year"].eq(YEAR)]
    columns = {"ending_aum": "Ending AUM", "ending_aum_ly": "Ending AUM LY",
               "net_flows": "Net Flows", "market_change": "Market Change"}

    rows = []
    for key, prefix in [("client_tier", "Tier"), ("region", "Region")]:
        sums = ext.groupby(key)[list(columns)].sum(min_count=1)
        for member, values in sums.iterrows():
            for col, measure in columns.items():
                rows.append({"measure": measure, "slice": f"{prefix} {member} {YEAR}",
                             "extract_value": float(values[col])})
    check = pd.DataFrame(rows).merge(
        recon[["measure", "slice", "powerbi_value", "pandas_value"]],
        on=["measure", "slice"], how="left", validate="one_to_one",
    )
    # The extract CSV is written with 2 decimals; use the same $0.01 currency tolerance.
    expected_rows = (len(TIERS) + len(REGIONS)) * len(columns)   # 32
    if len(check) != expected_rows:
        raise ValueError(f"extract check has {len(check)} rows, expected {expected_rows}")
    if check[["extract_value", "powerbi_value", "pandas_value"]].isna().any().any():
        raise ValueError("extract check has missing values:\n"
                         + check[check.isna().any(axis=1)].to_string(index=False))
    check["diff_vs_powerbi"] = (check["extract_value"] - check["powerbi_value"].astype(float)).abs()
    check["diff_vs_pandas"] = (check["extract_value"] - check["pandas_value"].astype(float)).abs()
    check["match"] = (check["diff_vs_powerbi"] <= CURRENCY_TOL) & (check["diff_vs_pandas"] <= CURRENCY_TOL)
    return check


# --------------------------------------------------------------------------
# Summary
# --------------------------------------------------------------------------
def print_summary(recon: pd.DataFrame, check: pd.DataFrame, extra: list) -> int:
    failures = recon.loc[~recon["match"]]
    print("\n" + "=" * 60)
    print(f"KPI RECONCILIATION SUMMARY ({YEAR})")
    print("=" * 60)
    print(f"Required KPI rows     : {len(recon)}")
    print(f"Matches               : {int(recon['match'].sum())}")
    print(f"Mismatches            : {int(recon['status'].eq('mismatch').sum())}")
    print(f"Blank (not allowed)   : {int(recon['status'].eq('blank').sum())}")
    print(f"Missing in Power BI   : {int(recon['status'].eq('missing_in_powerbi').sum())}")
    if failures.empty:
        print("All required KPIs reconcile to pandas within tolerance.")
    else:
        print("\nFailing rows:")
        with pd.option_context("display.max_rows", None, "display.width", 200,
                               "display.float_format", "{:,.6f}".format):
            print(failures.to_string(index=False))
    print(f"\nWrote {OUTPUT_CSV.relative_to(HW07_DIR)}")

    bad = check.loc[~check["match"]]
    print("\n" + "=" * 60)
    print("EXTRACT CHECK: growth_extract.csv (2024, summed) vs kpi_reconciliation.csv")
    print("=" * 60)
    print(f"Tier and region rows compared : {len(check)}")
    print(f"Matches (within $0.01)        : {int(check['match'].sum())}")
    print(f"Largest diff vs Power BI      : ${check['diff_vs_powerbi'].max():,.4f}")
    print(f"Largest diff vs pandas        : ${check['diff_vs_pandas'].max():,.4f}")
    if not bad.empty:
        print(bad.to_string(index=False))
    return len(failures) + len(bad) + len(extra)


def main() -> None:
    # 1) Independent pandas rebuild - no Power BI inputs.
    pandas_values = compute_pandas_values()

    # 2) Only now bring in Power BI's values.
    pbi_values = load_powerbi_values()

    # 3) Compare and write.
    extra = find_extra(pandas_values, pbi_values)
    recon = reconcile(pandas_values, pbi_values)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    recon[OUTPUT_COLUMNS].to_csv(OUTPUT_CSV, index=False)

    # 4) Extract check, then summary.
    check = extract_check(recon)
    if print_summary(recon, check, extra):
        sys.exit(1)


if __name__ == "__main__":
    main()
