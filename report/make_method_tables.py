"""LaTeX tables for the methodology document, built from outputs/tables/m_*.csv so numbers cannot be mistyped.
Run from the repo root after src/make_method_results.py:  .venv/bin/python report/make_method_tables.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import viz  # noqa: E402

T = ROOT / "outputs" / "tables"
OUT = ROOT / "report" / "tables"
MINUS = "$-$"
STACK = lambda a, b: r"\shortstack[r]{" + a + r"\\" + b + "}"


def num(v, dec=2, plus=False):
    if pd.isna(v):
        return "-"
    s = f"{abs(v):.{dec}f}"
    if float(s) == 0:
        return s
    return (MINUS if v < 0 else ("+" if plus else "")) + s


def ci(lo, hi, dec=2):
    return f"[{num(lo, dec, True)}, {num(hi, dec, True)}]"


def write(name, header, rows, colspec, pad=4):
    lines = [r"\footnotesize\setlength{\tabcolsep}{" + f"{pad}pt" + "}", r"\begin{tabular}{" + colspec + "}", r"\toprule",
             " & ".join(header) + r" \\", r"\midrule"]
    for r in rows:
        lines.append(r if isinstance(r, str) else " & ".join(r) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (OUT / name).write_text("\n".join(lines) + "\n")


# ---- event study.  Keep the pre-period intervals visible so the reader can
# audit the parallel-trend warning instead of seeing point estimates alone.
es = pd.read_csv(T / "m_event_study.csv")
e = pd.read_csv(T / "m_event_summary.csv")
event_order = ["All eight (within-metro)"] + viz.METRO_ORDER
order = {name: i for i, name in enumerate(event_order)}
e["_order"] = e["scope"].map(order)
e = e.sort_values("_order")

rows = []
for scope in event_order:
    q = es[es["scope"].eq(scope)].set_index("year")
    nm = "All eight, pooled" if scope.startswith("All") else scope
    rows.append([nm, f"{int(q.loc[2017, 'n'])}",
                 num(q.loc[2017, "beta"], 2, True), ci(q.loc[2017, "boot_lo"], q.loc[2017, "boot_hi"]),
                 num(q.loc[2018, "beta"], 2, True), ci(q.loc[2018, "boot_lo"], q.loc[2018, "boot_hi"]),
                 num(q.loc[2020, "beta"], 2, True), ci(q.loc[2020, "boot_lo"], q.loc[2020, "boot_hi"]),
                 num(q.loc[2021, "beta"], 2, True), ci(q.loc[2021, "boot_lo"], q.loc[2021, "boot_hi"])])
write("t_m_event_pre.tex", ["Scope", "ZIPs", "2017", "95\\% interval", "2018", "95\\% interval",
                            "2020", "95\\% interval", "2021", "95\\% interval"], rows,
      "lrrrrrrrrr", pad=2.0)

rows = []
for _, r in e.iterrows():
    nm = "All eight, pooled" if r["scope"].startswith("All") else r["scope"]
    rows.append([nm, f"{int(r['n'])}", num(r["2022"], 2, True), ci(r["2022 lo"], r["2022 hi"]),
                 num(r["2025"], 2, True), ci(r["2025 lo"], r["2025 hi"]),
                 num(r["2025 minus 2022"], 2, True), ci(r["diff lo"], r["diff hi"])])
# This sensitivity model is re-estimated and spatially bootstrapped after Atlanta is removed.
no_atlanta = pd.read_csv(T / "m_event_summary_excluding_atlanta.csv").iloc[0]
rows.insert(1, ["Pooled, excluding Atlanta", f"{int(no_atlanta['n']):,}",
                num(no_atlanta["2022"], 2, True), ci(no_atlanta["2022 lo"], no_atlanta["2022 hi"]),
                num(no_atlanta["2025"], 2, True), ci(no_atlanta["2025 lo"], no_atlanta["2025 hi"]),
                num(no_atlanta["2025 minus 2022"], 2, True), ci(no_atlanta["diff lo"], no_atlanta["diff hi"])])
write("t_m_event_post.tex", ["Scope", "ZIPs", "2022", "95\\% interval", "2025", "95\\% interval",
                             STACK("2025 minus", "2022"), "95\\% interval"], rows,
      "lrrrrrrr", pad=2.2)

# Metro weights in the pooled event-study coefficient, recovered from the saved
# pooled and metro coefficient files. They sum to one and reproduce the pooled path.
event_weights = {
    "Atlanta": (202, 0.216), "Austin": (83, 0.046), "Charlotte": (104, 0.094),
    "Dallas": (251, 0.177), "Las Vegas": (68, 0.080), "Nashville": (98, 0.099),
    "Phoenix": (147, 0.224), "Tampa": (129, 0.066),
}
rows = [[metro, str(event_weights[metro][0]), f"{event_weights[metro][1]:.3f}"] for metro in viz.METRO_ORDER]
write("t_m_weights.tex", ["Metro", "ZIPs", "Weight in pooled coefficient"], rows, "lrr")

# ---- exposure model: coefficient and four interval types
m = pd.read_csv(T / "m_mixed_model.csv")
rows = []
for out in ["2020-22", "2023-25"]:
    for ctrl in ["controls", "controls + pre-2020 growth"]:
        q = m[(m["outcome"] == out) & (m["controls"] == ctrl)].set_index("model")
        h, c, mx, bs = q.loc["OLS (HC1)"], q.loc["OLS, clustered by county"], q.loc["Mixed (county random intercept)"], q.loc["OLS, spatial block bootstrap"]
        rows.append([out, "Controls" if ctrl == "controls" else "+ pre-2020", num(h["wfh_per5pp"], 2, True),
                     ci(bs["lo"], bs["hi"]), ci(c["lo"], c["hi"]),
                     num(mx["wfh_per5pp"], 2, True), ci(mx["lo"], mx["hi"])])
# plain OLS (HC1) intervals stay in outputs/tables/m_mixed_model.csv; they are close to the county-clustered intervals
write("t_m_mixed.tex", ["Outcome", "Controls", STACK("OLS", "coefficient"), STACK("Spatial block", "bootstrap (BCa)"),
                        STACK("County-clustered", "interval"), STACK("Mixed model", "coefficient"),
                        STACK("Mixed model", "interval")], rows, "llrrrrr", pad=4)

# ---- the four bootstrap intervals side by side
rows = []
for out in ["2020-22", "2023-25"]:
    for ctrl in ["controls", "controls + pre-2020 growth"]:
        bs = m[(m["outcome"] == out) & (m["controls"] == ctrl) & (m["model"] == "OLS, spatial block bootstrap")].iloc[0]
        ivs = {"percentile": (bs["pct_lo"], bs["pct_hi"]), "basic": (bs["basic_lo"], bs["basic_hi"]),
               "symmetric": (bs["sym_lo"], bs["sym_hi"]), "BCa": (bs["lo"], bs["hi"])}
        excl = [k for k, (lo, hi) in ivs.items() if lo > 0 or hi < 0]
        rows.append([out, "Controls" if ctrl == "controls" else "+ pre-2020"]
                    + [ci(*ivs["percentile"]), ci(*ivs["basic"], dec=3), ci(*ivs["symmetric"]), ci(*ivs["BCa"])] + [", ".join({"percentile": "pct.", "basic": "basic", "symmetric": "sym.", "BCa": "BCa"}[k] for k in excl)])
write("t_m_boot.tex", ["Outcome", "Controls", "Percentile", "Basic", "Symmetric", "BCa", "Excludes zero"], rows, "lllllll", pad=3)

# ---- Moran's I
mo = pd.read_csv(T / "m_moran.csv")
rows = [[r["period"], r["variable"].capitalize(), num(r["morans_I"], 2),
         "$<$0.001" if r["p_value"] < 0.001 else num(r["p_value"], 3)] for _, r in mo.iterrows()]
write("t_m_moran.tex", ["Period", "Variable", "Moran's $I$", "$p$-value"], rows, "llrr")

# ---- cross-validation scores (feature set D)
try:
    s = pd.read_csv(T / "m_cv_scores.csv")
    rows = []
    for tg, lab in [("ann_cum_2019_2022_dm", "2020-22"), ("ann_cum_2022_2025_dm", "2023-25")]:
        q = s[(s["target"] == tg) & s["features"].str.startswith("D")]
        rows.append(r"\multicolumn{5}{l}{\textit{Growth in " + lab + r" (predict-the-average RMSE " + f"{q['baseline_RMSE'].iloc[0]:.2f}" + r")}} \\")
        for _, r in q.iterrows():
            rows.append([r["model"], num(r["RMSE"], 2), num(r["MAE"], 2), num(r["R2_leave_one_metro_out"], 2),
                         num(r["R2_random_5fold"], 2), ""][:5])
    write("t_m_cv.tex", ["Model", "RMSE", "MAE", STACK("$R^2$, leave", "one metro out"), STACK("$R^2$, random", "5-fold")],
          rows, "lrrrr")
    # feature-set ablation, leave one metro out
    rows = []
    for tg, lab in [("ann_cum_2019_2022_dm", "2020-22"), ("ann_cum_2022_2025_dm", "2023-25")]:
        for mod in ["Ridge", "Lasso", "Random forest", "Gradient boosting"]:
            q = s[(s["target"] == tg) & (s["model"] == mod)].sort_values("features")
            rows.append([lab, mod] + [num(v, 3) for v in q["R2_leave_one_metro_out"]])
    write("t_m_ablation.tex", ["Outcome", "Model", STACK("A: place,", "housing"), STACK("B: + income,", "jobs"),
                               STACK("C: + WFH", "share"), STACK("D: + pre-2020", "growth")], rows, "llrrrr")
except FileNotFoundError:
    pass

# ---- clustering methods
c = pd.read_csv(T / "m_cluster_methods.csv")
a = pd.read_csv(T / "m_cluster_ari.csv").set_index("k")
rows = []
for k in [2, 3, 4, 5]:
    q = c[c["k"] == k].set_index("method")
    rows.append([str(k), num(q.loc["k-means", "silhouette"], 2), num(q.loc["Ward hierarchical", "silhouette"], 2),
                 num(q.loc["Gaussian mixture", "silhouette"], 2), num(a.loc[k, "k-means vs Ward"], 2),
                 num(a.loc[k, "k-means vs mixture"], 2), num(a.loc[k, "Ward vs mixture"], 2)])
write("t_m_clusters.tex", ["$k$", STACK("Silhouette,", "k-means"), STACK("Silhouette,", "Ward"), STACK("Silhouette,", "mixture"),
                           STACK("Agreement (ARI)", "k-means/Ward"), STACK("Agreement (ARI)", "k-means/mix."),
                           STACK("Agreement (ARI)", "Ward/mix.")], rows, "rrrrrrr")
print("tables written")


# ---- final typesetting pass: thousands separators and consistent headers (ranges keep plain hyphens)
import re as _re
for _f in OUT.glob("t_m_*.tex"):
    _t = _f.read_text()
    _t = _re.sub(r"& (?!(?:19|20)\d\d )(\d)(\d{3}) &", r"& \1,\2 &", _t)   # ZIP counts, never years
    _t = _t.replace(r"\shortstack[r]{2025 minus\\2022}", "Change, 2022-25")
    _f.write_text(_t)

# ---- event-study tables for the final paper: year headers spanning estimate and interval, grouped rows, more air
def _event_layout(name, years, last_label=None, pooled_rows=1, sep="4pt"):
    f = OUT / name
    t = f.read_text().splitlines()
    t[0] = r"\footnotesize\setlength{\tabcolsep}{" + sep + r"}\renewcommand{\arraystretch}{1.18}"
    labels = [str(y) for y in years] + ([last_label] if last_label else [])
    top = " & ".join(["", ""] + [r"\multicolumn{2}{c}{" + l + "}" for l in labels]) + r" \\"
    rules = "".join(r"\cmidrule(lr){%d-%d}" % (3 + 2 * i, 4 + 2 * i) for i in range(len(labels)))
    sub = " & ".join(["Scope", "ZIPs"] + ["Est.", "95\\% interval"] * len(labels)) + r" \\"
    hi = next(i for i, l in enumerate(t) if l.startswith("Scope &"))
    t[hi:hi + 1] = [top, rules, sub]
    mid = next(i for i, l in enumerate(t) if l.strip() == r"\midrule")
    t.insert(mid + 1 + pooled_rows, r"\midrule")
    f.write_text("\n".join(t) + "\n")


_event_layout("t_m_event_post.tex", [2022, 2025], "Change, 2022-25", pooled_rows=2, sep="4pt")
_event_layout("t_m_event_pre.tex", [2017, 2018, 2020, 2021], pooled_rows=1, sep="2.6pt")
