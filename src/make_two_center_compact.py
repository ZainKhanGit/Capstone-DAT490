"""Compact two-center comparison for the final paper (Appendix C): for Dallas-Fort Worth and Tampa-St. Petersburg,
the level and growth slopes under three distance definitions, read from outputs/tables/two_center_fits.csv.

    python src/make_two_center_compact.py
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from PIL import Image  # noqa: E402

import viz  # noqa: E402
from config import ROOT  # noqa: E402

viz.set_style()
t = pd.read_csv(ROOT / "outputs" / "tables" / "two_center_fits.csv")
SECOND = {"Dallas": ("Dallas", "Fort Worth"), "Tampa": ("Tampa", "St. Petersburg")}
TITLE = {"Dallas": "Dallas-Fort Worth", "Tampa": "Tampa-St. Petersburg"}

fig, axes = plt.subplots(2, 2, figsize=(viz.FIG_W, 7.6))
for r, metro in enumerate(["Dallas", "Tampa"]):
    first, second = SECOND[metro]
    rows = [("A. First-named city", "pooled", f"From {first} city hall"),
            ("B. Nearest, one fit", "pooled", "Nearer city hall, one fit"),
            ("C. Nearest, fit per center", first, f"Nearer hall: {first} ZIPs"),
            ("C. Nearest, fit per center", second, f"Nearer hall: {second} ZIPs")]
    for c, measure in enumerate(["level", "growth"]):
        ax = axes[r, c]
        d = t[(t.metro == metro) & (t.measure == measure)]
        panels = list(dict.fromkeys(d.panel))
        for i, (row, grp, lab) in enumerate(rows):
            for j, pn in enumerate(panels):
                x = d[(d.row == row) & (d.group == grp) & (d.panel == pn)].iloc[0]
                y = i + (j - 1) * 0.22
                ax.plot([x.slope_lo, x.slope_hi], [y, y], color=viz.ORDINAL[j], lw=2.0, solid_capstyle="butt")
                ax.plot(x.slope, y, "o", color=viz.ORDINAL[j], markersize=5.5, markeredgecolor="white", markeredgewidth=0.8)
        ax.axvline(0, color=viz.INK["axis"], lw=1.0, zorder=0)
        ax.set_yticks(range(len(rows)))
        ax.set_yticklabels([lab for *_, lab in rows] if c == 0 else [""] * len(rows))
        ax.set_ylim(len(rows) - 0.5, -0.5)
        ax.set_xlabel("% per 10 miles" if measure == "level" else "Points per year per 10 miles")
        ax.set_title(f"{TITLE[metro]}: " + ("value" if measure == "level" else "growth"), loc="left",
                     fontsize=viz.fs(10.5), fontweight="bold")
        ax.margins(x=0.06)
        if r == 1:
            ax.legend(handles=[Line2D([0], [0], color=viz.ORDINAL[j], lw=2.2, marker="o", label=l) for j, l in enumerate(panels)],
                      loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, frameon=False, fontsize=viz.fs(8.5),
                      handlelength=1.4, columnspacing=0.8, handletextpad=0.4)
fig.tight_layout(h_pad=2.0, w_pad=1.5)
out_png = ROOT / "outputs" / "figures" / "c_two_center_compact.png"
fig.savefig(out_png)
im = Image.open(out_png).convert("RGB")
im = im.resize((1800, round(im.height * 1800 / im.width)), Image.LANCZOS)
im.save(ROOT / "report" / "figures" / "c_two_center_compact.jpg", quality=90, optimize=True, subsampling=0)
print("saved c_two_center_compact")
