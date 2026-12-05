"""Traffic volume, speed-camera and street-design facts for the Connecting Bridgeport corridors.

Writes report/web/data/traffic.json. Run from the repo root:
    .venv/bin/python tools/web/traffic.py            # core data (a few minutes at most)
    .venv/bin/python tools/web/traffic.py --speeds   # also pull CTA bus-probe speeds on Halsted (slow; portal often times out)

Sources (all accessed 2026-12-04):
  City of Chicago "Average Daily Traffic Counts" gc7y-n4xa (camera-derived, 30-day rolling average, per direction)
  City of Chicago "Average Daily Traffic Counts - 2006 Study - Historical" pfsx-4n4m (context only)
  IDOT AADT 2025 layer (gis1.dot.illinois.gov AADT_Historical/MapServer/2025; each segment carries its own count year)
  IDOT District 1 Roads 2017 (IRIS inventory: lanes, surface width, parking, speed limit, median)
  IDOT Jurisdiction + National Highway System layers
  City "Speed Camera Locations" 4i42-qv3h and "Speed Camera Violations" hhkd-xvj4
  CTA "Bus Routes - Daily Totals by Route" jyb9-n7fm, "Bus Routes" 6uva-a5ei (alignment), bynn-gwxy (route names)
  Chicago Traffic Tracker segment speeds 2024-2026 4g9f-3jbs (optional --speeds)
"""
import json, math, sys, time, urllib.parse, urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/chicago-data-mcp"))
import soda  # noqa: E402

OUT = ROOT / "report/web/data/traffic.json"
ACCESSED = "2026-12-04"
BBOX = dict(lat=(41.805, 41.870), lon=(-87.700, -87.615))
CORE = dict(lat=(41.818, 41.850), lon=(-87.680, -87.625))
IDOT_AADT = "https://gis1.dot.illinois.gov/arcgis/rest/services/AdministrativeData/AADT_Historical/MapServer/2025"
IDOT_ROADS17 = "https://services2.arcgis.com/aIrBD8yn1TDTEXoz/arcgis/rest/services/D1_Roads_2017/FeatureServer/0"
IDOT_JUR = "https://gis1.dot.illinois.gov/arcgis/rest/services/AdministrativeData/Jurisdiction/MapServer/0"
IDOT_NHS = "https://gis1.dot.illinois.gov/arcgis/rest/services/AdministrativeData/FunctionalClass/MapServer/1"

# Proposal corridors as simple lines (lon, lat) for clipping and distance tests.
CORRIDORS = {
    "Halsted": [(-87.6462, 41.8235), (-87.6464, 41.8453)],      # Pershing (39th) -> 26th
    "35th": [(-87.6656, 41.8305), (-87.6461, 41.8308)],         # Ashland -> Halsted
    "26th": [(-87.6383, 41.8454), (-87.6303, 41.8456)],         # Canal -> Federal (curb segments lie inside)
    "Union": [(-87.6435, 41.8235), (-87.6440, 41.8454)],        # Pershing -> 26th (extent not published)
    "Emerald": [(-87.6450, 41.8235), (-87.6454, 41.8453)],      # Pershing -> 26th (extent not published)
}


def nice(e):
    """'W 27TH ST' -> '27th St'"""
    w = [x for x in e.split() if x not in ("N", "S", "E", "W")]
    return " ".join(x.lower() if x[:1].isdigit() else x.capitalize() for x in w)


def r5(x):
    return round(float(x), 5)


def inbox(lat, lon, box):
    return box["lat"][0] <= float(lat) <= box["lat"][1] and box["lon"][0] <= float(lon) <= box["lon"][1]


