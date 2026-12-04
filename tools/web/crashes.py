#!/usr/bin/env python3
"""Crash data for the web report (slug: crashes).

Outputs
  report/web/data/crash_points.json   map layer: bike/ped/KSI crashes in the study bbox, 2018-01-01 .. data cutoff
  report/web/data/crash_by_year.json  per-geography x year counts + corridor stats + Bridgeport bike timing
Prints a reconciliation against data/processed/safety-crashes/*.csv.

Sources: Chicago Data Portal, Traffic Crashes - Crashes (85ca-t3if), Traffic Crashes - People (u6pd-qa9d),
Boundaries - Community Areas (igwz-8jzy), Boundaries - Wards 2023- (p293-wvbd).

Definitions
  mode  : "bike" if any People row is BICYCLE or first_crash_type = PEDALCYCLIST; else "ped" if any PEDESTRIAN
          row or first_crash_type = PEDESTRIAN; else "veh". (bike wins ties; ties are rare.)
  sev   : "K" if crash injuries_fatal > 0; "A" if injuries_incapacitating > 0; else "other".
  KSI crash = sev in (K, A).  ksi_people = People rows with injury_classification FATAL / INCAPACITATING INJURY.
  deaths = sum of crash injuries_fatal.
  door  : crash dooring_i = 'Y' (CPD "dooring" indicator on the crash report).
  Halsted corridor: (street_name HALSTED ST, street_no 2600-3900) OR (within 25 m of the Halsted centerline and
          between the 2600 S and 3900 S latitudes). Centerline = median longitude of address-matched crashes.
  35th corridor: (street_name 35TH ST, street_no 800-1600) OR (within 25 m of the 35th centerline, between the
          Halsted and Ashland centerlines). Crashes at 35th/Halsted count in both corridors.
Run: .venv/bin/python tools/web/crashes.py [--refresh]
"""
import json, sys, time, math, statistics, collections, urllib.parse, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/chicago-data-mcp"))
import soda  # noqa: E402  (reads portal credentials from .env)
from shapely.geometry import shape, Point  # noqa: E402
from shapely.prepared import prep  # noqa: E402

SCRATCH = Path("/tmp/claude-1000/s/539581188030/scratchpad/crashes")
SCRATCH.mkdir(parents=True, exist_ok=True)
OUT = ROOT / "report/web/data"
LAT0, LAT1, LON0, LON1 = 41.805, 41.870, -87.700, -87.615
START = "2018-01-01T00:00:00"
ACCESSED = datetime.date.today().isoformat()
REFRESH = "--refresh" in sys.argv


def _get(url, timeout=400):
    """Same auth as soda._get (env vars loaded from .env by soda), with a longer timeout."""
    import os, base64, urllib.request
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    if os.environ.get("SODA_APP_TOKEN"): req.add_header("X-App-Token", os.environ["SODA_APP_TOKEN"])
    kid, sec = os.environ.get("SODA_KEY_ID"), os.environ.get("SODA_KEY_SECRET")
    if kid and sec: req.add_header("Authorization", "Basic " + base64.b64encode(f"{kid}:{sec}".encode()).decode())
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def q(ds, params, tries=4):
    qs = urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            return _get(f"https://{soda.DOMAIN}/resource/{ds}.json?{qs}")
        except Exception as e:  # portal is slow under load; retry
            print("retry", ds, i, e, file=sys.stderr)
            time.sleep(5 * (i + 1))
    raise RuntimeError("portal failed")


def paged(ds, params, size=20000):
    off, out = 0, []
    while True:
        rows = q(ds, {**params, "$limit": size, "$offset": off, "$order": ":id"})
        out += rows
        print(ds, off, len(rows), file=sys.stderr)
        if len(rows) < size:
            return out
        off += size


def cached(name, fn):
    f = SCRATCH / f"{name}.json"
    if f.exists() and not REFRESH:
        return json.load(open(f))
    d = fn()
    json.dump(d, open(f, "w"))
    return d


