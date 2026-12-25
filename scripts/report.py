"""Exports results from the dbt database, draws the chart and fills README.md from README.template.md."""
import csv, json, os
import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

con = duckdb.connect(os.environ.get("AUDIT_DB", "audit.duckdb"), read_only=True)


def row(sql):
    cur = con.execute(sql)
    return dict(zip([c[0] for c in cur.description], cur.fetchone()))


def one(sql):
    return con.execute(sql).fetchone()[0]


periods = {r[0][2:]: r for r in con.execute("select * from srm_vs_announcement").fetchall()}
r = {
    "tests_total": one("select count(*) from dim_test"),
    "arms_total": one("select count(*) from fct_arm"),
    "viewers_total": int(one("select sum(viewers) from fct_arm")),
    "srm": row("select count(*) as tests_checked, sum(failed::int)::int as failed, avg(failed::int) as fail_rate, "
               "sum(failed_at_01::int)::int as failed_at_01 from srm_by_test"),
    "window_found": row("select first_day::varchar as first_day, last_day::varchar as last_day, "
                        "date_diff('day', first_day, last_day) + 1 as days, tests_inside::int as tests_inside, "
                        "fail_rate_inside, fail_rate_outside, score from srm_window_scan order by score desc limit 1"),
    "window_simple_score": row("select first_day::varchar as first_day, last_day::varchar as last_day from srm_window_scan_simple_score"),
    "window_shuffled_score": one("select score from shuffled_window_scan"),
    "window_announced": row("select first_day::varchar as first_day, last_day::varchar as last_day, tests_announced from announced_window"),
    "tests_in_announced_window": one("select count(*) from dim_test, announced_window where start_date between first_day and last_day"),
    "periods": {k: {"tests": v[1], "failed": int(v[2]), "fail_rate": v[3]} for k, v in periods.items()},
    "peeking": {
        **row("select count(*) as comparisons, sum(significant_on_some_day::int)::int as ever, sum(significant_at_end::int)::int as at_end, "
              "sum((significant_on_some_day and not significant_at_end)::int)::int as vanished from peeking_by_comparison"),
        **row("select avg((final_z > 1.96)::int) as false_rate_one_look, avg((max_z > 1.96)::int) as false_rate_daily, "
              "quantile_cont(max_z, 0.95) as safe_z from aa_peeking"),
        "looks_median": one("select median(looks) from peeking_by_comparison"),
    },
    "multiple": {
        **row("select count(*) as tests, sum(naive_winner::int)::int as naive, sum(corrected_winner::int)::int as corrected from multiple_comparisons"),
        **row("select naive_rate as false_rate_naive, corrected_rate as false_rate_corrected from aa_multiple"),
    },
    "controls": {s: {"fail_rate": f, "simulated_tests": n} for s, n, f in
                 con.execute("select scenario, simulated_tests, fail_rate from aa_srm").fetchall()},
}
r["share_of_fails_in_window"] = r["periods"]["announced window"]["failed"] / r["srm"]["failed"]
r["multiple"]["lost_share"] = 1 - r["multiple"]["corrected"] / r["multiple"]["naive"]
r["peeking"]["vanished_share"] = r["peeking"]["vanished"] / r["peeking"]["ever"]
os.makedirs("results", exist_ok=True)
json.dump(r, open("results/summary.json", "w"), indent=2)