def dist_m(lon, lat, line):
    """Distance in metres from a point to a 2-point segment (equirectangular)."""
    kx, ky = 111320 * math.cos(math.radians(41.83)), 110540
    (x1, y1), (x2, y2) = [(a * kx, b * ky) for a, b in line]
    px, py = lon * kx, lat * ky
    dx, dy = x2 - x1, y2 - y1
    t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def arcgis(url, **params):
    base = dict(f="json", outFields="*", returnGeometry="false", inSR=4326, outSR=4326)
    base.update(params)
    q = urllib.parse.urlencode(base)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(f"{url}/query?{q}", timeout=90) as r:
                d = json.load(r)
            if "error" in d:
                raise RuntimeError(d["error"])
            return d.get("features", [])
        except Exception as e:  # retry transient failures
            if attempt == 2:
                raise
            time.sleep(3)


def env(box):
    return f"{box['lon'][0]},{box['lat'][0]},{box['lon'][1]},{box['lat'][1]}"


def sq(ds, soql, tries=3):
    for attempt in range(tries):
        try:
            return soda.query(ds, soql)
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(5)


# ---------------------------------------------------------------- 1. ADT
def city_adt():
    """Camera-derived ADT (gc7y-n4xa). Values are per direction; pair directions and sum."""
    roads = ["HALSTED", "35TH", "26TH", "EMERALD", "UNION", "31ST", "PERSHING"]
    last = sq("gc7y-n4xa", "$select=max(timestamp) as t")[0]["t"][:10]
    snap = sq("gc7y-n4xa",
              f"$select=segmentid,roadname,direction,fromsegment,tosegment,vehiclecount,midpointlat,midpointlon"
              f"&$where=timestamp='{last}T00:00:00' AND roadname in({','.join(repr(r) for r in roads)})&$limit=5000")
    snap = [s for s in snap if inbox(s["midpointlat"], s["midpointlon"], CORE)]
    segs = [s["segmentid"] for s in snap]
    # Stability check: mean/min/max of the daily 30-day averages since 2026-05-01 (CDOT: data more accurate from May 2026).
    stats = {}
    for i in range(0, len(segs), 10):
        chunk = segs[i:i + 10]
        rows = sq("gc7y-n4xa",
                  f"$select=segmentid,avg(vehiclecount) as a,min(vehiclecount) as lo,max(vehiclecount) as hi,count(*) as n"
                  f"&$where=segmentid in({','.join(chunk)}) AND timestamp>='2026-05-01T00:00:00'&$group=segmentid")
        for r in rows:
            stats[r["segmentid"]] = r
    # Pair opposite directions whose midpoints lie within ~100 m (same block, slightly different segment ends).
    groups = []
    for s in snap:
        la, lo = float(s["midpointlat"]), float(s["midpointlon"])
        for g in groups:
            g0 = g[0]
            if (g0["roadname"] == s["roadname"] and g0["direction"] != s["direction"] and len(g) == 1
                    and math.hypot((la - float(g0["midpointlat"])) * 110540, (lo - float(g0["midpointlon"])) * 83000) < 100):
                g.append(s)
                break
        else:
            groups.append([s])
    out = []
    for dirs in groups:
        road = dirs[0]["roadname"]
        lat = sum(float(x["midpointlat"]) for x in dirs) / len(dirs)
        lon = sum(float(x["midpointlon"]) for x in dirs) / len(dirs)
        name = {"35TH": "35th", "26TH": "26th", "31ST": "31st"}.get(road, road.title())
        ends = sorted({x.get("fromsegment", "?") for x in dirs} | {x.get("tosegment", "?") for x in dirs})
        st = [stats.get(x["segmentid"]) for x in dirs]
        out.append(dict(
            street=name, location=" to ".join(nice(e) for e in ends if e != "?"),
            lat=r5(lat), lon=r5(lon),
            adt=(sum(int(x["vehiclecount"]) for x in dirs) if len(dirs) == 2 else None),
            one_direction_count=(int(dirs[0]["vehiclecount"]) if len(dirs) == 1 else None),
            by_dir={x["direction"]: int(x["vehiclecount"]) for x in dirs},
            adt_mean_since_may=(round(sum(float(s["a"]) for s in st)) if all(st) and len(dirs) == 2 else None),
            adt_range_since_may=([round(sum(float(s["lo"]) for s in st)), round(sum(float(s["hi"]) for s in st))] if all(st) and len(dirs) == 2 else None),
            two_way=len(dirs) == 2, year=2026,
            window=f"30-day average ending {last}; mean/range over daily values {('2026-05-01')} to {last}",
            source="City of Chicago, Average Daily Traffic Counts (gc7y-n4xa), camera-derived",
            on_proposal=any(dist_m(float(lon), float(lat), CORRIDORS[k]) < 80 for k in CORRIDORS if k.lower() in name.lower())))
    return sorted(out, key=lambda r: (r["street"], -r["lat"])), last


