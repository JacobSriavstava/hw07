# Part E: Design critique with Claude

## What I gave Claude
- Screenshots of both pages: `before_page1.png` (Growth Drivers, year = 2024, risk profile = All) and `before_page2.png` (Segment Detail after drilling through on UHNW)
- **Audience:** Wildcat Capital's managing director
- **Question:** Where did 2024 AUM growth come from (markets or new money), and which client segments and regions drove it?
- **Ask:** critique the pages against the Week 11 checklist and name the top three changes

Claude's **top three changes:** (1) one consistent, accessible color scheme; (2) delete the blank visual and fix the reading order; (3) add the KPI cards.

## Suggestions and my decisions

| # | Page | Claude's suggestion (Week 11 principle) | Decision | Reason |
|---|---|---|---|---|
| 1 | 1 | **One accent / accessible color.** The waterfall used Power BI's default green, pink and blue, and the bar charts used light blue + dark navy: three schemes on one page, a green/pink pair that colorblind readers can't separate, and two blues that are hard to tell apart. Use market change = blue `#257DE0`, net flows = orange `#F47230`, total = gray `#9AA3AD` everywhere. | **Accept** | Matches my design plan, and the same color now means the same thing on every visual. Before/after below. |
| 2 | 1 | **Reading order.** The top-left was empty, a blank visual ("Ending AUM and Ending AUM LY by date") filled the bottom-left, and the main answer (the waterfall) sat top-center. | **Accept** | Deleted the blank visual and moved the waterfall to the left, where the eye starts. |
| 3 | 1 | **Headline numbers first.** No KPI cards, so the four headline numbers can't be read at a glance (and they are required). | **Adapt** | The card visual renders blank in my Apporto version of Power BI Desktop, even though the same measures show correctly in a table. Instead of empty cards, the KPI values are documented and verified (43/43 in `reports/kpi_reconciliation.csv`), and the README explains how to view them in Table view. See "Known issue: KPI cards" in `README.md`. |
| 4 | 1 | **Remove clutter.** Auto-generated subtitles repeat each insight title in database terms (e.g. "by client_tier"), and the waterfall legend lists "Decrease" when no bar decreases. | **Accept** | Turned off all three subtitles and the waterfall legend; the data labels already name each bar. |
| 5 | 1 | **Label what the title talks about.** The tier and region titles are about new money, but the labels showed the market-change share (95.62%…), and the region chart's net-flows slivers had no labels. | **Accept** | Labels now show the Net Flows share only, so "only Retail" and "3–4%" can be read straight off the bars. |
| 6 | 1 | **Readable caveat.** The Market Change caveat was in very small text, away from the chart it qualifies. | **Adapt** | I kept it as a text box (not a subtitle) because it is three sentences long, and left it in the top-right beside the year and risk-profile slicers, where the reader looks to see what the page is showing. |
| 7 | 1 | **Clean slicer.** The year slicer shows a blank "--" option; add a "year is not blank" visual filter. | **Reject** | The page is saved on 2024, so the blank option is harmless, and a visual-level filter is one more hidden filter to document in the filter audit. A visible blank option is more honest than a hidden filter. |
| 8 | 2 | **Honest encoding.** The AUM line was smoothed, drawing curves between monthly snapshots that never existed. | **Accept** | Interpolation set to Linear, with markers on the 12 month-start points. |
| 9 | 2 | **Hierarchy.** The page heading was a solid blue box in the top-right that looked like a button. | **Adapt** | Turned the fill off and made the text dark gray so it reads as a heading, not a button. I left it in the top-right, where it sits apart from the back button. |
| 10 | 2 | **Clutter.** The line chart's auto subtitle "Ending AUM by Year, Quarter, Month and Day" adds nothing. | **Accept** | Subtitle turned off. |
| 11 | 2 | **Ambiguous total.** The table's "Total $552,126,968" is the top 10 only, but could be read as the segment total. | **Reject** | I kept the totals row: the top 10 total ($784M at 2024 for UHNW) compared with the segment's Ending AUM ($9.65B) shows how concentrated the segment is. The table title says "Top 10 clients", which labels what the total covers. |

## One claim Claude made about my page that was wrong
Claude told me that after a drill-through, the Filters pane on Segment Detail would show **"client_tier is UHNW" under *Filters on this page***. My screenshot (`before_page2.png`) shows that section **empty**. In Power BI Desktop the drill-through filter lives in the Visualizations pane's **Drill through** well, not in the Filters pane. The dynamic subtitle is what tells the reader which tier is selected, which is why it matters that the subtitle names the tier, the year, and any risk-profile filter.

## Before and after (suggestion 1: one accessible color scheme, plus 2, 4, 5, 8 and 10)

Each image shows Page 1 (top) and Page 2 after drilling through on UHNW (bottom).

**Before:** default green/pink/blue waterfall and light blue + navy bars; a blank visual; auto-generated subtitles and a waterfall legend; labels on the market-change share; a smoothed line on Page 2

![Before](before.png)

**After:** blue = market change, orange = net flows, gray = total on every visual; blank visual removed and the waterfall moved left; subtitles and legend off; labels on the net-flows share only; a linear line with markers on Page 2

![After](after.png)
