"""Writes the small star schema for the Power BI report and the values every DAX measure has to reproduce."""
import json, os, pathlib
import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi" / "data"
OUT.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(os.environ.get("AUDIT_DB", str(ROOT / "audit.duckdb")), read_only=True)

PERIOD = "case when t.start_date < w.first_day then 1 when t.start_date <= w.last_day then 2 else 3 end"
TABLES = {
    "Period": """select * from (values (1, '1. Before'), (2, '2. Unreliable period'), (3, '3. After')) as p("Period Key", "Period")""",
    "Version Group": """select n::int as "Version Group Key", case when n = 7 then '7 or more versions' else n || ' versions' end as "Version Group" from range(2, 8) as r(n)""",
    "Date": """select day::date as "Date", date_trunc('week', day)::date as "Week Start", year(day)::int as "Year", month(day)::int as "Month Number",
                      strftime(day, '%b') as "Month" from generate_series(date '2013-01-01', date '2015-12-31', interval 1 day) as d(day)""",
    # one row per headline test with at least two versions; the winner columns are blank for tests left out of that check
    "Tests": f"""select row_number() over (order by s.start_date, s.test_id)::int as "Test Key", s.start_date as "Start Date", {PERIOD}::int as "Period Key",
                       least(s.arms, 7)::int as "Version Group Key", s.arms::int as "Versions", s.viewers::bigint as "Viewers", s.max_min_ratio as "Largest To Smallest Version",
                       s.failed as "Failed Fair Split", m.test_id is not null as "In Winner Check", m.naive_winner as "Apparent Winner", m.corrected_winner as "Confirmed Winner"
                from srm_by_test as s join dim_test as t using (test_id) cross join announced_window as w left join multiple_comparisons as m using (test_id)""",
    "Comparisons": """select row_number() over (order by comparison_id)::int as "Comparison Key", 'Metric ' || metric_id as "Metric", last_day::int as "Last Day",
                             first_significant_day::int as "First Significant Day", significant_on_some_day as "Won On Some Day", significant_at_end as "Still Won On Last Day"
                      from peeking_by_comparison""",
    "Daily Readings": """select k.comparison_key as "Comparison Key", d.day_no::int as "Day No", d.z as "Z Score", abs(d.z) > 1.96 as "Significant"
                         from fct_daily_reading as d join (select comparison_id, row_number() over (order by comparison_id)::int as comparison_key from peeking_by_comparison) as k
                         using (comparison_id) order by 1, 2""",
    "Day": 'select n::int as "Day No" from range(1, (select max(day_no) + 1 from fct_daily_reading)) as r(n)',
    "False Win Rates": """select 1 as "Sort", 'Looking every day' as "Question", 'One planned look' as "Rule", avg((final_z > 1.96)::int) as "False Win Share" from aa_peeking
                          union all select 2, 'Looking every day', 'Stop at the first win', avg((max_z > 1.96)::int) from aa_peeking
                          union all select 3, 'Many versions at once', 'Every comparison counted', corrected_rate from aa_multiple
                          union all select 4, 'Many versions at once', 'No correction', naive_rate from aa_multiple order by 1""",
}
for name, sql in TABLES.items():
    con.execute(f"copy ({sql}) to '{OUT / (name + '.parquet')}' (format parquet, compression zstd)")


def one(sql):
    cur = con.execute(sql)
    return dict(zip([d[0] for d in cur.description], cur.fetchone()))


# The expected values come from the dbt tables, not from the exported files.
def tests(where):
    return one(f"""select count(*) as "Tests Checked", sum(s.failed::int)::int as "Failed Tests", avg(s.failed::int) as "Fail Rate",
            sum(s.failed::int) / (select sum(failed::int) from srm_by_test) as "Share of All Failures",
            count(m.test_id) as "Tests in Winner Check", coalesce(sum(m.naive_winner::int), 0)::int as "Apparent Winners",
            coalesce(sum(m.corrected_winner::int), 0)::int as "Confirmed Winners", avg(m.naive_winner::int) as "Apparent Winner Rate",
            avg(m.corrected_winner::int) as "Confirmed Winner Rate", 1 - sum(m.corrected_winner::int) / sum(m.naive_winner::int) as "Lost Winner Share"
        from srm_by_test as s join dim_test as t using (test_id) cross join announced_window as w left join multiple_comparisons as m using (test_id)
        where {where}""")


def comparisons(where, day=None):
    last = day or 10_000
    readings = "true" if day is None else f"d.day_no = {day}"
    return one(f"""select count(*) as "Comparisons", sum(significant_on_some_day::int)::int as "Won on Some Day", sum(significant_at_end::int)::int as "Still Won on Last Day",
            sum((significant_on_some_day and not significant_at_end)::int)::int as "Vanished Wins",
            sum((significant_on_some_day and not significant_at_end)::int) / sum(significant_on_some_day::int) as "Vanished Share",
            count(*) filter (where first_significant_day <= {last}) / count(*) as "Won So Far Share",
            (select avg((abs(d.z) > 1.96)::int) from fct_daily_reading as d where {readings} and {where}) as "Significant That Day Share"
        from peeking_by_comparison where {where}""")


expected = {
    "Headline tests": {
        "total": tests("true"),
        "Period = 2. Unreliable period": tests(f"{PERIOD} = 2"),
        "Period = 3. After": tests(f"{PERIOD} = 3"),
        "Version Group = 4 versions": tests("s.arms = 4"),
        "Year = 2014 and Version Group = 6 versions": tests("year(s.start_date) = 2014 and s.arms = 6"),
    },
    "Shop comparisons": {
        "total": comparisons("true"),
        "Metric = Metric 1": comparisons("metric_id = 1"),
        "Metric = Metric 2": comparisons("metric_id = 2"),
        "Day No = 7": comparisons("true", 7),
        "Day No = 28 and Metric = Metric 3": comparisons("metric_id = 3", 28),
    },
}
(ROOT / "powerbi" / "expected.json").write_text(json.dumps(expected, indent=2) + "\n")
print(round(sum(f.stat().st_size for f in OUT.iterdir()) / 1e6, 2), "MB")
