"""Extract Divvy trips touching the Rate Field area + daily systemwide counts.
Reuses the normalized parquets written by tools/divvy/divvy_loader.py.
Usage: python3 -I extract_ballpark_trips.py PARQUET_DIR OUT_DIR
Writes OUT_DIR/ballpark_trips.parquet (trips whose start OR end is within 3 km of Rate Field,
March-November 2019-2026) and OUT_DIR/daily_system.csv (date -> systemwide trips).
"""
import sys, os, glob
import numpy as np, pandas as pd
PARK = (41.8299, -87.6338)  # Rate Field (approx. center of the ballpark, 333 W 35th St)
M_LAT, M_LNG = 111_000, 83_000  # metres per degree at 41.8 N

def dist_m(lat, lng):
    return np.hypot((lat - PARK[0]) * M_LAT, (lng - PARK[1]) * M_LNG)

pq, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
keep, daily = [], []
for f in sorted(glob.glob(os.path.join(pq, '*.parquet'))):
    df = pd.read_parquet(f, columns=['started_at', 'ended_at', 'rideable_type', 'member_casual',
                                      'start_station_name', 'end_station_name',
                                      'start_lat', 'start_lng', 'end_lat', 'end_lng'])
    df = df[df.started_at.dt.month.between(3, 11) & (df.started_at.dt.year >= 2019)]
    if df.empty:
        continue
    daily.append(df.groupby(df.started_at.dt.date).size())
    ds, de = dist_m(df.start_lat, df.start_lng), dist_m(df.end_lat, df.end_lng)
    sub = df[(ds < 3000) | (de < 3000)].copy()
    sub['d_start'], sub['d_end'] = ds[sub.index], de[sub.index]
    keep.append(sub)
    print(os.path.basename(f), len(df), len(sub), flush=True)
pd.concat(keep).reset_index(drop=True).to_parquet(os.path.join(out, 'ballpark_trips.parquet'))
d = pd.concat(daily).groupby(level=0).sum().rename('system_trips')
d.index.name = 'date'; d.to_csv(os.path.join(out, 'daily_system.csv'))
