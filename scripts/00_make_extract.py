"""
HW07 - Part A, item 5: Build data/growth_extract.csv for prototyping.

Grain: one row per year x client_tier x region (5 years x 3 tiers x 5 regions = 75 rows).
Built with pandas from the same clean CSVs the HW06 script reads (copied
unchanged into hw07/data/raw/), NOT from Power BI.

Columns
  year, client_tier, region
  ending_aum     BALANCE  SUM(aum) on the December snapshot of that year
  ending_aum_ly  BALANCE  ending_aum of the same tier/region one year earlier
                          (blank for the first year in the data)
  net_flows      FLOW     Deposits - Withdrawals summed over the calendar year
                          (same definition as the Net Flows measure / HW06 script)
  market_change  FLOW     ending_aum - ending_aum_ly - net_flows (blank in the first year)

Region: each client's AUM is assigned to dim_advisor[region] through the fact
table's advisor_id, the same relationship as the Power BI model
(fact[advisor_id] -> dim_advisor[advisor_id]). Tier comes from
fact[client_id] -> dim_client[client_tier].

Run from the hw07 folder:  python scripts/00_make_extract.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

# --------------------------------------------------------------------------
# Paths (relative to this file)
# --------------------------------------------------------------------------
HW07_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = HW07_DIR / "data" / "raw"   # same source CSVs as HW06, copied unchanged
OUT_CSV = HW07_DIR / "data" / "growth_extract.csv"

KEYS = ["year", "client_tier", "region"]

# Fixed expectations (Claude Code finding 5: the old check compared the extract to itself).
EXPECTED_YEARS = [2020, 2021, 2022, 2023, 2024]
EXPECTED_TIERS = ["HNW", "Retail", "UHNW"]
EXPECTED_REGIONS = ["Mid-Atlantic", "Midwest", "Northeast", "Southeast", "West"]
EXPECTED_ROWS = len(EXPECTED_YEARS) * len(EXPECTED_TIERS) * len(EXPECTED_REGIONS)  # 75
COLUMNS = KEYS + ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]


# --------------------------------------------------------------------------
# Load
# --------------------------------------------------------------------------
def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    clients = pd.read_csv(DATA_DIR / "dim_client.csv", usecols=["client_id", "client_tier"])
    advisors = pd.read_csv(DATA_DIR / "dim_advisor.csv", usecols=["advisor_id", "region"])
    if clients["client_id"].duplicated().any():
        raise ValueError("dim_client.client_id is not unique")
    if advisors["advisor_id"].duplicated().any():
        raise ValueError("dim_advisor.advisor_id is not unique")

    snap = pd.read_csv(
        DATA_DIR / "fact_portfolio_snapshot.csv",
        usecols=["snapshot_date", "client_id", "advisor_id", "aum"],
        parse_dates=["snapshot_date"],
    )
    txns = pd.read_csv(
        DATA_DIR / "fact_transactions.csv",
        usecols=["txn_date", "client_id", "advisor_id", "txn_type", "amount"],
        parse_dates=["txn_date"],
    )

    def attach_dims(df: pd.DataFrame) -> pd.DataFrame:
        out = (df.merge(clients, on="client_id", how="left", validate="many_to_one")
                 .merge(advisors, on="advisor_id", how="left", validate="many_to_one"))
        missing = out[["client_tier", "region"]].isna().any(axis=1).sum()
        if missing:
            raise ValueError(f"{missing} fact rows have no matching tier or region")
        return out

    return attach_dims(snap), attach_dims(txns)


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------
def ending_aum_by_year(snap: pd.DataFrame) -> pd.DataFrame:
    """Balance on the December snapshot of each year (one snapshot per month)."""
    dec = snap.loc[snap["snapshot_date"].dt.month.eq(12)].copy()
    dec["year"] = dec["snapshot_date"].dt.year
    return dec.groupby(KEYS, as_index=False)["aum"].sum().rename(columns={"aum": "ending_aum"})


def net_flows_by_year(txns: pd.DataFrame) -> pd.DataFrame:
    """Deposits minus withdrawals, summed over the calendar year."""
    flows = txns.loc[txns["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    flows["year"] = flows["txn_date"].dt.year
    flows["signed"] = flows["amount"].where(flows["txn_type"].eq("Deposit"), -flows["amount"])
    return flows.groupby(KEYS, as_index=False)["signed"].sum().rename(columns={"signed": "net_flows"})


def build_extract(snap: pd.DataFrame, txns: pd.DataFrame) -> pd.DataFrame:
    years = sorted(snap["snapshot_date"].dt.year.unique())
    tiers = sorted(snap["client_tier"].unique())
    regions = sorted(snap["region"].unique())

    # Full grid so every year x tier x region combination gets a row.
    grid = pd.MultiIndex.from_product([years, tiers, regions], names=KEYS).to_frame(index=False)

    flows = net_flows_by_year(txns)
    # Claude Code finding 6: fail loudly if a flow cell falls outside the snapshot grid
    # instead of silently dropping it.
    outside = flows.merge(grid, on=KEYS, how="left", indicator=True)["_merge"].eq("left_only")
    if outside.any():
        raise ValueError(f"{int(outside.sum())} net-flow cells have no matching snapshot cell")

    out = (grid.merge(ending_aum_by_year(snap), on=KEYS, how="left")
               .merge(flows, on=KEYS, how="left"))

    # Prior-year balance for the same tier/region (blank for the first year).
    prior = out[KEYS + ["ending_aum"]].copy()
    prior["year"] = prior["year"] + 1
    out = out.merge(prior.rename(columns={"ending_aum": "ending_aum_ly"}), on=KEYS, how="left")

    out["net_flows"] = out["net_flows"].fillna(0.0)
    out["market_change"] = out["ending_aum"] - out["ending_aum_ly"] - out["net_flows"]  # NaN in first year
    return out[COLUMNS].sort_values(KEYS).reset_index(drop=True)


def main() -> None:
    snap, txns = load()
    extract = build_extract(snap, txns)

    # Check against fixed values, not against the extract itself.
    checks = {
        "years": (sorted(extract["year"].unique()), EXPECTED_YEARS),
        "tiers": (sorted(extract["client_tier"].unique()), EXPECTED_TIERS),
        "regions": (sorted(extract["region"].unique()), EXPECTED_REGIONS),
    }
    for name, (got, want) in checks.items():
        if list(got) != want:
            raise ValueError(f"unexpected {name}: {list(got)} (expected {want})")
    if len(extract) != EXPECTED_ROWS:
        raise ValueError(f"expected {EXPECTED_ROWS} rows, got {len(extract)}")

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    extract.to_csv(OUT_CSV, index=False, float_format="%.2f")

    print(f"Wrote {OUT_CSV.relative_to(HW07_DIR.parent)}  ({len(extract)} rows)")
    firm = extract.groupby("year")[["ending_aum", "ending_aum_ly", "net_flows", "market_change"]] \
                  .sum(min_count=1)
    with pd.option_context("display.float_format", "{:,.2f}".format, "display.width", 120):
        print("\nFirm totals by year (sanity check against Power BI):")
        print(firm)


if __name__ == "__main__":
    main()
