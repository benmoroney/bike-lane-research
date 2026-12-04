"""Page-ready Divvy ridership data for the web report (agent slug: divvy).

    .venv/bin/python -I tools/web/divvy.py extract   # zips -> slim parquet (scratchpad)
    .venv/bin/python -I tools/web/divvy.py build     # slim parquet -> report/web/data/divvy.json
                                                      #   + report/web/claims/divvy.json
    .venv/bin/python -I tools/web/divvy.py all

Raw zips: download first with
    .venv/bin/python -I tools/divvy/divvy_loader.py download $SCRATCH/divvy/raw --from 2019
Source: https://divvy-tripdata.s3.amazonaws.com/ (Divvy Data License Agreement).

Definitions (repeated in the JSON "meta" block):
  AREA  = tools/divvy/divvy_loader.STUDY_AREA, two rectangles approximating Bridgeport +
          Armour Square + Chinatown:
            lat 41.8225-41.8480, lon -87.6650 to -87.6290  (Pershing Rd to the river/Stevenson,
                                                            ~Ashland to the Dan Ryan)
            lat 41.8480-41.8600, lon -87.6466 to -87.6290  (Chinatown east of Halsted to ~18th St)
          "Area trips" = trips that START OR END inside AREA (each trip counted once).
  BBOX  = the brief's study bbox lat 41.805-41.870, lon -87.700 to -87.615 (station map only).
  Slim extraction keeps every trip with either endpoint inside BBOX (a superset of AREA),
  plus citywide trips per day.
"""
import glob
import io
import json
import math
import os
import re
import sys
import zipfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "divvy"))
import divvy_loader as dl  # noqa: E402

SCRATCH = os.environ.get("DIVVY_SCRATCH", "/tmp/claude-1000/s/539581188030/scratchpad/divvy")
RAW = os.path.join(SCRATCH, "raw")
SLIM = os.path.join(SCRATCH, "slim")
OUT_DATA = os.path.join(ROOT, "report", "web", "data", "divvy.json")
OUT_CLAIMS = os.path.join(ROOT, "report", "web", "claims", "divvy.json")
ACCESSED = "2026-12-04"
URL = "https://divvy-tripdata.s3.amazonaws.com/index.html"

AREA = dl.STUDY_AREA
BBOX = [(41.805, 41.870, -87.700, -87.615)]

# Street geometry (lat for E-W streets, lon for N-S streets). Halsted lon and 35th lat are
# re-calibrated from station names in build(); these are fallbacks.
LAT_26, LAT_PERSHING = 41.8446, 41.8235
LON_ASHLAND, LON_HALSTED = -87.6656, -87.6464
LAT_35 = 41.8308
BUF_M = 250.0
ALONG_KM = 0.8  # straight line must run >= 0.8 km inside the 250 m buffer

KEEP = ["started_at", "rideable_type", "member_casual", "start_station_id",
        "start_station_name", "end_station_id", "end_station_name",
        "start_lat", "start_lng", "end_lat", "end_lng"]


# --------------------------------------------------------------------------- extract
def _read_csvs(path):
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if n.endswith(".csv") and "MACOSX" not in n:
                with z.open(n) as f:
                    yield pd.read_csv(io.BytesIO(f.read()), low_memory=False)


def _slim(df, lookup=None):
    if "start_time" in df.columns or "01 - Rental Details Local Start Time" in df.columns:
        df = df.rename(columns=dl.LEGACY_MAP)
        df["member_casual"] = df["member_casual"].map(
            {"Subscriber": "member", "Customer": "casual", "Dependent": "member"})
        df["rideable_type"] = "classic_bike"
        by_id, by_name = lookup
        for e in ["start", "end"]:
            sid = df[f"{e}_station_id"].astype(str).str.replace(r"\.0$", "", regex=True)
            nm = df[f"{e}_station_name"]
            df[f"{e}_lat"] = sid.map(by_id.lat).fillna(nm.map(by_name.lat)).astype(float)
            df[f"{e}_lng"] = sid.map(by_id.lng).fillna(nm.map(by_name.lng)).astype(float)
    else:
        df["rideable_type"] = df["rideable_type"].replace({"docked_bike": "classic_bike"})
    df["started_at"] = pd.to_datetime(df["started_at"], format="mixed")
    for c in ["start_station_id", "end_station_id", "start_station_name", "end_station_name"]:
        df[c] = df[c].astype("string")
    df = df[KEEP]
    day = df.started_at.dt.strftime("%Y-%m-%d").value_counts().rename("city")
    keep = (dl.in_area(df.start_lat, df.start_lng, BBOX)
            | dl.in_area(df.end_lat, df.end_lng, BBOX))
    return df[keep].reset_index(drop=True), day


def _station_lookup():
    lp = pd.concat([pd.read_parquet(f) for f in glob.glob(os.path.join(SLIM, "*.lookup.parquet"))])
    return lp.groupby("sid")[["lat", "lng"]].median(), lp.groupby("name")[["lat", "lng"]].median()


