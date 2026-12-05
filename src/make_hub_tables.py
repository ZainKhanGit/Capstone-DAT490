"""LaTeX tables for the employment-hub robustness check."""
import pandas as pd
from config import ROOT
T, R = ROOT / "outputs" / "tables", ROOT / "report" / "tables"
f = lambda v: ("+" if v > 0.005 else ("$-$" if v < -0.005 else "")) + f"{abs(v):.2f}" if abs(v) >= 0.005 else "0.00"
ci = lambda a, b: f"[{f(a)}, {f(b)}]"
ch = pd.read_csv(T / "m_event_summary.csv"); ch7 = pd.read_csv(T / "m_event_summary_excluding_atlanta.csv")
hb = pd.read_csv(T / "hub_event_summary.csv"); hb7 = pd.read_csv(T / "hub_event_summary_excluding_atlanta.csv")
ds = pd.read_csv(T / "hub_distance_summary.csv").set_index("metro_short")
order = [("All eight, pooled", "All eight (within-metro)", ch, hb), ("Pooled, excluding Atlanta", None, ch7, hb7)] + \
        [(m, m, ch, hb) for m in ["Atlanta", "Austin", "Charlotte", "Dallas", "Las Vegas", "Nashville", "Phoenix", "Tampa"]]
rows = []
for lab, key, a, b in order:
    ra = a.iloc[0] if key is None else a[a.scope == key].iloc[0]
    rb = b[b.scope.str.startswith("All 7")].iloc[0] if key is None else b[b.scope == key].iloc[0]
    hubs = f"{int(ds.loc[key,'hubs'])}" if key in ds.index else ""
    rows.append(f"{lab} & {hubs} & {f(ra['2025'])} & {f(rb['2025'])} {ci(rb['2025 lo'], rb['2025 hi'])} & "
                f"{f(ra['2025 minus 2022'])} & {f(rb['2025 minus 2022'])} {ci(rb['diff lo'], rb['diff hi'])} \\\\")
tex = r"""\footnotesize\setlength{\tabcolsep}{3pt}
\begin{tabular}{lcrlrl}
\toprule
 & & \multicolumn{2}{c}{2025 coefficient} & \multicolumn{2}{c}{Change, 2022--25} \\
\cmidrule(lr){3-4}\cmidrule(lr){5-6}
Scope & Centers & City hall & Nearest hub [95\% interval] & City hall & Nearest hub [95\% interval] \\
\midrule
""" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n"
(R / "t_hub.tex").write_text(tex)
h = pd.read_csv(ROOT / "data/reference/employment_hubs.csv")
lines = [f"{m} & {', '.join(g['hub'])} \\\\" for m, g in h.groupby("metro")]
(R / "t_hub_list.tex").write_text(r"""\small\setlength{\tabcolsep}{4pt}
\begin{tabular}{@{}lP{.78\linewidth}@{}}
\toprule
Metro & Employment hubs added to the city hall(s) \\
\midrule
""" + "\n".join(lines).replace("&", "\\&", 0) + "\n\\bottomrule\n\\end{tabular}\n")
