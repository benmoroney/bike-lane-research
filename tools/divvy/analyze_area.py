"""Aggregate Divvy trips for the Bridgeport / Armour Square / Chinatown study area.

python3 -I tools/divvy/analyze_area.py PARQUET_DIR OUT_DIR

Writes small CSV aggregates to OUT_DIR (one pass over every normalized parquet):
  monthly.csv          month x scope(city/area_either/area_start/area_end/area_both/brief_bbox_either)
                       x rideable_type x member_casual -> trips
  daily.csv            date -> city trips, area_either trips
  od_pairs_by_year.csv year x start_label x end_label (area-touching trips) -> trips
  corridor_candidates.csv  year x corridor -> trips whose endpoints are consistent with
                       travel along that corridor (straight-line heuristic; see README)
  demographics_2019.csv    scope x member_casual x gender x age_band -> trips (2019 only)
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import divvy_loader as dl  # noqa: E402

# Street centerlines (approximate) used by the corridor heuristic.
NS = {"Halsted/Emerald (~800 W)": -87.6464}
EW = {"26th St": 41.8446, "31st St": 41.8380, "35th St": 41.8308}
AREA_LAT = (41.8225, 41.8480)
AREA_LNG = (-87.6650, -87.6290)


def label(name, lat, lng):
    out = name.astype("string").copy()
    miss = out.isna()
    out[miss] = ("[no station ~" + lat[miss].round(2).astype(str) + ","
                 + lng[miss].round(2).astype(str) + "]")
    return out


def corridor_flags(df):
    f = {}
    slat, slng, elat, elng = (df[c].to_numpy(float) for c in
                              ["start_lat", "start_lng", "end_lat", "end_lng"])
    lo_lat, hi_lat = np.minimum(slat, elat), np.maximum(slat, elat)
    lo_lng, hi_lng = np.minimum(slng, elng), np.maximum(slng, elng)
    for k, x in NS.items():
        f[k] = ((np.abs(slng - x) <= 0.006) & (np.abs(elng - x) <= 0.006)
                & (hi_lat - lo_lat >= 0.01)
                & (lo_lat <= AREA_LAT[1]) & (hi_lat >= AREA_LAT[0]))
    for k, y in EW.items():
        f[k] = ((np.abs(slat - y) <= 0.004) & (np.abs(elat - y) <= 0.004)
                & (hi_lng - lo_lng >= 0.01)
                & (lo_lng <= AREA_LNG[1]) & (hi_lng >= AREA_LNG[0]))
    return f


def main(pq, out):
    os.makedirs(out, exist_ok=True)
    monthly, daily, od, corr, demo = [], [], [], [], []
    for f in sorted(glob.glob(os.path.join(pq, "*.parquet"))):
        df = pd.read_parquet(f)
        df = df[df.started_at.notna()]
        df = df[(df.started_at >= "2019-01-01")]
        df["month"] = df.started_at.dt.to_period("M").astype(str)
        df["date"] = df.started_at.dt.date
        si = dl.in_area(df.start_lat, df.start_lng)
        ei = dl.in_area(df.end_lat, df.end_lng)
        bi = (dl.in_area(df.start_lat, df.start_lng, dl.BRIEF_BBOX)
              | dl.in_area(df.end_lat, df.end_lng, dl.BRIEF_BBOX))
        scopes = {"city": np.ones(len(df), bool), "area_either": si | ei,
                  "area_start": si, "area_end": ei, "area_both": si & ei,
                  "brief_bbox_either": bi}
        for s, m in scopes.items():
            g = (df[m].groupby(["month", "rideable_type", "member_casual"], dropna=False)
                 .size().rename("trips").reset_index())
            g["scope"] = s
            monthly.append(g)
        d = pd.DataFrame({"date": df.date, "city": 1, "area_either": (si | ei).astype(int)})
        daily.append(d.groupby("date").sum().reset_index())

        a = df[si | ei].copy()
        a["year"] = a.started_at.dt.year
        a["start_label"] = label(a.start_station_name, a.start_lat, a.start_lng)
        a["end_label"] = label(a.end_station_name, a.end_lat, a.end_lng)
        od.append(a.groupby(["year", "start_label", "end_label"]).size()
                  .rename("trips").reset_index())

        df["year"] = df.started_at.dt.year
        for k, m in corridor_flags(df).items():
            g = df[m].groupby(["year", "rideable_type", "member_casual"]).size() \
                .rename("trips").reset_index()
            g["corridor"] = k
            corr.append(g)

        if df.birthyear.notna().any():
            age = df.started_at.dt.year - df.birthyear
            band = pd.cut(age, [0, 17, 24, 34, 44, 54, 64, 120],
                          labels=["<18", "18-24", "25-34", "35-44", "45-54", "55-64", "65+"])
            df["age_band"] = band.astype("string").fillna("unknown")
            df["gender"] = df.gender.fillna("unknown")
            for s in ["city", "area_either", "area_start"]:
                m = scopes[s]
                g = df[m].groupby(["member_casual", "gender", "age_band"]).size() \
                    .rename("trips").reset_index()
                g["scope"] = s
                demo.append(g)
        print(os.path.basename(f), len(df), int((si | ei).sum()), flush=True)

    pd.concat(monthly).groupby(["month", "scope", "rideable_type", "member_casual"],
                               dropna=False).trips.sum().reset_index() \
        .to_csv(os.path.join(out, "monthly.csv"), index=False)
    pd.concat(daily).groupby("date").sum().reset_index() \
        .to_csv(os.path.join(out, "daily.csv"), index=False)
    o = pd.concat(od).groupby(["year", "start_label", "end_label"]).trips.sum().reset_index()
    o = o[o.trips >= 20]  # keep the file small; drop rare pairs
    o.sort_values(["year", "trips"], ascending=[True, False]) \
        .to_csv(os.path.join(out, "od_pairs_by_year.csv"), index=False)
    pd.concat(corr).groupby(["year", "corridor", "rideable_type", "member_casual"]) \
        .trips.sum().reset_index().to_csv(os.path.join(out, "corridor_candidates.csv"),
                                          index=False)
    pd.concat(demo).groupby(["scope", "member_casual", "gender", "age_band"], dropna=False) \
        .trips.sum().reset_index().to_csv(os.path.join(out, "demographics_2019.csv"),
                                          index=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
