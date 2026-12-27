"""Writes the Power BI tables (powerbi/data) and the numbers its measures must match (powerbi/expected.json)."""
import json, os, pathlib
import duckdb

root = pathlib.Path(__file__).resolve().parent.parent / "powerbi"
data = root / "data"
data.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(os.environ.get("AUDIT_DB", "audit.duckdb"), read_only=True)


def export(name, sql):
    """Keep the table for the checks below and write it as one Parquet file."""
    con.execute(f'create or replace temp table "x {name}" as {sql}')
    con.execute(f"copy \"x {name}\" to '{(data / (name + '.parquet')).as_posix()}' (format parquet, compression snappy)")
    print(name, con.execute(f'select count(*) from "x {name}"').fetchone()[0])


def one(sql):
    return con.execute(sql).fetchone()[0]


def normal_draw(key):
    """Same repeatable draw as the macro normal_draw in macros/checks.sql."""
    return (f"sqrt(-2 * ln((md5_number_lower({key} || '|u')::double + 1) / 18446744073709551617.0))"
            f" * cos(2 * pi() * md5_number_lower({key} || '|v')::double / 18446744073709551616.0)")


# ---------------------------------------------------------------- check 1: fair split
export("Date", """
    select d::date as "Date", date_trunc('week', d)::date as "Week Start", year(d)::bigint as "Year",
        case when d < w.first_day then 'Before' when d <= w.last_day then 'In the block' else 'After' end as "Period",
        (case when d < w.first_day then 1 when d <= w.last_day then 2 else 3 end)::bigint as "Period Order"
    from range(date '2013-01-21', date '2015-05-04', interval 1 day) t(d) cross join announced_window w
    order by 1""")
export("Versions", """
    select a::bigint as "Versions", case when a >= 8 then '8+' else a::varchar end as "Version Group",
        least(a, 8)::bigint as "Group Order", (a * (a - 1) / 2)::bigint as "Pairs",
        h.crit_001::double as "Chi Limit 1 in 1000", h.crit_01::double as "Chi Limit 1 in 100", z.z_two_sided_05::double as "Win Limit"
    from (select distinct arms as a from srm_by_test)
    join chi2_critical h on h.df = a - 1
    join z_critical z on z.comparisons = a * (a - 1) / 2
    order by 1""")
export("Fairness Limit", """select * from (values (1::bigint, '1 in 1,000'), (2::bigint, '1 in 100')) t("Limit Order", "Limit")""")
export("Tests", """
    select row_number() over (order by s.start_date, s.test_id)::bigint as "Test Key", s.start_date as "Start Date",
        s.arms::bigint as "Versions", s.viewers::bigint as "Viewers", s.chi2::double as "Chi Square", m.max_z::double as "Largest Z"
    from srm_by_test s left join multiple_comparisons m using (test_id)
    order by 1""")

# ---------------------------------------------------------------- check 2: daily checks
con.execute("""
    create temp table picks as
    with experiments as (
        select experiment_id, row_number() over (order by experiment_id) as n, count(*) as k from dim_treatment group by 1
    ),
    treatments as (
        select treatment_id, n, k, row_number() over (partition by experiment_id order by variant_id) as v
        from dim_treatment join experiments using (experiment_id)
    )
    select p.*, row_number() over (order by t.n, t.v, p.metric_id)::bigint as pick_key,
        t.n || case when t.k > 1 then chr((96 + t.v)::int) else '' end || ', metric ' || p.metric_id as short_name,
        case when not p.significant_on_some_day then 'Never' when p.significant_at_end then 'Kept' else 'Gone' end as outcome
    from peeking_by_comparison p
    join treatments t on t.treatment_id || '-' || p.metric_id = p.comparison_id""")
export("Comparison", """
    select pick_key as "Comparison Key", 'Test ' || short_name as "Comparison", 'Metric ' || metric_id as "Metric", outcome as "Outcome",
        (case outcome when 'Gone' then 1 when 'Kept' then 2 else 3 end)::bigint as "Outcome Order", last_day::bigint as "Last Day",
        outcome || ': ' || short_name as "Pick", row_number() over (order by "Outcome Order", pick_key)::bigint as "Pick Order"
    from picks order by 1""")
export("Day", """select d::bigint as "Day" from range(1, (select max(day_no) + 1 from fct_daily_reading)) t(d)""")
export("Daily Readings", """
    select p.pick_key as "Comparison Key", r.day_no::bigint as "Day", r.z::double as "Z", r.is_final as "Is Last"
    from fct_daily_reading r join picks p using (comparison_id)
    order by 1, 2""")
