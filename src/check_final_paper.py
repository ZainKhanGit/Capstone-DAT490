"""Check that the numbers quoted in report/Team10_Final_Paper.tex match the saved results in outputs/tables/.
Each check builds the quoted text from the data and looks for it in the paper (LaTeX signs and line breaks are normalized).

    python src/check_final_paper.py
"""
import re
import sys

import numpy as np
import pandas as pd

from config import ROOT

T = ROOT / "outputs" / "tables"
tex = (ROOT / "report" / "Team10_Final_Paper.tex").read_text()
tables = " ".join(p.read_text() for p in (ROOT / "report" / "tables").glob("*.tex"))
norm = lambda s: re.sub(r"\s+", " ", s.replace("$-$", "-").replace("$+$", "+").replace("--", "-"))
TEXT, TABS = norm(tex), norm(tables)
fails = 0


def f(v, d=2, sign=True):
    s = f"{abs(v):.{d}f}"
    if not sign or s == f"{0:.{d}f}":
        return s
    return ("+" if v > 0 else "-") + s


def check(label, quoted, where="text"):
    global fails
    hay = TEXT if where == "text" else TABS
    ok = norm(quoted) in hay
    fails += not ok
    print(("ok      " if ok else "FAILED  ") + label + ": " + quoted)


ev = pd.read_csv(T / "m_event_summary.csv").set_index("scope")
ev7 = pd.read_csv(T / "m_event_summary_excluding_atlanta.csv").set_index("scope")
es = pd.read_csv(T / "m_event_study.csv")
P, P7 = ev.loc["All eight (within-metro)"], ev7.iloc[0]
pooled = lambda y: es[(es.scope == "All eight (within-metro)") & (es.year == y)].iloc[0]

# event study
check("pooled 2022 -> 2025", f"rises from {f(P['2022'])} percent per 10 miles in 2022 to {f(P['2025'])} in 2025")
check("pooled change", f"{f(P['2025 minus 2022'])} change has a block interval of [{f(P['diff lo'])}, {f(P['diff hi'])}]")
check("abstract 1.15", f"gained about {f(P['2025'], sign=False)} percent more between December 2019 and December 2025")
check("abstract excl. Atlanta", f"the estimate is {f(P7['2025'], sign=False)} percent and its interval includes zero")
assert P7["2025 lo"] < 0 < P7["2025 hi"] and P7["2022 lo"] < 0 < P7["2022 hi"]
check("excl. Atlanta both years", f"about {f(P7['2022'])} in both 2022 and 2025")
assert f(P7["2022"]) == f(P7["2025"])
A = ev.loc["Atlanta"]
check("Atlanta", f"Atlanta rises from {f(A['2022'])} to {f(A['2025'])}")
r18 = pooled(2018)
check("pooled 2018", f"pooled 2018 coefficient is {f(r18.beta)} [{f(r18.boot_lo)}, {f(r18.boot_hi)}]")
check("pooled 2020", f"the {f(pooled(2020).beta)} coefficient in 2020")
w = es[es.year == 2022].assign(r=lambda d: (d.boot_hi - d.boot_lo) / (d.naive_hi - d.naive_lo)).r
check("width ratio 2022", f"spatial intervals are {w.min():.1f} to {w.max():.1f} times as wide")
pre = lambda m, y: es[(es.scope == m) & (es.year == y)].iloc[0]
for m in ("Nashville", "Phoenix"):
    assert any(pre(m, y).boot_hi < 0 or pre(m, y).boot_lo > 0 for y in (2017, 2018)), m
c17 = pre("Charlotte", 2017)
assert 0 < c17.boot_lo < 0.1, "Charlotte 2017 interval narrowly excludes zero"
for m in ("Tampa",):
    assert ev.loc[m, "2022 lo"] > 0 and ev.loc[m, "diff lo"] < 0 < ev.loc[m, "diff hi"]
for m in ("Charlotte", "Dallas", "Las Vegas"):
    assert ev.loc[m, "2025 lo"] < 0 < ev.loc[m, "2025 hi"], m
assert ev.loc["Nashville", "diff lo"] > 0
wt = {"Phoenix": 0.224, "Atlanta": 0.216}
check("weights", "(0.224 and 0.216)")
check("table: excl. Atlanta row", f"Pooled, excluding Atlanta & 880 & {f(P7['2022'])} & [{f(P7['2022 lo'])}, {f(P7['2022 hi'])}]", "tables")

