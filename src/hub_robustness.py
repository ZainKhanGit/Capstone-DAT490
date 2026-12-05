"""Robustness check requested in the rough-draft review: replace distance to the nearer named city hall with distance to
the nearest of several employment hubs (city hall(s) plus major suburban employment districts), then rerun the
event study with the same spatial block bootstrap."""
import numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
import methods as M
from config import ROOT
T = ROOT / "outputs" / "tables"

def hav(lat1, lon1, lat2, lon2):
    R = 3958.7613
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))

cc = pd.read_csv(ROOT / "data/reference/city_centers.csv")
cc = cc.assign(hub=cc["building"])[["metro", "hub", "lat", "lon"]]
hubs = pd.concat([cc, pd.read_csv(ROOT / "data/reference/employment_hubs.csv")[["metro", "hub", "lat", "lon"]]])

gd, _ = M.load()
dist = np.full(len(gd), np.nan); near = np.empty(len(gd), object)
for m, h in hubs.groupby("metro"):
    sel = (gd["metro_short"] == m).to_numpy()
    D = hav(gd.loc[sel, "zcta_lat"].to_numpy()[:, None], gd.loc[sel, "zcta_lon"].to_numpy()[:, None],
            h["lat"].to_numpy()[None], h["lon"].to_numpy()[None])
    dist[sel] = D.min(1); near[sel] = h["hub"].to_numpy()[D.argmin(1)]
gd["dist_hub_mi"], gd["nearest_hub"] = dist, near
gd[["zip", "metro_short", "dist_nearest_mi", "dist_hub_mi", "nearest_hub"]].to_csv(T / "hub_distance.csv", index=False)

# descriptive comparison of the two distance measures (balanced sample)
b = gd[gd["balanced"]]
desc = b.groupby("metro_short").apply(lambda d: pd.Series({
    "n": len(d), "hubs": int((hubs["metro"] == d.name).sum()),
    "median city-hall mi": d["dist_nearest_mi"].median(), "median hub mi": d["dist_hub_mi"].median(),
    "share nearer a non-city-hall hub": (~d["nearest_hub"].isin(cc["hub"])).mean(),
    "corr": np.corrcoef(d["dist_nearest_mi"], d["dist_hub_mi"])[0, 1]})).reset_index()
desc.to_csv(T / "hub_distance_summary.csv", index=False)
print(desc.round(2).to_string())

g2 = gd.copy(); g2["dist_nearest_mi"] = g2["dist_hub_mi"]          # event_study reads dist_nearest_mi
tab, summ = M.event_study(g2, B=1000)
tab.to_csv(T / "hub_event_study.csv", index=False); summ.to_csv(T / "hub_event_summary.csv", index=False)
tab7, summ7 = M.event_study(g2[g2["metro_short"] != "Atlanta"].copy(), B=1000)
summ7.to_csv(T / "hub_event_summary_excluding_atlanta.csv", index=False)
cols = ["scope", "n", "2018", "2022", "2022 lo", "2022 hi", "2025", "2025 lo", "2025 hi", "2025 minus 2022", "diff lo", "diff hi"]
print(pd.concat([summ, summ7])[cols].round(2).to_string())
