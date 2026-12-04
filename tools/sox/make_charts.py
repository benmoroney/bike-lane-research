"""Charts for sox-gameday. Usage: python3 -I make_charts.py WORK_DIR OUT_DIR"""
import sys, os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
work, out = sys.argv[1:3]
BLUE, ORANGE, GRAY, TXT, TXT2 = '#257de0', '#f47230', '#9c9c9c', '#191919', '#666666'
plt.rcParams.update({'font.size': 10, 'axes.edgecolor': '#cccccc', 'axes.labelcolor': TXT2, 'xtick.color': TXT2,
                     'ytick.color': TXT2, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True,
                     'grid.color': '#eeeeee', 'axes.axisbelow': True})
SRC = 'Source: Divvy trip data (divvy-tripdata.s3.amazonaws.com); schedule: Retrosheet. Analysis: tools/sox/.'

# 1. Trend: regular-season home games vs matched non-game days, plus postseason, day-level metric
g = pd.read_csv(f'{out}/postseason_vs_regular_summary.csv')
reg = g[g.group.str.contains('regular')].copy(); reg['year'] = reg.group.str[:4].astype(int)
fig, ax = plt.subplots(figsize=(9, 4.8))
x = np.arange(len(reg)); w = 0.38
ax.bar(x - w / 2 - 0.01, reg.arrivals, w, color=BLUE, label='Home game day (avg per date)')
ax.bar(x + w / 2 + 0.01, reg.ctrl_arrivals, w, color=GRAY, label='Matched non-game day (same month & weekday)')
for i, r in enumerate(reg.itertuples()):
    ax.text(i - w / 2, r.arrivals + 0.8, f'{r.arrivals:.0f}', ha='center', fontsize=8, color=TXT)
labels = [str(y) + ('\n(no fans)' if y == 2020 else '\n(inferred days*)' if y == 2026 else '') for y in reg.year]
pst = g[g.group.str.contains('ALDS')]
for k, r in enumerate(pst.itertuples()):
    xi = len(reg) + 0.4 + k
    ax.bar(xi - w / 2 - 0.01, r.arrivals, w, color=ORANGE, label='ALDS home game day' if k == 0 else None)
    ax.bar(xi + w / 2 + 0.01, r.ctrl_arrivals, w, color=GRAY)
    ax.text(xi - w / 2, r.arrivals + 0.8, f'{r.arrivals:.0f}', ha='center', fontsize=8, color=TXT)
    labels.append(('2021' if '2021' in r.group else '2026') + '\nALDS')
ax.set_xticks(list(x) + [len(reg) + 0.4, len(reg) + 1.4]); ax.set_xticklabels(labels, fontsize=8)
ax.set_ylabel('Divvy trips ending at the 4 stations\nwithin 800 m of Rate Field, 10:00-24:00')
ax.set_title('Divvy arrivals near Rate Field: home game days vs. ordinary days, 2019-2026', loc='left', color=TXT)
ax.legend(frameon=False, fontsize=8, loc='upper left')
fig.text(0.01, 0.01, SRC + '\n*2026 regular-season dates inferred from Divvy spikes (no 2026 schedule source reachable); biased toward busier games.',
         fontsize=7, color=TXT2)
fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(f'{out}/01_gameday_vs_nongame_trend.png', dpi=150); plt.close(fig)