# models/controls/aa_peeking.sql keeps only the end of each simulated test; this repeats it with the same draws and keeps every day.
con.execute(f"""
    create temp table paths as
    with looks as (
        select treatment_id, look_no, day_no, users_control * users_treatment / (users_control + users_treatment) as info
        from fct_daily_reading where metric_id = 1
    ),
    steps as (select *, info - coalesce(lag(info) over (partition by treatment_id order by look_no), 0) as new_info from looks),
    scores as (
        select s.treatment_id, r.rep, s.day_no,
            sum(sqrt(greatest(s.new_info, 0)) * {normal_draw("s.treatment_id || '|' || s.look_no || '|' || r.rep")})
                over (partition by s.treatment_id, r.rep order by s.look_no) / sqrt(s.info) as z
        from steps s, range(400) r(rep)
    )
    select treatment_id, rep, day_no, abs(z) > 1.96 as win, lead(day_no) over (partition by treatment_id, rep order by day_no) as next_day
    from scores""")
export("Daily Simulation", """
    with per_test as (
        select treatment_id, rep, min(day_no) as first_day, min(day_no) filter (where win) as first_win from paths group by 1, 2
    ),
    daily as (
        select d."Day" as d, count(*) as tests, count(*) filter (where first_win <= d."Day") as wins
        from "x Day" d join per_test on first_day <= d."Day" group by 1
    ),
    single as (
        select d."Day" as d, count(*) as wins
        from "x Day" d join paths on win and day_no <= d."Day" and (next_day is null or d."Day" < next_day) group by 1
    )
    select daily.d::bigint as "Day", tests::bigint as "Simulated Tests", daily.wins::bigint as "Daily False Wins",
        coalesce(single.wins, 0)::bigint as "Single False Wins"
    from daily left join single using (d)
    order by 1""")

# ---------------------------------------------------------------- check 3: many versions
# models/controls/aa_multiple.sql gives one rate for all tests; this repeats it with the same draws, by number of versions.
pooled = "((a.clicks + b.clicks)::double / (a.viewers + b.viewers))"
export("Version Simulation", f"""
    with fair as (
        select a.test_id, a.arm_no, a.viewers,
            greatest(round(a.viewers * p.rate + sqrt(a.viewers * p.rate * (1 - p.rate)) * {normal_draw("'mc|' || a.arm_id")}), 0) as clicks
        from fct_arm a
        join (select test_id, clicks::double / viewers as rate from dim_test) p using (test_id)
        join multiple_comparisons m using (test_id)
    ),
    per_test as (
        select a.test_id, count(*) as comparisons,
            coalesce(max(abs((a.clicks::double / a.viewers - b.clicks::double / b.viewers)
                / nullif(sqrt({pooled} * (1 - {pooled}) * (1.0 / a.viewers + 1.0 / b.viewers)), 0))), 0) as max_z
        from fair a join fair b on a.test_id = b.test_id and a.arm_no < b.arm_no
        group by a.test_id
    )
    select t.arms::bigint as "Versions", count(*)::bigint as "Simulated Tests",
        count(*) filter (where max_z > 1.96)::bigint as "False Winners",
        count(*) filter (where max_z > z_two_sided_05)::bigint as "False Winners Kept"
    from per_test join z_critical using (comparisons) join dim_test t using (test_id)
    group by 1 order by 1""")

# ---------------------------------------------------------------- expected numbers, from the SQL models and not from the exported tables
first_day, last_day = (str(d) for d in con.execute("select first_day, last_day from announced_window").fetchone())
PERIODS = {"Before": f"start_date < '{first_day}'", "In the block": f"start_date between '{first_day}' and '{last_day}'", "After": f"start_date > '{last_day}'"}