def idot_aadt():
    feats = arcgis(IDOT_AADT, geometry=env(CORE), geometryType="esriGeometryEnvelope",
                   spatialRel="esriSpatialRelIntersects", returnGeometry="true",
                   outFields="ROAD_NAME,AADT,AADT_YR,HCV_AADT,INVENTORY")
    want = {"Halsted St": "Halsted", "35th St": "35th", "26th St": "26th", "Union Ave": "Union",
            "31st St": "31st", "Pershing Rd": "Pershing"}
    groups = defaultdict(list)
    for f in feats:
        a = f["attributes"]
        if a["ROAD_NAME"] not in want:
            continue
        pts = [p for path in f["geometry"]["paths"] for p in path]
        groups[(want[a["ROAD_NAME"]], a["AADT"], a["AADT_YR"])].extend(pts)
    out = []
    for (st, aadt, yr), pts in groups.items():
        lons, lats = [p[0] for p in pts], [p[1] for p in pts]
        mid = (sum(lons) / len(lons), sum(lats) / len(lats))
        out.append(dict(street=st, location=idot_label(st, min(lats), max(lats), min(lons), max(lons)),
                        extent=dict(lat=[r5(min(lats)), r5(max(lats))], lon=[r5(min(lons)), r5(max(lons))]), lat=r5(mid[1]), lon=r5(mid[0]),
                        adt=aadt, year=yr, two_way=True,
                        window=f"Annual average daily traffic, count year {yr} (published in IDOT 2025 AADT layer)",
                        source="IDOT Average Annual Daily Traffic 2025 layer (AADT_Historical/MapServer/2025)",
                        on_proposal=any(dist_m(mid[0], mid[1], CORRIDORS[k]) < 120 for k in CORRIDORS if k == st)))
    # Emerald: only figure is in the 2017 IRIS roads file
    em = arcgis(IDOT_ROADS17, where="ROAD_NAME='EMERALD AV'", geometry=env(CORE), geometryType="esriGeometryEnvelope",
                spatialRel="esriSpatialRelIntersects", returnGeometry="true", outFields="ROAD_NAME,AADT,AADT_YR")
    em = [f for f in em if f["attributes"]["AADT"]]
    if em:
        pts = [p for f in em for path in f["geometry"]["paths"] for p in path]
        near = [p for p in pts if 41.82 < p[1] < 41.85] or pts
        out.append(dict(street="Emerald", location="IDOT IRIS segment near 35th St", lat=r5(near[0][1]), lon=r5(near[0][0]),
                        adt=em[0]["attributes"]["AADT"], year=int(em[0]["attributes"]["AADT_YR"]), two_way=False,
                        window=f"AADT count year {em[0]['attributes']['AADT_YR']} (IDOT District 1 Roads 2017 file)",
                        source="IDOT District 1 Roads 2017 (IRIS)", on_proposal=True))
    return sorted(out, key=lambda r: (r["street"], -r["adt"]))


