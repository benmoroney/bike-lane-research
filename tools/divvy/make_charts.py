"""Charts for research/divvy-ridership. python3 -I tools/divvy/make_charts.py OUT_DIR"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

OUT = sys.argv[1]
S1, S2, S3, S4 = "#257de0", "#f47230", "#00b894", "#6a4ce2"
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
SRC = "Source: Divvy public trip data (divvy-tripdata.s3.amazonaws.com), accessed 2026-12-04."
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TXT2,
                     "xtick.color": TXT2, "ytick.color": TXT2, "axes.grid": True,
                     "grid.color": GRID, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlecolor": TXT, "axes.titlesize": 12, "axes.titleweight": "bold"})


def foot(fig, extra=""):
    import textwrap
    fig.text(0.01, 0.01, textwrap.fill(SRC + (" " + extra if extra else ""), 140),
             fontsize=7.5, color=TXT2, va="bottom")


m = pd.read_csv(os.path.join(OUT, "monthly.csv"))
m["date"] = pd.to_datetime(m.month)

# 1. monthly area trips by bike type (stacked)
a = m[m.scope == "area_either"].pivot_table(index="date", columns="rideable_type",
                                            values="trips", aggfunc="sum").fillna(0)
a["electric"] = a.get("electric_bike", 0) + a.get("electric_scooter", 0)
fig, ax = plt.subplots(figsize=(10, 4.8))
ax.stackplot(a.index, a.classic_bike, a.electric, colors=[S1, S2],
             labels=["Classic bike", "E-bike / e-scooter"], edgecolor="white", linewidth=0.5)
ax.set_title("Divvy trips starting or ending in Bridgeport / Armour Square / Chinatown, by month")
ax.set_ylabel("Trips per month")
ax.legend(loc="upper left", frameon=False)
ax.set_xlim(a.index.min(), a.index.max())
foot(fig, "Study area = two rectangles approximating the 3 community areas; see tools/divvy/README.md. Jan 2019-Oct 2026.")
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.savefig(os.path.join(OUT, "01_monthly_area_trips_by_biketype.png"), dpi=150)

# 2. share of annual trips by calendar month, 2021-2025, area vs city
mm = m[m.date.dt.year.between(2021, 2025)].copy()
mm["mo"] = mm.date.dt.month
sh = mm[mm.scope.isin(["city", "area_either"])].pivot_table(index="mo", columns="scope",
                                                            values="trips", aggfunc="sum")
sh = sh / sh.sum() * 100
fig, ax = plt.subplots(figsize=(8, 4.6))
ax.plot(sh.index, sh.area_either, color=S1, lw=2, marker="o", ms=5, label="Study area")
ax.plot(sh.index, sh.city, color=S2, lw=2, marker="o", ms=5, label="Citywide")
for x, y in sh.area_either.items():
    if x in (1, 2, 7, 12):
        ax.annotate(f"{y:.1f}%", (x, y), textcoords="offset points", xytext=(0, 8),
                    ha="center", fontsize=8.5, color=TXT)
ax.axvspan(0.5, 2.5, color="#eef4fc", zorder=0)
ax.axvspan(11.5, 12.5, color="#eef4fc", zorder=0)
ax.set_xticks(range(1, 13))
ax.set_xticklabels(list("JFMAMJJASOND"))
ax.set_ylabel("% of the year's trips")
ax.set_ylim(0, 15.5)
ax.set_title("Seasonality: share of annual Divvy trips by month (2021-2025 pooled)")
ax.legend(frameon=False)
foot(fig, "Shaded = Dec-Feb.")
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.savefig(os.path.join(OUT, "02_seasonality_share_by_month.png"), dpi=150)

# 3. avg daily trips winter vs summer, area
s = pd.read_csv(os.path.join(OUT, "seasonality_winter_vs_summer.csv"))
s = s[s.wy.between(2020, 2026)]
fig, ax = plt.subplots(figsize=(8, 4.6))
x = range(len(s))
ax.bar([i - 0.2 for i in x], s.winter_area_per_day, width=0.38, color=S1, label="Winter (Dec-Feb)")
ax.bar([i + 0.2 for i in x], s.summer_area_per_day, width=0.38, color=S2, label="Summer (Jun-Aug)")
for i, (w, r) in enumerate(zip(s.winter_area_per_day, s.area_w_s_ratio)):
    ax.annotate(f"{w:.0f}/day\n({r:.0%} of summer)", (i - 0.2, w), textcoords="offset points",
                xytext=(0, 3), ha="center", fontsize=7.5, color=TXT)
ax.set_xticks(list(x))
ax.set_xticklabels([f"{int(w)-1}-{str(int(w))[2:]}\n/ {int(w)}" for w in s.wy], fontsize=8.5)
ax.set_ylabel("Average trips per day")
ax.set_title("Study area: average daily Divvy trips, winter vs summer")
ax.legend(frameon=False, loc="upper left")
foot(fig, "Winter label = Dec of prior year + Jan-Feb; summer = Jun-Aug of the later year.")
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.savefig(os.path.join(OUT, "03_winter_vs_summer_daily_trips.png"), dpi=150)

# 4. corridor candidate trips by year
c = pd.read_csv(os.path.join(OUT, "corridor_candidates.csv"))
p = c.pivot_table(index="year", columns="corridor", values="trips", aggfunc="sum")
p = p[p.index <= 2025]
fig, ax = plt.subplots(figsize=(8, 4.6))
for col, colr in zip(["Halsted/Emerald (~800 W)", "31st St", "35th St", "26th St"], [S1, S2, S3, S4]):
    ax.plot(p.index, p[col], color=colr, lw=2, marker="o", ms=5, label=col)
ax.set_ylabel("Trips per year")
ax.set_title("Divvy trips whose endpoints line up along a proposed corridor")
ax.legend(frameon=False, loc="upper left", ncol=2)
foot(fig, "Heuristic: both endpoints near the street line, >=~1 km apart along it, overlapping the area. Not GPS routes. Full years 2019-2025.")
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.savefig(os.path.join(OUT, "04_corridor_candidate_trips.png"), dpi=150)
print("ok")