weeks = con.execute("select start_week, tests, failed::int, fail_rate from srm_by_week order by 1").fetchall()
with open("results/srm_by_week.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["start_week", "tests", "failed", "fail_rate"])
    w.writerows([(a, b, c, round(d, 4)) for a, b, c, d in weeks])

# Chart: weekly share of tests that fail the fair-split check
INK, SOFT, GRID, BASE, BLUE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 12, "text.color": INK})
fig, ax = plt.subplots(figsize=(10, 4.9), dpi=160)
d0, d1 = (mdates.datestr2num(r["window_found"][k]) for k in ("first_day", "last_day"))
x = [mdates.date2num(a) for a, *_ in weeks]
y = [100 * d for *_, d in weeks]
ax.axvspan(d0, d1, color="#efefef", lw=0, zorder=0)
ax.fill_between(x, y, color=BLUE, alpha=0.10, lw=0)
ax.plot(x, y, color=BLUE, lw=2, solid_joinstyle="round", solid_capstyle="round")
ax.set_ylim(0, 100); ax.set_xlim(x[0], x[-1])
ax.set_yticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
ax.tick_params(colors=SOFT, length=0)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color(BASE)
fmt = lambda d: mdates.num2date(d).strftime("%-d %b %Y")
ax.text(d1 + 12, 97, "Window the query found", weight="bold", va="top")
ax.text(d1 + 12, 91, f"{fmt(d0)} to {fmt(d1)}\nThe archive's owners announced the same dates", color=SOFT, va="top", linespacing=1.5)
fig.text(0.045, 0.955, "Broken A/B tests sit in one 200-day block" if r["window_found"]["days"] == 200 else "Weekly fail rate",
         size=17, weight="bold", va="top")
fig.text(0.045, 0.885, "Share of tests started each week whose versions did not get equal viewers (chance alone: 0.1%)", color=SOFT, va="top")
fig.text(0.045, 0.02, "Source: Upworthy Research Archive (CC BY 4.0). Own calculation.", color=SOFT, size=10)
fig.subplots_adjust(left=0.075, right=0.965, top=0.80, bottom=0.12)
fig.savefig("results/broken_tests_by_week.png")

if not os.environ.get("SKIP_README"):
    p = lambda v, d=0: f"{100 * v:.{d}f}%"
    values = {
        "failed": f"{r['srm']['failed']:,}", "checked": f"{r['srm']['tests_checked']:,}", "fail_rate": p(r["srm"]["fail_rate"]),
        "share_in_window": p(r["share_of_fails_in_window"]), "days": r["window_found"]["days"],
        "first_day": fmt(d0), "last_day": fmt(d1), "in_rate": p(r["window_found"]["fail_rate_inside"]),
        "out_rate": p(r["window_found"]["fail_rate_outside"], 1), "tests_total": f"{r['tests_total']:,}",
        "window_tests": f"{r['tests_in_announced_window']:,}", "announced_tests": f"{r['window_announced']['tests_announced']:,}",
        "before_rate": p(r["periods"]["before"]["fail_rate"], 1), "after_rate": p(r["periods"]["after"]["fail_rate"], 1),
        "peek_one": p(r["peeking"]["false_rate_one_look"]), "peek_daily": p(r["peeking"]["false_rate_daily"]),
        "ever": r["peeking"]["ever"], "vanished": r["peeking"]["vanished"], "vanished_share": p(r["peeking"]["vanished_share"]),
        "comparisons": r["peeking"]["comparisons"], "safe_z": f"{r['peeking']['safe_z']:.1f}",
        "naive": f"{r['multiple']['naive']:,}", "corrected": f"{r['multiple']['corrected']:,}", "lost_share": p(r["multiple"]["lost_share"]),
        "mc_tests": f"{r['multiple']['tests']:,}", "mc_naive": p(r["multiple"]["false_rate_naive"]), "mc_corrected": p(r["multiple"]["false_rate_corrected"], 1),
        "fair_rate": p(r["controls"]["fair split"]["fail_rate"], 2), "fair_n": f"{r['controls']['fair split']['simulated_tests']:,}",
        "broken_rate": p(r["controls"]["one arm loses 10%"]["fail_rate"]), "score": f"{r['window_found']['score']:,.0f}",
        "alt_first_day": fmt(mdates.datestr2num(r["window_simple_score"]["first_day"])),
        "shuffled_score": f"{r['window_shuffled_score']:.0f}",
    }
    text = open("README.template.md").read()
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", str(v))
    assert "{{" not in text, "unfilled number in README"
    open("README.md", "w").write(text)
print("results written")
