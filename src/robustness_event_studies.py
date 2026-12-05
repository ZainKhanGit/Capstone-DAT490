"""Two event-study robustness checks reported in Section 6.5 of the final paper, rerun with the same model and spatial
block bootstrap as methods.event_study:

1. flag-free sample: drop every balanced ZIP code that carries any data-quality flag (zip_flags.csv);
2. rent comparison: ZIP codes with both a home value and a rent (ZORI) every December 2017-2025, with log price,
   log rent, and log(price / rent) as outcomes.

    python src/robustness_event_studies.py
"""
import warnings

import numpy as np
import pandas as pd

import methods as M
from config import CLEAN, ROOT

warnings.filterwarnings("ignore")
T = ROOT / "outputs" / "tables"
FLAG_COLS = ["zhvi_incomplete", "zhvi_late_entry", "metro_col_only", "acs_baseline_missing", "wfh_unreliable"]


def with_values(L):
    """Run methods.event_study on a custom ZIP x year matrix of 100 * log values."""
    original = M.annual_log_values
    M.annual_log_values = lambda gd: L
    try:
        return M.event_study(GD.copy(), B=1000)
    finally:
        M.annual_log_values = original


GD, _ = M.load()
price = M.annual_log_values(GD)

# 1. flag-free sample
fl = pd.read_csv(CLEAN / "zip_flags.csv", dtype={"zip": str}).set_index("zip")
flagged = fl.loc[fl.index.intersection(price.index), FLAG_COLS].any(axis=1)
keep = flagged.index[~flagged]
print(f"flag-free: {len(keep)} of {len(price)} ZIPs kept; dropped {int(flagged.sum())} "
      f"({int(fl.loc[flagged.index[flagged], 'wfh_unreliable'].sum())} with an unreliable WFH estimate)")
tab_ff, sum_ff = with_values(price.loc[keep])
sum_ff.to_csv(T / "robust_flagfree_event_summary.csv", index=False)
tab_ff.to_csv(T / "robust_flagfree_event_study.csv", index=False)

# 2. rent comparison on ZIPs with price and rent at every December endpoint
z = pd.read_parquet(CLEAN / "zori_analysis_panel.parquet", columns=["zip", "date", "log_zori"])
z = z[(z["date"].dt.month == 12) & (z["date"].dt.year.isin(M.YEARS))]
rent = (z.assign(year=z["date"].dt.year).pivot(index="zip", columns="year", values="log_zori") * 100).dropna(how="any")
both = price.index.intersection(rent.index)
far = (GD.set_index("zip").loc[both, "dist_nearest_mi"] >= 30).sum()
print(f"rent sample: {len(both)} ZIPs with price and rent every December; {far} at least 30 miles from the center "
      f"(full price sample: {(GD.set_index('zip').loc[price.index, 'dist_nearest_mi'] >= 30).sum()})")
out = []
for name, L in [("price", price.loc[both]), ("rent", rent.loc[both]), ("price minus rent", price.loc[both] - rent.loc[both])]:
    tab, _ = with_values(L)
    out.append(tab.assign(outcome=name))
rr = pd.concat(out)
rr.to_csv(T / "robust_rent_event_study.csv", index=False)
pooled = rr[rr["scope"].str.startswith("All")]
print(pooled[pooled["year"].isin([2020, 2022, 2025])][["outcome", "year", "beta", "boot_lo", "boot_hi"]].round(2).to_string())

# 2022-to-2025 change for each rent-sample outcome (bootstrap draws are not stored, so rerun the summary)
summ = []
for name, L in [("price", price.loc[both]), ("rent", rent.loc[both]), ("price minus rent", price.loc[both] - rent.loc[both])]:
    _, s = with_values(L)
    s = s[s["scope"].str.startswith("All")].assign(outcome=name)
    summ.append(s)
pd.concat(summ).to_csv(T / "robust_rent_event_summary.csv", index=False)
cols = ["outcome", "2022", "2025", "2025 minus 2022", "diff lo", "diff hi"]
print(pd.concat(summ)[cols].round(2).to_string())
cols = ["scope", "n", "2025", "2025 lo", "2025 hi"]
print(sum_ff[cols].round(2).to_string())