def expected(period=None, year=None, versions=None, group=None, limit=None, metric=None, outcome=None, comparison=None, day=None):
    arms = [f"arms = {versions}"] if versions else ["arms >= 8" if group == "8+" else f"arms = {group}"] if group else []
    where = " and ".join(["true"] + arms + ([PERIODS[period]] if period else []) + ([f"year(start_date) = {year}"] if year else []))
    flag = "failed_at_01" if limit == "1 in 100" else "failed"
    tests, unfair, viewers = con.execute(f"select count(*), count(*) filter (where {flag}), sum(viewers) from srm_by_test where {where}").fetchone()
    in_block = one(f"select count(*) from srm_by_test where {where} and {flag} and {PERIODS['In the block']}")
    healthy, winners, kept = con.execute(f"""
        select count(*), count(*) filter (where naive_winner), count(*) filter (where corrected_winner)
        from multiple_comparisons join srm_by_test using (test_id) where {where}""").fetchone()
    share = {p: one(f"select avg({flag}::int) from srm_by_test where {where} and {w}") for p, w in PERIODS.items()}
    r = {
        "Tests": tests, "Unfair Tests": unfair, "Unfair Share": unfair / tests, "Viewers": int(viewers),
        "Viewers in Unfair Tests": int(one(f"select sum(viewers) from srm_by_test where {where} and {flag}") or 0),
        "Block Share": in_block / unfair if unfair else None,
        "Unfair Share in Block": share["In the block"], "Unfair Share Before": share["Before"], "Unfair Share After": share["After"],
        "Healthy Tests": healthy or None, "Winners": winners if healthy else None, "Kept Winners": kept if healthy else None,
        "Lost Winners": winners - kept if healthy else None, "Lost Share": (winners - kept) / winners if healthy else None,
        "Winner Share": winners / healthy if healthy else None, "Kept Share": kept / healthy if healthy else None,
        "Lost Share of Tests": (winners - kept) / healthy if healthy else None,
    }
    pick = " and ".join(["true"] + ([f"p.metric_id = {metric[-1]}"] if metric else []) + ([f"outcome = '{outcome}'"] if outcome else [])
                        + ([f"'Test ' || short_name = '{comparison}'"] if comparison else []))
    readings = f"(select r.* from fct_daily_reading r join picks p using (comparison_id) where {pick}{f' and r.day_no = {day}' if day else ''})"
    early = one(f"select count(distinct comparison_id) from {readings} where abs(z) > 1.96")
    final = one(f"select count(*) from {readings} where abs(z) > 1.96 and is_final")
    r |= {
        "Comparisons": one(f"select count(*) from picks p where {pick}"), "Early Wins": early, "Final Wins": final,
        "Gone Wins": early - final, "Gone Share": (early - final) / early if early else None,
        "Z Score": one(f"select avg(z) from {readings}"), "Win Days": one(f"select count(*) from {readings} where abs(z) > 1.96"),
        "Last Score": one(f"select avg(z) from {readings} where is_final"),
    }
    if day:
        daily = one(f"select count(distinct (treatment_id, rep)) filter (where win) / count(distinct (treatment_id, rep)) from paths where day_no <= {day}")
        single = one(f"""select avg(win::int) from (select win from paths where day_no <= {day}
            qualify row_number() over (partition by treatment_id, rep order by day_no desc) = 1)""")
    else:
        daily, single = con.execute("select avg((max_z > 1.96)::int), avg((final_z > 1.96)::int) from aa_peeking").fetchone()
    if arms:
        naive, corrected = con.execute(f"""select sum("False Winners") / sum("Simulated Tests"), sum("False Winners Kept") / sum("Simulated Tests")
            from "x Version Simulation" where {arms[0].replace('arms', '"Versions"')}""").fetchone()
    else:
        naive, corrected = con.execute("select naive_rate, corrected_rate from aa_multiple").fetchone()
    return r | {"False Wins Daily": daily, "False Wins One Look": single, "False Winners": naive, "False Winners Kept": corrected}


contexts = {
    "No filter": {},
    "Period = Before": dict(period="Before"),
    "Period = In the block": dict(period="In the block"),
    "Period = After": dict(period="After"),
    "Year = 2013": dict(year=2013),
    "Year = 2014": dict(year=2014),
    "Versions = 4": dict(versions=4),
    "Versions = 6": dict(versions=6),
    "Version Group = 8+": dict(group="8+"),
    "Period = In the block, Versions = 4": dict(period="In the block", versions=4),
    "Limit = 1 in 100": dict(limit="1 in 100"),
    "Limit = 1 in 100, Period = After": dict(limit="1 in 100", period="After"),
    "Metric = Metric 2": dict(metric="Metric 2"),
    "Outcome = Gone": dict(outcome="Gone"),
    "Metric = Metric 4, Outcome = Kept": dict(metric="Metric 4", outcome="Kept"),
    "Comparison = Test 59, metric 4": dict(comparison="Test 59, metric 4"),
    "Day = 10": dict(day=10),
    "Day = 30": dict(day=30),
}
result = {"tolerance": "counts: exact; shares and z scores: 0.000001", "contexts": {name: expected(**f) for name, f in contexts.items()}}
with open(root / "expected.json", "w", encoding="utf-8", newline="\n") as f:
    json.dump(result, f, indent=2)
    f.write("\n")
print(len(contexts), "contexts,", sum(len(v) for v in result["contexts"].values()), "expected numbers")