# 2. 15-minute profile, postseason days vs controls
d = c.load(work)
def prof(day, col, flag):
    x = d[d[flag] & (d[col] >= pd.Timestamp(day) + pd.Timedelta('9h')) & (d[col] < pd.Timestamp(day) + pd.Timedelta('25h'))]
    h = ((x[col] - pd.Timestamp(day)).dt.total_seconds() // 1800) / 2
    return h.value_counts().reindex(np.arange(9, 25, 0.5), fill_value=0)
def ctrl(day, col, flag, excl):
    dd = pd.Timestamp(day)
    cs = [y for y in pd.date_range(dd.replace(day=1), dd + pd.offsets.MonthEnd(0)) if y.weekday() == dd.weekday() and y not in excl]
    return pd.concat([prof(y, col, flag) for y in cs], axis=1).mean(axis=1)
sch = c.schedule(f'{out}/sox_home_games_2019_2025.csv'); excl = set(sch.date) | set(pd.to_datetime(['2026-10-07', '2026-10-08']))
inf = pd.read_csv(f'{out}/inferred_event_days_2026.csv', parse_dates=['date']); excl |= set(inf[inf.inferred_event].date)
days = [('2021-10-10', '2021 ALDS G3 (Sun, 7:07 pm)'), ('2021-10-12', '2021 ALDS G4 (Tue, 1:07 pm)'),
        ('2026-10-07', '2026 ALDS G3 (Wed, inferred)'), ('2026-10-08', '2026 ALDS G4 (Thu, inferred)')]
fig, axs = plt.subplots(2, 2, figsize=(10, 6), sharey=True)
for ax, (day, lab) in zip(axs.flat, days):
    a = prof(day, 'ended_at', 'end_core'); b = prof(day, 'started_at', 'start_core'); ca = ctrl(day, 'ended_at', 'end_core', excl)
    ax.step(a.index, a.values, where='post', color=BLUE, lw=2, label='Arrivals (trips ending)')
    ax.step(b.index, b.values, where='post', color=ORANGE, lw=2, label='Departures (trips starting)')
    ax.step(ca.index, ca.values, where='post', color=GRAY, lw=1.5, ls='--', label='Arrivals, matched non-game days')
    ax.set_title(lab, loc='left', fontsize=10, color=TXT); ax.set_xticks(range(9, 26, 3))
    ax.set_xticklabels(['9a', '12p', '3p', '6p', '9p', '12a'])
axs[0, 0].legend(frameon=False, fontsize=8); axs[0, 0].set_ylabel('Trips per 30 min'); axs[1, 0].set_ylabel('Trips per 30 min')
fig.suptitle('Postseason home games at Rate Field: Divvy trips at the 4 stations within 800 m, by half hour', x=0.01, ha='left', color=TXT)
fig.text(0.01, 0.01, SRC + ' 2026 game dates/times inferred from MLB.com coverage + Divvy surge timing.', fontsize=7, color=TXT2)
fig.tight_layout(rect=(0, 0.04, 1, 0.95)); fig.savefig(f'{out}/02_postseason_halfhour_profiles.png', dpi=150); plt.close(fig)

# 3. Origins & destinations: excess trips per game by zone
o = pd.read_csv(f'{out}/origins_pregame_by_zone.csv'); dsn = pd.read_csv(f'{out}/destinations_postgame_by_zone.csv')
fig, axs = plt.subplots(1, 2, figsize=(11, 5))
for ax, t, ttl in [(axs[0], o, 'Where pre-game riders come FROM'), (axs[1], dsn, 'Where post-game riders GO')]:
    r = t[t.group == 'Regular 2019-2025'].set_index('zone'); p = t[t.group.str.startswith('Postseason')].groupby('zone').excess.sum() / 4
    zs = r.excess_per_game.sort_values(ascending=False).head(10).index
    y = np.arange(len(zs))
    ax.barh(y - 0.2, r.loc[zs, 'excess_per_game'], 0.38, color=BLUE, label='Regular season 2019-25 (per game)')
    ax.barh(y + 0.2, p.reindex(zs).fillna(0), 0.38, color=ORANGE, label='ALDS 2021+2026 (per game)')
    ax.set_yticks(y); ax.set_yticklabels(zs, fontsize=8); ax.invert_yaxis()
    for lbl in ax.get_yticklabels():
        if 'Halsted' in lbl.get_text() or 'Chinatown' in lbl.get_text(): lbl.set_fontweight('bold')
    ax.set_title(ttl, loc='left', fontsize=10, color=TXT); ax.set_xlabel('Extra trips per game vs. matched non-game days')
axs[0].legend(frameon=False, fontsize=8, loc='lower right')
fig.suptitle('Game-day Divvy trips to/from Rate Field by neighborhood (approximate zones)', x=0.01, ha='left', color=TXT)
fig.text(0.01, 0.01, SRC + ' Zones = nearest approximate community-area centroid; Halsted district = Halsted +/-250 m, 26th-37th St.', fontsize=7, color=TXT2)
fig.tight_layout(rect=(0, 0.04, 1, 0.95)); fig.savefig(f'{out}/03_origins_destinations.png', dpi=150); plt.close(fig)

# 4. Approach corridors (share of game-day excess)
co = pd.read_csv(f'{out}/origins_pregame_by_corridor.csv'); co = co[co.corridor != 'Unknown']
piv = co.pivot(index='group', columns='corridor', values='excess').clip(lower=0)
piv = piv.div(piv.sum(axis=1), axis=0).loc[['Regular 2019-2025', 'Postseason 2021', 'Regular 2026 (inferred)', 'Postseason 2026']]
order = [k for k in ['North: via Wentworth/State/Federal (26th St curb segments)', 'North-west: via Halsted (PBL proposed 26th-39th) / Union',
                     'West: via 35th St / 31st St (35th St PBL proposed Halsted-Ashland)', 'Local Bridgeport (Emerald/Union/Halsted local)',
                     'East/South (outside proposal)'] if k in piv.columns]
cols = ['#257de0', '#f47230', '#00b894', '#f2a600', GRAY]
fig, ax = plt.subplots(figsize=(10, 4))
left = np.zeros(len(piv))
for k, cl in zip(order, cols):
    ax.barh(piv.index, piv[k], left=left, color=cl, label=k, edgecolor='white', linewidth=2)
    for i, v in enumerate(piv[k]):
        if v > 0.07: ax.text(left[i] + v / 2, i, f'{v:.0%}', ha='center', va='center', fontsize=8, color='white')
    left += piv[k].values
ax.invert_yaxis(); ax.set_xlim(0, 1); ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
ax.legend(frameon=False, fontsize=7.5, loc='upper center', bbox_to_anchor=(0.5, -0.12), ncol=2)
ax.set_title('Likely approach direction of extra pre-game Divvy trips (share of game-day excess)', loc='left', color=TXT)
fig.text(0.01, 0.01, SRC + ' Straight-line origin direction only; actual routes unknown.', fontsize=7, color=TXT2)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(f'{out}/04_approach_corridors.png', dpi=150); plt.close(fig)
print('charts done')
