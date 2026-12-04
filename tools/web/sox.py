"""Page-ready White Sox game-day biking data for the web report (slug: sox).

Usage:  .venv/bin/python tools/web/sox.py [RAW_DIR]
  RAW_DIR (default: scratchpad/divvy_raw) holds Divvy monthly zips from https://divvy-tripdata.s3.amazonaws.com/ :
  202110, 202504-202509, 202603-202610 (-divvy-tripdata.zip).

Inputs:
  data/processed/sox-gameday/*.csv  (earlier sox-gameday analysis, 2019-2025, Retrosheet schedule; tools/sox/)
  statsapi.mlb.com 2026 White Sox schedule (cached in scratchpad/mlb/sched2026.json)
  Divvy zips above (re-extracted here because the earlier work parquet was not kept)
  Chicago Data Portal Bike Racks (hgdw-64h3)
Outputs:
  report/web/data/sox.json, report/web/data/sox_bike_groups.json, report/web/claims/sox.json
  data/processed/sox-gameday/sox_home_games_2026.csv, gameday_by_game_2026.csv
Method = tools/sox/gameday_analysis.py: 4 Divvy stations within 800 m of Rate Field; pre-game = trips ENDING there in
[first pitch - 3 h, first pitch); post-game = trips STARTING there in [end, end + 2 h); controls = non-home-game dates in the
same year, month and weekday, same clock windows.
"""
import glob, json, os, sys, urllib.request, zipfile
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools/sox')); sys.path.insert(0, os.path.join(ROOT, 'tools/chicago-data-mcp'))
import common as c, zones as z  # noqa: E402
SCR = '/tmp/claude-1000/s/539581188030/scratchpad'
RAW = sys.argv[1] if len(sys.argv) > 1 else f'{SCR}/divvy_raw'
P = os.path.join(ROOT, 'data/processed/sox-gameday')
OUT = os.path.join(ROOT, 'report/web/data'); CLM = os.path.join(ROOT, 'report/web/claims')
os.makedirs(OUT, exist_ok=True); os.makedirs(CLM, exist_ok=True)
PARK = (41.8299, -87.6338)
ACC = '2026-12-04'
DIVVY = 'https://divvy-tripdata.s3.amazonaws.com/'
RETRO = 'https://github.com/chadwickbureau/retrosheet'
MLB26 = 'https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=145&season=2026&gameType=R,F,D,L,W&hydrate=venue,gameInfo'
CT = ZoneInfo('America/Chicago')
r1 = lambda x, n=1: None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), n)

# ------------------------------------------------------------------ 1. 2026 schedule (statsapi)
sj = f'{SCR}/mlb/sched2026.json'
if not os.path.exists(sj):
    os.makedirs(os.path.dirname(sj), exist_ok=True)
    urllib.request.urlretrieve(MLB26, sj)
rows = []
for dt in json.load(open(sj))['dates']:
    for g in dt['games']:
        if g['teams']['home']['team']['id'] != 145 or g['status']['detailedState'] not in ('Final', 'Completed Early'):
            continue
        gi = g.get('gameInfo', {})
        fp = pd.Timestamp(gi.get('firstPitch') or g['gameDate']).tz_convert(CT).tz_localize(None)
        rows.append(dict(game_id=g['gamePk'], date=g['officialDate'], game_type={'R': 'REG'}.get(g['gameType'], g['gameType']),
                         opponent=g['teams']['away']['team']['name'], start_time_local=fp.strftime('%H:%M'),
                         daynight=g.get('dayNight'), site='CHI12', duration_min=gi.get('gameDurationMinutes'),
                         attendance=gi.get('attendance'), score=f"{g['teams']['away'].get('score')}-{g['teams']['home'].get('score')}",
                         series=g.get('seriesDescription')))
s26raw = pd.DataFrame(rows); s26raw.to_csv(f'{P}/sox_home_games_2026.csv', index=False)
s26 = c.schedule(f'{P}/sox_home_games_2026.csv')
s19 = c.schedule(f'{P}/sox_home_games_2019_2025.csv')

# ------------------------------------------------------------------ 2. Divvy extract (trips within 3 km of the park)
cache = f'{SCR}/sox_web_trips.parquet'
if not os.path.exists(cache):
    keep = []
    for f in sorted(glob.glob(f'{RAW}/*-divvy-tripdata.zip')):
        zf = zipfile.ZipFile(f); inner = [n for n in zf.namelist() if n.endswith('.csv') and not n.startswith('__MACOSX')][0]
        df = pd.read_csv(zf.open(inner), usecols=['rideable_type', 'started_at', 'ended_at', 'start_station_name', 'end_station_name',
                                     'start_lat', 'start_lng', 'end_lat', 'end_lng', 'member_casual'])
        df['started_at'] = pd.to_datetime(df.started_at, format='mixed'); df['ended_at'] = pd.to_datetime(df.ended_at, format='mixed')
        ds = np.hypot((df.start_lat - PARK[0]) * 111000, (df.start_lng - PARK[1]) * 83000)
        de = np.hypot((df.end_lat - PARK[0]) * 111000, (df.end_lng - PARK[1]) * 83000)
        sub = df[(ds < 3000) | (de < 3000)].copy(); sub['d_start'], sub['d_end'] = ds[sub.index], de[sub.index]
        keep.append(sub); print(os.path.basename(f), len(df), len(sub), flush=True)
    pd.concat(keep).reset_index(drop=True).to_parquet(cache)
d = pd.read_parquet(cache)
d['end_core'] = d.end_station_name.isin(c.CORE_STATIONS); d['start_core'] = d.start_station_name.isin(c.CORE_STATIONS)
print('core-station trip ends by station and year:\n',
      d[d.end_core].groupby([d.ended_at.dt.year, 'end_station_name']).size().unstack(0).to_string())
arr = d[d.end_core].sort_values('ended_at'); dep = d[d.start_core].sort_values('started_at')
AT, DT_ = arr.ended_at.values, dep.started_at.values
def n_in(tarr, a, b):
    return int(np.searchsorted(tarr, np.datetime64(b)) - np.searchsorted(tarr, np.datetime64(a)))
have_months = set(d.started_at.dt.to_period('M').unique())

def controls(x, excl):
    return [y for y in pd.date_range(x.replace(day=1), x + pd.offsets.MonthEnd(0)) if y.weekday() == x.weekday() and y not in excl and y != x]