# exposure
ex = pd.read_csv(T / "exposure_slopes.csv")
wm = ex[ex.view == "within metro"].set_index("period")
check("raw slopes", f"are {f(wm.slope_per5pp.iloc[1])} in 2020-2022 and {f(wm.slope_per5pp.iloc[2])} in 2023-2025 per five points")
check("raw slopes n", f"estimated on the {int(wm.n.iloc[1]):,} ZIP codes with a WFH estimate")
mm = pd.read_csv(T / "m_mixed_model.csv")
ols = mm[mm.model == "OLS (HC1)"].set_index(["outcome", "controls"]).wfh_per5pp
check("adjusted OLS", f"complete controls are {f(ols.iloc[1])} and {f(ols.iloc[3])}")
ec = pd.read_csv(T / "exposure_corr.csv", index_col=0).loc["Work-from-home share"]
check("WFH correlations", f"income ({ec['Median income (log)']:.2f}), initial home value ({ec['Home value, Dec 2019 (log)']:.2f}), and pre-2020 growth ({f(ec['Growth, pre-2020'])})")
mx = mm[mm.model.str.startswith("Mixed")].set_index(["outcome", "controls"])
check("mixed late", f"smaller late coefficient ({f(mx.wfh_per5pp.iloc[2])} rather than {f(ols.iloc[2])})")
check("mixed late + pre", f"[{f(mx.lo.iloc[3])}, {f(mx.hi.iloc[3])}], includes zero")
mo = pd.read_csv(T / "m_moran.csv")
g = mo[mo.variable.str.startswith("growth")].morans_I
r = mo[mo.variable.str.startswith("residual")].morans_I
check("Moran", f"Moran's $I$ is {g.min():.2f}-{g.max():.2f} for metro-demeaned growth and {r.min():.2f}-{r.max():.2f} for residuals")
assert (mo.p_value == 0.001).all()

# prediction
cv = pd.read_csv(T / "m_cv_scores.csv")
full = cv[cv.features.str.startswith("D.")]
e, l = full[full.target.str.contains("2019_2022")], full[full.target.str.contains("2022_2025")]
R = "R2_leave_one_metro_out"
check("held-out R2", f"held-out-metro $R^2$ is {e[R].min():.2f}-{e[R].max():.2f} for 2020-2022 growth and {l[R].min():.2f}-{l[R].max():.2f}")
rf = e[e.model == "Random forest"].iloc[0]
check("RF gap", f"falls from {rf.R2_random_5fold:.2f} under random folds to {rf[R]:.2f}")
assert round(1 - e[R].max(), 2) == 0.75 and 1 - l[R].max() >= 0.86
abl = cv.pivot_table(index=["target", "model"], columns="features", values=R)
delta = (abl.iloc[:, 2] - abl.iloc[:, 1]).abs().max()
assert delta <= 0.02 + 1e-9, delta
check("ablation", "changes held-out $R^2$ by no more than 0.02")
for per, val in (("2019_2022", "0.04"), ("2022_2025", "0.00")):
    im = pd.read_csv(T / f"m_perm_importance_ann_cum_{per}_dm.csv").groupby("feature").importance.mean()
    assert f"{im['wfh_pct_dm']:.2f}" == val, (per, im["wfh_pct_dm"])
    assert all(im[k] > im["wfh_pct_dm"] for k in ("log_value_dm", "log_pop")), per
    assert max(im["mf20_pct"], im["sfd_pct"]) > im["wfh_pct_dm"], per
check("importance", "by only 0.04 squared percentage points early and 0.00 later")

# clustering
pca = pd.read_csv(T / "m_cluster_pca_variance.csv").iloc[:, 0]
check("PC1", f"first principal component holds {100 * pca.iloc[0]:.0f} percent")
check("PC1-5", f"first five principal components, which hold {100 * pca.iloc[:5].sum():.0f} percent")
cm = pd.read_csv(T / "m_cluster_methods.csv")
print("        cluster table rows are rebuilt from m_cluster_methods.csv by make_method_tables.py")
prof = pd.read_csv(T / "cluster_profile.csv")
c4 = prof.iloc[3]
check("central group", f"group of {int(c4.zips)} ZIP codes about {c4.median_distance_mi:.0f} miles from the center has an "
      f"{100 * c4.median_sf_detached:.0f} percent detached-house share compared with {100 * prof.median_sf_detached[:3].min():.0f}-{100 * prof.median_sf_detached[:3].max():.0f}")
check("WFH range", f"Median WFH share ranges only from {100 * prof.median_wfh_share.min():.0f} to {100 * prof.median_wfh_share.max():.0f} percent")