def i0(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


# ---------------- fetch ----------------
crashes = cached("crashes_bbox", lambda: paged("85ca-t3if", {
    "$select": "crash_record_id,crash_date,latitude,longitude,first_crash_type,injuries_fatal,"
               "injuries_incapacitating,street_no,street_direction,street_name,dooring_i,crash_hour,"
               "crash_month,crash_day_of_week",
    "$where": f"crash_date>='{START}' AND latitude between {LAT0} and {LAT1} AND longitude between {LON0} and {LON1}"}))
people = cached("people_citywide_vru_ksi", lambda: paged("u6pd-qa9d", {
    "$select": "crash_record_id,person_type,injury_classification",
    "$where": f"crash_date>='{START}' AND (person_type in ('BICYCLE','PEDESTRIAN') OR "
              "injury_classification in ('FATAL','INCAPACITATING INJURY'))"}, size=50000))
cas = cached("community_areas", lambda: q("igwz-8jzy", {"$select": "area_numbe,community,the_geom", "$limit": 100}))
wards = cached("wards2023", lambda: q("p293-wvbd", {"$select": "ward,the_geom", "$limit": 60}))

cutoff = max(c["crash_date"] for c in crashes)
print("crashes in bbox:", len(crashes), "cutoff:", cutoff, "people rows:", len(people), file=sys.stderr)

# ---------------- people join ----------------
pp = collections.defaultdict(lambda: {"bike": 0, "ped": 0, "ksi": 0, "k": 0})
for p in people:
    d = pp[p["crash_record_id"]]
    t, inj = p.get("person_type"), p.get("injury_classification")
    if t == "BICYCLE": d["bike"] += 1
    if t == "PEDESTRIAN": d["ped"] += 1
    if inj in ("FATAL", "INCAPACITATING INJURY"): d["ksi"] += 1
    if inj == "FATAL": d["k"] += 1

# ---------------- geographies ----------------
GEO = {}
for c in cas:
    n = {"60": "bridgeport", "34": "armour_square", "59": "mckinley_park"}.get(str(c["area_numbe"]))
    if n: GEO[n] = prep(shape(c["the_geom"]))
GEO["ward11"] = prep(shape([w for w in wards if str(w["ward"]) == "11"][0]["the_geom"]))
w11_bounds = shape([w for w in wards if str(w["ward"]) == "11"][0]["the_geom"]).bounds

recs = []
for c in crashes:
    try:
        lat, lon = float(c["latitude"]), float(c["longitude"])
    except (KeyError, TypeError, ValueError):
        lat = lon = None
    if lat is not None and (lat == 0 or lon == 0): lat = lon = None
    d = pp.get(c["crash_record_id"], {"bike": 0, "ped": 0, "ksi": 0, "k": 0})
    fct = c.get("first_crash_type")
    mode = "bike" if (d["bike"] or fct == "PEDALCYCLIST") else ("ped" if (d["ped"] or fct == "PEDESTRIAN") else "veh")
    kf, ka = i0(c.get("injuries_fatal")), i0(c.get("injuries_incapacitating"))
    recs.append({"id": c["crash_record_id"], "date": c["crash_date"], "yr": int(c["crash_date"][:4]),
                 "mo": int(c["crash_date"][5:7]), "hr": i0(c.get("crash_hour")), "dow": i0(c.get("crash_day_of_week")),
                 "lat": lat, "lon": lon, "mode": mode, "fct": fct, "kf": kf,
                 "sev": "K" if kf > 0 else ("A" if ka > 0 else "other"), "ksi_people": d["ksi"],
                 "door": 1 if c.get("dooring_i") == "Y" else 0, "sn": c.get("street_name") or "",
                 "sd": c.get("street_direction") or "", "no": i0(c.get("street_no")),
                 "bike_fct": fct == "PEDALCYCLIST", "ped_fct": fct == "PEDESTRIAN"})

# ---------------- corridors ----------------
M_PER_DEG_LAT = 111_132
M_PER_DEG_LON = 111_320 * math.cos(math.radians(41.835))


def fit(rs, key):  # linear fit lat (or lon) ~ street_no
    xs = [r["no"] for r in rs]; ys = [r[key] for r in rs]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return lambda n: my + b * (n - mx)


hal = [r for r in recs if r["sn"] == "HALSTED ST" and r["sd"] == "S" and 2600 <= r["no"] <= 3900 and r["lat"]]
hal_lon = statistics.median(r["lon"] for r in hal)
hal_lat_at = fit(hal, "lat")
th = [r for r in recs if r["sn"] == "35TH ST" and r["sd"] == "W" and 800 <= r["no"] <= 1600 and r["lat"]]
th_lat = statistics.median(r["lat"] for r in th)
ash = [r for r in recs if r["sn"] == "ASHLAND AVE" and r["sd"] == "S" and 3300 <= r["no"] <= 3700 and r["lat"]]
ash_lon = statistics.median(r["lon"] for r in ash)
BUF = 25
H_N, H_S = hal_lat_at(2600), hal_lat_at(3900)
CENTER = {"halsted_lon": round(hal_lon, 6), "halsted_lat_26th(2600S)": round(H_N, 6),
          "halsted_lat_pershing(3900S)": round(H_S, 6), "35th_lat": round(th_lat, 6), "ashland_lon": round(ash_lon, 6)}


def in_halsted(r, how="union"):
    a = r["sn"] == "HALSTED ST" and 2600 <= r["no"] <= 3900
    b = bool(r["lat"]) and abs(r["lon"] - hal_lon) * M_PER_DEG_LON <= BUF and H_S - BUF / M_PER_DEG_LAT <= r["lat"] <= H_N + BUF / M_PER_DEG_LAT
    return {"union": a or b, "address": a, "buffer": b}[how]


def in_35th(r, how="union"):
    a = r["sn"] == "35TH ST" and 800 <= r["no"] <= 1600
    b = bool(r["lat"]) and abs(r["lat"] - th_lat) * M_PER_DEG_LAT <= BUF and ash_lon - BUF / M_PER_DEG_LON <= r["lon"] <= hal_lon + BUF / M_PER_DEG_LON
    return {"union": a or b, "address": a, "buffer": b}[how]


for r in recs:
    pt = Point(r["lon"], r["lat"]) if r["lat"] else None
    r["geo"] = {g for g, P in GEO.items() if pt is not None and P.contains(pt)}
    if in_halsted(r): r["geo"].add("halsted_26th_pershing")
    if in_35th(r): r["geo"].add("35th_ashland_halsted")

GEOS = ["bridgeport", "armour_square", "mckinley_park", "ward11", "halsted_26th_pershing", "35th_ashland_halsted"]
YEARS = list(range(2018, 2027))
YTD_MMDD = "11-30"  # same-period comparison window (Jan 1 - Nov 30) avoids the last days' reporting lag


def agg(rs):
    return {"total": len(rs), "ksi": sum(r["sev"] != "other" for r in rs), "ksi_people": sum(r["ksi_people"] for r in rs),
            "deaths": sum(r["kf"] for r in rs), "bike": sum(r["mode"] == "bike" for r in rs),
            "ped": sum(r["mode"] == "ped" for r in rs), "door": sum(r["door"] for r in rs),
            "door_bike": sum(r["door"] and r["mode"] == "bike" for r in rs)}


by_year = {}
for g in GEOS:
    rows = []
    for y in YEARS:
        rs = [r for r in recs if g in r["geo"] and r["yr"] == y]
        a = agg(rs)
        ytd = [r for r in rs if r["date"][5:10] <= YTD_MMDD]
        a.update({"ytd_total": len(ytd), "ytd_ksi": sum(r["sev"] != "other" for r in ytd),
                  "ytd_bike": sum(r["mode"] == "bike" for r in ytd)})
        rows.append([y] + [a[k] for k in ["total", "ksi", "ksi_people", "deaths", "bike", "ped", "door", "door_bike",
                                          "ytd_total", "ytd_ksi", "ytd_bike"]])
    by_year[g] = rows
COLS = ["year", "total", "ksi", "ksi_people", "deaths", "bike", "ped", "door", "door_bike", "ytd_total", "ytd_ksi", "ytd_bike"]

# ---------------- item 3 stats ----------------
stats = {}
for g, f in [("halsted_26th_pershing", in_halsted), ("35th_ashland_halsted", in_35th)]:
    s = {}
    for how in ["union", "address", "buffer"]:
        rs = [r for r in recs if f(r, how)]
        bk = [r for r in rs if r["mode"] == "bike"]
        s[how] = {"crashes": len(rs), "bike": len(bk), "bike_door": sum(r["door"] for r in bk),
                   "bike_ksi_2018_2022": sum(r["sev"] != "other" and r["yr"] <= 2022 for r in bk),
                   "bike_ksi_2023_2026": sum(r["sev"] != "other" and r["yr"] >= 2023 for r in bk),
                  "crashes_per_year_2018_2025": round(sum(r["yr"] <= 2025 for r in rs) / 8, 1),
                  "crashes_per_year_2021_2025": round(sum(2021 <= r["yr"] <= 2025 for r in rs) / 5, 1)}
    stats[g] = s
br_bike = [r for r in recs if "bridgeport" in r["geo"] and r["mode"] == "bike"]
br_bike_full = [r for r in br_bike if r["yr"] <= 2025]
timing = {
    "geography": "Bridgeport community area (60)", "mode": "bike crashes (definition above)",
    "hour_2018_2026": [sum(r["hr"] == h for r in br_bike) for h in range(24)],
    "month_2018_2025": [sum(r["mo"] == m for r in br_bike_full) for m in range(1, 13)],
    "dow_2018_2026_sun_first": [sum(r["dow"] == d for r in br_bike) for d in range(1, 8)],
    "n_2018_2026": len(br_bike), "n_2018_2025": len(br_bike_full),
    "share_3pm_to_7pm": round(sum(15 <= r["hr"] <= 18 for r in br_bike) / max(1, len(br_bike)), 3),
    "share_may_to_sep_2018_2025": round(sum(5 <= r["mo"] <= 9 for r in br_bike_full) / max(1, len(br_bike_full)), 3),
}
door_all_br = [r for r in br_bike if r["door"]]
timing["bike_door_2018_2026"] = len(door_all_br)

# ---------------- points ----------------
SUFFIX = {"ST", "AVE", "RD", "BLVD", "PL", "DR", "PKWY", "CT", "TER", "EXPY", "HWY", "SQ", "WAY", "PLZ", "LN", "ROW"}


def short(sn):
    w = sn.split()
    if len(w) > 1 and w[-1] in SUFFIX: w = w[:-1]
    return " ".join(x.capitalize() for x in w)


pts = [[round(r["lat"], 5), round(r["lon"], 5), r["yr"], r["mo"], r["mode"], r["sev"], short(r["sn"]), r["door"]]
       for r in sorted(recs, key=lambda r: r["date"])
       if r["lat"] and (r["mode"] != "veh" or r["sev"] != "other")]
meta_common = {"source": "Chicago Data Portal, Traffic Crashes - Crashes (85ca-t3if) joined to People (u6pd-qa9d)",
               "url": "https://data.cityofchicago.org/d/85ca-t3if", "accessed": ACCESSED,
               "window": f"2018-01-01 to {cutoff[:10]} (latest crash_date in the pull: {cutoff}); 2026 is partial and the "
                         "final weeks are under-reported because reports arrive late",
               "bbox": [LAT0, LAT1, LON0, LON1],
               "definitions": {"mode": "bike if any person_type BICYCLE or first_crash_type PEDALCYCLIST; else ped if any "
                                       "PEDESTRIAN or first_crash_type PEDESTRIAN; else veh (bike wins ties)",
                               "sev": "K = crash injuries_fatal>0; A = injuries_incapacitating>0 (and not K); other",
                               "door": "1 if CPD dooring_i = 'Y'",
                               "note": "CPD data; expressway crashes (state police) mostly absent"}}
json.dump({"meta": {**meta_common, "filter": "crashes with mode bike or ped, or sev K/A",
                    "cols": ["lat", "lon", "year", "month", "mode", "sev", "street", "door"], "n": len(pts)},
           "rows": pts}, open(OUT / "crash_points.json", "w"), separators=(",", ":"))

json.dump({"meta": {**meta_common, "cols": COLS,
                    "col_defs": {"total": "all crashes", "ksi": "crashes with >=1 fatal or incapacitating injury",
                                 "ksi_people": "people killed or incapacitated (People table)",
                                 "deaths": "sum of injuries_fatal", "bike": "bike crashes", "ped": "pedestrian crashes",
                                 "door": "crashes with dooring_i=Y (any mode)", "door_bike": "bike crashes with dooring_i=Y",
                                 "ytd_*": f"same metric, Jan 1 - {YTD_MMDD} of each year (like-for-like with 2026)"},
                    "geographies": {"bridgeport": "community area 60 (polygon igwz-8jzy)",
                                    "armour_square": "community area 34", "mckinley_park": "community area 59",
                                    "ward11": "Ward 11, 2023- map (p293-wvbd)",
                                    "halsted_26th_pershing": "HALSTED ST 2600-3900 by address OR within 25 m of the Halsted "
                                                             "centerline between 2600 S and 3900 S",
                                    "35th_ashland_halsted": "35TH ST 800-1600 by address OR within 25 m of the 35th "
                                                            "centerline between Ashland and Halsted"},
                    "centerlines": CENTER},
           "by_year": by_year, "corridor_stats": stats, "bridgeport_bike_timing": timing},
          open(OUT / "crash_by_year.json", "w"), separators=(",", ":"))

# ---------------- reconciliation ----------------
print("\nWard11 polygon bounds (lon0,lat0,lon1,lat1):", w11_bounds, " old crash_queries BOX: lat 41.818-41.856, lon -87.687..-87.624")
OLD = ROOT / "data/processed/safety-crashes"
import csv  # noqa: E402
for g, f in [("bridgeport", "Bridgeport"), ("armour_square", "ArmourSquare"), ("mckinley_park", "McKinleyPark"), ("ward11", "Ward11")]:
    old = {int(r["year"]): r for r in csv.DictReader(open(OLD / f"ksi_by_year_{f}.csv"))}
    print(f"\n{g}: year new_total/old_crashes  new_ksi_people/old_KSI  new_deaths/old_fatal")
    for row in by_year[g]:
        o = old.get(row[0], {})
        print(row[0], f"{row[1]}/{o.get('crashes')}", f"{row[3]}/{o.get('KSI')}", f"{row[4]}/{o.get('fatal')}")
old = list(csv.DictReader(open(OLD / "corridor_trend_2018_2026.csv")))
print("\nCorridor reconcile: old CSV (address, first_crash_type) vs union definition")
for cname, g, f, addr in [("Halsted 26th-Pershing", "halsted_26th_pershing", in_halsted,
                           lambda r: r["sn"] == "HALSTED ST" and r["sd"] == "S" and 2600 <= r["no"] <= 3999),
                          ("35th Halsted-Ashland", "35th_ashland_halsted", in_35th,
                           lambda r: r["sn"] == "35TH ST" and r["sd"] == "W" and 800 <= r["no"] <= 1599)]:
    for o in [x for x in old if x["corridor"] == cname]:
        y = int(o["yr"])
        rs = [r for r in recs if r["yr"] == y and addr(r)]
        new = by_year[g][YEARS.index(y)]
        print(cname, y, f"old crashes {o['crashes']} / replicated {len(rs)} / union {new[1]}",
              f"| old bike(fct) {o['bike_crashes']} / repl {sum(r['bike_fct'] for r in rs)} / union bike(any) {new[5]}",
              f"| old ped {o['ped_crashes']} / union ped {new[6]}")
print("\nCENTER", CENTER)
print("stats", json.dumps(stats, indent=1))
print("timing", timing)
print("points", len(pts), "size KB", round((OUT / "crash_points.json").stat().st_size / 1024))
oneil = [r for r in recs if r["date"].startswith("2026-06-05") and r["sn"] == "HALSTED ST"]
print("O'Neil acceptance:", [(r["mode"], r["sev"], r["door"], sorted(r["geo"])) for r in oneil])

# ---------------- KSI people by age band, 2021-2025 (Bridgeport, Ward 11) ----------------
ppl_age = cached("people_ksi_age_2021_2025", lambda: paged("u6pd-qa9d", {
    "$select": "crash_record_id,person_type,age,injury_classification",
    "$where": "crash_date between '2021-01-01T00:00:00' and '2025-12-31T23:59:59' AND "
              "injury_classification in ('FATAL','INCAPACITATING INJURY')"}, size=50000))


def band(a):  # same bands as tools/safety-crashes/crash_queries.py
    try: a = int(float(a))
    except (TypeError, ValueError): return "unknown"
    return "unknown" if a <= 0 else ("<18" if a < 18 else ("65+" if a >= 65 else "18-64"))


geo_of = {r["id"]: r["geo"] for r in recs}
ages = {g: collections.Counter() for g in ["bridgeport", "ward11"]}
for p in ppl_age:
    for g in ages:
        if g in geo_of.get(p["crash_record_id"], ()):
            ages[g][band(p.get("age"))] += 1; ages[g]["total"] += 1
print("KSI people by age 2021-2025:", {g: dict(c) for g, c in ages.items()})
cby = json.load(open(OUT / "crash_by_year.json"))
cby["ksi_people_by_age_2021_2025"] = {g: dict(c) for g, c in ages.items()}
json.dump(cby, open(OUT / "crash_by_year.json", "w"), separators=(",", ":"))