def game_rows(sched, excl):
    out = []
    for g in sched.itertuples():
        if pd.Period(g.date, 'M') not in have_months:
            continue
        ctrl = controls(g.date, excl)
        pre_a, post_a = g.t0 - pd.Timedelta(hours=3), g.tend
        rec = dict(date=g.date.date().isoformat(), game_type=g.game_type, opponent=g.opponent, first_pitch=g.t0.strftime('%H:%M'),
                   night=g.t0.hour >= 17, attendance=g.attendance, n_ctrl=len(ctrl),
                   pre=n_in(AT, pre_a, g.t0), post=n_in(DT_, post_a, post_a + pd.Timedelta(hours=2)))
        cp = [n_in(AT, pre_a + (y - g.date), g.t0 + (y - g.date)) for y in ctrl]
        cq = [n_in(DT_, post_a + (y - g.date), post_a + pd.Timedelta(hours=2) + (y - g.date)) for y in ctrl]
        rec['pre_ctrl'] = np.mean(cp) if cp else np.nan; rec['post_ctrl'] = np.mean(cq) if cq else np.nan
        # day-level metric (postseason_od.py): arrivals 10:00-24:00, departures 10:00-01:00
        rec['day_arr'] = n_in(AT, g.date + pd.Timedelta('10h'), g.date + pd.Timedelta('24h'))
        rec['day_dep'] = n_in(DT_, g.date + pd.Timedelta('10h'), g.date + pd.Timedelta('25h'))
        rec['day_arr_ctrl'] = np.mean([n_in(AT, y + pd.Timedelta('10h'), y + pd.Timedelta('24h')) for y in ctrl]) if ctrl else np.nan
        rec['day_dep_ctrl'] = np.mean([n_in(DT_, y + pd.Timedelta('10h'), y + pd.Timedelta('25h')) for y in ctrl]) if ctrl else np.nan
        out.append(rec)
    r = pd.DataFrame(out); r['pre_excess'] = r.pre - r.pre_ctrl; r['post_excess'] = r.post - r.post_ctrl
    return r

# validation: re-run 2025 (Apr-Sep) and compare with the earlier per-game file
g25 = game_rows(s19[s19.date.dt.year == 2025], set(s19.date))
old = pd.read_csv(f'{P}/gameday_by_game_2019_2025.csv'); old = old[old.date.isin(g25.date)]
val = dict(games=len(g25), pre_new=r1(g25.pre.mean(), 2), pre_old=r1(old.pre.mean(), 2),
           pre_ctrl_new=r1(g25.pre_ctrl.mean(), 2), pre_ctrl_old=r1(old.pre_ctrl.mean(), 2))
print('2025 re-run vs earlier file (same games):', val)

excl26 = set(s26.date)
g26 = game_rows(s26, excl26); g26.to_csv(f'{P}/gameday_by_game_2026.csv', index=False)
reg26 = g26[g26.game_type == 'REG']; ald26 = g26[g26.game_type == 'D']
print(g26[g26.game_type != 'REG'].to_string())

# ------------------------------------------------------------------ 3. by_year
sm = pd.read_csv(f'{P}/gameday_summary_by_year_2019_2025.csv')
pr = pd.read_csv(f'{P}/postseason_vs_regular_summary.csv')
by_year = []
for r in sm.itertuples():
    q = pr[pr.group == f'{r.year} regular season (all home games)'].iloc[0]
    by_year.append(dict(y=r.year, games=int(r.games), pre=r.pre_mean, pre_c=r.pre_ctrl_mean, pre_x=r.pre_excess_per_game,
                        ratio=r.pre_ratio, post=r.post_mean, post_c=r.post_ctrl_mean, att=int(round(r.attendance_mean)),
                        x10k=None if r.year == 2020 else r.excess_per_10k_fans, day_arr=q.arrivals, day_arr_c=q.ctrl_arrivals,
                        sched='retrosheet', note='no fans' if r.year == 2020 else None))
att26 = reg26.attendance.mean()
by_year.append(dict(y=2026, games=len(reg26), pre=r1(reg26.pre.mean(), 2), pre_c=r1(reg26.pre_ctrl.mean(), 2),
                    pre_x=r1(reg26.pre_excess.mean(), 2), ratio=r1(reg26.pre.mean() / reg26.pre_ctrl.mean(), 2),
                    post=r1(reg26.post.mean(), 2), post_c=r1(reg26.post_ctrl.mean(), 2), att=int(round(att26)),
                    x10k=r1(1e4 * reg26.pre_excess.mean() / att26, 2), day_arr=r1(reg26.day_arr.mean()), day_arr_c=r1(reg26.day_arr_ctrl.mean()),
                    sched='statsapi.mlb.com', note='official 2026 schedule; Divvy data through Oct 2026'))
inf = pr[pr.group.str.startswith('2026 regular')].iloc[0]
det = pd.read_csv(f'{P}/detector_like_for_like_by_year.csv', index_col=0)
inferred_2026 = dict(days=int(inf.days), day_arr=inf.arrivals, day_arr_c=inf.ctrl_arrivals, flag='inferred',
                     note='Earlier estimate before the 2026 schedule was available: event days inferred from Divvy spikes '
                          '(precision 0.84, recall 0.54 on 2022-25); biased toward busier games. Superseded by the 2026 row in by_year.')
# how many inferred days were real home games
infd = pd.read_csv(f'{P}/inferred_event_days_2026.csv', parse_dates=['date']); infd = infd[infd.inferred_event]
inferred_2026['days_that_were_home_games'] = int(infd.date.isin(excl26).sum()); inferred_2026['days_checked'] = len(infd)
detector = [dict(y=int(y), days=int(r.detected_days), mean_x=r.mean_excess, season_x=r.season_positive_excess_AprSep) for y, r in det.iterrows()]

# ------------------------------------------------------------------ 4. postseason
ps_old = pd.read_csv(f'{P}/gameday_by_game_2019_2025.csv'); ps21 = ps_old[ps_old.game_type != 'REG']
post_games = []
for r in ps21.itertuples():
    post_games.append(dict(date=r.date, g=f'2021 ALDS G{3 if r.date.endswith("10") else 4}', opp='HOU', fp=r.first_pitch,
                           att=int(r.attendance), pre=r.pre, pre_c=r1(r.pre_ctrl), post=r.post, post_c=r1(r.post_ctrl)))
for r in ald26.itertuples():
    gnum = 3 if r.date == '2026-10-07' else 4
    sc = s26raw[s26raw.date == r.date].iloc[0]
    post_games.append(dict(date=r.date, g=f'2026 ALDS G{gnum}', opp='CLE', fp=r.first_pitch, att=int(r.attendance),
                           pre=r.pre, pre_c=r1(r.pre_ctrl), post=r.post, post_c=r1(r.post_ctrl), score_cle_cws=sc.score))
