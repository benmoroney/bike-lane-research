"""Divvy trip-data loader: download, normalize, and filter by area/date.

Usage (CLI):
    python3 -I tools/divvy/divvy_loader.py download  RAW_DIR [--from 2019 --to 2026]
    python3 -I tools/divvy/divvy_loader.py normalize RAW_DIR PARQUET_DIR [--workers 3]

Usage (library):
    import sys; sys.path.insert(0, "tools/divvy"); import divvy_loader as dl
    df = dl.load(PARQUET_DIR, start="2026-09-30", end="2026-10-31",
                 area=dl.STUDY_AREA, how="either")   # trips starting OR ending in area

Normalized schema (one parquet per source zip, named by source file):
    started_at, ended_at (datetime64), duration_s (float), rideable_type (str),
    member_casual ('member'/'casual'), start_station_id, start_station_name,
    end_station_id, end_station_name, start_lat, start_lng, end_lat, end_lng,
    gender, birthyear (2019 files only; NaN otherwise), src (source zip)

Notes / caveats:
  * 2019 + 2020Q1 files: 2019 has no coordinates; we attach station coordinates
    from the median of 2020 trips sharing the same numeric station id (2020 data
    still used the legacy numeric ids) and fall back to station-name matching.
    2019 usertype Subscriber->member, Customer->casual; rideable_type='classic_bike'.
  * 'docked_bike' (2020-2023 label for casual classic rides) is mapped to
    'classic_bike' in column rideable_type; the raw label is kept in rideable_raw.
  * E-bike/scooter trips that start/end away from a station have coordinates
    ROUNDED TO 2 DECIMALS (~1.1 km x 0.8 km). Area filters on those are approximate.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import glob
import io
import os
import re
import urllib.request
import zipfile

import numpy as np
import pandas as pd

BUCKET = "https://divvy-tripdata.s3.amazonaws.com/"

# ---------------------------------------------------------------------------
# Areas. Each area is a list of (lat_min, lat_max, lng_min, lng_max) rectangles;
# a point is "in" the area if it is inside any rectangle.
# STUDY_AREA approximates Bridgeport + Armour Square + Chinatown (11th Ward core):
#   - south rectangle: Pershing Rd (39th, ~41.8235) north to the South Branch /
#     Stevenson (~41.848), Ashland-ish (-87.665) east to the Dan Ryan / rail
#     embankment (-87.629). State St stations (IIT / Douglas, South Loop) are
#     deliberately EXCLUDED: they are outside Armour Square and dominated by IIT.
#   - north rectangle: Chinatown / north Armour Square, east of Halsted
#     (-87.6466) only, so Pilsen (west of Halsted, north of the river) is excluded,
#     up to 18th St (~41.858).
STUDY_AREA = [
    (41.8225, 41.8480, -87.6650, -87.6290),
    (41.8480, 41.8600, -87.6466, -87.6290),
]
# The simple bbox from the task brief, for sensitivity checks.
BRIEF_BBOX = [(41.82, 41.86, -87.665, -87.625)]
# Rate Field (White Sox) ~ 333 W 35th St: 500 m-ish box around the ballpark.
SOX_PARK = [(41.8255, 41.8345, -87.6400, -87.6280)]


def in_area(lat, lng, area=STUDY_AREA):
    lat = np.asarray(lat, dtype=float)
    lng = np.asarray(lng, dtype=float)
    m = np.zeros(lat.shape, dtype=bool)
    for a, b, c, d in area:
        m |= (lat >= a) & (lat <= b) & (lng >= c) & (lng <= d)
    return m


# ---------------------------------------------------------------------------
def list_bucket():
    xml = urllib.request.urlopen(BUCKET, timeout=60).read().decode()
    return re.findall(r"<Key>(.*?)</Key>", xml)


def download(raw_dir, yfrom=2019, yto=2100):
    """Download trip zips for years [yfrom, yto]; skips files that already exist."""
    os.makedirs(raw_dir, exist_ok=True)
    for k in list_bucket():
        if not k.endswith(".zip"):
            continue
        m = re.search(r"(20\d\d)", k)
        if not m or not (yfrom <= int(m.group(1)) <= yto):
            continue
        dst = os.path.join(raw_dir, k)
        if os.path.exists(dst) and os.path.getsize(dst) > 0:
            continue
        tmp = dst + f".part{os.getpid()}"
        urllib.request.urlretrieve(BUCKET + k, tmp)
        os.replace(tmp, dst)
        print("downloaded", k)


# ---------------------------------------------------------------------------
LEGACY_MAP = {  # 2019 Q1/Q3/Q4 and Q2 header variants -> normalized
    "start_time": "started_at", "end_time": "ended_at", "tripduration": "duration_s",
    "from_station_id": "start_station_id", "from_station_name": "start_station_name",
    "to_station_id": "end_station_id", "to_station_name": "end_station_name",
    "usertype": "member_casual", "gender": "gender", "birthyear": "birthyear",
    "01 - Rental Details Local Start Time": "started_at",
    "01 - Rental Details Local End Time": "ended_at",
    "01 - Rental Details Duration In Seconds Uncapped": "duration_s",
    "03 - Rental Start Station ID": "start_station_id",
    "03 - Rental Start Station Name": "start_station_name",
    "02 - Rental End Station ID": "end_station_id",
    "02 - Rental End Station Name": "end_station_name",
    "User Type": "member_casual", "Member Gender": "gender",
    "05 - Member Details Member Birthday Year": "birthyear",
}
COLS = ["started_at", "ended_at", "duration_s", "rideable_type", "rideable_raw",
        "member_casual", "start_station_id", "start_station_name", "end_station_id",
        "end_station_name", "start_lat", "start_lng", "end_lat", "end_lng",
        "gender", "birthyear", "src"]


def _read_zip(path):
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.endswith(".csv") and "MACOSX" not in n]
        frames = []
        for n in names:
            with z.open(n) as f:
                frames.append(pd.read_csv(io.BytesIO(f.read()), low_memory=False))
    return pd.concat(frames, ignore_index=True)


def _normalize(df, src):
    if "start_time" in df.columns or "01 - Rental Details Local Start Time" in df.columns:
        df = df.rename(columns=LEGACY_MAP)
        df["duration_s"] = pd.to_numeric(
            df["duration_s"].astype(str).str.replace(",", ""), errors="coerce")
        df["member_casual"] = df["member_casual"].map(
            {"Subscriber": "member", "Customer": "casual", "Dependent": "member"})
        df["rideable_raw"] = "legacy"
        df["rideable_type"] = "classic_bike"
        for c in ["start_lat", "start_lng", "end_lat", "end_lng"]:
            df[c] = np.nan
    else:
        df["gender"] = None
        df["birthyear"] = np.nan
        df["rideable_raw"] = df["rideable_type"]
        df["rideable_type"] = df["rideable_type"].replace({"docked_bike": "classic_bike"})
    df["started_at"] = pd.to_datetime(df["started_at"], format="mixed")
    df["ended_at"] = pd.to_datetime(df["ended_at"], format="mixed")
    if "duration_s" not in df.columns:
        df["duration_s"] = (df["ended_at"] - df["started_at"]).dt.total_seconds()
    for c in ["start_station_id", "end_station_id", "start_station_name",
              "end_station_name", "gender", "rideable_type", "rideable_raw", "member_casual"]:
        df[c] = df[c].astype("string")
    df["birthyear"] = pd.to_numeric(df["birthyear"], errors="coerce")
    df["src"] = src
    return df[COLS]


def _convert_one(args):
    path, out_dir = args
    src = os.path.basename(path)
    out = os.path.join(out_dir, src.replace(".zip", ".parquet"))
    if os.path.exists(out):
        return out, "exists"
    df = _normalize(_read_zip(path), src)
    df.to_parquet(out + ".tmp", index=False)
    os.replace(out + ".tmp", out)
    return out, len(df)


def station_lookup(parquet_dir):
    """Numeric station id -> (lat, lng) and name -> (lat, lng), from 2020 data."""
    files = [f for f in glob.glob(os.path.join(parquet_dir, "*.parquet"))
             if "2020" in os.path.basename(f)]
    parts = []
    for f in files:
        d = pd.read_parquet(f, columns=["start_station_id", "start_station_name",
                                        "start_lat", "start_lng"])
        d = d.dropna()
        d = d[d.start_station_id.str.fullmatch(r"\d+")]
        parts.append(d)
    d = pd.concat(parts)
    by_id = d.groupby("start_station_id")[["start_lat", "start_lng"]].median()
    by_name = d.groupby("start_station_name")[["start_lat", "start_lng"]].median()
    return by_id, by_name


def attach_legacy_coords(parquet_dir):
    """Fill start/end coords for 2019 legacy files using 2020 station lookup."""
    by_id, by_name = station_lookup(parquet_dir)
    for f in sorted(glob.glob(os.path.join(parquet_dir, "Divvy_Trips_2019_*.parquet"))):
        df = pd.read_parquet(f)
        if df.start_lat.notna().mean() > 0.5:
            continue
        for e in ["start", "end"]:
            sid = df[f"{e}_station_id"].astype(str).str.replace(r"\.0$", "", regex=True)
            lat = sid.map(by_id.start_lat)
            lng = sid.map(by_id.start_lng)
            nm = df[f"{e}_station_name"]
            lat = lat.fillna(nm.map(by_name.start_lat))
            lng = lng.fillna(nm.map(by_name.start_lng))
            df[f"{e}_lat"] = lat.astype(float)
            df[f"{e}_lng"] = lng.astype(float)
        print(os.path.basename(f), "coord coverage start=%.4f end=%.4f" % (
            df.start_lat.notna().mean(), df.end_lat.notna().mean()))
        df.to_parquet(f + ".tmp", index=False)
        os.replace(f + ".tmp", f)


def normalize(raw_dir, parquet_dir, workers=3):
    os.makedirs(parquet_dir, exist_ok=True)
    zips = sorted(glob.glob(os.path.join(raw_dir, "*.zip")))
    zips = [z for z in zips if re.search(r"(2019|2020_Q1|20\d{4}-divvy)", z)]
    with cf.ProcessPoolExecutor(workers) as ex:
        for out, n in ex.map(_convert_one, [(z, parquet_dir) for z in zips]):
            print(os.path.basename(out), n)
    attach_legacy_coords(parquet_dir)


# ---------------------------------------------------------------------------
def load(parquet_dir, start=None, end=None, area=None, how="either", columns=None):
    """Load normalized trips, optionally filtered.

    start/end: inclusive date strings on started_at (end is inclusive of the whole day).
    area: list of rectangles (see STUDY_AREA); how = 'start' | 'end' | 'either' | 'both'.
    Adds boolean columns start_in / end_in when area is given.
    """
    files = sorted(glob.glob(os.path.join(parquet_dir, "*.parquet")))
    s = pd.Timestamp(start) if start else None
    e = pd.Timestamp(end) + pd.Timedelta(days=1) if end else None
    out = []
    for f in files:
        b = os.path.basename(f)
        # cheap file-level skip by period encoded in the filename
        m = re.match(r"(\d{4})(\d{2})-", b)
        if m:
            fs = pd.Timestamp(int(m.group(1)), int(m.group(2)), 1)
            fe = fs + pd.offsets.MonthBegin(1)
        else:
            y = int(re.search(r"(20\d\d)", b).group(1))
            q = re.search(r"Q(\d)", b)
            qn = int(q.group(1)) if q else 1
            fs = pd.Timestamp(y, 3 * qn - 2, 1)
            fe = fs + pd.offsets.MonthBegin(3)
        if (s is not None and fe <= s) or (e is not None and fs >= e):
            continue
        cols = None
        if columns is not None:
            need = ["started_at"] + (["start_lat", "start_lng", "end_lat", "end_lng"]
                                     if area is not None else [])
            cols = list(dict.fromkeys(list(columns) + need))
        df = pd.read_parquet(f, columns=cols)
        if s is not None:
            df = df[df.started_at >= s]
        if e is not None:
            df = df[df.started_at < e]
        if area is not None:
            si = in_area(df.start_lat, df.start_lng, area)
            ei = in_area(df.end_lat, df.end_lng, area)
            keep = {"start": si, "end": ei, "either": si | ei, "both": si & ei}[how]
            df = df.assign(start_in=si, end_in=ei)[keep]
        out.append(df)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=columns)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    d = sp.add_parser("download"); d.add_argument("raw_dir")
    d.add_argument("--from", dest="yfrom", type=int, default=2019)
    d.add_argument("--to", dest="yto", type=int, default=2100)
    n = sp.add_parser("normalize"); n.add_argument("raw_dir"); n.add_argument("parquet_dir")
    n.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    if a.cmd == "download":
        download(a.raw_dir, a.yfrom, a.yto)
    else:
        normalize(a.raw_dir, a.parquet_dir, a.workers)