NS = [(41.8233, "Pershing"), (41.8308, "35th"), (41.8381, "31st"), (41.8453, "26th"), (41.8477, "Archer"), (41.8521, "Cermak"), (41.8168, "43rd")]
EW = [(-87.6812, "Leavitt"), (-87.6777, "Damen"), (-87.6656, "Ashland"), (-87.6618, "Loomis"), (-87.6461, "Halsted"),
      (-87.6412, "Normal"), (-87.6390, "Canal"), (-87.6377, "Stewart"), (-87.6309, "Dan Ryan"), (-87.6262, "State"), (-87.6234, "Michigan")]


def idot_label(st, la0, la1, lo0, lo1):
    near = lambda v, tbl: min(tbl, key=lambda t: abs(t[0] - v))[1]
    if la1 - la0 > lo1 - lo0:
        return f"{near(la0, NS)} to {near(la1, NS)} (IDOT segment)"
    return f"{near(lo0, EW)} to {near(lo1, EW)} (IDOT segment)"


def adt_2006():
    rows = sq("pfsx-4n4m", "$select=street,traffic_volume_count_location_address,date_of_count,total_passing_vehicle_volume,latitude,longitude&$limit=5000")
    keep = ("halsted", "35th", "26th", "31st", "union", "emerald")
    out = []
    for r in rows:
        if not r.get("latitude") or not inbox(r["latitude"], r["longitude"], CORE):
            continue
        st = r["street"].strip().lower()
        if any(st.startswith(k) for k in keep):
            out.append(dict(street=r["street"].split()[0].title(),
                            location=f"{r['traffic_volume_count_location_address']} {r['street'].strip()}",
                            lat=r5(r["latitude"]), lon=r5(r["longitude"]), adt=int(r["total_passing_vehicle_volume"]),
                            year=2006, date=r["date_of_count"][:10], two_way=True,
                            window="Single count, 2006 study (context only; different method)",
                            source="City of Chicago, Average Daily Traffic Counts - 2006 Study (pfsx-4n4m)"))
    return sorted(out, key=lambda r: (r["street"], r["location"]))


# ---------------------------------------------------------------- 2. Speed cameras
def regime(y):
    if y <= 2020:
        return "10+ mph over"
    if y == 2021:
        return "mixed: 10+ until 2021-02-28, 6+ from 2021-03-01"
    return "6+ mph over"


def speed_cameras():
    locs = sq("4i42-qv3h", "$select=location_id,address,first_approach,second_approach,go_live_date,latitude,longitude&$limit=1000")
    locs = {l["location_id"]: l for l in locs if l.get("latitude") and inbox(l["latitude"], l["longitude"], BBOX)}
    v = sq("hhkd-xvj4",
           "$select=camera_id,address,date_extract_y(violation_date) as yr,sum(violations) as v,count(*) as days,"
           "min(latitude) as lat,min(longitude) as lon,max(violation_date) as last"
           f"&$where=latitude between {BBOX['lat'][0]} and {BBOX['lat'][1]} AND longitude between {BBOX['lon'][0]} and {BBOX['lon'][1]}"
           "&$group=camera_id,address,yr&$order=camera_id,yr&$limit=5000")
    cams = {}
    for r in v:
        c = cams.setdefault(r["camera_id"], dict(id=r["camera_id"], address=r["address"].title(),
                                                  lat=r5(r["lat"]), lon=r5(r["lon"]), years=[]))
        y = int(r["yr"])
        c["years"].append(dict(yr=y, violations=int(float(r["v"])), days_with_record=int(r["days"]),
                               last=r["last"][:10], threshold=regime(y)))
    for cid, l in locs.items():
        cams.setdefault(cid, dict(id=cid, address=l["address"], lat=r5(l["latitude"]), lon=r5(l["longitude"]), years=[]))
    for c in cams.values():
        l = locs.get(c["id"])
        c["go_live"] = l["go_live_date"][:10] if l else None
        c["approaches"] = "/".join(x for x in (l.get("first_approach"), l.get("second_approach")) if x) if l else None
        c["active_in_location_list"] = bool(l)
        d = min(dist_m(c["lon"], c["lat"], CORRIDORS[k]) for k in ("Halsted", "35th"))
        c["relation"] = "on_corridor" if d < 80 else ("adjacent" if d < 800 else "in_bbox")
        c["dist_to_halsted_or_35th_m"] = round(d)
    order = {"on_corridor": 0, "adjacent": 1, "in_bbox": 2}
    return sorted(cams.values(), key=lambda c: (order[c["relation"]], c["id"]))