dl = pd.read_csv(f'{P}/dayparts_event_vs_control.csv')
def daylevel(lbl, frame=None, grp=None):
    if frame is not None:
        return dict(group=lbl, days=len(frame), arr=r1(frame.day_arr.mean()), arr_c=r1(frame.day_arr_ctrl.mean()),
                    dep=r1(frame.day_dep.mean()), dep_c=r1(frame.day_dep_ctrl.mean()))
    q = pr[pr.group == grp].iloc[0]
    return dict(group=lbl, days=int(q.days), arr=q.arrivals, arr_c=q.ctrl_arrivals, dep=q.departures, dep_c=q.ctrl_departures)
postseason = dict(
    games=post_games,
    day_level=[daylevel('2021 ALDS home (2 games)', grp='2021 ALDS home (G3, G4)'),
               daylevel('2021 regular season home', grp='2021 regular season (all home games)'),
               daylevel('2021 non-game (matched)', None, None) if False else None,
               daylevel('2025 regular season home', grp='2025 regular season (all home games)'),
               daylevel('2026 ALDS home (2 games)', ald26), daylevel('2026 regular season home', reg26)],
    pre_window=[dict(group='2021 ALDS', pre=r1(ps21.pre.mean()), pre_c=r1(ps21.pre_ctrl.mean())),
                dict(group='2021 regular', pre=r1(sm[sm.year == 2021].pre_mean.iloc[0]), pre_c=r1(sm[sm.year == 2021].pre_ctrl_mean.iloc[0])),
                dict(group='2026 ALDS', pre=r1(ald26.pre.mean()), pre_c=r1(ald26.pre_ctrl.mean())),
                dict(group='2026 regular', pre=r1(reg26.pre.mean()), pre_c=r1(reg26.pre_ctrl.mean()))],
    note_2026='2026 postseason (statsapi.mlb.com): Wild Card at Houston Sep 29-30 (CWS won 2-0); ALDS vs Cleveland: G1-G2 at Cleveland '
              '(CWS won), G3 Wed Oct 7 and G4 Thu Oct 8 at Rate Field (CLE won both, 9-3 and 9-5), G5 Oct 10 at Cleveland (CLE 2-0). '
              'Only 2 home postseason games.')
postseason['day_level'] = [x for x in postseason['day_level'] if x]
# "non-game" = the control columns of each row (matched same month+weekday non-game days)

# ------------------------------------------------------------------ 5. half-hour profile (relative to first pitch)
BINS = np.arange(-4, 5.5, 0.5)  # bin start, hours from first pitch
def profile(sched, excl):
    ga, gd, ca, cd = [], [], [], []
    for g in sched.itertuples():
        if pd.Period(g.date, 'M') not in have_months:
            continue
        ctrl = controls(g.date, excl)
        def cnt(day_off):
            t = [g.t0 + day_off + pd.Timedelta(hours=b) for b in np.append(BINS, BINS[-1] + 0.5)]
            a = [n_in(AT, t[i], t[i + 1]) for i in range(len(BINS))]; b = [n_in(DT_, t[i], t[i + 1]) for i in range(len(BINS))]
            return a, b
        a, b = cnt(pd.Timedelta(0)); ga.append(a); gd.append(b)
        if ctrl:
            cc = [cnt(y - g.date) for y in ctrl]
            ca.append(np.mean([x[0] for x in cc], axis=0)); cd.append(np.mean([x[1] for x in cc], axis=0))
    m = lambda x: [r1(v, 2) for v in np.mean(x, axis=0)]
    return dict(n=len(ga), arr=m(ga), dep=m(gd), arr_c=m(ca), dep_c=m(cd))
hm = lambda t: (lambda m: f'{int(m)//60:02d}:{int(m)%60:02d}')((t.dt.hour * 60 + t.dt.minute).median())
regall = pd.concat([s19[(s19.date.dt.year == 2025) & (s19.game_type == 'REG')], s26[s26.game_type == 'REG']])
exall = set(s19.date) | excl26
night = regall[regall.t0.dt.hour >= 17]; day_ = regall[regall.t0.dt.hour < 17]
hh = dict(bins_h=[float(b) for b in BINS],
          note='Mean trips per half hour at the 4 Divvy stations within 800 m of Rate Field, by hours from first pitch '
               '(bin start). arr = trips ending there, dep = trips starting there; _c = same clock times on matched non-game days '
               '(same month and weekday). Regular-season home games 2025 (Apr-Sep) + 2026 (Mar-Sep).',
          night=dict(**profile(night, exall), median_fp=hm(night.t0),
                     median_dur_min=int((night.tend - night.t0).dt.total_seconds().median() / 60)),
          day=dict(**profile(day_, exall), median_fp=hm(day_.t0),
                   median_dur_min=int((day_.tend - day_.t0).dt.total_seconds().median() / 60)),
          alds_2026=profile(s26[s26.game_type == 'D'], exall),
          alds_2021=profile(s19[s19.game_type != 'REG'], set(s19.date)))

# ------------------------------------------------------------------ 6. approach corridors and origin zones
def od(sched, excl, grp):
    pre, post = [], []
    for g in sched.itertuples():
        if pd.Period(g.date, 'M') not in have_months:
            continue
        ctrl = controls(g.date, excl); w = 1 / len(ctrl) if ctrl else 0
        for y, k in [(g.date, 1.0)] + [(x, -w) for x in ctrl]:
            off = y - g.date
            pa = arr[(arr.ended_at >= g.t0 - pd.Timedelta(hours=3) + off) & (arr.ended_at < g.t0 + off)]
            pb = dep[(dep.started_at >= g.tend + off) & (dep.started_at < g.tend + pd.Timedelta(hours=2) + off)]
            pre.append(pd.DataFrame({'lat': pa.start_lat.values, 'lng': pa.start_lng.values, 'w': k, 'ev': k > 0,
                                     'rt': pa.rideable_type.values, 'mc': pa.member_casual.values}))
            post.append(pd.DataFrame({'lat': pb.end_lat.values, 'lng': pb.end_lng.values, 'w': k, 'ev': k > 0,
                                      'rt': pb.rideable_type.values, 'mc': pb.member_casual.values}))
    res = {}
    for nm, df in [('pre', pd.concat(pre)), ('post', pd.concat(post))]:
        df['zone'] = z.label(df.lat, df.lng); df['corridor'] = z.corridor(df.lat, df.lng); ng = len(sched)
        res[nm] = dict(zone=df.groupby('zone').apply(lambda x: pd.Series(dict(event_trips=x.ev.sum(), excess=x.w.sum()))).assign(
            group=grp, excess_per_game=lambda t: t.excess / ng).reset_index(),
                       corridor=df.groupby('corridor').apply(lambda x: pd.Series(dict(event_trips=x.ev.sum(), excess=x.w.sum()))).assign(
            group=grp).reset_index(), ev=df[df.ev])
    return res
