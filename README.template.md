<!-- Generated from README.template.md by scripts/report.py; every number comes from results/summary.json. -->
# A/B Test Audit in SQL

**Business question:** how many real A/B tests should not be trusted, and can a SQL query catch them?

## Answer: {{fail_rate}} of tests

**{{failed}} of {{checked}} real headline tests fail a basic fairness check: their versions did not get equal numbers of viewers.**
{{share_in_window}} of those failures sit in one {{days}}-day block. A query that was not given the dates placed it at {{first_day}} to
{{last_day}}, within a day of the period the data owners have announced as unreliable.

## What I would recommend

1. Run the fair-split check on every test before anyone reads the result, and stop reading if it fails. It is one query.
2. Fix the end date before the test starts. Checking every day and stopping at the first "win" raises false wins from {{peek_one}} to {{peek_daily}}.
3. When a test has several versions, count every comparison. Doing so removes {{lost_share}} of the apparent winners here.

![Weekly share of tests that fail the fair-split check](results/broken_tests_by_week.png)

## Power BI report

[![Pages of the Power BI report: 5,012 of 32,485 tests did not split their viewers fairly, and 98% of them sit in one block of 200 days](docs/powerbi-demo.gif)](docs/powerbi-1.png)

Open `powerbi/report/ABTestAudit.pbix` in Power BI Desktop: the data is inside. To use the project version, open `powerbi/report/ABTestAudit.pbip`, set the `DataFolder` parameter to your local `powerbi/data/` folder and refresh.

More pages: [daily checks](docs/powerbi-2.png), [many versions](docs/powerbi-3.png). Model, measures and checks: [`powerbi/`](powerbi/MODEL.md), [notes](powerbi/REPORT_NOTES.md).

## The three checks

| Check | Data | Without the check | With it |
|---|---|---|---|
| Fair split between versions | {{checked}} Upworthy tests | all look usable | {{failed}} fail ({{in_rate}} inside the block, {{out_rate}} outside) |
| Looking every day | {{comparisons}} ASOS comparisons | {{ever}} "win" on some day | {{vanished}} of them ({{vanished_share}}) are gone on the last day |
| Many versions at once | {{mc_tests}} healthy Upworthy tests | {{naive}} have a "winner" | {{corrected}} keep it |

## Data model

```mermaid
erDiagram
    dim_test ||--o{ fct_arm : "has versions"
    dim_test ||--|| srm_by_test : "fair-split result"
    dim_treatment ||--o{ fct_daily_reading : "read once a day"
    dim_test { varchar test_id PK
               date start_date
               int arms }
    fct_arm { varchar arm_id PK
              varchar test_id FK
              int viewers
              int clicks }
    dim_treatment { varchar treatment_id PK
                    varchar experiment_id }
    fct_daily_reading { varchar comparison_id
                        varchar treatment_id FK
                        int day_no
                        double z }
```

`staging` cleans, `marts` holds the star schema, `analysis` answers the question, `controls` tests the checks themselves.

## Queries worth reading

**[srm_by_test.sql](models/analysis/srm_by_test.sql)**: the fairness check, a chi-square statistic in one `group by`.

```sql
sum(viewers * viewers) * count(*)::double / sum(viewers) - sum(viewers) as chi2
```

**[srm_window_scan.sql](models/analysis/srm_window_scan.sql)**: finds *when* testing broke. Running totals make every possible start and
end day cheap to score, and the best split wins. **[aa_peeking.sql](models/controls/aa_peeking.sql)** replays daily checking on tests
with no true difference, using ASOS's real visitor counts and calendar.

## How it was checked

- **Against the publishers:** {{tests_total}} tests and the per-file counts match the archive's own page. The announced period holds {{window_tests}}
  tests here and {{announced_tests}} in the announcement; I could not explain the small gap.
- **False alarms:** on {{fair_n}} simulated fair tests the check fails {{fair_rate}} of the time (target 0.1%).
- **Does it react?** When one version is made to lose 10% of its viewers, {{broken_rate}} of the simulated tests fail.
- **Shuffled dates:** the window search scores {{score}} on the real dates and {{shuffled_score}} when dates are shuffled.
- **Broken on purpose:** `scripts/negative_control.sh` duplicates rows and confirms that the tests fail.

## Limits

- The announcement covers a period, not single tests. A failed check is a warning, not proof that a given result is wrong.
- The owners also found the problem from uneven viewer counts, so the matching dates confirm the query, not an independent cause.
- The start day depends slightly on the score used: a simpler score (z value of the gap in fail rates) gives {{alt_first_day}} instead of {{first_day}}.
- Before the block, {{before_rate}} of tests fail, against {{after_rate}} after it. Both are above chance; the cause is unknown.
- "Gone on the last day" does not mean the early win was false. The {{peek_one}} to {{peek_daily}} figure is a simulation, because true effects are
  never known in real tests. With this calendar a steady bar of |z| > {{safe_z}} instead of 1.96 would keep daily checking near 5%.
- The four ASOS metrics are related, so its {{comparisons}} comparisons are not independent. Planned split ratios are not published, so the
  fair-split check was not run on ASOS.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && uv tool install dbt-oss==2.0.15
bash scripts/download.sh                                      # about 100 MB, reduced to 3 MB
dbt build --profiles-dir . && python scripts/report.py
python scripts/export_powerbi.py                              # tables for the Power BI report
```

## Data and licence

- [Upworthy Research Archive](https://osf.io/jd64p/), Matias, Munger, Le Quere and Ebersole, CC BY 4.0. Period announced in the
  [Author Correction](https://doi.org/10.1038/s41597-024-03600-w).
- [ASOS Digital Experiments Dataset](https://osf.io/64jsb/), Liu, Cardoso, Couturier and McCoy, CC BY 4.0.
- Changes: headline text removed, readings reduced to one per day. `data/sample` is a small extract used by the automated tests.
- Code: MIT.

Independent portfolio project by Kateryna Ipek. It is not affiliated with Upworthy or ASOS and uses no employer's data or systems.
