"""Writes the critical values the SQL compares against (DuckDB has no chi-square or normal quantile function)."""
import csv
from statistics import NormalDist
from scipy.stats import chi2

with open("seeds/chi2_critical.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["df", "crit_01", "crit_001"])
    for df in range(1, 31):
        w.writerow([df, round(chi2.ppf(0.99, df), 4), round(chi2.ppf(0.999, df), 4)])
with open("seeds/z_critical.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["comparisons", "z_two_sided_05"])
    for m in range(1, 201):  # Bonferroni: 0.05 shared across m comparisons
        w.writerow([m, round(NormalDist().inv_cdf(1 - 0.05 / m / 2), 4)])