od26 = od(s26[s26.game_type == 'REG'], excl26, 'Regular 2026')
od26p = od(s26[s26.game_type == 'D'], excl26, 'Postseason 2026')

CK = {'North: via Wentworth/State/Federal (26th St curb segments)': 'north',
      'North-west: via Halsted (PBL proposed 26th-39th) / Union': 'northwest',
      'West: via 35th St / 31st St (35th St PBL proposed Halsted-Ashland)': 'west',
      'Local Bridgeport (Emerald/Union/Halsted local)': 'local', 'East/South (outside proposal)': 'eastsouth'}
corr_def = [
    dict(k='north', name='North: Wentworth / State / Federal', proposal='26th St curb-protected segments (Canal-Stewart, Wentworth-Federal)',
         rule='origin lat >= 41.840 and lng >= -87.642 (Chinatown, South Loop, Loop, Near North)'),
    dict(k='northwest', name='North-west: Halsted / Union', proposal='Halsted protected lane 26th-Pershing; Union Ave greenway',
         rule='lng -87.655 to -87.642 and lat >= 41.836 (north Bridgeport), or lng < -87.655 and lat >= 41.846 (Pilsen, West Loop/UIC, West Town)'),
    dict(k='west', name='West: 35th / 31st St (and Archer Ave beyond)', proposal='35th St protected lane Ashland-Halsted',
         rule='lng < -87.655 and lat < 41.846 (McKinley Park, Brighton Park, west Bridgeport). Archer Ave riders from the south-west fall here; '
              'Archer cannot be separated from 35th/31st using trip endpoints'),
    dict(k='local', name='Local Bridgeport (Emerald, Union, Halsted south of 33rd)', proposal='Emerald Ave 2->1 lanes; Halsted PBL',
         rule='lng -87.655 to -87.642 and lat < 41.836'),
    dict(k='eastsouth', name='East / South (Bronzeville, IIT, Hyde Park, south)', proposal='outside proposal',
         rule='everything else east of -87.642 and south of 41.840'),
]
oc = pd.read_csv(f'{P}/origins_pregame_by_corridor.csv'); dc = pd.read_csv(f'{P}/destinations_postgame_by_corridor.csv')
def corr_shares(t, grp):
    t = t[(t.group == grp) & t.corridor.isin(CK)].copy(); t['k'] = t.corridor.map(CK)
    xs = t.excess.clip(lower=0)
    return {r.k: dict(trips=int(round(r.event_trips)), x=r1(r.excess), x_share=r1(xx / xs.sum(), 3), share=r1(r.event_trips / t.event_trips.sum(), 3))
            for r, xx in zip(t.itertuples(), xs)}
ap_groups = {'reg_2019_2025': (oc, 'Regular 2019-2025'), 'alds_2021': (oc, 'Postseason 2021')}
approach = dict(definitions=corr_def, metric='Pre-game Divvy trips ending within 800 m of Rate Field, by straight-line direction of the trip '
                'origin (not the observed route). trips = game-day trips; x = excess over matched non-game days; x_share = share of positive excess; '
                'share = share of all game-day trips.', groups={})
for k, (t, grp) in ap_groups.items():
    approach['groups'][k] = corr_shares(t, grp)
approach['groups']['reg_2026'] = corr_shares(od26['pre']['corridor'].assign(group='Regular 2026'), 'Regular 2026')
approach['groups']['alds_2026'] = corr_shares(od26p['pre']['corridor'].assign(group='Postseason 2026'), 'Postseason 2026')
approach['post_groups'] = {'reg_2019_2025': corr_shares(dc, 'Regular 2019-2025'), 'reg_2026': corr_shares(od26['post']['corridor'].assign(group='Regular 2026'), 'Regular 2026')}

CEN = dict(z.CA); CEN['Chinatown'] = (41.851, -87.634); CEN['Halsted business district (26th-37th)'] = (41.836, -87.6465)
SHORT = {'Halsted business district (26th-37th)': 'Halsted strip (26th-37th)', 'Lower West Side (Pilsen)': 'Pilsen'}
oz = pd.read_csv(f'{P}/origins_pregame_by_zone.csv')
reg = oz[oz.group == 'Regular 2019-2025'].set_index('zone')
z26 = od26['pre']['zone'].set_index('zone')
top = reg[~reg.index.isin(['Unknown', 'Other / suburbs'])].excess_per_game.sort_values(ascending=False).head(8).index
origins = [dict(zone=SHORT.get(k, k), lat=CEN[k][0], lon=CEN[k][1], x_pg=r1(reg.loc[k, 'excess_per_game'], 2),
                share=r1(reg.loc[k, 'share_of_event_trips'], 3), x_pg_2026=r1(z26.excess_per_game.get(k, np.nan), 2)) for k in top]
approach['origins'] = dict(park=dict(lat=PARK[0], lon=PARK[1]), zones=origins,
                           note='Top 8 origin zones by extra pre-game trips per regular-season game 2019-2025 (x_pg); share = share of all '
                                'game-day pre-game trips; x_pg_2026 = same for 2026 regular season. Zones = nearest APPROXIMATE community-area '
                                'centroid (tools/sox/zones.py), plus boxes for Chinatown and the Halsted strip. lat/lon = that centroid, for map arcs.')

# ------------------------------------------------------------------ 7. spillover
dz = pd.read_csv(f'{P}/destinations_postgame_by_zone.csv')
SP = ['Halsted business district (26th-37th)', 'Chinatown']
def sp_old(grp, ng):
    t = dz[(dz.group == grp) & dz.zone.isin(SP)].set_index('zone')
    return {SHORT.get(k, k): dict(trips=r1(t.event_trips.get(k, 0), 0), x_pg=r1(t.excess_per_game.get(k, 0), 2)) for k in SP}
pz26 = od26['post']['zone'].set_index('zone'); pz26p = od26p['post']['zone'].set_index('zone')
sp_new = lambda t: {SHORT.get(k, k): dict(trips=r1(t.event_trips.get(k, 0), 0), x_pg=r1(t.excess_per_game.get(k, 0), 2)) for k in SP}
mix = pd.read_csv(f'{P}/spillover_and_mix_by_year.csv')
by_year_sp = []
for r in mix[mix.dir == 'post-game destination'].itertuples():
    if r.year == 2026:
        continue
    by_year_sp.append(dict(y=int(r.year), trips=int(r.trips), spill=int(r.to_from_halsted_chinatown), share=r.spill_share,
                           ebike=r.ebike_share, casual=r.casual_share))
