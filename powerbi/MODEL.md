# Semantic model

Import mode. Each file in `data/` is a table with the same name (`Parquet.Document(File.Contents(DataFolder & "Tests.parquet"))`,
with `DataFolder` as a text parameter). `scripts/export_powerbi.py` writes the files from the dbt database.

## Tables

| Table | Grain | Kind |
|---|---|---|
| Date | one row per day; `Period` says whether the day is before, in or after the block announced as unreliable | dimension |
| Versions | one row per number of versions in a test, with its pairs and its limits | dimension |
| Fairness Limit | how strict the fair-split check is; not related to other tables | choice |
| Tests | one row per Upworthy test with two or more versions; `Largest Z` is blank for tests left out of check 3 | fact |
| Comparison | one row per ASOS version and metric (381); the source gives no metric names | dimension |
| Day | day of a test, 1 to 131 | dimension |
| Daily Readings | one row per comparison and day: the z score so far | fact |
| Daily Simulation | 39,600 simulated tests without a true difference, counted per day | fact |
| Version Simulation | 25,352 simulated tests with equal versions, counted per number of versions | fact |

## Relationships (single direction, dimension filters fact, one to many)

| One side | Many side |
|---|---|
| Date[Date] | Tests[Start Date] |
| Versions[Versions] | Tests[Versions] |
| Versions[Versions] | Version Simulation[Versions] |
| Comparison[Comparison Key] | Daily Readings[Comparison Key] |
| Day[Day] | Daily Readings[Day] |
| Day[Day] | Daily Simulation[Day] |

Test identifiers are replaced by neutral keys. A "win" is any z score beyond 1.96, in either direction.

## Measures