# ---------------------------------------------------------------- 3. Street facts
IRIS_PRK = {"0": "undetermined", "1": "no parking (peak hours)", "2": "parallel parking", "3": "diagonal parking", "4": "other"}
IRIS_MED = {0: "none", 1: "unprotected", 2: "curbed", 3: "positive barrier", 4: "rumble strip", 5: "painted", 6: "cable", 7: "traversable"}
IRIS_SPC = {"0": "none", "1": "right+left turn lanes", "2": "right turn lane", "3": "left turn lane", "4": "bi-directional turn lane"}


def iris_corridor(name, road_names, box):
    feats = arcgis(IDOT_ROADS17, where=" OR ".join(f"ROAD_NAME='{r}'" for r in road_names),
                   geometry=box, geometryType="esriGeometryEnvelope", spatialRel="esriSpatialRelIntersects",
                   outFields="ROAD_NAME,LNS,SURF_WTH,LN_WTH,PRK_LT,PRK_RT,SP_LIM,JUR_TYPE,FC_NAME,MED_TYP,MED_WTH,LN_SPC,OP_1_2_WAY,TRK_RT")
    A = [f["attributes"] for f in feats]
    if not A:
        return None

    def vals(k, fn=lambda x: x):
        return sorted({fn(a[k]) for a in A}, key=str)
    return dict(segments=len(A), through_lanes_peak=vals("LNS"), surface_width_ft=vals("SURF_WTH"),
                lane_width_ft=vals("LN_WTH"), parking_left=vals("PRK_LT", lambda x: IRIS_PRK.get(x, x)),
                parking_right=vals("PRK_RT", lambda x: IRIS_PRK.get(x, x)), speed_limit_mph=vals("SP_LIM"),
                median=vals("MED_TYP", lambda x: IRIS_MED.get(x, x)), median_width_ft=vals("MED_WTH"),
                special_lanes=vals("LN_SPC", lambda x: IRIS_SPC.get(x, x)), functional_class=vals("FC_NAME"),
                one_or_two_way=vals("OP_1_2_WAY"))


def jurisdiction(box):
    j = arcgis(IDOT_JUR, geometry=box, geometryType="esriGeometryEnvelope", spatialRel="esriSpatialRelIntersects",
               outFields="ROAD_NAME,JUR_TYPE")
    n = arcgis(IDOT_NHS, geometry=box, geometryType="esriGeometryEnvelope", spatialRel="esriSpatialRelIntersects", outFields="NHS")
    return {f["attributes"]["ROAD_NAME"]: f["attributes"]["JUR_TYPE"] for f in j}, sorted({f["attributes"]["NHS"] for f in n})