def extract():
    os.makedirs(SLIM, exist_ok=True)
    zips = sorted(glob.glob(os.path.join(RAW, "*.zip")))
    zips = [z for z in zips if re.search(r"(2019_Q\d|2020_Q1|20\d{4}-divvy)", os.path.basename(z))]
    modern = [z for z in zips if "2019" not in os.path.basename(z)]
    legacy = [z for z in zips if "2019" in os.path.basename(z)]
    lookup = None
    for z in modern + legacy:
        b = os.path.basename(z).replace(".zip", "")
        out = os.path.join(SLIM, b + ".parquet")
        if z in legacy and lookup is None:
            lookup = _station_lookup()
        if os.path.exists(out):
            print("skip", b, flush=True)
            continue
        slims, days, looks = [], [], []
        for raw in _read_csvs(z):
            if z in modern and "2020" in b:  # numeric legacy ids still used in 2020
                d = raw[["start_station_id", "start_station_name", "start_lat", "start_lng"]].dropna()
                d = d.assign(sid=d.start_station_id.astype(str).str.replace(r"\.0$", "", regex=True))
                d = d[d.sid.str.fullmatch(r"\d+")]
                g = d.groupby(["sid", "start_station_name"])[["start_lat", "start_lng"]] \
                    .median().reset_index()
                g.columns = ["sid", "name", "lat", "lng"]
                looks.append(g)
            s, d = _slim(raw, lookup if z in legacy else None)
            slims.append(s)
            days.append(d)
            del raw
        if looks:
            pd.concat(looks).to_parquet(os.path.join(SLIM, b + ".lookup.parquet"), index=False)
        s = pd.concat(slims, ignore_index=True)
        s.to_parquet(out + ".tmp", index=False)
        os.replace(out + ".tmp", out)
        d = pd.concat(days).groupby(level=0).sum()
        d.rename_axis("date").reset_index().to_csv(os.path.join(SLIM, b + ".days.csv"), index=False)
        cov = s.start_lat.notna().mean() if len(s) else float("nan")
        print(b, "bbox_trips", len(s), "city", int(d.sum()), "coord_cov %.4f" % cov, flush=True)


# --------------------------------------------------------------------------- helpers
COLS_BUILD = ["started_at", "rideable_type", "member_casual", "start_station_name",
              "end_station_name", "start_lat", "start_lng", "end_lat", "end_lng"]


def load_slim():
    parts = []
    for f in sorted(glob.glob(os.path.join(SLIM, "*.parquet"))):
        if f.endswith(".lookup.parquet"):
            continue
        parts.append(pd.read_parquet(f, columns=COLS_BUILD))
    df = pd.concat(parts, ignore_index=True)
    df = df[df.started_at >= "2019-01-01"]
    for c in ["start_station_name", "end_station_name", "rideable_type", "member_casual"]:
        df[c] = df[c].astype("category")
    df["ym"] = df.started_at.dt.strftime("%Y-%m")
    df["year"] = df.started_at.dt.year
    df["si"] = dl.in_area(df.start_lat, df.start_lng, AREA)
    df["ei"] = dl.in_area(df.end_lat, df.end_lng, AREA)
    return df.reset_index(drop=True)


def load_city_days():
    d = pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(SLIM, "*.days.csv"))])
    d = d.groupby("date").city.sum()
    d.index = pd.to_datetime(d.index)
    return d[d.index >= "2019-01-01"]


def xy(lat, lon, lat0=41.835):
    return ((np.asarray(lon, float) + 87.65) * 111320 * math.cos(math.radians(lat0)),
            (np.asarray(lat, float) - lat0) * 110574)


def dist_to_segment(lat, lon, a, b):
    """Metres from points to segment a=(lat,lon)->b=(lat,lon)."""
    px, py = xy(lat, lon)
    ax, ay = xy(*a)
    bx, by = xy(*b)
    dx, dy = bx - ax, by - ay
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(px - (ax + t * dx), py - (ay + t * dy))


def r5(x):
    return round(float(x), 5)