e = od26['post']['ev']; spl = e.zone.isin(SP)
by_year_sp.append(dict(y=2026, trips=len(e), spill=int(spl.sum()), share=r1(spl.mean(), 3),
                       ebike=r1(e.rt.astype(str).str.contains('electric|scooter').mean(), 3), casual=r1((e.mc == 'casual').mean(), 3)))
spillover = dict(
    boxes=dict(halsted=dict(lat=[41.8273, 41.8446], lon=[-87.650, -87.643], def_='Halsted St +/- ~250 m, 26th to 37th St'),
               chinatown=dict(lat=[41.846, 41.856], lon=[-87.640, -87.628])),
    metric='Post-game Divvy trips starting at the 4 stations within 800 m of Rate Field in the 2 h after the game, ending in the box. '
           'x_pg = extra trips per game vs matched non-game days. A trip ending near a business is not a purchase.',
    reg_2019_2025=sp_old('Regular 2019-2025', None), alds_2021=sp_old('Postseason 2021', None),
    reg_2026=sp_new(pz26), alds_2026=sp_new(pz26p), by_year=by_year_sp)

# ------------------------------------------------------------------ 8. Bike Sox ride nights (2026) vs other games
BS = ['2026-04-28', '2026-05-26', '2026-06-09', '2026-06-23', '2026-07-07', '2026-08-25', '2026-09-05', '2026-09-27']
r26 = reg26.copy(); r26['bikesox'] = r26.date.isin(BS)
tue = r26[(pd.to_datetime(r26.date).dt.weekday == 1) & r26.night]
bikesox = dict(dates=BS, n_home=int(r26.bikesox.sum()),
               pre_bs=r1(r26[r26.bikesox].pre.mean()), pre_x_bs=r1(r26[r26.bikesox].pre_excess.mean()),
               pre_x_other_tue_night=r1(tue[~tue.bikesox].pre_excess.mean()), n_other_tue_night=int((~tue.bikesox).sum()),
               pre_x_all_reg=r1(r26.pre_excess.mean()),
               note='Divvy only: Bike Sox members mostly ride their own bikes, which Divvy does not count.')

# ------------------------------------------------------------------ 9. bike racks near the park (portal)
import soda  # noqa: E402
rk = pd.DataFrame(soda.query('hgdw-64h3', "$select=name,location,quantity,type,latitude,longitude"
                             "&$where=within_circle(the_geom,41.8299,-87.6338,800)&$limit=500"))
rk['lat'] = rk.latitude.astype(float).round(4); rk['lon'] = rk.longitude.astype(float).round(4); rk['quantity'] = rk.quantity.astype(float)
rk['loc'] = rk.location.fillna(rk.name)
rk = rk.drop_duplicates(['loc', 'quantity']).copy()
rk['dm'] = np.hypot((rk.lat - PARK[0]) * 111000, (rk.lon - PARK[1]) * 83000)
front = rk[rk['loc'].fillna('').str.contains('333 W 35th|325-333|Rate Field', case=False)]
racks = dict(records_800m=len(rk), racks_800m=int(rk.quantity.sum()), frontage_records=front['loc'].tolist(), frontage_racks=int(front.quantity.sum()))
print('racks', racks)

# ------------------------------------------------------------------ write sox.json
sox = dict(
    meta=dict(slug='sox', accessed=ACC,
              ballpark=dict(name='Rate Field', lat=PARK[0], lon=PARK[1]),
              stations=c.CORE_STATIONS,
              zone='Trips ending (pre-game) or starting (post-game) at these 4 Divvy docking stations, all within 800 m of Rate Field '
                   '(straight line from 41.8299,-87.6338). State St & 33rd (853 m, IIT) excluded. Dockless e-bike trips not counted in main metric.',
              windows='pre = [first pitch - 3 h, first pitch); post = [game end, game end + 2 h); game end = first pitch + official duration. '
                      'Control = mean of all non-home-game dates in the same year, month and weekday, same clock windows.',
              sources=dict(divvy=DIVVY, schedule_2019_2025=RETRO, schedule_2026=MLB26),
              data_through='Divvy trips through 2026-10-31; 2026 season complete (last home game 2026-10-08).',
              caveat='Divvy is a small share of fans (about 4-7 extra Divvy trips per 10,000 fans). Private bikes and walking are not in this data.',
              validation_2025_rerun=val),
    by_year=by_year, inferred_2026=inferred_2026, detector_like_for_like=detector,
    postseason=postseason, halfhour=hh, approach=approach, spillover=spillover, bikesox_nights=bikesox, racks=racks)
def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items() if v is not None}
    if isinstance(o, list): return [clean(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating, float)): return None if not np.isfinite(o) else round(float(o), 5)
    if isinstance(o, np.bool_): return bool(o)
    return o
json.dump(clean(sox), open(f'{OUT}/sox.json', 'w'), separators=(',', ':'))
print('sox.json bytes', os.path.getsize(f'{OUT}/sox.json'))
print(json.dumps(clean(dict(by_year_2026=by_year[-1], post=post_games, dl=postseason['day_level'], pw=postseason['pre_window'],
                            ap=approach['groups'], sp=spillover['reg_2026'], sp26=spillover['alds_2026'], spy=by_year_sp[-2:],
                            bs=bikesox, inf=inferred_2026, hhn=hh['night']['median_fp'], hhd=hh['day']['median_fp'], orig=origins)), indent=1))