def cta():
    names = {r["route"]: r["routename"] for r in sq("bynn-gwxy", "$select=route,routename,max(month_beginning) as m&$where=route in('8','35')&$group=route,routename&$order=m")}
    rides = sq("jyb9-n7fm", "$select=route,date_extract_y(date) as yr,avg(rides) as avg,count(*) as n,max(date) as last"
                            "&$where=route in('8','35') AND daytype='W' AND date>='2019-01-01'&$group=route,yr&$order=route,yr")
    shapes = sq("6uva-a5ei", "$where=route in('8','35')&$limit=10")
    align = {}
    for s in shapes:
        pts = [p for line in s["the_geom"]["coordinates"] for p in line]
        on35 = [p for p in pts if abs(p[1] - 41.8306) < 0.0006 and -87.6660 <= p[0] <= -87.6455]
        onH = [p for p in pts if abs(p[0] + 87.6462) < 0.0005 and 41.8230 <= p[1] <= 41.8455]
        align[s["route"]] = dict(runs_on_35th_ashland_halsted=len(on35) >= 10, runs_on_halsted_26th_pershing=len(onH) >= 10)
    out = {}
    for rt in ("8", "35"):
        out[rt] = dict(route=rt, name=names.get(rt), alignment_check=align.get(rt),
                       weekday_avg_rides=[dict(yr=int(r["yr"]), avg=round(float(r["avg"])), days=int(r["n"]), last=r["last"][:10])
                                          for r in rides if r["route"] == rt],
                       note="Route-wide boardings (whole route, not just Bridgeport). Weekdays only (daytype W).")
    return out


def street_facts():
    boxes = {"Halsted": "-87.6470,41.8240,-87.6455,41.8450",
             "35th": "-87.6650,41.8300,-87.6470,41.8312",
             "26th": "-87.6390,41.8450,-87.6300,41.8460",
             "Union": "-87.6443,41.8240,-87.6432,41.8450",
             "Emerald": "-87.6457,41.8240,-87.6446,41.8450"}
    names = {"Halsted": ["Halsted St"], "35th": ["35th St"], "26th": ["26th St"], "Union": ["Union Ave"], "Emerald": ["EMERALD AV"]}
    jur_label = {"1": "State", "2": "Other State Agency", "3": "County", "4": "Municipality", "5": "Federal"}
    facts = {}
    for k, box in boxes.items():
        iris = iris_corridor(k, names[k], box)
        jur, nhs = jurisdiction(box)
        jt = next((v for rn, v in jur.items() if rn in names[k]), None)
        facts[k] = dict(
            iris_2017=iris,
            iris_source=dict(source="IDOT District 1 Roads 2017 (IRIS inventory); code meanings from IRIS Roadway Information & Procedure Manual (2014)",
                             url=IDOT_ROADS17, vintage="2017 inventory", label="PARTIAL",
                             note="LNS = peak-hour through lanes; SURF_WTH = through-traffic surface incl. parking, excl. turn lanes/median; PRK = peak-hour parking. Municipal fields may be stale."),
            jurisdiction=jur_label.get(jt, jt), nhs_codes_in_box=nhs,
            state_route=False,
            state_route_source=dict(source="IDOT Jurisdiction layer (JUR_TYPE) + IDOT AADT layer (blank marked-route name) + NHS layer",
                                    url=IDOT_JUR, label="VERIFIED"),
            bus_route={"Halsted": "8", "35th": "35"}.get(k),
            curb_to_curb_ft="unknown",
            curb_to_curb_source=dict(source="No official curb-to-curb measurement found (IRIS surface width is not curb-to-curb)", label="UNVERIFIED"))
    if facts["Emerald"]["iris_2017"]:
        facts["Emerald"]["iris_2017"]["surface_width_ft_note"] = "IRIS codes 9 ft / lane width 0 on local streets: placeholder, not a measurement"
    if facts["Union"]["iris_2017"]:
        facts["Union"]["iris_2017"]["surface_width_ft_note"] = "IRIS codes 9 ft / lane width 0 on local streets: placeholder, not a measurement"
    return facts


