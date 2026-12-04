#!/usr/bin/env python3
"""Pull Chicago crash + people records for the 11th Ward study area and summarize
crashes / injuries / KSI / deaths by year, mode and age group.

Run once data.cityofchicago.org is reachable:
    python3 -I crash_queries.py --out /home/user/bike-lane-research/data/processed/safety-crashes

Method: download crashes inside a bounding box around the study area (SODA
within_box), then assign each crash to community areas (Bridgeport 60, Armour
Square 34, McKinley Park 59) and to Ward 11 (2023- boundaries) by local
point-in-polygon. Chinatown is not a community area: it is split between Armour
Square (34) and Near South Side (33); report it separately with a custom polygon
if needed. Expressway crashes are reported by ISP and are mostly absent from the
CPD dataset (note when comparing to IDOT totals).

Definitions (match CDOT/Bike Grid Now usage):
  KSI = people with injury_classification in ('FATAL','INCAPACITATING INJURY')
  Mode = person_type: PEDESTRIAN, BICYCLE (incl. many e-bikes/scooters),
         NON-MOTOR VEHICLE, DRIVER/PASSENGER (vehicle occupants)
  Age bands: <18, 18-64, 65+ (age is null/0 for many records; report unknowns)
"""
import argparse, json, sys, urllib.parse, urllib.request, csv, collections

BASE = "https://data.cityofchicago.org/resource/"
CRASHES, PEOPLE = "85ca-t3if", "u6pd-qa9d"
COMMUNITY_AREAS = "igwz-8jzy"   # Boundaries - Community Areas (verify ID)
WARDS_2023 = "p293-wvbd"        # Boundaries - Wards (2023-) (verify ID)
# Bounding box: NW corner (lat, lon), SE corner. Covers Cermak (22nd) to ~39th, Ashland/Damen to Federal/Stewart.
BOX = (41.8560, -87.6870, 41.8180, -87.6240)
START, END = "2018-01-01T00:00:00", "2026-12-31T23:59:59"

def soda(ds, params):
    url = BASE + ds + ".json?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=120) as r:
        return json.load(r)

def pages(ds, params, size=50000):
    off = 0
    while True:
        rows = soda(ds, {**params, "$limit": size, "$offset": off, "$order": ":id"})
        yield from rows
        if len(rows) < size: break
        off += size

def crash_params():
    n, w, s, e = BOX
    return {"$select": "crash_record_id,crash_date,latitude,longitude,injuries_total,"
                       "injuries_fatal,injuries_incapacitating,most_severe_injury,first_crash_type,street_name,street_no",
            "$where": f"within_box(location,{n},{w},{s},{e}) AND crash_date between '{START}' and '{END}'"}

def people_params():
    n, w, s, e = BOX
    # People has no location; filter by crash_record_id after crash download, or use a
    # subquery-free approach: pull people for KSI + all ped/bike in date window, then join.
    return {"$select": "crash_record_id,person_type,age,sex,injury_classification,crash_date",
            "$where": f"crash_date between '{START}' and '{END}' AND (injury_classification in ('FATAL','INCAPACITATING INJURY') OR person_type in ('PEDESTRIAN','BICYCLE','NON-MOTOR VEHICLE'))"}

def pip(x, y, poly):
    inside = False
    for ring in poly:
        j = len(ring) - 1
        for i in range(len(ring)):
            xi, yi = ring[i]; xj, yj = ring[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                inside = not inside
            j = i
    return inside

def in_geom(lon, lat, geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return any(pip(lon, lat, p) for p in polys)

def age_band(a):
    try: a = int(a)
    except (TypeError, ValueError): return "unknown"
    if a <= 0: return "unknown"
    return "<18" if a < 18 else ("65+" if a >= 65 else "18-64")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); a = ap.parse_args()
    cas = {r["area_numbe"]: r["the_geom"] for r in soda(COMMUNITY_AREAS, {"$limit": 100})
           if r.get("area_numbe") in ("33", "34", "59", "60")}
    ward11 = [r["the_geom"] for r in soda(WARDS_2023, {"$limit": 60}) if str(r.get("ward")) == "11"][0]
    areas = {"Bridgeport(60)": cas["60"], "ArmourSquare(34)": cas["34"], "McKinleyPark(59)": cas["59"],
             "NearSouthSide(33)": cas["33"], "Ward11": ward11}
    crash_area = collections.defaultdict(set); crashes = {}
    for c in pages(CRASHES, crash_params()):
        try: lon, lat = float(c["longitude"]), float(c["latitude"])
        except (KeyError, ValueError): continue
        crashes[c["crash_record_id"]] = c
        for name, g in areas.items():
            if in_geom(lon, lat, g): crash_area[c["crash_record_id"]].add(name)
    summ = collections.Counter()
    for cid, names in crash_area.items():
        yr = crashes[cid]["crash_date"][:4]
        for n in names:
            summ[(n, yr, "crashes")] += 1
            summ[(n, yr, "injuries_total")] += int(float(crashes[cid].get("injuries_total") or 0))
    for p in pages(PEOPLE, people_params()):
        names = crash_area.get(p["crash_record_id"])
        if not names: continue
        yr = p["crash_date"][:4]; inj = p.get("injury_classification", "")
        sev = "fatal" if inj == "FATAL" else ("serious" if inj == "INCAPACITATING INJURY" else "other")
        for n in names:
            summ[(n, yr, f"{p.get('person_type')}|{age_band(p.get('age'))}|{sev}")] += 1
    with open(f"{a.out}/crash_summary_2018_2026.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["area", "year", "metric", "count"])
        for (n, y, m), v in sorted(summ.items()): w.writerow([n, y, m, v])
    print("wrote", f"{a.out}/crash_summary_2018_2026.csv", file=sys.stderr)

if __name__ == "__main__":
    main()