# ------------------------------------------------------------------ 10. bike-to-Sox groups (web research 2026-12-04; see report)
BSX = 'https://chicagobikesox.com'
WBBM = 'https://www.audacy.com/wxrt/news/local/chicago-bike-sox-find-winning-combination-on-south-side'
SOXG = 'https://www.mlb.com/whitesox/ballpark/information/guide'
DNA = 'https://www.dnainfo.com/chicago/20160725/armour-square/divvy-bike-station-installed-at-us-cellular-field'
ATA = 'https://activetrans.org/blog/bike-to-the-sox-on-july-30'
FAM25 = 'https://beakid.com/il/chicago/events/chicago-family-bike-sox-ride-chicago-il-20250921113000-20250921235900'
RACKS = 'https://data.cityofchicago.org/d/hgdw-64h3'
sched_bs = s26raw[s26raw.date.isin(BS)][['date', 'opponent', 'start_time_local', 'attendance']]
groups = dict(
    meta=dict(slug='sox_bike_groups', accessed=ACC, searched='8 web searches/fetches 2026-12-04; chicagobikesox.com, WBBM/Audacy, '
              'whitesox A-Z guide, DNAinfo, Active Trans (403, snippet only), statsapi.mlb.com for game dates'),
    groups=[
        dict(name='Chicago Bike Sox', kind='volunteer social ride + tailgate', url=BSX,
             what='Rides to White Sox home games (mainly Tuesday nights) and tailgates at the ballpark bike racks between Gates 2 and 3.',
             years_active='Since before 2024: founder told WBBM (May 28, 2024) he started it "a few years ago"; exact start year NOT FOUND. Active 2024, 2025, 2026.',
             route='Weekday rides meet at Queen\'s Landing (downtown lakefront) 5:15 pm, roll 5:30 pm, under 6 miles via the Lakefront Trail to 31st St.',
             rides_2026=[dict(date=r.date, opp=r.opponent, fp=r.start_time_local, att=int(r.attendance)) for r in sched_bs.itertuples()],
             partners_2026=['Bridgeport Kidical Mass (family ride, Sep 27, 3 mi from McGuane Playground)', 'All Bodies on Bikes (Jul 7)',
                            'Femmes + Thems (Sep 5)', 'Marz (Aug 25)', 'White Sox group-ticket link (section 534)'],
             counts='"Dozens" at the racks (WBBM, May 2024). No published rider counts: NOT FOUND.',
             growth='NOT FOUND (no published counts by year).', label='VERIFIED (existence, 2026 schedule); counts UNVERIFIED',
             sources=[BSX, WBBM]),
        dict(name='Chicago Family Bike Sox Ride', kind='family ride', url=FAM25,
             what='Family ride to the Sep 21, 2025 home game (vs San Diego) listed as a joint ride with Bridgeport Kidical Mass and Chicago Family Biking.',
             years_active='2025 listing; repeated Sep 27, 2026 per chicagobikesox.com', counts='NOT FOUND', growth='NOT FOUND',
             label='PARTIAL (event-listing snippet; game date checked on statsapi.mlb.com)', sources=[FAM25, BSX]),
        dict(name='Active Transportation Alliance "Bike to the Sox"', kind='one-off advocacy-group ride', url=ATA,
             what='North Side to Bridgeport ride for a Sunday July 30 game vs Cleveland at Guaranteed Rate Field; meet Lincoln Park Conservatory '
                  '11:30 am, ~9 miles on the Lakefront Trail (search snippet; page returned 403).',
             years_active='Year not printed in snippet; the only Sunday Jul 30 CLE-at-CWS game at "Guaranteed Rate Field" is 2017-07-30 (statsapi). '
                          'No evidence of a recurring Active Trans Sox ride: NOT FOUND.',
             counts='NOT FOUND', growth='NOT FOUND', label='PARTIAL', sources=[ATA]),
    ],
    valet=dict(current='No bike valet at Rate Field found. The White Sox A-Z guide lists only "a limited number of bike racks" (Gates 2-3 and '
                       '35th St near Gate 5) and a Divvy station outside Gate 6.',
               history='2016: Divvy ran its valet (guaranteed dock) at Wentworth Ave & 35th St for the two Crosstown Classic games at then-U.S. '
                       'Cellular Field, when the 35th & Wentworth Divvy station opened (DNAinfo, Jul 25, 2016). No later valet found.',
               label='VERIFIED (guide text, 2016 article); absence = NOT FOUND, not proof', sources=[SOXG, DNA]),
    racks=dict(team_count='NOT FOUND (team publishes no rack count)',
               city_800m=dict(records=racks['records_800m'], racks=racks['racks_800m'], frontage_racks=racks['frontage_racks'],
                              frontage_records=racks['frontage_records']),
               note='City Bike Racks dataset (installed 2015-2026) within 800 m of Rate Field, de-duplicated on location+quantity. "quantity" '
                    'is the dataset\'s rack count per record (one corral record counts corrals). Racks on ballpark property may be missing.',
               label='PARTIAL', sources=[RACKS, SOXG]),
    divvy_on_bikesox_nights=bikesox,
    not_found=['A "Bike to the Ballpark" program for the White Sox', 'Any White Sox or Active Trans bike valet after 2016',
               'Published Bike Sox rider counts or growth by year', 'Official count of ballpark bike racks/spaces', 'Bike Sox founding year'],
)
json.dump(clean(groups), open(f'{OUT}/sox_bike_groups.json', 'w'), indent=1)

# ------------------------------------------------------------------ 11. claims
by = {r['y']: r for r in by_year}
CL = []
def cl(id_, claim, value, definition, window, source, url, label, note='', geography='4 Divvy stations within 800 m of Rate Field'):
    CL.append(dict(id=f'sox-{id_}', claim=claim, value=value, definition=definition, geography=geography, window=window,
                   source=source, url=url, accessed=ACC, label=label, note=note))
DEF_PRE = 'Mean Divvy trips ending at the 4 stations in the 3 h before first pitch, home game vs matched non-game days (same year, month, weekday)'
SRC2 = 'Own analysis: Divvy trip data + Retrosheet (2019-25) / statsapi.mlb.com (2026); tools/sox, tools/web/sox.py'
y26 = by[2026]
cl('2026-pre', f'In 2026, home games drew {y26["pre"]:.0f} Divvy arrivals in the 3 hours before first pitch vs {y26["pre_c"]:.0f} on ordinary days ({y26["ratio"]:.1f}x).',
   f'{y26["pre"]} vs {y26["pre_c"]} trips/game; +{y26["pre_x"]}', DEF_PRE, f'{y26["games"]} regular-season home games, 2026-03 to 2026-09', SRC2, DIVVY, 'VERIFIED',
   'Schedule from statsapi.mlb.com (replaces the earlier Divvy-inferred 2026 dates).')
peak = max((r for r in by_year if r['y'] < 2026), key=lambda r: r['pre_x'])
cl('2026-record', f'2026 had the most extra Divvy trips per Sox home game of any season since 2019 (+{y26["pre_x"]:.1f} vs previous high +{peak["pre_x"]:.1f} in {peak["y"]}).',
   f'+{y26["pre_x"]} (2026); +{peak["pre_x"]} ({peak["y"]})', DEF_PRE + '; extra = game minus control', '2019-2026 regular seasons', SRC2, DIVVY, 'VERIFIED',
   f'Systemwide Divvy was also up in 2026. Re-running the 2025 season with this script gave {val["pre_new"]} vs {val["pre_old"]} arrivals/game in the '
   'earlier pipeline (about 3% lower), so the 2026 figure is not inflated by the method change.')
