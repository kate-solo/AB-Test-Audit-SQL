# Report notes

**Checks**
- 29 measures match `expected.json` in all 18 filter contexts: 522 of 522 comparisons, run as real DAX queries. Details: `check_results.csv`.
- A second export of the same results, written independently (commit 144f977), was compared too: 65 of 65 numbers are the same.
- Negative control: with the relationship from Date to Tests switched off 161 of 522 comparisons fail; with 2.96 instead of 1.96 in Early Wins 51 fail. Both undone, 0 fail.
- The unfair tests are counted again in DAX from the chi-square value and its limit; the pass/fail flag of the SQL model is not imported.

**Good to know**
- "Gone" and "lost" do not mean that a win was false. They mean that it does not hold under the stricter rule.
- The two simulations use the same draws as `models/controls`. The day-by-day and per-version counts end at the published 21%, 5%, 28% and 5%.
- Two tests with a single version cannot be checked and are left out: 32,485 of 32,487.
- The headline on each page is about all tests. The figures, the chart title of the weekly chart and the texts under the figures follow the filters.
- With eight or more versions there are few tests (753), so single weeks jump.

**Open it**
- `ABTestAudit.pbix` holds the data. `ABTestAudit.pbip` is the project: set the `DataFolder` parameter to your own `powerbi/data/` path (with a final backslash) and refresh.

**Not tested**
- Filters were tested by presetting two sets of choices and reloading, not by mouse clicks.
- Screen reader reading order, Power BI Service, mobile layout, and versions of Power BI Desktop other than the installed one.
