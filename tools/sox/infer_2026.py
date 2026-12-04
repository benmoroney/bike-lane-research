"""Infer 2026 Rate Field event days from Divvy arrivals (no 2026 schedule source was reachable).
Method: for each date, count trips ending at the 4 core stations in a night window (16:00-19:10)
and a day window (10:00-13:10). Score = count - median(same-weekday, same-month dates of that year).
A threshold is chosen on 2022-2025 against the Retrosheet schedule (precision/recall printed), then
applied to 2026. Output: inferred_event_days_2026.csv and detection_validation.csv.
Usage: python3 -I infer_2026.py WORK_DIR SCHEDULE_CSV OUT_DIR
"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
work, sched, out = sys.argv[1:4]
d = c.load(work)
s = c.schedule(sched)
a = d[d.end_core]
t = a.ended_at
dates = t.dt.normalize(); mins = t.dt.hour * 60 + t.dt.minute
feat = pd.DataFrame({
    'night': a[(mins >= 960) & (mins < 1150)].groupby(dates).size(),
    'day': a[(mins >= 600) & (mins < 790)].groupby(dates).size()}).fillna(0)
idx = pd.date_range('2019-03-01', '2026-10-31'); feat = feat.reindex(idx, fill_value=0)
feat = feat[feat.index.month.isin(range(3, 11))]
feat['ym'] = feat.index.to_period('M'); feat['wd'] = feat.index.weekday
for k in ['night', 'day']:
    feat[k + '_base'] = feat.groupby(['ym', 'wd'])[k].transform('median')
    feat[k + '_score'] = feat[k] - feat[k + '_base']
feat['score'] = feat[['night_score', 'day_score']].max(axis=1)
feat['kind'] = np.where(feat.night_score >= feat.day_score, 'night', 'day')
gd = set(s.date)
feat['home_game'] = feat.index.isin(gd)
val = []
for thr in [3, 4, 5, 6, 7, 8, 10]:
    for y in range(2022, 2026):
        v = feat[(feat.index.year == y) & feat.index.month.isin(range(4, 10))]
        pred = v.score >= thr
        tp = (pred & v.home_game).sum(); fp = (pred & ~v.home_game).sum(); fn = (~pred & v.home_game).sum()
        val.append(dict(threshold=thr, year=y, tp=tp, fp=fp, fn=fn, precision=round(tp / max(tp + fp, 1), 3),
                        recall=round(tp / max(tp + fn, 1), 3)))
val = pd.DataFrame(val); val.to_csv(f'{out}/detection_validation.csv', index=False)
print(val.groupby('threshold')[['tp', 'fp', 'fn']].sum().assign(
    precision=lambda x: (x.tp / (x.tp + x.fp)).round(3), recall=lambda x: (x.tp / (x.tp + x.fn)).round(3)))
thr = float(sys.argv[4]) if len(sys.argv) > 4 else 6
f26 = feat[feat.index.year == 2026].copy()
f26['inferred_event'] = f26.score >= thr
f26.index.name = 'date'
f26.drop(columns=['ym']).to_csv(f'{out}/inferred_event_days_2026.csv')
print('2026 inferred event days by month:', f26[f26.inferred_event].groupby(f26[f26.inferred_event].index.month).size().to_dict())
print(f26[(f26.index.month >= 9) & (f26.index.day >= 20) | (f26.index.month == 10)][['night', 'day', 'night_base', 'day_base', 'score', 'kind', 'inferred_event']].to_string())