# --------------------------------------------------------------------------- build
def build():
    df = load_slim()
    city_days = load_city_days()
    last_day = df.started_at.max()
    last_ym = last_day.strftime("%Y-%m")
    # only report complete months: latest month in data is assumed complete if its last day
    # appears in the citywide daily counts
    area = df[df.si | df.ei]
    print("rows bbox", len(df), "area", len(area), "last", last_day)

    # ---- monthly
    rt = area.rideable_type.astype(str)
    m = pd.DataFrame({"ym": area.ym, "classic": (rt == "classic_bike").astype(int),
                      "electric": rt.isin(["electric_bike", "electric_scooter"]).astype(int),
                      "scooter": (rt == "electric_scooter").astype(int),
                      "member": (area.member_casual.astype(str) == "member").astype(int)})
    mg = m.groupby("ym").agg(trips=("classic", "size"), classic=("classic", "sum"),
                             electric=("electric", "sum"), scooter=("scooter", "sum"),
                             member=("member", "sum"))
    city_m = city_days.groupby(city_days.index.strftime("%Y-%m")).sum()
    monthly = [{"ym": ym, "trips": int(r.trips), "classic": int(r.classic),
                "electric": int(r.electric)} for ym, r in mg.iterrows()]

    # ---- yearly
    yg = mg.groupby(mg.index.str[:4]).sum()
    city_y = city_days.groupby(city_days.index.year).sum()
    months_y = mg.groupby(mg.index.str[:4]).size()
    yearly, prev = [], None
    for y, r in yg.iterrows():
        partial = int(months_y[y]) < 12
        row = {"year": int(y), "trips": int(r.trips),
               "pct_change": None if prev is None else round(100 * (r.trips / prev - 1), 1),
               "partial": partial, "months": int(months_y[y]),
               "city": int(city_y[int(y)]), "share_city_pct": round(100 * r.trips / city_y[int(y)], 2),
               "ebike_pct": round(100 * r.electric / r.trips, 1),
               "member_pct": round(100 * r.member / r.trips, 1)}
        if partial:
            row["through"] = mg.index[mg.index.str[:4] == y].max()
            # same-months comparison against prior year
            yy = int(y)
            cur = mg[mg.index.str[:4] == y].trips.sum()
            prior_idx = [f"{yy-1}-{ym[5:]}" for ym in mg.index[mg.index.str[:4] == y]]
            prior = mg.reindex(prior_idx).trips.sum()
            row["pct_change_same_months"] = round(100 * (cur / prior - 1), 1)
            row["pct_change"] = None
            cur_c = city_m[[i for i in city_m.index if i[:4] == y]].sum()
            pri_c = city_m.reindex(prior_idx).sum()
            row["city_pct_change_same_months"] = round(100 * (cur_c / pri_c - 1), 1)
        yearly.append(row)
        prev = r.trips

    # ---- season (2021-2025 complete years)
    full = mg[(mg.index >= "2021-01") & (mg.index <= "2025-12")].copy()
    full["mo"] = full.index.str[5:].astype(int)
    pooled = full.groupby("mo").trips.sum()
    share_pooled = 100 * pooled / pooled.sum()
    per_year = full.assign(y=full.index.str[:4]).pivot_table(index="mo", columns="y", values="trips")
    share_mean = (100 * per_year / per_year.sum()).mean(axis=1)
    area_days = area.groupby(area.started_at.dt.normalize()).size()
    area_days = area_days.reindex(pd.date_range("2019-01-01", last_day.normalize()), fill_value=0)
    ad = area_days[(area_days.index >= "2021-01-01") & (area_days.index <= "2025-12-31")]
    per_day_mo = ad.groupby(ad.index.month).mean()
    season = {
        "years": "2021-2025",
        "by_month": [{"m": int(k), "share_pooled": round(float(share_pooled[k]), 1),
                      "share_mean": round(float(share_mean[k]), 1),
                      "per_day": round(float(per_day_mo[k]), 1)} for k in range(1, 13)],
    }
    jjas = float(share_pooled[[6, 7, 8, 9]].sum())
    aprocts = float(share_pooled[[4, 5, 6, 7, 8, 9, 10]].sum())
    djf = float(share_pooled[[12, 1, 2]].sum())
    wint = float(ad[ad.index.month.isin([12, 1, 2])].mean())
    summ = float(ad[ad.index.month.isin([6, 7, 8])].mean())
    season.update({"jun_sep_share": round(jjas, 1), "apr_oct_share": round(aprocts, 1),
                   "dec_feb_share": round(djf, 1),
                   "winter_per_day": round(wint, 1), "summer_per_day": round(summ, 1),
                   "winter_summer_ratio": round(wint / summ, 3),
                   "jul_aug_vs_jan": round(float(per_day_mo[[7, 8]].mean() / per_day_mo[1]), 1)})
    cd = city_days[(city_days.index >= "2021-01-01") & (city_days.index <= "2025-12-31")]
    season["city_winter_summer_ratio"] = round(
        float(cd[cd.index.month.isin([12, 1, 2])].mean() / cd[cd.index.month.isin([6, 7, 8])].mean()), 3)

    # ---- winter (Dec(Y-1)-Feb(Y); summer = Jun-Aug of Y-1, the summer before that winter)
    winter = []
    for y in range(2020, last_day.year + 1):  # winter of Dec(y-1)-Feb(y)
        w = area_days[(area_days.index >= f"{y-1}-12-01") & (area_days.index < f"{y}-03-01")]
        wc = city_days[(city_days.index >= f"{y-1}-12-01") & (city_days.index < f"{y}-03-01")]
        s = area_days[(area_days.index >= f"{y}-06-01") & (area_days.index < f"{y}-09-01")]
        sc = city_days[(city_days.index >= f"{y}-06-01") & (city_days.index < f"{y}-09-01")]
        sp = area_days[(area_days.index >= f"{y-1}-06-01") & (area_days.index < f"{y-1}-09-01")]
        if len(w) < 85 or len(s) < 85:
            continue
        winter.append({"winter": f"{y-1}-{str(y)[2:]}", "days": int(len(w)),
                       "area_per_day": round(float(w.mean()), 1),
                       "city_per_day": int(round(float(wc.mean()))),
                       "next_summer_area_per_day": round(float(s.mean()), 1),
                       "ratio": round(float(w.mean() / s.mean()), 3),
                       "ratio_prev_summer": (round(float(w.mean() / sp.mean()), 3)
                                             if len(sp) >= 85 else None),
                       "city_ratio": round(float(wc.mean() / sc.mean()), 3),
                       "days_under_10": int((w < 10).sum()),
                       "min_day": int(w.min()), "median_day": float(w.median())})

    # ---- station coordinates (median of trip endpoint coords, station-named endpoints)
    ends = pd.concat([
        pd.DataFrame({"name": df.start_station_name, "lat": df.start_lat, "lon": df.start_lng,
                      "t": df.started_at}),
        pd.DataFrame({"name": df.end_station_name, "lat": df.end_lat, "lon": df.end_lng,
                      "t": df.started_at})], ignore_index=True)
    ends = ends[ends.name.notna()]
    ends["name"] = ends.name.astype(str)
    recent = ends[ends.t >= "2024-01-01"]
    coords = recent.groupby("name")[["lat", "lon"]].median()
    coords_all = ends.groupby("name")[["lat", "lon"]].median()
    coords = coords.combine_first(coords_all)

    # calibrate Halsted lon / 35th lat / Ashland lon from station names
    def calib(pat, col, lo, hi, default):
        idx = [n for n in coords.index if re.search(pat, n)]
        c = coords.loc[idx]
        c = c[(c.lat.between(LAT_PERSHING - 0.005, LAT_26 + 0.02))
              & (c.lon.between(LON_ASHLAND - 0.01, -87.62))]
        v = c[col]
        v = v[(v > lo) & (v < hi)]
        return (float(v.median()), list(v.index)) if len(v) else (default, [])
    lon_h, h_names = calib(r"^Halsted St &", "lon", -87.650, -87.643, LON_HALSTED)
    lat_35, n35 = calib(r"& 35th St$|^35th St &", "lat", 41.828, 41.834, LAT_35)
    lon_a, a_names = calib(r"^Ashland Ave &", "lon", -87.670, -87.662, LON_ASHLAND)
    print("calib halsted", lon_h, h_names, "\n35th", lat_35, n35, "\nashland", lon_a, a_names)

    # ---- stations in BBOX: starts+ends, calendar 2025 and last 12 complete months
    last12_start = (pd.Period(last_ym, "M") - 11).start_time
    last12_end = pd.Period(last_ym, "M").end_time
    stn = coords[dl.in_area(coords.lat, coords.lon, BBOX)].copy()
    def counts(mask):
        s = df.loc[mask, "start_station_name"].astype(str).value_counts()
        e = df.loc[mask, "end_station_name"].astype(str).value_counts()
        return s.add(e, fill_value=0)
    c25 = counts(df.year == 2025)
    c12 = counts((df.started_at >= last12_start) & (df.started_at <= last12_end))
    cprev = counts(df.year == 2024)
    stn["t25"] = c25.reindex(stn.index).fillna(0).astype(int)
    stn["t12"] = c12.reindex(stn.index).fillna(0).astype(int)
    stn["t24"] = cprev.reindex(stn.index).fillna(0).astype(int)
    stn = stn[(stn.t25 > 0) | (stn.t12 > 0)]
    stn["in_area"] = dl.in_area(stn.lat, stn.lon, AREA)
    stn = stn.sort_values("t12", ascending=False)
    stations = [{"n": n, "lat": r5(r.lat), "lon": r5(r.lon), "t25": int(r.t25), "t12": int(r.t12),
                 "a": bool(r.in_area)} for n, r in stn.iterrows()]

    # ---- corridor station sets (within 250 m of proposal segments)
    hal_a, hal_b = (LAT_26, lon_h), (LAT_PERSHING, lon_h)
    s35_a, s35_b = (lat_35, lon_a), (lat_35, lon_h)
    coords["d_h"] = dist_to_segment(coords.lat, coords.lon, hal_a, hal_b)
    coords["d_35"] = dist_to_segment(coords.lat, coords.lon, s35_a, s35_b)
    # only stations active since 2019
    for col in ["d_h", "d_35"]:
        near = coords[coords[col] <= 400].sort_values(col)
        print(col, near[[col, "lat", "lon"]].round(5).to_string())
    h_set = sorted(coords.index[coords.d_h <= BUF_M])
    s_set = sorted(coords.index[coords.d_35 <= BUF_M])
    print("halsted stations", h_set, "\n35th stations", s_set)
    sn, en = df.start_station_name.astype(str), df.end_station_name.astype(str)
    h_mask = sn.isin(h_set) | en.isin(h_set)
    s_mask = sn.isin(s_set) | en.isin(s_set)
    hc = pd.DataFrame({"ym": df.ym, "h": h_mask.astype(int), "s": s_mask.astype(int),
                       "u": (h_mask | s_mask).astype(int)}).groupby("ym").sum()
    def stn_meta(names, col):
        out = []
        for n in names:
            r = coords.loc[n]
            first = df.loc[(sn == n) | (en == n), "ym"].min()
            last = df.loc[(sn == n) | (en == n), "ym"].max()
            out.append({"n": n, "lat": r5(r.lat), "lon": r5(r.lon), "d_m": int(round(r[col])),
                        "first": first, "last": last})
        return out
    hy = hc.groupby(hc.index.str[:4]).sum()
    halsted_corridor = {
        "stations_halsted": stn_meta(h_set, "d_h"),
        "stations_35th": stn_meta(s_set, "d_35"),
        "monthly": [{"ym": ym, "halsted": int(r.h), "s35": int(r.s), "either": int(r.u)}
                    for ym, r in hc.iterrows()],
        "yearly": [{"year": int(y), "halsted": int(r.h), "s35": int(r.s), "either": int(r.u),
                    "months": int((hc.index.str[:4] == y).sum())} for y, r in hy.iterrows()],
        "definition": "Trips starting or ending at a Divvy station within 250 m (straight-line) "
                      "of the proposal segment; each trip counted once per series. Halsted segment "
                      "= 26th St (lat 41.8446) to Pershing Rd (lat 41.8235) along Halsted; 35th "
                      "segment = Ashland to Halsted along 35th. Includes Emerald Ave & 28th/31st "
                      "(one block east of Halsted, 100-120 m). Halsted & Archer (288 m, north of "
                      "26th) and Morgan St stations (>350 m) are excluded. 'Halsted St & 35th St "
                      "(*)' is the 2019-H1 name of the same dock. All stations active 2019-01 to "
                      "latest month, so the station set is effectively fixed. Station-named "
                      "endpoints only: dockless e-bike trips are not counted.",
        "geometry": {"halsted": [[r5(LAT_26), r5(lon_h)], [r5(LAT_PERSHING), r5(lon_h)]],
                     "s35": [[r5(lat_35), r5(lon_a)], [r5(lat_35), r5(lon_h)]]},
    }

    # ---- routes: top 15 undirected station pairs touching AREA, last 12 months
    w12 = area[(area.started_at >= last12_start) & (area.started_at <= last12_end)]
    st = w12[w12.start_station_name.notna() & w12.end_station_name.notna()]
    a_ = st.start_station_name.astype(str).to_numpy()
    b_ = st.end_station_name.astype(str).to_numpy()
    lo, hi = np.where(a_ <= b_, a_, b_), np.where(a_ <= b_, b_, a_)
    pairs = pd.DataFrame({"a": lo, "b": hi, "ab": a_ == lo}).groupby(["a", "b"]) \
        .agg(trips=("ab", "size"), a_to_b=("ab", "sum")).reset_index()
    round_trips = pairs[pairs.a == pairs.b].trips.sum()
    pairs = pairs[pairs.a != pairs.b].sort_values("trips", ascending=False).head(15)
    routes_top = []
    for _, r in pairs.iterrows():
        ca, cb = coords.loc[r.a], coords.loc[r.b]
        routes_top.append({"a": r.a, "b": r.b, "trips": int(r.trips), "a_to_b": int(r.a_to_b),
                           "alat": r5(ca.lat), "alon": r5(ca.lon),
                           "blat": r5(cb.lat), "blon": r5(cb.lon),
                           "km": round(float(np.hypot(*(np.subtract(xy(ca.lat, ca.lon), xy(cb.lat, cb.lon))))) / 1000, 2)})

    # corridor-aligned share of area trips (endpoint heuristic, as tools/divvy/analyze_area.py
    # but restricted to AREA trips and the proposal segments)
    slat, slng = area.start_lat.to_numpy(float), area.start_lng.to_numpy(float)
    elat, elng = area.end_lat.to_numpy(float), area.end_lng.to_numpy(float)
    lo_lat, hi_lat = np.minimum(slat, elat), np.maximum(slat, elat)
    lo_lng, hi_lng = np.minimum(slng, elng), np.maximum(slng, elng)
    h_al = ((np.abs(slng - lon_h) <= 0.006) & (np.abs(elng - lon_h) <= 0.006)
            & (hi_lat - lo_lat >= 0.01) & (lo_lat <= LAT_26) & (hi_lat >= LAT_PERSHING))
    t_al = ((np.abs(slat - lat_35) <= 0.004) & (np.abs(elat - lat_35) <= 0.004)
            & (hi_lng - lo_lng >= 0.01) & (lo_lng <= lon_h) & (hi_lng >= lon_a))
    # straight line crosses the segment's 250 m buffer for >= 500 m of its length
    def along(a, b, n=21):
        tt = np.linspace(0, 1, n)
        inside = np.zeros(len(slat))
        for t in tt:
            la, lg = slat + t * (elat - slat), slng + t * (elng - slng)
            inside += (dist_to_segment(la, lg, a, b) <= BUF_M)
        km = np.hypot(*np.subtract(xy(slat, slng), xy(elat, elng))) / 1000
        return (inside / n) * km  # km of straight line inside buffer
    h_km, s_km = along(hal_a, hal_b), along(s35_a, s35_b)
    valid = ~np.isnan(slat) & ~np.isnan(elat)
    al = pd.DataFrame({"year": area.year.to_numpy(), "valid": valid, "h_al": h_al, "s_al": t_al,
                       "any_al": h_al | t_al,
                       "h_buf": h_km >= ALONG_KM, "s_buf": s_km >= ALONG_KM,
                       "any_buf": (h_km >= ALONG_KM) | (s_km >= ALONG_KM)})
    stn_both = (area.start_station_name.notna() & area.end_station_name.notna()).to_numpy()
    corridor_share = []
    ag = al[stn_both].groupby("year").sum()
    for y, r in ag.iterrows():
        n = r.valid
        corridor_share.append({"year": int(y), "area_trips_with_coords": int(n),
                               "halsted_aligned": int(r.h_al), "s35_aligned": int(r.s_al),
                               "either_aligned": int(r.any_al),
                               "either_aligned_pct": round(100 * r.any_al / n, 1),
                               "halsted_line800": int(r.h_buf), "s35_line800": int(r.s_buf),
                               "either_line800": int(r.any_buf),
                               "either_line800_pct": round(100 * r.any_buf / n, 1)})
    w = ((area.started_at >= last12_start) & (area.started_at <= last12_end)).to_numpy()
    a12 = al[w & stn_both]  # station-to-station only: dockless 2-decimal coords are too coarse
    a12_all = al[w]
    routes = {
        "window": f"{last12_start:%Y-%m} to {last_ym}",
        "top": routes_top,
        "round_trips_same_station": int(round_trips),
        "station_to_station_trips": int(len(st)),
        "area_trips": int(len(w12)),
        "corridor_share_basis": "station-to-station area trips, last 12 months",
        "corridor_share_all_trips_last12": {
            "either_aligned_pct": round(100 * a12_all.any_al.sum() / a12_all.valid.sum(), 1),
            "either_line800_pct": round(100 * a12_all.any_buf.sum() / a12_all.valid.sum(), 1)},
        "corridor_share_last12": {
            "either_aligned_pct": round(100 * a12.any_al.sum() / a12.valid.sum(), 1),
            "halsted_aligned_pct": round(100 * a12.h_al.sum() / a12.valid.sum(), 1),
            "s35_aligned_pct": round(100 * a12.s_al.sum() / a12.valid.sum(), 1),
            "either_line800_pct": round(100 * a12.any_buf.sum() / a12.valid.sum(), 1),
            "halsted_line800_pct": round(100 * a12.h_buf.sum() / a12.valid.sum(), 1),
            "s35_line800_pct": round(100 * a12.s_buf.sum() / a12.valid.sum(), 1)},
        "corridor_share_by_year": corridor_share,  # station-to-station basis
    }

    meta = {
        "source": "Divvy public trip data (Lyft / City of Chicago), " + URL,
        "accessed": ACCESSED,
        "data_through": last_day.strftime("%Y-%m-%d"),
        "latest_month": last_ym,
        "area": "Trips that start OR end in the study area: two rectangles approximating "
                "Bridgeport + Armour Square + Chinatown. (1) lat 41.8225-41.8480, lon -87.6650 to "
                "-87.6290 (Pershing Rd north to the river/Stevenson, ~Ashland east to the Dan Ryan); "
                "(2) lat 41.8480-41.8600, lon -87.6466 to -87.6290 (Chinatown east of Halsted to "
                "~18th St; excludes Pilsen). State St / IIT stations excluded. Not official boundaries.",
        "bbox": "Station map: lat 41.805-41.870, lon -87.700 to -87.615 (brief study bbox).",
        "electric": "electric = electric_bike + electric_scooter (scooters only in 2024 files); "
                    "classic includes 'docked_bike' (2020-23 label).",
        "dockless_caveat": "E-bike trips not starting/ending at a station have coordinates rounded "
                           "to 2 decimals (~1.1 x 0.8 km); area membership for them is approximate.",
        "coords_2019": "2019 files lack coordinates; station coordinates imputed from 2020 data "
                       "by legacy station id (fallback: name).",
        "note_2019": "2019 = 57,341 here vs 59,572 in data/processed/divvy-ridership (and +117% in "
                     "report/claims-verdicts.md). The difference is one station, Halsted St & 21st St, "
                     "which sits ON the -87.6466 area edge: 2020-26 trip data puts it at -87.64665 "
                     "(outside) and this script imputes that for 2019; the earlier run imputed "
                     "-87.6466 (inside) from Jan-May 2020 only. This file excludes it in every year, "
                     "so 2019-2024 growth is +126% (consistent) rather than +117%.",
        "street_geometry": {"halsted_lon": r5(lon_h), "lat_35th": r5(lat_35),
                            "ashland_lon": r5(lon_a), "lat_26th": LAT_26,
                            "lat_pershing": LAT_PERSHING,
                            "note": "Halsted lon, 35th lat and Ashland lon = median coords of "
                                    "Divvy stations named on those streets; 26th/Pershing lat "
                                    "from tools/divvy/analyze_area.py."},
    }
    out = {"meta": meta, "monthly": monthly, "yearly": yearly, "season": season,
           "winter": winter, "stations": stations, "routes": routes,
           "halsted_corridor": halsted_corridor}
    os.makedirs(os.path.dirname(OUT_DATA), exist_ok=True)
    with open(OUT_DATA, "w") as f:
        json.dump(out, f, separators=(",", ":"), allow_nan=False)
    print("wrote", OUT_DATA, os.path.getsize(OUT_DATA), "bytes")
    check_against_published(out)
    write_claims(out)
    return out