| Measure | Meaning | DAX | Format |
|---|---|---|---|
| Tests | Tests that can be checked. | `COUNTROWS ( Tests )` | `#,0` |
| Unfair Tests | Tests whose versions did not get equal numbers of viewers. | `VAR Loose = SELECTEDVALUE ( 'Fairness Limit'[Limit], "1 in 1,000" ) = "1 in 100" VAR Failed = COUNTROWS ( FILTER ( Tests, Tests[Chi Square] > IF ( Loose, RELATED ( Versions[Chi Limit 1 in 100] ), RELATED ( Versions[Chi Limit 1 in 1000] ) ) ) ) RETURN IF ( [Tests] > 0, Failed + 0 )` | `#,0` |
| Unfair Share | Unfair tests as a share of all tests. | `DIVIDE ( [Unfair Tests], [Tests] )` | `0.0%` |
| Viewers | Viewers in the tests. | `SUM ( Tests[Viewers] )` | `#,0` |
| Viewers in Unfair Tests | Viewers whose test cannot be trusted. | `VAR Loose = SELECTEDVALUE ( 'Fairness Limit'[Limit], "1 in 1,000" ) = "1 in 100" VAR Seen = SUMX ( Tests, IF ( Tests[Chi Square] > IF ( Loose, RELATED ( Versions[Chi Limit 1 in 100] ), RELATED ( Versions[Chi Limit 1 in 1000] ) ), Tests[Viewers] ) ) RETURN IF ( [Tests] > 0, Seen + 0 )` | `#,0` |
| Block Share | Share of the unfair tests that sit in the announced block. | `DIVIDE ( CALCULATE ( [Unfair Tests], KEEPFILTERS ( 'Date'[Period] = "In the block" ) ) + 0, [Unfair Tests] )` | `0.0%` |
| Unfair Share in Block | Unfair share inside the announced block. | `CALCULATE ( [Unfair Share], KEEPFILTERS ( 'Date'[Period] = "In the block" ) )` | `0.0%` |
| Unfair Share Before | Unfair share before the block. | `CALCULATE ( [Unfair Share], KEEPFILTERS ( 'Date'[Period] = "Before" ) )` | `0.0%` |
| Unfair Share After | Unfair share after the block. | `CALCULATE ( [Unfair Share], KEEPFILTERS ( 'Date'[Period] = "After" ) )` | `0.0%` |
| Comparisons | Version against control, one metric. | `COUNTROWS ( Comparison )` | `#,0` |
| Early Wins | Comparisons that looked like a win on some day. | `COUNTROWS ( FILTER ( Comparison, CALCULATE ( MAXX ( 'Daily Readings', ABS ( 'Daily Readings'[Z] ) ) ) > 1.96 ) ) + 0` | `#,0` |
| Final Wins | Comparisons that are a win on their last day. | `COUNTROWS ( FILTER ( 'Daily Readings', 'Daily Readings'[Is Last] && ABS ( 'Daily Readings'[Z] ) > 1.96 ) ) + 0` | `#,0` |
| Gone Wins | Early wins that are no longer there on the last day. | `[Early Wins] - [Final Wins]` | `#,0` |
| Gone Share | Gone wins as a share of the early wins. | `DIVIDE ( [Gone Wins], [Early Wins] )` | `0.0%` |
| Z Score | Gap between version and control, in standard errors. Beyond 1.96 looks like a win. | `AVERAGE ( 'Daily Readings'[Z] )` | `0.00` |
| Win Days | Days on which a result looked like a win. | `COUNTROWS ( FILTER ( 'Daily Readings', ABS ( 'Daily Readings'[Z] ) > 1.96 ) ) + 0` | `#,0` |
| Last Score | The z score on the last day. | `CALCULATE ( [Z Score], KEEPFILTERS ( 'Daily Readings'[Is Last] = TRUE () ) )` | `0.00` |
| False Wins Daily | Simulated tests without a true difference that show a win by this day when checked every day. | `VAR LastDay = MAX ( 'Day'[Day] ) RETURN CALCULATE ( DIVIDE ( SUM ( 'Daily Simulation'[Daily False Wins] ), SUM ( 'Daily Simulation'[Simulated Tests] ) ), 'Day'[Day] = LastDay )` | `0.0%` |
| False Wins One Look | The same tests, checked only once, on this day. | `VAR LastDay = MAX ( 'Day'[Day] ) RETURN CALCULATE ( DIVIDE ( SUM ( 'Daily Simulation'[Single False Wins] ), SUM ( 'Daily Simulation'[Simulated Tests] ) ), 'Day'[Day] = LastDay )` | `0.0%` |
| Healthy Tests | Tests outside the block that pass the fair-split check at 1 in 1,000. | `COUNT ( Tests[Largest Z] )` | `#,0` |
| Winners | Healthy tests with at least one pair beyond 1.96. | `IF ( [Healthy Tests] > 0, COUNTROWS ( FILTER ( Tests, Tests[Largest Z] > 1.96 ) ) + 0 )` | `#,0` |
| Kept Winners | Winners that also pass the limit for their number of pairs. | `IF ( [Healthy Tests] > 0, COUNTROWS ( FILTER ( Tests, Tests[Largest Z] > RELATED ( Versions[Win Limit] ) ) ) + 0 )` | `#,0` |
| Lost Winners | Winners that do not survive the count of pairs. | `[Winners] - [Kept Winners]` | `#,0` |
| Lost Share | Lost winners as a share of the winners. | `DIVIDE ( [Lost Winners], [Winners] )` | `0.0%` |
| Winner Share | Winners as a share of the healthy tests. | `DIVIDE ( [Winners], [Healthy Tests] )` | `0.0%` |
| Kept Share | Kept winners as a share of the healthy tests. | `DIVIDE ( [Kept Winners], [Healthy Tests] )` | `0.0%` |
| False Winners | Simulated tests with equal versions where some pair still beats 1.96. | `DIVIDE ( SUM ( 'Version Simulation'[False Winners] ), SUM ( 'Version Simulation'[Simulated Tests] ) )` | `0.0%` |
| False Winners Kept | The same tests with the limit for their number of pairs. | `DIVIDE ( SUM ( 'Version Simulation'[False Winners Kept] ), SUM ( 'Version Simulation'[Simulated Tests] ) )` | `0.0%` |
| Lost Share of Tests | Lost winners as a share of the healthy tests. | `[Winner Share] - [Kept Share]` | `0.0%` |

All measures sit in the table Key Measures. The folder Display holds texts and axis limits only; they are not in `expected.json`.

Every measure above matches [`expected.json`](expected.json): 522 of 522 comparisons, run in Power BI ([check_results.csv](check_results.csv)).
The report is in [`report/`](report/), and [REPORT_NOTES.md](REPORT_NOTES.md) lists what was tested and what was not.