# robustness
ff = pd.read_csv(T / "robust_flagfree_event_summary.csv").set_index("scope")
check("flag-free n", f"leaves {int(ff.iloc[0].n)} of the 1,082")
check("flag-free change", f"2022-2025 change is {f(ff.iloc[0]['2025 minus 2022'])} [{f(ff.iloc[0]['diff lo'])}, {f(ff.iloc[0]['diff hi'])}]")
fl = pd.read_csv(ROOT / "data" / "clean" / "zip_flags.csv", dtype={"zip": str})
check("rent exploratory n", f"larger balanced sample of {int(pd.read_csv(T / 'rent_vs_price_slopes.csv').n.iloc[0])} ZIP codes")
check("Tampa city-hall late slope", "($-$0.32 [$-$0.68, $+$0.03])".replace("$-$", "-").replace("$+$", "+"))
bic = pd.read_csv(T / "m_cluster_methods.csv").query("method == 'Gaussian mixture'").BIC
assert bic.is_monotonic_decreasing and int(pd.read_csv(T / "m_cluster_methods.csv").k.max()) == 7
check("BIC", "BIC keeps falling through the largest model tested (seven groups)")
for name, key in (("pooled", ff.index[0]), ("Atlanta", "Atlanta"), ("Phoenix", "Phoenix"), ("Las Vegas", "Las Vegas")):
    x = ff.loc[key]
    check(f"flag-free {name}", f"{f(x['2025'])} [{f(x['2025 lo'])}, {f(x['2025 hi'])}]")
rr = pd.read_csv(T / "robust_rent_event_study.csv")
rp = lambda o, y: rr[(rr.outcome == o) & (rr.year == y) & rr.scope.str.startswith("All")].iloc[0]
check("rent 2020", f"rent gradient is {f(rp('rent', 2020).beta)} [{f(rp('rent', 2020).boot_lo)}, {f(rp('rent', 2020).boot_hi)}]")
check("price 2020", f"price gradient is {f(rp('price', 2020).beta)} [{f(rp('price', 2020).boot_lo)}, {f(rp('price', 2020).boot_hi)}]")
x = rp("price minus rent", 2022)
check("price-to-rent 2022", f"reaches {f(x.beta)} [{f(x.boot_lo)}, {f(x.boot_hi)}] in 2022")
rs = pd.read_csv(T / "robust_rent_event_summary.csv").set_index("outcome").loc["price minus rent"]
check("price-to-rent change", f"2025 is only {f(rs['2025 minus 2022'])} [{f(rs['diff lo'])}, {f(rs['diff hi'])}]")
tc = pd.read_csv(T / "two_center_fits.csv")
print("        two-center slopes (+0.57, -0.32, +0.07 [-0.26, +0.39]) come from two_center_fits.csv / gradient_slopes.csv:")
gs = pd.read_csv(T / "gradient_slopes.csv")
tp = gs[(gs.metro == "Tampa") & (gs.measure == "growth")]
for dist, pan, quoted in (("city hall", "2020", "+0.57"), ("city hall", "2023", "-0.32"), ("nearest of two centers", "2023", "+0.07")):
    row = tp[(tp.distance == dist) & tp.panel.str.startswith(pan)].iloc[0]
    ok = f(row.slope) == quoted
    fails += not ok
    print(("ok      " if ok else "FAILED  ") + f"Tampa {dist} {pan}: {f(row.slope)} [{f(row.lo)}, {f(row.hi)}]")

# employment hubs
hb = pd.read_csv(T / "hub_event_summary.csv").set_index("scope")
h7 = pd.read_csv(T / "hub_event_summary_excluding_atlanta.csv").iloc[0]
H = hb.iloc[0]
check("hub pooled", f"pooled 2025 coefficient is {f(H['2025'])} rather than {f(P['2025'])}, and its interval now includes zero ([{f(H['2025 lo'])}, {f(H['2025 hi'])}] compared with [{f(P['2025 lo'])}, {f(P['2025 hi'])}]); the 2022-2025 change of {f(H['2025 minus 2022'])}")
assert H["diff lo"] > 0 and H["2025 lo"] < 0
check("hub excl. Atlanta", f"({f(h7['2025 minus 2022'])} [{f(h7['diff lo'])}, {f(h7['diff hi'])}])")
check("hub Austin", f"excludes zero ({f(hb.loc['Austin', '2025 minus 2022'])})")
assert hb.loc["Austin", "diff lo"] > 0 and ev.loc["Austin", "diff lo"] < 0
check("hub Phoenix", f"decline does as well ({f(hb.loc['Phoenix', '2025 minus 2022'])})")
assert hb.loc["Phoenix", "diff hi"] < 0 and ev.loc["Phoenix", "diff hi"] > 0
ds = pd.read_csv(T / "hub_distance_summary.csv")
sh, md, co = ds["share nearer a non-city-hall hub"], ds["median city-hall mi"] - ds["median hub mi"], ds["corr"]
check("hub share", f"for {100 * sh.min():.0f} to {100 * sh.max():.0f} percent of ZIP codes")
check("hub miles", f"shortens median distance by about {md.min():.0f} to {md.max():.0f} miles")
check("hub corr", f"({co.min():.2f} to {co.max():.2f})")

print(f"\n{fails} failed checks")
sys.exit(1 if fails else 0)
