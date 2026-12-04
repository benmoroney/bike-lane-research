"""Build White Sox home-game schedule (2019-2025) from Retrosheet event files.
Source: https://github.com/chadwickbureau/retrosheet (seasons/<yr>/<yr>CHA.EVA, <yr>AL*.EVE, GL<yr>.TXT)
Usage: python -I build_schedule.py <retrosheet_seasons_dir> <out_csv>
Output columns: date,game_type,opponent,start_time_local,daynight,site,duration_min,attendance
"""
import sys, glob, os, csv, datetime as dt
src, out = sys.argv[1], sys.argv[2]
rows = {}
for y in range(2019, 2026):
    files = glob.glob(os.path.join(src, str(y), f"{y}CHA.EVA")) + glob.glob(os.path.join(src, str(y), f"{y}AL*.EVE"))
    for f in files:
        gtype = 'REG' if f.endswith('CHA.EVA') else os.path.basename(f)[4:8]
        cur = None
        for line in open(f, encoding='latin-1'):
            p = line.rstrip('\n').split(',')
            if p[0] == 'id':
                cur = {'id': p[1], 'game_type': gtype} if p[1].startswith('CHA') else None
                if cur: rows[p[1]] = cur
            elif cur and p[0] == 'info':
                cur[p[1]] = p[2] if len(p) > 2 else ''
    # gamelogs for duration/attendance
    gl = os.path.join(src, str(y), f"GL{y}.TXT")
    if os.path.exists(gl):
        for r in csv.reader(open(gl, encoding='latin-1')):
            if r[6] == 'CHA':
                gid = f"CHA{r[0]}{r[1]}"
                if gid in rows:
                    rows[gid]['duration_min'] = r[18]; rows[gid]['attendance_gl'] = r[17]
out_rows = []
for gid, r in sorted(rows.items()):
    d = r['date'].replace('/', '-')
    st = r.get('starttime', '')
    try:
        t = dt.datetime.strptime(st, '%I:%M%p').strftime('%H:%M')
    except ValueError:
        t = ''
    out_rows.append(dict(game_id=gid, date=d, game_type=r['game_type'], opponent=r.get('visteam'),
                         start_time_local=t, daynight=r.get('daynight'), site=r.get('site'),
                         duration_min=r.get('duration_min') or r.get('timeofgame', ''),
                         attendance=r.get('attendance') or r.get('attendance_gl', '')))
with open(out, 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(out_rows[0].keys())); w.writeheader(); w.writerows(out_rows)
print(len(out_rows), 'home games written')
