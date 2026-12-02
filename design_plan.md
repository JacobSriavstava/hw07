# HW7 Design Plan: Where Did 2024 Growth Come From?

## 1. Audience and question

- **Audience:** Wildcat Capital's managing director, who reads the page in under a minute and decides where to focus the business.
- **Question:** Where did 2024 AUM growth come from (markets or new money), and which client segments and regions drove it?
- **10-second conclusion:** AUM grew about $2.08B (+19.6%) in 2024, and roughly 96% of that came from market change, not new money. Retail is the one segment where most growth (about 52%) came from net new flows.

## 2. Wireframes

Each box is labeled with the visual, its fields and measures, and the question it answers.

**Page 1: Growth Drivers**
![Page 1 wireframe](design/wireframe_page1.png)

**Page 2: Segment Detail (drill-through)**
![Page 2 wireframe](design/wireframe_page2.png)

## 3. Visual choices (Week 11 reasoning)

### Page 1: Growth Drivers

| Visual | Data types | # measures | Analysis type | Why this visual |
|---|---|---|---|---|
| **K1–K4** KPI cards: Ending AUM (vs. LY, with AUM YoY %), Net Flows, Market Change, Organic Growth Rate | Single quantitative values | 1 each (K1 adds a comparison) | Headline / status | One number each needs no chart. Cards are read first and give the MD the scale before the breakdown. |
| **V1** Waterfall: 2024 AUM change | 1 categorical (Growth Component: Net flows, Market change) + 1 quantitative | 1 (`Growth Amount`) | Composition of a change | A waterfall is built to show how parts add up to a change. The total bar equals Ending AUM − LY. It starts at $0 instead of at the $10.6B prior balance, so the $78M flows bar is still visible next to the $2.0B market bar. |
| **V2** 100% stacked bar by client tier | 1 categorical (`dim_client[client_tier]`, 3 values) + 2 quantitative | 2 (Net Flows, Market Change) | Part-to-whole compared across categories | Normalizing to 100% compares the *mix* of growth across tiers no matter their size, which is what surfaces Retail's 52% new-money share. Horizontal bars keep labels readable; sorted by Net Flows (largest first); dollar values go in the tooltip so size isn't hidden. |
| **V3** 100% stacked bar by region | 1 categorical (`dim_advisor[region]`, 5 values) + 2 quantitative | 2 | Part-to-whole compared across categories | Same reasoning as V2, so the two charts can be read the same way. |
| **T** Caveat text box | Text | none | Context | Required: tells the reader what Market Change does and does not include. |

**Principles applied across Page 1**
- **One accent:** Market Change is blue and Net Flows is orange on every visual. The pair passes a colorblind-separation check, and the labels name the series, so color is never the only cue.
- **Bars from zero:** the waterfall and both bar charts start at $0 / 0%.
- **Sorting:** bar charts are sorted by Net Flows, largest first (for tiers this is also the order of new-money share).
- **Insight titles:** each visual's title states the finding (e.g., "Only Retail grew mostly from new money"), not just the chart type.

### Page 2: Segment Detail

| Visual | Data types | # measures | Analysis type | Why this visual |
|---|---|---|---|---|
| **K1–K5** Cards: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha with Alpha Signal | Single quantitative values (+ 1 text label) | 1 each | Status | Fast profile of the segment. Alpha Signal turns the alpha number into plain words. |
| **V1** Line chart: AUM trend | 1 temporal (month) + 1 quantitative | 1 (Ending AUM) | Change over time | A line is the standard form for a continuous time series and shows the path through the year, not just the endpoints. |
| **V2** Table: top 10 clients by Ending AUM | 1 categorical (client) + several quantitative | 3 (Ending AUM, AUM YoY %, AUM-Weighted Alpha) | Ranking / lookup | The MD needs to look up specific clients. A table with data bars gives the ranking at a glance and the exact values. |

## 4. Interaction plan

- **Slicers:** `dim_date[year]` (dropdown, saved with **2024** selected) and `dim_client[risk_profile]` (dropdown, default All). Both filter every visual on Page 1. I chose risk profile as the second slicer because it doesn't remove a category from the tier or region charts.
- **Edited interactions:**
  - Clicking a tier bar (V2) **filters** (instead of highlighting) the waterfall, the region chart, and the KPI cards, so the MD can see one tier's story everywhere.
  - Clicking a region bar (V3) filters the waterfall and the KPI cards, but **not** the tier chart (V2).
  - The KPI cards don't cross-filter anything.
- **Drill-through:** right-click a tier bar on Page 1 → **Drill through → Segment Detail**. The drill field is `dim_client[client_tier]` with **Keep all filters** on, so the year and risk-profile selections carry over. A back button returns to Page 1.
- **Tooltips:** on V2 and V3, the default tooltip shows the Net Flows and Market Change dollar values behind each segment, so the 100% bars don't hide size.
- **Known risk:** a 100% stacked bar can't show a negative value correctly. In 2022, Market Change was negative (−$778M), so if the MD switches the year slicer to 2022, V2 and V3 would mislead. The page is saved on 2024, and the dynamic title warns when market change is negative.

