"""Postseason comparison (2021 vs 2026), schedule-free season index, and origin/destination zones.
Usage: python3 -I postseason_od.py WORK_DIR SCHEDULE_CSV OUT_DIR
Day-level metric (time-agnostic, comparable when first-pitch times are unknown):
  arrivals = trips ENDING at the 4 core stations 10:00-24:00; departures = trips STARTING there 10:00-01:00(+1d).
  control = mean over non-event dates, same year+month+weekday.
"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c, zones as z
work, sched, out = sys.argv[1:4]
d = c.load(work)
s = c.schedule(sched)
inf = pd.read_csv(f'{out}/inferred_event_days_2026.csv', parse_dates=['date'])
inf26 = inf[inf.inferred_event]
event_dates = set(s.date) | set(inf26.date)

arr = d[d.end_core]; dep = d[d.start_core]
def day_counts(x):
    a = arr[(arr.ended_at >= x + pd.Timedelta(hours=10)) & (arr.ended_at < x + pd.Timedelta(hours=24))]
    b = dep[(dep.started_at >= x + pd.Timedelta(hours=10)) & (dep.started_at < x + pd.Timedelta(hours=25))]
    return len(a), len(b)
def controls(x):
    return [y for y in pd.date_range(x.replace(day=1), x + pd.offsets.MonthEnd(0))
            if y.weekday() == x.weekday() and y not in event_dates and y != x]

def summarize(dates, label):
    recs = []
    for x in dates:
        a, b = day_counts(x)
        ca = [day_counts(y) for y in controls(x)]
        recs.append(dict(group=label, date=x.date(), arrivals=a, departures=b,
                         ctrl_arrivals=np.mean([u for u, _ in ca]), ctrl_departures=np.mean([v for _, v in ca])))
    return recs

post21 = pd.to_datetime(['2021-10-10', '2021-10-12'])
post26 = pd.to_datetime(['2026-10-07', '2026-10-08'])
rows = summarize(post21, '2021 ALDS home (G3, G4)') + summarize(post26, '2026 ALDS home (G3 10/7, G4 10/8; dates inferred)')
for y in range(2019, 2026):
    rows += summarize(sorted(s[(s.date.dt.year == y) & (s.game_type == 'REG')].date), f'{y} regular season (all home games)')
rows += summarize(sorted(inf26[inf26.date.dt.month.isin(range(3, 10))].date), '2026 regular season (Divvy-inferred event days, biased high)')
# for a like-for-like with 2026: 2019-2025 games that the same detector would have flagged
det = pd.read_csv(f'{out}/inferred_event_days_2026.csv')  # only 2026; recompute flags for prior years below
r = pd.DataFrame(rows)
r['arr_excess'] = r.arrivals - r.ctrl_arrivals; r['dep_excess'] = r.departures - r.ctrl_departures
r.to_csv(f'{out}/dayparts_event_vs_control.csv', index=False)
g = r.groupby('group', sort=False).agg(days=('date', 'size'), arrivals=('arrivals', 'mean'), ctrl_arrivals=('ctrl_arrivals', 'mean'),
                                        departures=('departures', 'mean'), ctrl_departures=('ctrl_departures', 'mean'),
                                        arr_excess=('arr_excess', 'mean'), dep_excess=('dep_excess', 'mean')).round(1)
g['arr_ratio'] = (g.arrivals / g.ctrl_arrivals).round(2)
g.to_csv(f'{out}/postseason_vs_regular_summary.csv')
print(g.to_string())

# ---------------- origins / destinations -----------------
def windows():
    """(date, pre_start, pre_end, post_start, post_end, group)"""
    w = []
    for g_ in s.itertuples():
        grp = 'Postseason 2021' if g_.game_type != 'REG' else ('Regular 2019-2025')
        w.append((g_.date, g_.t0 - pd.Timedelta(hours=3), g_.t0, g_.tend, g_.tend + pd.Timedelta(hours=2), grp, g_.date.year))
    # 2026 ALDS: windows read off the 15-minute Divvy profile (see findings): G3 arrivals surge 12:00-13:30,
    # departures 18:00-19:00; G4 arrivals 17:15-18:45, departures 22:00-23:59.
    w.append((pd.Timestamp('2026-10-07'), pd.Timestamp('2026-10-07 11:00'), pd.Timestamp('2026-10-07 14:00'),
              pd.Timestamp('2026-10-07 18:00'), pd.Timestamp('2026-10-07 20:00'), 'Postseason 2026', 2026))
    w.append((pd.Timestamp('2026-10-08'), pd.Timestamp('2026-10-08 16:00'), pd.Timestamp('2026-10-08 19:00'),
              pd.Timestamp('2026-10-08 22:00'), pd.Timestamp('2026-10-09 00:00'), 'Postseason 2026', 2026))
    for x in inf26[inf26.date.dt.month.isin(range(3, 10))].itertuples():
        if x.kind == 'night':
            w.append((x.date, x.date + pd.Timedelta('16h'), x.date + pd.Timedelta('19h10min'), x.date + pd.Timedelta('21h'),
                      x.date + pd.Timedelta('23h'), 'Regular 2026 (inferred)', 2026))
        else:
            w.append((x.date, x.date + pd.Timedelta('10h'), x.date + pd.Timedelta('13h10min'), x.date + pd.Timedelta('16h'),
                      x.date + pd.Timedelta('18h'), 'Regular 2026 (inferred)', 2026))
    return w

pre_rows, post_rows = [], []
for (dt_, a0, a1, b0, b1, grp, yr) in windows():
    for y, kind in [(dt_, 'event')] + [(cc, 'control') for cc in controls(dt_)]:
        off = y - dt_
        pa = arr[(arr.ended_at >= a0 + off) & (arr.ended_at < a1 + off)]
        pb = dep[(dep.started_at >= b0 + off) & (dep.started_at < b1 + off)]
        pre_rows.append(pd.DataFrame({'group': grp, 'year': yr, 'kind': kind, 'event_date': dt_,
                                      'lat': pa.start_lat.values, 'lng': pa.start_lng.values,
                                      'member_casual': pa.member_casual.values, 'rideable': pa.rideable_type.values}))
        post_rows.append(pd.DataFrame({'group': grp, 'year': yr, 'kind': kind, 'event_date': dt_,
                                       'lat': pb.end_lat.values, 'lng': pb.end_lng.values,
                                       'member_casual': pb.member_casual.values, 'rideable': pb.rideable_type.values}))
pre = pd.concat(pre_rows); post = pd.concat(post_rows)
for df in (pre, post):
    df['zone'] = z.label(df.lat, df.lng); df['corridor'] = z.corridor(df.lat, df.lng)
ncs = pd.concat([pd.DataFrame({'group': [grp], 'event_date': [dt_], 'n_ctrl': [len(controls(dt_))]}) for (dt_, *_r, grp, yr) in windows()])

def excess_table(df, col):
    ev = df[df.kind == 'event'].groupby(['group', col]).size().rename('event_trips')
    ct = df[df.kind == 'control'].merge(ncs, on=['group', 'event_date'])
    ct = (1 / ct.n_ctrl).groupby([ct.group, ct[col]]).sum().rename('control_equiv_trips')
    t = pd.concat([ev, ct], axis=1).fillna(0)
    t['excess'] = t.event_trips - t.control_equiv_trips
    ngames = ncs.groupby('group').size()
    t['event_per_game'] = (t.event_trips / t.index.get_level_values(0).map(ngames)).round(2)
    t['excess_per_game'] = (t.excess / t.index.get_level_values(0).map(ngames)).round(2)
    t['share_of_event_trips'] = (t.event_trips / t.groupby(level=0).event_trips.transform('sum')).round(3)
    return t.round(2)
for nm, df in [('origins_pregame', pre), ('destinations_postgame', post)]:
    for col in ['zone', 'corridor']:
        t = excess_table(df, col); t.to_csv(f'{out}/{nm}_by_{col}.csv')
        print('\n==', nm, col); print(t.sort_values(['group', 'event_trips'], ascending=[True, False]).groupby(level=0).head(8).to_string())
# by-year share to Halsted BD + Chinatown, and member/casual mix
post['spill'] = post.zone.isin(['Halsted business district (26th-37th)', 'Chinatown'])
pre['spill'] = pre.zone.isin(['Halsted business district (26th-37th)', 'Chinatown'])
yy = pd.concat([pre.assign(dir='pre-game origin'), post.assign(dir='post-game destination')])
yy = yy[yy.kind == 'event'].groupby(['dir', 'year']).agg(trips=('spill', 'size'), to_from_halsted_chinatown=('spill', 'sum'),
                                                          casual_share=('member_casual', lambda x: (x == 'casual').mean()),
                                                          ebike_share=('rideable', lambda x: x.astype(str).str.contains('electric|scooter').mean()))
yy['spill_share'] = (yy.to_from_halsted_chinatown / yy.trips).round(3); yy = yy.round(3)
yy.to_csv(f'{out}/spillover_and_mix_by_year.csv'); print(yy.to_string())