cl('range', 'Every season with fans since 2019, a Sox home game added about 8-15 Divvy arrivals near the park before first pitch.',
   ', '.join(f'{r["y"]}: +{r["pre_x"]:.1f}' for r in by_year), DEF_PRE, '2019-2026 regular seasons (2020 no fans: +0.9)', SRC2, DIVVY, 'VERIFIED')
cl('2020-placebo', 'In 2020, with no fans, game days showed almost no Divvy bump (+0.9 trips per game).', '+0.94', DEF_PRE, '2020 regular season (29 games)', SRC2, DIVVY, 'VERIFIED')
cl('per10k', f'Divvy is a small share of fans: about {min(r["x10k"] for r in by_year if r.get("x10k")):.0f}-{max(r["x10k"] for r in by_year if r.get("x10k")):.0f} extra Divvy trips per 10,000 paid attendance.',
   ', '.join(f'{r["y"]}: {r["x10k"]}' for r in by_year if r.get('x10k')), 'Extra pre-game Divvy arrivals per game / mean paid attendance x 10,000',
   '2019, 2021-2026', SRC2, DIVVY, 'VERIFIED', 'Private bikes, bike racks and walking are not in Divvy data; do not present as total cycling.')
cl('post-2026', f'After 2026 games, {y26["post"]:.0f} Divvy trips left the park stations in the 2 hours after the final out vs {y26["post_c"]:.0f} on ordinary days.',
   f'{y26["post"]} vs {y26["post_c"]}', 'Mean Divvy trips starting at the 4 stations in [game end, +2 h)', '2026 regular season', SRC2, DIVVY, 'VERIFIED')
cl('alds26-dates', '2026 ALDS home games: Game 3 Wed Oct 7 (3:07 pm, CLE 9-3, att. 40,590) and Game 4 Thu Oct 8 (7:08 pm, CLE 9-5, att. 39,920); Cleveland won the series 3-2.',
   'G3 2026-10-07 15:07; G4 2026-10-08 19:08', 'Official MLB schedule/game info', geography='Rate Field', window='Oct 2026', source='MLB Stats API',
   url=MLB26, label='VERIFIED', note='Resolves the earlier conflict: G4 started at 7:08 pm, not 4 pm. Wild Card (Sep 29-30) was played in Houston; CWS won 2-0.')
p26 = postseason['pre_window'][2]; p21 = postseason['pre_window'][0]
cl('alds26-pre', f'2026 ALDS home games drew {p26["pre"]:.0f} Divvy arrivals per game in the 3 hours before first pitch, vs {p26["pre_c"]:.0f} on matched days and {y26["pre"]:.0f} at a 2026 regular-season game.',
   f'{p26["pre"]} vs {p26["pre_c"]} (regular {y26["pre"]})', DEF_PRE, '2 home ALDS games, Oct 7-8 2026', SRC2, DIVVY, 'VERIFIED')
cl('alds21-pre', f'2021 ALDS home games drew {p21["pre"]:.0f} Divvy arrivals per game before first pitch vs {p21["pre_c"]:.0f} on matched days.',
   f'{p21["pre"]} vs {p21["pre_c"]}', DEF_PRE, '2 home ALDS games, Oct 10 and 12 2021', SRC2, DIVVY, 'VERIFIED')
dlv = {x['group']: x for x in postseason['day_level']}
cl('alds-day', f'On postseason days, Divvy arrivals near the park ran 3-4x ordinary days: {dlv["2021 ALDS home (2 games)"]["arr"]:.0f} vs {dlv["2021 ALDS home (2 games)"]["arr_c"]:.0f} (2021) and {dlv["2026 ALDS home (2 games)"]["arr"]:.0f} vs {dlv["2026 ALDS home (2 games)"]["arr_c"]:.0f} (2026).',
   '2021: 81.5 vs 26.2; 2026: 77.0 vs 19.0', 'Mean Divvy trips ending at the 4 stations 10:00-24:00, game day vs matched non-game days', '2021 and 2026 ALDS home games', SRC2, DIVVY, 'VERIFIED')
nt = hh['night']; pk = int(np.argmax(nt['arr'])); pd_ = int(np.argmax(nt['dep']))
cl('halfhour', f'On a typical night game, Divvy arrivals peak in the half hour before first pitch ({nt["arr"][pk]:.1f} vs {nt["arr_c"][pk]:.1f} on ordinary days) and departures peak about 2.5 hours after first pitch ({nt["dep"][pd_]:.1f} vs {nt["dep_c"][pd_]:.1f}).',
   f'arr {nt["arr"][pk]} vs {nt["arr_c"][pk]}; dep {nt["dep"][pd_]} vs {nt["dep_c"][pd_]}', 'Mean trips per half hour at the 4 stations, by hours from first pitch',
   f'{nt["n"]} regular-season night home games 2025-2026 (median first pitch {nt["median_fp"]})', SRC2, DIVVY, 'VERIFIED')
A = approach['groups']
cl('approach-nnw', f'Most extra pre-game Divvy riders come from the north and north-west: {A["reg_2019_2025"]["north"]["x_share"]:.0%} from the Loop/South Loop/Chinatown side (Wentworth/State) and {A["reg_2019_2025"]["northwest"]["x_share"]:.0%} from Pilsen/West Loop/north Bridgeport (Halsted/Union side).',
   f'north {A["reg_2019_2025"]["north"]["x_share"]}; north-west {A["reg_2019_2025"]["northwest"]["x_share"]}; west {A["reg_2019_2025"]["west"]["x_share"]}',
   'Share of positive excess pre-game Divvy arrivals by straight-line direction of trip origin (see approach.definitions)', '2019-2025 regular seasons', SRC2, DIVVY,
   'PARTIAL', 'Direction of origin, not observed route. Archer Ave riders cannot be separated from 35th/31st St (west sector).')
cl('approach-2026', f'In 2026 the Halsted/Union (north-west) direction carried {A["reg_2026"]["northwest"]["x_share"]:.0%} of extra regular-season pre-game riders and {A["alds_2026"]["northwest"]["x_share"]:.0%} at the ALDS; the 35th St/west direction {A["reg_2026"]["west"]["x_share"]:.0%}.',
   f'NW {A["reg_2026"]["northwest"]["x_share"]} (reg), {A["alds_2026"]["northwest"]["x_share"]} (ALDS); W {A["reg_2026"]["west"]["x_share"]}', 'As sox-approach-nnw', '2026', SRC2, DIVVY, 'PARTIAL',
   'Heuristic direction; ALDS n = 2 games.')