# ---------------------------------------------------------------- optional: bus-probe speeds
def bus_speeds():
    segs = {"1214": "Halsted NB Pershing->35th", "1215": "Halsted NB 35th->31st", "1216": "Halsted NB 31st->Archer",
            "1250": "Halsted SB 35th->Pershing", "1251": "Halsted SB 31st->35th", "1252": "Halsted SB Archer->31st"}
    out = []
    for sid, label in segs.items():
        try:
            r = sq("4g9f-3jbs", f"$select=hour,avg(speed) as v,count(*) as n&$where=segment_id={sid} AND time between "
                                "'2025-09-01T00:00:00' and '2025-11-30T23:59:59' AND speed>0 AND day_of_week between 2 and 6"
                                "&$group=hour&$order=hour&$limit=30", tries=2)
        except Exception as e:
            out.append(dict(segment=sid, label=label, mph_by_hour=None, am_peak_7_8=None, pm_peak_16_17=None,
                            midday_11_13=None, note="portal query timed out"))
            continue
        hrs = {int(x["hour"]): round(float(x["v"]), 1) for x in r}
        out.append(dict(segment=sid, label=label, mph_by_hour=hrs,
                        am_peak_7_8=round((hrs.get(7, 0) + hrs.get(8, 0)) / 2, 1),
                        pm_peak_16_17=round((hrs.get(16, 0) + hrs.get(17, 0)) / 2, 1),
                        midday_11_13=round((hrs.get(11, 0) + hrs.get(12, 0) + hrs.get(13, 0)) / 3, 1)))
    return dict(window="Weekdays (Mon-Fri), 2025-09-01 to 2025-11-30; 10-minute records with speed>0, averaged by hour",
                definition="Chicago Traffic Tracker 'observed speed' for a ~half-mile segment in one direction, estimated from GPS traces of CTA buses; CDOT notes segment speeds are volatile",
                source="City of Chicago, Chicago Traffic Tracker - Historical Congestion Estimates by Segment - 2024-2026 (4g9f-3jbs)",
                segments=out)


def main():
    t0 = time.time()
    adt, last = city_adt()
    print(f"city ADT rows {len(adt)} (snapshot {last})", round(time.time() - t0))
    idot = idot_aadt(); print("IDOT rows", len(idot))
    old = adt_2006(); print("2006 rows", len(old))
    cams = speed_cameras(); print("cameras", len(cams))
    facts = street_facts(); print("street facts", list(facts))
    routes = cta(); print("cta", {k: v["name"] for k, v in routes.items()})
    data = dict(
        meta=dict(accessed=ACCESSED, study_bbox=BBOX, core_bbox=CORE,
                  notes=["City ADT 'adt' = sum of both directions (opposite directions paired within ~100 m); rows with only one direction have adt=null and one_direction_count set.",
                         "City camera counts exist only where an enforcement/traffic camera sits: none on 35th between Ashland and Halsted, Emerald, Union or 26th.",
                         "IDOT 'year' is the count year (AADT_YR), not the layer year.",
                         "2006 counts are context only (different method, 20 years old).",
                         "Speed-camera 'violations' are violations recorded by the camera (not speeds, and not necessarily tickets issued); the enforcement threshold dropped from 10+ to 6+ mph over on 2021-03-01. 'days_with_record' = days with a row, not days enforced.",
                         "IRIS 2017 surface width = through-traffic surface incl. parking lanes, excluding turn lanes and median; it is not curb-to-curb."]),
        adt=adt + idot,
        adt_2006=old,
        speed_cameras=cams,
        street_facts=dict(corridors=facts, cta=routes),
    )
    if "--speeds" in sys.argv:
        data["bus_probe_speeds"] = bus_speeds()
    elif OUT.exists():  # keep a previously fetched slow block
        prev = json.loads(OUT.read_text())
        if "bus_probe_speeds" in prev:
            b = prev["bus_probe_speeds"]
            b["definition"] = ("Chicago Traffic Tracker 'observed speed' for a ~half-mile segment in one direction, estimated from "
                               "GPS traces of CTA buses; CDOT notes segment speeds are volatile")
            b["segments"] = [dict(segment=x["segment"], label=x["label"], mph_by_hour=None, am_peak_7_8=None, pm_peak_16_17=None,
                                  midday_11_13=None, note="portal query timed out") if "error" in x else x for x in b["segments"]]
            data["bus_probe_speeds"] = b
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, separators=(",", ":")))
    print("wrote", OUT, OUT.stat().st_size, "bytes", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