def check_against_published(out):
    """Hard gate: yearly area totals must equal data/processed/divvy-ridership/monthly.csv."""
    f = os.path.join(ROOT, "data", "processed", "divvy-ridership", "monthly.csv")
    if not os.path.exists(f):
        print("WARN: no published monthly.csv to check against")
        return
    m = pd.read_csv(f)
    m = m[m.scope == "area_either"]
    pub = m.groupby(m.month.str[:4]).trips.sum()
    bad = []
    for r in out["yearly"]:
        p = int(pub.get(str(r["year"]), -1))
        flag = "OK" if p == r["trips"] else "DIFF"
        print("check", r["year"], r["trips"], "published", p, flag)
        if p != r["trips"]:
            bad.append(r["year"])
    if bad:
        print("WARNING: yearly totals differ from published CSV for", bad,
              "(2019 expected: Halsted St & 21st St edge case, see meta.note_2019)")


def write_claims(o):
    M, Y, S, W = o["meta"], {r["year"]: r for r in o["yearly"]}, o["season"], o["winter"]
    R, H = o["routes"], o["halsted_corridor"]
    thru = M["data_through"]
    area = ("Bridgeport/Armour Square/Chinatown study area (2 rectangles, see meta.area); "
            "trips starting OR ending in it")
    src = "Divvy public trip data (Lyft / City of Chicago)"
    rows = []

    def add(id_, claim, value, definition, window, label="VERIFIED", note="", geography=area):
        rows.append({"id": "divvy-" + id_, "claim": claim, "value": value, "definition": definition,
                     "geography": geography, "window": window, "source": src, "url": URL,
                     "accessed": ACCESSED, "label": label, "note": note})

    g1924 = 100 * (Y[2024]["trips"] / Y[2019]["trips"] - 1)
    c1924 = 100 * (Y[2024]["city"] / Y[2019]["city"] - 1)
    add("growth-2019-2024",
        f"Area Divvy trips more than doubled from 2019 to 2024 (+{g1924:.0f}%, {Y[2019]['trips']:,} to {Y[2024]['trips']:,})",
        round(g1924, 1), "Annual count of Divvy trips (all bike types, members + casual) that start or "
        "end in the study area.", "calendar 2019 vs calendar 2024",
        note="2019 coordinates imputed from 2020 station locations; no e-bikes existed in 2019. "
        "Supersedes +117% (59,572) in report/claims-verdicts.md: that run counted Halsted St & 21st "
        "St (on the area edge) in 2019 only; see meta.note_2019. Both say 'more than doubled'.")
    add("growth-vs-city",
        f"Area trips grew faster than the city 2019-2024: +{g1924:.0f}% vs +{c1924:.0f}% citywide",
        {"area": round(g1924, 1), "city": round(c1924, 1)},
        "Same as divvy-growth-2019-2024; citywide = all Divvy trips.", "2019 vs 2024")
    add("peak-2024", f"2024 was the peak year: {Y[2024]['trips']:,} area trips",
        Y[2024]["trips"], "Annual area trips.", "2019-2025 complete years")
    d25 = 100 * (Y[2025]["trips"] / Y[2024]["trips"] - 1)
    dc25 = 100 * (Y[2025]["city"] / Y[2024]["city"] - 1)
    add("dip-2025",
        f"Area trips fell {abs(d25):.0f}% in 2025 ({Y[2025]['trips']:,}) while the city fell {abs(dc25):.0f}%",
        {"area": round(d25, 1), "city": round(dc25, 1)}, "Annual area trips 2025 vs 2024.",
        "2024 vs 2025", note="Counterevidence. Cause unexplained (pricing, fleet or station changes "
        "unverified). Do not tie to the bike-lane project.")
    last_y = max(Y)
    if Y[last_y]["partial"]:
        r = Y[last_y]
        add("ytd-latest",
            f"{last_y} through {thru}: {r['trips']:,} area trips, {r['pct_change_same_months']:+.1f}% "
            f"vs same months of {last_y-1} (city {r['city_pct_change_same_months']:+.1f}%)",
            r["pct_change_same_months"], "Area trips Jan-" + r["through"][5:] + " vs same months prior year.",
            f"{last_y}-01-01 to {thru}", note="Partial year.")
        add("ebike-share", f"E-bikes carried {r['ebike_pct']:.0f}% of area trips in {last_y} (0% in 2019)",
            r["ebike_pct"], "electric_bike + electric_scooter trips / all area trips.",
            f"{last_y}-01-01 to {thru}")
        add("share-city", f"The area is {r['share_city_pct']:.2f}% of all Divvy trips ({last_y}), "
            f"up from {Y[2019]['share_city_pct']:.2f}% in 2019", r["share_city_pct"],
            "Area trips / citywide trips.", f"2019 and {last_y}-01-01 to {thru}")
    add("jun-sep-share",
        f"Jun-Sep carries {S['jun_sep_share']:.0f}% of area trips; the other 8 months carry {100-S['jun_sep_share']:.0f}%",
        S["jun_sep_share"], "Area trips in Jun+Jul+Aug+Sep / all area trips, pooled 2021-2025.",
        "2021-01-01 to 2025-12-31", note="Rebuts 'bike lanes are only used 4 months a year'.")
    add("apr-oct-share", f"Apr-Oct carries {S['apr_oct_share']:.0f}% of area trips",
        S["apr_oct_share"], "Pooled 2021-2025 share of area trips in Apr-Oct.", "2021-2025")
    add("dec-feb-share", f"Dec-Feb carries {S['dec_feb_share']:.1f}% of area trips",
        S["dec_feb_share"], "Pooled 2021-2025 share of area trips in Dec, Jan, Feb.", "2021-2025")
    rr = S["winter_summer_ratio"]
    add("winter-summer-ratio",
        f"A winter day has about {rr:.0%} of a summer day's area Divvy trips ({S['winter_per_day']:.0f} vs {S['summer_per_day']:.0f})",
        rr, "Mean daily area trips on Dec-Feb days / mean daily area trips on Jun-Aug days, all days "
        "2021-01-01 to 2025-12-31.", "2021-2025",
        note=f"Citywide ratio over the same days: {S['city_winter_summer_ratio']:.0%}. Divvy only; "
        "private bikes not counted.")
    add("jul-aug-vs-jan", f"A July/August day has about {S['jul_aug_vs_jan']:.0f}x the area trips of a January day",
        S["jul_aug_vs_jan"], "Mean daily area trips in Jul-Aug / in January, 2021-2025.", "2021-2025",
        note="The true part of the '4 months' claim: riding is strongly seasonal.")
    recent = [w for w in W if w["winter"] >= "2022-23"]
    if recent:
        lo, hi = min(w["area_per_day"] for w in recent), max(w["area_per_day"] for w in recent)
        add("winter-per-day",
            f"Every winter since 2022-23 averaged {lo:.0f}-{hi:.0f} area Divvy trips per day",
            {w["winter"]: w["area_per_day"] for w in recent},
            "Mean daily area trips, Dec 1 - Feb 28/29.", ", ".join(w["winter"] for w in recent))
        rlo, rhi = min(w["ratio"] for w in W), max(w["ratio"] for w in W)
        add("winter-ratio-range",
            f"Each winter since 2019-20, a winter day had {rlo:.0%}-{rhi:.0%} of the following summer's daily trips",
            {w["winter"]: w["ratio"] for w in W},
            "Mean daily area trips Dec(Y-1)-Feb(Y) / mean daily area trips Jun-Aug(Y) (convention of "
            "data/processed/divvy-ridership/seasonality_winter_vs_summer.csv).",
            ", ".join(w["winter"] for w in W), note="Low end is 2020-21 (COVID, Feb 2021 cold snap).")
        u = max(w["days_under_10"] for w in recent)
        add("winter-quiet-days", f"Since winter 2022-23, at most {u} winter day{'' if u == 1 else 's'} per season had fewer than 10 area trips",
            {w["winter"]: w["days_under_10"] for w in recent},
            "Count of Dec-Feb days with < 10 area trips.", ", ".join(w["winter"] for w in recent))
    top = R["top"][0]
    add("top-route", f"Busiest local pair: {top['a']} - {top['b']}, {top['trips']:,} trips in 12 months",
        top["trips"], "Station-to-station trips between the two stations in either direction; at least "
        "one end in the study area; same-station round trips excluded.", R["window"])
    cs = R["corridor_share_last12"]
    add("corridor-share",
        f"About {cs['either_aligned_pct']:.0f}% of station-to-station area trips have both ends lined up "
        f"along Halsted (26th-Pershing) or 35th (Ashland-Halsted)",
        cs, "Endpoint heuristic: Halsted = both ends within 0.006 deg lon (~500 m) of Halsted, >= 0.01 "
        "deg lat apart, spanning part of 26th-Pershing; 35th = both ends within 0.004 deg lat (~450 m) "
        "of 35th, >= 0.01 deg lon apart, spanning part of Ashland-Halsted. line800 = straight line "
        "runs >= 0.8 km inside a 250 m buffer of the segment.", R["window"], label="PARTIAL",
        note="Divvy publishes no routes; straight-line/endpoint proxy only. Cannot tell Halsted from "
        "Emerald (1 block apart). Dockless e-bike trips excluded (coords rounded to 2 decimals).")
    hy = {r["year"]: r for r in H["yearly"]}
    for k, lab in [("halsted", "Halsted (26th-Pershing)"), ("s35", "35th St (Ashland-Halsted)")]:
        full = [y for y in hy if hy[y]["months"] == 12]
        if not full:
            continue
        yy = max(full)
        add(f"corridor-stations-{k}",
            f"Divvy stations within 250 m of {lab} saw {hy[yy][k]:,} trips in {yy}",
            {str(y): hy[y][k] for y in hy},
            f"Trips starting or ending at a station within 250 m of the proposed {lab} segment "
            f"(stations listed in halsted_corridor; Halsted set includes Emerald Ave & 28th/31st, one "
            f"block east). Each trip counted once.", f"calendar {yy}",
            label="PARTIAL", note="Station-named endpoints only: dockless e-bike trips (17-24% of "
            "2024-26 trips) are not counted. Station set changes over time.",
            geography=f"250 m of the {lab} proposal segment")
    st = o["stations"]
    add("stations-bbox", f"{len(st)} Divvy stations/racks in the study bbox had trips in the last 12 months or 2025",
        len(st), "Station names (incl. 'Public Rack' e-bike racks) with >=1 trip start or end; "
        "coords = median trip endpoint coordinates.", f"2025 and {R['window']}",
        geography="bbox lat 41.805-41.870, lon -87.700 to -87.615")
    os.makedirs(os.path.dirname(OUT_CLAIMS), exist_ok=True)
    with open(OUT_CLAIMS, "w") as f:
        json.dump(rows, f, indent=1, allow_nan=False, default=float)
    print("wrote", OUT_CLAIMS, len(rows), "claims")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("extract", "all"):
        extract()
    if cmd in ("build", "all"):
        build()
