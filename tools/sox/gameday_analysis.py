"""Game-day vs matched non-game-day Divvy activity at Rate Field, 2019-2025 (known schedule).
Usage: python3 -I gameday_analysis.py WORK_DIR SCHEDULE_CSV OUT_DIR
Pre-game window: trips ENDING at core stations in [first pitch - 3h, first pitch).
Post-game window: trips STARTING at core stations in [game end, game end + 2h), game end = first pitch + Retrosheet game duration.
Controls: every non-home-game date in the same year, same month, same weekday, using the same clock-time windows.
"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
work, sched, out = sys.argv[1:4]
d = c.load(work)
s = c.schedule(sched)
gdates = set(s.date)
daily = pd.read_csv(f'{work}/daily_system.csv', parse_dates=['date']).set_index('date').system_trips

ends = d[['ended_at', 'end_core', 'end_800']].sort_values('ended_at')
starts = d[['started_at', 'start_core', 'start_800']].sort_values('started_at')

def count(df, tcol, flag, a, b):
    i, j = df[tcol].searchsorted(a), df[tcol].searchsorted(b)
    return int(df[flag].iloc[i:j].sum())

rows = []
for g in s.itertuples():
    pre_a, pre_b = g.t0 - pd.Timedelta(hours=3), g.t0
    post_a, post_b = g.tend, g.tend + pd.Timedelta(hours=2)
    ctrl = [x for x in pd.date_range(g.date.replace(day=1), g.date + pd.offsets.MonthEnd(0))
            if x.weekday() == g.date.weekday() and x not in gdates]
    rec = dict(date=g.date.date(), year=g.date.year, game_type=g.game_type, opponent=g.opponent,
               first_pitch=g.t0.strftime('%H:%M'), est_end=g.tend.strftime('%H:%M'),
               night=g.t0.hour >= 17, attendance=g.attendance, n_ctrl=len(ctrl),
               system_trips=daily.get(g.date, np.nan))
    for flag_e, flag_s, tag in [('end_core', 'start_core', ''), ('end_800', 'start_800', '_any800')]:
        rec['pre' + tag] = count(ends, 'ended_at', flag_e, pre_a, pre_b)
        rec['post' + tag] = count(starts, 'started_at', flag_s, post_a, post_b)
        cp, cq = [], []
        for x in ctrl:
            off = x - g.date
            cp.append(count(ends, 'ended_at', flag_e, pre_a + off, pre_b + off))
            cq.append(count(starts, 'started_at', flag_s, post_a + off, post_b + off))
        rec['pre_ctrl' + tag] = np.mean(cp) if cp else np.nan
        rec['post_ctrl' + tag] = np.mean(cq) if cq else np.nan
    rows.append(rec)
r = pd.DataFrame(rows)
r['pre_excess'] = r.pre - r.pre_ctrl
r['post_excess'] = r.post - r.post_ctrl
os.makedirs(out, exist_ok=True)
r.to_csv(f'{out}/gameday_by_game_2019_2025.csv', index=False)
reg = r[r.game_type == 'REG']
agg = reg.groupby('year').agg(games=('date', 'size'), pre_mean=('pre', 'mean'), pre_ctrl_mean=('pre_ctrl', 'mean'),
                              post_mean=('post', 'mean'), post_ctrl_mean=('post_ctrl', 'mean'),
                              pre_any800=('pre_any800', 'mean'), pre_ctrl_any800=('pre_ctrl_any800', 'mean'),
                              attendance_mean=('attendance', 'mean')).round(2)
agg['pre_ratio'] = (agg.pre_mean / agg.pre_ctrl_mean).round(2)
agg['pre_excess_per_game'] = (agg.pre_mean - agg.pre_ctrl_mean).round(2)
agg['post_ratio'] = (agg.post_mean / agg.post_ctrl_mean).round(2)
agg['excess_per_10k_fans'] = (1e4 * agg.pre_excess_per_game / agg.attendance_mean).round(2)
agg.to_csv(f'{out}/gameday_summary_by_year_2019_2025.csv')
print(agg.to_string())
print(r[r.game_type != 'REG'].to_string())
