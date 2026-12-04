"""Like-for-like check for 2026: apply the same Divvy spike detector (threshold 6) to every year and
compare the night/day-window arrivals on detected days. Usage: python3 -I detector_like_for_like.py WORK_DIR OUT_DIR"""
import sys, os
import pandas as pd, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
work, out = sys.argv[1:3]
d = c.load(work); a = d[d.end_core]; t = a.ended_at
dates = t.dt.normalize(); mins = t.dt.hour * 60 + t.dt.minute
f = pd.DataFrame({'night': a[(mins >= 960) & (mins < 1150)].groupby(dates).size(),
                  'day': a[(mins >= 600) & (mins < 790)].groupby(dates).size()})
idx = pd.date_range('2019-03-01', '2026-10-31'); f = f.reindex(idx, fill_value=0)
f = f[f.index.month.isin(range(4, 10))]
f['ym'] = f.index.to_period('M'); f['wd'] = f.index.weekday
for k in ['night', 'day']:
    f[k + '_score'] = f[k] - f.groupby(['ym', 'wd'])[k].transform('median')
f['score'] = f[['night_score', 'day_score']].max(axis=1)
f['win'] = np.where(f.night_score >= f.day_score, f.night, f.day)
det = f[f.score >= 6]
r = det.groupby(det.index.year).agg(detected_days=('score', 'size'), mean_window_arrivals=('win', 'mean'),
                                     mean_excess=('score', 'mean'), total_excess=('score', 'sum')).round(2)
r['season_positive_excess_AprSep'] = f.score.clip(lower=0).groupby(f.index.year).sum()
r.to_csv(f'{out}/detector_like_for_like_by_year.csv'); print(r.to_string())