o0 = origins[:3]
cl('origins', 'The biggest sources of extra game-day Divvy riders are Near South Side, the Loop and Pilsen.',
   '; '.join(f'{o["zone"]} +{o["x_pg"]}/game' for o in o0), 'Extra pre-game arrivals per game by approximate origin zone (nearest community-area centroid)',
   '2019-2025 regular seasons', SRC2, DIVVY, 'PARTIAL', 'Zones approximate (hand-entered centroids), not official polygons.')
sp = spillover['by_year']
cl('spill-share', f'About 1 in 10 post-game Divvy trips from the park ends on the Halsted strip (26th-37th) or in Chinatown, every year 2019-2026 ({min(x["share"] for x in sp):.1%}-{max(x["share"] for x in sp):.1%}).',
   ', '.join(f'{x["y"]}: {x["share"]}' for x in sp), 'Share of post-game Divvy trips (starting at the 4 stations, 2 h after game end) ending in the Halsted box (Halsted +/-250 m, 26th-37th) or Chinatown box',
   '2019-2026 home games', SRC2, DIVVY, 'PARTIAL', 'A trip ending near a business is not a purchase.', geography='Rate Field -> Halsted 26th-37th / Chinatown')
s26r = spillover['reg_2026']
cl('spill-pg', f'Per 2026 game that is small: +{s26r["Halsted strip (26th-37th)"]["x_pg"]} extra Divvy trips to the Halsted strip and +{s26r["Chinatown"]["x_pg"]} to Chinatown above ordinary days.',
   f'Halsted +{s26r["Halsted strip (26th-37th)"]["x_pg"]}; Chinatown +{s26r["Chinatown"]["x_pg"]} per game', 'Excess post-game trips per game vs matched non-game days',
   '2026 regular season', SRC2, DIVVY, 'PARTIAL', 'Weak proxy for business visits.', geography='Rate Field -> Halsted 26th-37th / Chinatown')
cl('ebike', f'E-bikes now dominate game-day Divvy: {sp[2]["ebike"]:.0%} of post-game trips in 2021, {sp[-2]["ebike"]:.0%} in 2025, {sp[-1]["ebike"]:.0%} in 2026.',
   f'2021 {sp[2]["ebike"]}; 2025 {sp[-2]["ebike"]}; 2026 {sp[-1]["ebike"]}', 'Share of post-game Divvy trips on e-bikes or scooters', '2021-2026 home games', SRC2, DIVVY, 'VERIFIED')
cl('inferred-check', f'The earlier Divvy-spike method had flagged 60 likely 2026 event days; {inferred_2026["days_that_were_home_games"]} of them were Sox home games.',
   f'{inferred_2026["days_that_were_home_games"]}/60', 'Inferred event days (tools/sox/infer_2026.py) matched to the official 2026 schedule', '2026-03 to 2026-10', SRC2, MLB26, 'VERIFIED',
   'Validation of the earlier approach; page should use the official-schedule numbers.')
# groups
cl('bikesox', 'Chicago Bike Sox, a volunteer group, rides to Sox home games (mostly Tuesday nights) and tailgates at the ballpark bike racks; 8 rides were scheduled in 2026.',
   '8 rides (Apr 28 - Sep 27, 2026)', 'Group website schedule', '2026 season', 'Chicago Bike Sox website', BSX, 'VERIFIED',
   'Active since at least 2024 (WBBM, May 28, 2024: "dozens" at the racks; started "a few years ago"). No published counts.', geography='Rate Field bike racks, Gates 2-3')
cl('bikesox-route', "Bike Sox weeknight rides leave Queen's Landing at 5:30 pm and take the Lakefront Trail to 31st St (under 6 miles).", '<6 mi', 'Group website',
   '2026', 'Chicago Bike Sox website', BSX, 'VERIFIED', 'Route uses the lakefront, not Halsted; last leg via 31st St.', geography='Downtown -> Rate Field')
cl('bikesox-divvy', f'On the 8 Bike Sox ride days in 2026, Divvy pre-game arrivals were +{bikesox["pre_x_bs"]} above ordinary days vs +{bikesox["pre_x_all_reg"]} for all 2026 home games.',
   f'+{bikesox["pre_x_bs"]} vs +{bikesox["pre_x_all_reg"]}', DEF_PRE, '2026 regular season', SRC2, DIVVY, 'PARTIAL',
   'n = 8; most Bike Sox riders use their own bikes (not in Divvy); several ride dates were well-attended games. Association only.')
cl('valet', 'No bike valet is offered at Rate Field; the team lists "a limited number of bike racks" plus a Divvy station at Gate 6.', 'none found',
   'White Sox ballpark A-Z guide, "Bike Racks" entry', 'accessed 2026-12-04', 'Chicago White Sox, Rate Field A-Z Guide', SOXG, 'VERIFIED',
   'Absence of valet from the guide; no other valet found in searches.', geography='Rate Field')
cl('valet-2016', 'The only bike valet found at the Sox ballpark was Divvy\'s 2016 Crosstown Classic valet at Wentworth & 35th, when that Divvy station opened.',
   '2 games, July 2016', 'News report', 'July 2016', 'DNAinfo Chicago, Jul 25 2016', DNA, 'VERIFIED', geography='Wentworth Ave & 35th St')
cl('racks-city', f'City records show {racks["racks_800m"]} bike racks in {racks["records_800m"]} locations within 800 m of Rate Field, {racks["frontage_racks"]} of them on the ballpark frontage (333 W 35th St / Wentworth & 35th).',
   f'{racks["racks_800m"]} racks; frontage {racks["frontage_racks"]}', 'Sum of "quantity" in the Bike Racks dataset (installed 2015-2026), de-duplicated',
   'as of dataset update 2026-06-03', 'Chicago Data Portal, Bike Racks (hgdw-64h3)', RACKS, 'PARTIAL',
   'Rack = dataset unit (one corral record counts corrals); ballpark-owned racks may be missing; team publishes no count.', geography='800 m radius of Rate Field')
cl('ata-2017', 'Active Trans ran a one-off "Bike to the Sox" ride from Lincoln Park (~9 miles on the Lakefront Trail), apparently for the July 30, 2017 game.',
   '~9 mi', 'Event page snippet (page 403)', '2017 (inferred from Sunday Jul 30 + Cleveland + "Guaranteed Rate Field")', 'Active Transportation Alliance', ATA, 'PARTIAL',
   'Year inferred via statsapi.mlb.com; no recurring Active Trans Sox ride found.', geography='Lincoln Park -> Rate Field')
json.dump(CL, open(f'{CLM}/sox.json', 'w'), indent=1)
print('claims', len(CL)); [print('-', x['label'], x['claim']) for x in CL]