## 5. Prototype with Claude

**Extract:** `scripts/00_make_extract.py` builds `data/growth_extract.csv` (75 rows: 5 years × 3 tiers × 5 regions) from the same source CSVs as Assignment 6. `data/README.md` labels each column as a balance or a flow. Claude Code's review and my changes are in `README.md`.

**Prototypes** (made with Claude from the extract; saved in `design/prototypes/`):

| Option | Visual | Strength | Weakness |
|---|---|---|---|
| 1 | ![Waterfall](design/prototypes/option1_waterfall.png) Waterfall, firm total | Tells the whole story in one picture: $10.64B → +$78M → +$2.01B → $12.73B | Starting at the $10.6B balance makes the $78M flows bar invisible; can't show tiers and regions at the same time |
| 2 | ![Stacked bar](design/prototypes/option2_stacked_bar.png) Stacked bar ($), tier and region | Shows where the dollars came from (UHNW +$1.58B, Northeast +$735M) | Net flows are slivers, so the mix is hard to compare across bars |
| 3 | ![100% stacked bar](design/prototypes/option3_100pct_stacked_bar.png) 100% stacked bar, tier and region | Shows *how* each segment grew; Retail stands out at 52% new money | Hides size (Retail's 52% is only $86M); can't handle negative values |

**My choice:** Option 1 for the firm total, **adapted** to start at $0 and show only the change (net flows, market change, total), so the flows bar is visible; plus **Option 3** for tier and region, with dollar values in tooltips. Together they answer both halves of the question: *markets or new money* (waterfall) and *which segments* (100% bars).

**What Claude got wrong:**
1. **Misleading axis labels.** In Claude's first draft of Option 2, the axis ticks were rounded to one decimal, so the $0.25B gridline read "$0.2B" and $0.75B read "$0.8B". I had it relabel the axis in $M.
2. **The waterfall as first drawn hid the smallest component.** Starting from the $10.6B prior balance shrank the $78M net-flows bar to almost nothing, which undercuts the very comparison the chart is for. I adapted it to show only the change.
3. **Balances across years:** Claude did not add balances across years in these prototypes (all three use 2024 only). `data/README.md` warns against it anyway.

## 6. Claude-assisted formatting measure

**What it is:** a dynamic insight title for the waterfall (`Waterfall Title`), applied with **Format → General → Title → fx → Field value**. A typed title would keep saying "2024 … 96%" even after the reader picks another year. This one is written from the data, and it handles the case my interaction plan flagged: a year where market change is negative.

**What I asked Claude for:** a title measure that states the 2024 finding in words, updates with the year slicer, and still reads correctly when the year has no prior year (2020) or when markets fell (2022).

**Claude's draft:**
```DAX
Waterfall Title =
VAR Yr = SELECTEDVALUE ( dim_date[year] )
VAR Flows = [Net Flows]
VAR Mkt = [Market Change]
VAR Growth = Flows + Mkt
VAR MktShare = DIVIDE ( Mkt, Growth )
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( Yr ), "Select one year to see where AUM growth came from",
        ISBLANK ( Mkt ), Yr & ": first year of data, no prior year to compare",
        Growth < 0,
            "AUM fell " & FORMAT ( ABS ( Growth ) / 1e6, "$#,0" ) & "M in " & Yr
                & ": markets lost " & FORMAT ( ABS ( Mkt ) / 1e6, "$#,0" ) & "M",
        Mkt < 0,
            "New money offset a " & FORMAT ( ABS ( Mkt ) / 1e6, "$#,0" ) & "M market loss in " & Yr,
        Mkt >= Flows,
            "Markets drove " & FORMAT ( MktShare, "0%" ) & " of " & Yr
                & " AUM growth; new money added only " & FORMAT ( 1 - MktShare, "0%" ),
        "New money drove " & FORMAT ( 1 - MktShare, "0%" ) & " of " & Yr & " AUM growth"
    )
```

**My final DAX:** the same as Claude's draft. It worked on the first try.

**What I changed and why:** I made no changes to the DAX. Before keeping it, I tested every branch against the slicer:

| Year selected | Title shown | Check |
|---|---|---|
| 2024 | Markets drove 96% of 2024 AUM growth; new money added only 4% | Matches Market Change $2,007M / growth $2,085M = 96% |
| 2022 | AUM fell $702M in 2022: markets lost $778M | Matches the extract (−$777.7M market change, +$75.6M flows) |
| 2020 | 2020: first year of data, no prior year to compare | Correct; 2020 has no Ending AUM LY |

**A related change I did make:** the required `Market Change` formula returns all of Ending AUM (minus flows) in 2020, because Ending AUM LY is blank there. I wrapped it so it is blank when there is no prior year, matching `growth_extract.csv`. Whenever a prior year exists it is identical to the formula in the directions:
```DAX
Market Change =
IF ( NOT ISBLANK ( [Ending AUM LY] ), ( [Ending AUM] - [Ending AUM LY] ) - [Net Flows] )
```
