# Power BI model

Status: hand-over package. The report itself is not built yet, and the DAX below is a draft that has never been run.

## Tables (`data/`, Parquet)

| Table | One row per | Used for |
|---|---|---|
| Tests | headline test with at least two versions (32,485) | fair-split check and winner check |
| Period | before, during and after the unreliable period | slicing Tests |
| Version Group | number of versions, 7 or more in one group | slicing Tests |
| Date | day | start date of a test; mark as the date table |
| Comparisons | shop comparison: one treatment, one metric (381) | wins that appear and vanish |
| Daily Readings | comparison and day | the result as seen on that day |
| Day | day number since the start, 1 to 131 | horizontal axis of page 2 |
| False Win Rates | checking rule (4 rows, from the simulations) | small bar chart; **not related to any table** |

## Relationships (one to many, single direction)

- Period[Period Key] 1 → * Tests[Period Key]
- Version Group[Version Group Key] 1 → * Tests[Version Group Key]
- Date[Date] 1 → * Tests[Start Date]
- Comparisons[Comparison Key] 1 → * Daily Readings[Comparison Key]
- Day[Day No] 1 → * Daily Readings[Day No]

Tests and Comparisons come from two different companies and must stay unconnected. Hide all key columns. Sort Period by Period Key, Version Group by Version Group Key, Date[Month] by Date[Month Number], False Win Rates[Rule] by [Sort].

## Measures

| Measure | Business meaning | DAX draft |
|---|---|---|
| Tests Checked | headline tests with two or more versions | `COUNTROWS(Tests)` |
| Failed Tests | versions did not get a fair share of viewers | `CALCULATE([Tests Checked], Tests[Failed Fair Split] = TRUE()) + 0` |
| Fail Rate | share of tests that should not be trusted | `DIVIDE([Failed Tests], [Tests Checked])` |
| Share of All Failures | how much of the problem sits in this selection | `DIVIDE([Failed Tests], CALCULATE([Failed Tests], REMOVEFILTERS(Tests), REMOVEFILTERS(Period), REMOVEFILTERS('Version Group'), REMOVEFILTERS('Date')))` |
| Tests in Winner Check | healthy tests outside the unreliable period | `CALCULATE([Tests Checked], Tests[In Winner Check] = TRUE()) + 0` |
| Apparent Winners | at least one pair of versions differs, no correction | `CALCULATE([Tests Checked], Tests[Apparent Winner] = TRUE()) + 0` |
| Confirmed Winners | still differs when every pair is counted | `CALCULATE([Tests Checked], Tests[Confirmed Winner] = TRUE()) + 0` |
| Apparent Winner Rate | | `DIVIDE([Apparent Winners], [Tests in Winner Check])` |
| Confirmed Winner Rate | | `DIVIDE([Confirmed Winners], [Tests in Winner Check])` |
| Lost Winner Share | winners that disappear after the correction | `DIVIDE([Apparent Winners] - [Confirmed Winners], [Apparent Winners])` |
| Comparison Count | treatment and metric pairs of the shop (`Comparisons` in expected.json) | `COUNTROWS(Comparisons)` |
| Won on Some Day | looked like a win or a loss at least once | `CALCULATE(COUNTROWS(Comparisons), Comparisons[Won On Some Day] = TRUE()) + 0` |
| Still Won on Last Day | | `CALCULATE(COUNTROWS(Comparisons), Comparisons[Still Won On Last Day] = TRUE()) + 0` |
| Vanished Wins | seen on some day, gone on the last | `CALCULATE(COUNTROWS(Comparisons), Comparisons[Won On Some Day] = TRUE(), Comparisons[Still Won On Last Day] = FALSE()) + 0` |
| Vanished Share | | `DIVIDE([Vanished Wins], [Won on Some Day])` |
| Won So Far Share | share that has shown a "win" by this day | see below |
| Significant That Day Share | share of the readings of this day beyond 1.96 | `DIVIDE(CALCULATE(COUNTROWS('Daily Readings'), 'Daily Readings'[Significant] = TRUE()) + 0, COUNTROWS('Daily Readings'))` |
| False Win Share | simulated false wins under one rule | `SUM('False Win Rates'[False Win Share])`, only ever by Rule |

```dax
Won So Far Share =
VAR LastDay = MAX('Day'[Day No])
RETURN DIVIDE(
    COUNTROWS(FILTER(Comparisons, NOT ISBLANK(Comparisons[First Significant Day]) && Comparisons[First Significant Day] <= LastDay)) + 0,
    COUNTROWS(Comparisons))
```

Watch out:

- `Apparent Winner` and `Confirmed Winner` are blank for tests left out of the winner check. In DAX a blank equals `FALSE()`, so never count "no winner" with `= FALSE()`; subtract from [Tests in Winner Check] instead.
- `First Significant Day` is blank when a comparison never "won". Blank counts as 0 in `<=`, so without the `ISBLANK` test every comparison would look like an early win.
- [Won on Some Day] and [Vanished Wins] do not change with Day, because Day filters only the readings. That is intended.
- "Win" here means a difference in either direction. Do not call it a sales gain.
- Rates that divide by zero tests must stay blank, not 0.

`expected.json` holds the correct value of every measure except [False Win Share], in total and under four filters for each of the two groups. `null` means the DAX result must be blank. Allowed gap: 0 for counts, 0.000001 for rates.
