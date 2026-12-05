"""Comparable-corridor before/after crash check + external evidence (slug: corridors).

Run:  .venv/bin/python tools/web/corridors.py [--refresh]
Writes:
  report/web/data/corridors.json           one row per evaluated Chicago protected-lane corridor
  report/web/data/corridors_meta.json      method, citywide control series, exclusions, scatter test
  report/web/data/evidence_external.json   multi-site external evidence (hand-curated from primary sources)

Method (crash part)
- Crashes: Chicago Data Portal "Traffic Crashes - Crashes" (85ca-t3if), CPD reports. Citywide coverage complete
  from Sept 2017, so windows start no earlier than 2018.
- Corridor geometry: the real centerline rows of the current Bike Routes table (hvv9-38ut, rows updated 2025-12-16),
  selected by street + from/to names; buffered 50 m (local equirectangular metres). Archer is not yet a protected
  row in that table, so its line is a least-squares fit to geocoded crashes with street_name 'ARCHER AVE' between
  Western and 47th St (median residual ~15 m).
- Crashes are pulled per corridor bounding box and tested point-in-buffer locally (shapely).
- Measures (per crash): all crashes; KSI crash = most_severe_injury in (FATAL, INCAPACITATING INJURY);
  bike/ped crash = first_crash_type in (PEDALCYCLIST, PEDESTRIAN).
- Windows: before = up to 3 most recent full calendar years before the install year, >= 2018, excluding 2020;
  after = full calendar years after the install year through 2025. The install year itself is always excluded.
  Exceptions (documented per row): Clark curb upgrade (before = 2022 only, the posts era). Installs of 2024-25
  (Grand, Halsted south, Milwaukee California-Logan, Archer) use Jan-Nov months of each year so that Jan-Nov 2026
  counts: 2024 installs compare Jan-Nov 2021-23 with Jan-Nov 2025-26; Archer (2025) Jan-Nov 2022-24 with Jan-Nov 2026.
  The city control always uses the same months.
- Control: citywide crashes over exactly the same windows/months. pct = corridor % change in annual average;
  city_pct = citywide % change; diff_vs_city = pct - city_pct (percentage points);
  net_pct = ((after/before)/(city_after/city_before) - 1)*100 with an approximate 95% CI from a Poisson
  log-rate-ratio (se = sqrt(1/A + 1/B), city counts treated as fixed).
"""
import json, math, sys, time
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

import numpy as np
from shapely.geometry import shape, Point, LineString
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/chicago-data-mcp"))
import soda  # noqa: E402  (reads .env credentials itself)

CACHE = Path("/tmp/claude-1000/s/539581188030/scratchpad/corr")
CACHE.mkdir(parents=True, exist_ok=True)
OUT = ROOT / "report/web/data"
REFRESH = "--refresh" in sys.argv
ACCESSED = "2026-12-04"
BUF_M = 50.0
LAT0 = 41.85
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110574.0
CITY_END = "2026-12-01"  # 2026 counted Jan 1 - Nov 30 only (data pulled 2026-12-04)

def xy(lon, lat):
    return ((lon + 87.65) * KX, (lat - LAT0) * KY)

def proj(geom):
    if geom.geom_type == "LineString":
        return LineString([xy(x, y) for x, y in geom.coords])
    return unary_union([proj(g) for g in geom.geoms])

def cached(name, fn):
    p = CACHE / name
    if p.exists() and not REFRESH:
        return json.loads(p.read_text())
    for i in range(4):
        try:
            r = fn(); break
        except Exception as e:  # 503s happen on the portal; back off and retry
            print("retry", name, e, file=sys.stderr); time.sleep(5 * (i + 1))
    else:
        raise RuntimeError(name)
    p.write_text(json.dumps(r)); return r

# ---------------------------------------------------------------- corridors
# segs: list of (street, from, to) as spelled in hvv9-38ut (either order)
CORRIDORS = [
    dict(id="milwaukee_western_california", corridor="Milwaukee Ave, Western to California (Logan Square)",
         segs=[("MILWAUKEE AVE", "N WESTERN AVE", "W ARMITAGE AVE"), ("MILWAUKEE AVE", "W ARMITAGE AVE", "N CAMBPELL AVE"),
               ("MILWAUKEE AVE", "N CAMPBELL AVE", "N MAPLEWOOD AVE"), ("MILWAUKEE AVE", "N MAPLEWOOD AVE", "N CALIFORNIA AVE")],
         install_year=2020, before=[2018, 2019], after=[2021, 2022, 2023, 2024, 2025],
         design="plastic curb + posts, parking removed one side",
         install_source="Block Club Chicago 2020-10-05; Sun-Times 2020-09-14; first appears in Bike Routes snapshot as of Jan 2021",
         url="https://blockclubchicago.org/2020/10/05/logan-squares-milwaukee-avenue-gets-protected-bike-lanes-but-some-business-owners-protest-lost-parking/"),
    dict(id="milwaukee_california_logan", corridor="Milwaukee Ave, California to Logan Blvd",
         segs=[("MILWAUKEE AVE", "N CALIFORNIA AVE", "N SACRAMENTO"), ("MILWAUKEE AVE", "N SACRAMENTO AVE", "W LOGAN BLVD")],
         install_year=2024, before=[2021, 2022, 2023], after=[2025, 2026], months="Jan-Nov", design="concrete-protected",
         install_source="CDOT project page 'Milwaukee Avenue - California to Logan' (installed 2024)",
         url="https://chicago.gov/city/en/sites/complete-streets-chicago/home/featured-projects-and-innovations/projects0/MilwaukeeAvenueCaliforniatoLogan.html"),
    dict(id="milwaukee_addison_irving", corridor="Milwaukee Ave, Addison to Irving Park",
         segs=[("MILWAUKEE AVE", "W ADDISON ST", "W IRVING PARK RD")],
         install_year=2020, before=[2018, 2019], after=[2021, 2022, 2023, 2024, 2025], design="protected (type not checked)",
         install_source="Bike Routes snapshots: absent as of Feb 2020, protected as of Jan 2021 (install date inferred, not announced)",
         url="https://data.cityofchicago.org/d/8ec2-eaj2", approx=True),
    dict(id="harrison_ashland_halsted", corridor="Harrison St, Ashland to Halsted",
         segs=[("HARRISON ST", "S ASHLAND AVE", "S HALSTED ST")],
         install_year=2020, before=[2018], after=[2021, 2022, 2023, 2024, 2025], design="protected (type not checked)",
         install_source="Bike Routes snapshots: absent Nov 2018, 77% protected Feb 2020, 100% Jan 2021 (installed 2019-20; 2019 dropped from before)",
         url="https://data.cityofchicago.org/d/ard8-rcb7", approx=True),
    dict(id="loomis_blvd_71_76", corridor="Loomis Blvd, 71st to 76th",
         segs=[("LOOMIS BLVD", "W 76TH ST", "W 71ST ST")],
         install_year=2020, before=[2018, 2019], after=[2021, 2022, 2023, 2024, 2025], design="protected (type not checked)",
         install_source="Bike Routes snapshots: absent Feb 2020, protected Jan 2021 (install date inferred)",
         url="https://data.cityofchicago.org/d/8ec2-eaj2", approx=True),
    dict(id="31st_mlk_lakefront", corridor="31st St, King Dr to lakefront (Moe Dr / 31st Dr)",
         segs=[("31ST ST", "S DR MARTIN LUTHER KING JR DR", "S MOE DR"), ("31ST DR", "S MOE DR", "S FORT DEARBORN")],
         install_year=2019, before=[2018], after=[2021, 2022, 2023, 2024, 2025], design="protected (type not checked)",
         install_source="Bike Routes snapshots: absent Nov 2018, protected Feb 2020 (installed 2019, inferred)",
         url="https://data.cityofchicago.org/d/ard8-rcb7", approx=True),
    dict(id="clark_edgewater_devon_posts", corridor="Clark St, Edgewater to Devon (2021 posts)",
         segs=[("CLARK ST", "W EDGEWATER AVE", "W DEVEON AVE")],
         install_year=2021, before=[2018, 2019], after=[2022, 2023, 2024, 2025],
         design="4-to-3 lane conversion; flex posts 2021, concrete curb 2023 (after window spans both)",
         install_source="Block Club Chicago 2021-12-23; protected in Bike Routes snapshot as of Nov 2021, not Jan 2021",
         url="https://blockclubchicago.org/2021/12/23/clark-streets-bike-lane-made-riding-feel-even-more-dangerous-showing-flaws-in-chicagos-infrastructure-bicyclists-say/"),
    dict(id="clark_edgewater_devon_curb", corridor="Clark St, Edgewater to Devon (2023 curb upgrade vs posts era)",
         segs=[("CLARK ST", "W EDGEWATER AVE", "W DEVEON AVE")],
         install_year=2023, before=[2022], after=[2024, 2025], design="flex posts upgraded to concrete curb, fall 2023",
         install_source="CDOT 'Clark Street Bike Lane Upgrades' page; before window already had posts (mixed baseline)",
         url="https://www.chicago.gov/city/en/sites/complete-streets-chicago/home/featured-projects-and-innovations/projects0/ClarkStreetBikelaneUpgrades.html",
         extra_flags=["mixed_baseline"]),
    dict(id="dearborn_kinzie_north", corridor="Dearborn St, Kinzie to Delaware (northbound extension)",
         segs=[("DEARBORN ST", "W KINZIE ST", "E DELEWARE PL")],
         install_year=2023, before=[2019, 2021, 2022], after=[2024, 2025], design="concrete-protected northbound lane",
         install_source="Streetsblog Chicago 2023-09-21 (concrete islands being installed); 2024-03-13 (in service)",
         url="https://chi.streetsblog.org/2023/09/21/protected-bike-lanes-are-coming-to-dearborn-clark-and-maybe-someday-wells-in-river-north",
         ),
    dict(id="grand_chicago_damen", corridor="Grand Ave, Chicago Ave to Damen",
         segs=[("GRAND AVE", "W CHICAGO AVE", "N DAMEN AVE")],
         install_year=2024, before=[2021, 2022, 2023], after=[2025, 2026], months="Jan-Nov",
         design="protected bike lanes, bus boarding islands, refuge islands, raised crosswalks",
         install_source="CDOT project page 'Grand Ave: Chicago to Ogden' (built summer 2024)",
         url="https://www.chicago.gov/city/en/sites/complete-streets-chicago/home/featured-projects-and-innovations/projects0/GrandAveChicagotoOgden.html"),
    dict(id="halsted_pershing_59th", corridor="Halsted St, Pershing to 59th (New City/Englewood)",
         segs=[("HALSTED ST", "W 41ST ST", "W PERSHING RD"), ("HALSTED ST", "W 47TH ST", "W 41ST ST"),
               ("HALSTED ST", "W GARFIELD BLVD", "W 47TH ST"), ("HALSTED ST", "W 59TH ST", "W GARFIELD BLVD")],
         install_year=2024, before=[2021, 2022, 2023], after=[2025, 2026], months="Jan-Nov", design="protected bike lanes (some segments awaiting hard protection, Jan 2025)",
         install_source="CDOT Complete Streets 2024 Highlights; Streetsblog Chicago 2025-01-03",
         url="https://chicago.gov/city/en/sites/complete-streets-chicago/home/featured-projects-and-innovations/CompleteStreets2024Highlights.html"),
    dict(id="archer_western_47th", corridor="Archer Ave, Western to 47th St (Brighton Park)",
         segs=None, install_year=2025, before=[2022, 2023, 2024], after=[2026], months="Jan-Nov",
         design="4-to-3 road diet, concrete-protected lanes, bus islands; partly modified Apr 2026",
         install_source="CDOT Complete Streets 2025 Highlights (Archer, 47th to Western: construction underway, completion expected 2026); Block Club Chicago 2026-04-30 (new barriers in place, partly modified Apr 2026)",
         extra_flags=["construction_overlap"],
         url="https://blockclubchicago.org/2026/04/30/city-removes-brand-new-concrete-bike-lanes-pedestrian-islands-in-brighton-park-amid-protests/"),
]

EXCLUDED = [
    {"corridor": "Halsted St, 26th to Lumber (north of the proposal)", "reason": "protected before Nov 2018 (in every snapshot); no 'before' period in CPD data"},
    {"corridor": "Loomis St, Eleanor to Cermak (Bridgeport-Pilsen)", "reason": "protected before Nov 2018 (curbs added later, date unsourced); no 'before' period"},
    {"corridor": "31st St, LaSalle to King Dr core", "reason": "protected before Nov 2018; King Dr-lakefront (2019) is evaluated; Wells-LaSalle (~240 m, 2019) too short"},
    {"corridor": "18th St, Canal to Clark", "reason": "protected before Nov 2018. 18th St State-Indiana is new (2022-25) but install year unsourced"},
    {"corridor": "Wells St, Roosevelt to 9th / Wentworth north of 18th / Wells-Wentworth Connector", "reason": "short (<400 m) and install years unsourced (Streetsblog 2023-12-06 describes them as new or not yet open)"},
    {"corridor": "Halsted St, Roosevelt to Van Buren", "reason": "install year unsourced (protected between Nov 2021 and Dec 2025 snapshots)"},
    {"corridor": "Halsted St, Fulton Market to Hubbard (2021 per snapshots)", "reason": "short (364 m); not evaluated"},
    {"corridor": "Dearborn St, Polk to Kinzie (2012; rebuilt 2018-19 and 2024)", "reason": "original install predates CPD citywide data; rebuilds are not a protection change"},
    {"corridor": "Clark St, Montrose to Winnemac (2025)", "reason": "installed from Aug 2025; no full after-year yet"},
    {"corridor": "~55 other corridors first protected between the Nov 2021 and Dec 2025 snapshots", "reason": "exact install year unsourced; a 2022-25 bracket cannot define windows"},
]

# ---------------------------------------------------------------- data
def bike_routes():
    return cached("hvv9-38ut.json", lambda: soda.query("hvv9-38ut", "$limit=5000"))

def corridor_geom(c, routes):
    if c["segs"] is None:  # Archer: fit from crash geocodes
        pts = cached("archer_pts2.json", lambda: soda.query("85ca-t3if",
              "$select=latitude,longitude&$where=street_name='ARCHER AVE' and longitude between -87.7160 and -87.6840 "
              "and latitude>41.8&$limit=20000"))
        a = np.array([[float(p["latitude"]), float(p["longitude"])] for p in pts if "latitude" in p])
        k = np.polyfit(a[:, 1], a[:, 0], 1)
        lons = [-87.6848, -87.7140]  # Western Ave .. 47th St (where the fit line crosses lat 41.808)
        return LineString([(lo, float(np.polyval(k, lo))) for lo in lons])
    gs = []
    for st, f, t in c["segs"]:
        hit = [r for r in routes if r.get("street") == st and {r.get("f_street"), r.get("t_street")} == {f, t}
               and r.get("displayrou") == "Protected Bike Lane"]
        assert hit, (c["id"], st, f, t)
        gs += [shape(h["the_geom"]) for h in hit]
    return unary_union(gs)

def crashes_in(c, geom_ll):
    minx, miny, maxx, maxy = geom_ll.bounds
    m = 0.0012
    where = (f"latitude between {miny-m:.5f} and {maxy+m:.5f} and longitude between {minx-m:.5f} and {maxx+m:.5f} "
             f"and crash_date >= '2018-01-01' and crash_date < '{CITY_END}'")
    sel = "crash_date,latitude,longitude,most_severe_injury,first_crash_type,posted_speed_limit,lane_cnt"
    def pull():
        out, off = [], 0
        while True:
            r = soda.query("85ca-t3if", f"$select={sel}&$where={where}&$order=crash_date&$limit=50000&$offset={off}")
            out += r; off += 50000
            if len(r) < 50000: return out
    rows = cached(f"crashes_{c['id'].replace('_curb','').replace('_posts','')}.json", pull)
    buf = proj(geom_ll).buffer(BUF_M)
    keep = []
    for r in rows:
        if "latitude" not in r: continue
        if buf.contains(Point(xy(float(r["longitude"]), float(r["latitude"])))):
            keep.append(r)
    return keep, proj(geom_ll).length

def city_counts():
    def q(month_cut):
        w = f"crash_date >= '2018-01-01' and crash_date < '{CITY_END}'"
        if month_cut: w += " and date_extract_m(crash_date) <= 11"
        return soda.query("85ca-t3if",
            "$select=date_extract_y(crash_date) as yr, count(*) as n, "
            "sum(case(most_severe_injury in ('FATAL','INCAPACITATING INJURY'),1,true,0)) as ksi, "
            "sum(case(first_crash_type in ('PEDALCYCLIST','PEDESTRIAN'),1,true,0)) as bp"
            f"&$where={w}&$group=yr&$order=yr")
    full = cached("city_full.json", lambda: q(False))
    jan_nov = cached("city_jannov.json", lambda: q(True))
    conv = lambda rs: {int(r["yr"]): {"n": int(r["n"]), "ksi": int(r["ksi"]), "bp": int(r["bp"])} for r in rs}
    return conv(full), conv(jan_nov)

def classify(r):
    ksi = r.get("most_severe_injury") in ("FATAL", "INCAPACITATING INJURY")
    bp = r.get("first_crash_type") in ("PEDALCYCLIST", "PEDESTRIAN")
    return ksi, bp

def pct(a, b):
    return None if not b else round((a / b - 1) * 100, 1)

SNAPS = [("2018-11", "auur-f9g5", "bikeroute"), ("2020-02", "ard8-rcb7", "displayrou"),
         ("2021-01", "8ec2-eaj2", "displayrou"), ("2021-11", "9saw-v2cz", "displayrou")]

def snapshot_presence(routes):
    """Share of each evaluated corridor's current protected length that lies within 25 m of a protected row in each
    deprecated Bike Routes snapshot (as-of dates = dataset metadata 'Time Period'). Cross-check for install years."""
    snaps = {}
    for lab, d, f in SNAPS:
        rows = cached(f"{d}.json", lambda d=d: soda.query(d, "$limit=5000"))
        gs = [proj(shape(r["the_geom"])) for r in rows if "the_geom" in r and (r.get(f) or "").upper() == "PROTECTED BIKE LANE"]
        snaps[lab] = unary_union(gs).buffer(25)
    out = {}
    for c in CORRIDORS:
        if c["segs"] is None: out[c["id"]] = "not a protected row in any snapshot incl. Dec 2025"; continue
        g = proj(corridor_geom(c, routes))
        out[c["id"]] = {k: round(g.intersection(u).length / g.length, 2) for k, u in snaps.items()}
    return out

def grand_detail(routes):
    """KSI crashes on Grand (Chicago-Damen) after the summer-2024 install, split mid-corridor vs end junctions."""
    c = [c for c in CORRIDORS if c["id"] == "grand_chicago_damen"][0]
    g = corridor_geom(c, routes); rows, _ = crashes_in(c, g)
    gp = proj(g); line = gp.geoms[0] if gp.geom_type == "MultiLineString" else gp
    ends = [Point(line.coords[0]), Point(line.coords[-1])]
    if gp.geom_type == "MultiLineString":
        ends = [Point(gg.coords[i]) for gg in gp.geoms for i in (0, -1)]
        ends = [e for e in ends if sum(e.distance(o) < 1 for o in ends) == 1] or ends
    res = []
    for r in rows:
        if r["crash_date"] >= "2024-10-01" and classify(r)[0]:
            pt = Point(xy(float(r["longitude"]), float(r["latitude"])))
            res.append({"date": r["crash_date"][:10], "type": r.get("first_crash_type"),
                        "end_junction": min(pt.distance(e) for e in ends) < 60})
    return {"note": "KSI crashes in 50 m buffer from 2024-10-01 to 2026-11-30; end_junction = within 60 m of a corridor end",
            "cdot_cutoff": "2025-11-11", "crashes": sorted(res, key=lambda x: x["date"])}

# ---------------------------------------------------------------- run
def main():
    routes = bike_routes()
    city_full, city_jn = city_counts()
    out, scatter = [], []
    for c in CORRIDORS:
        g = corridor_geom(c, routes)
        rows, length_m = crashes_in(c, g)
        jan_nov = c.get("months") == "Jan-Nov"
        by = defaultdict(lambda: {"n": 0, "ksi": 0, "bp": 0})
        by_jn = defaultdict(lambda: {"n": 0, "ksi": 0, "bp": 0})
        speeds, lanes = Counter(), []
        for r in rows:
            y, mth = int(r["crash_date"][:4]), int(r["crash_date"][5:7])
            ksi, bp = classify(r)
            for d in ([by[y]] + ([by_jn[y]] if mth <= 11 else [])):
                d["n"] += 1; d["ksi"] += ksi; d["bp"] += bp
            if r.get("posted_speed_limit") and y <= 2025: speeds[int(r["posted_speed_limit"])] += 1
            if r.get("lane_cnt") and y <= 2019:
                try: lanes.append(int(float(r["lane_cnt"])))
                except ValueError: pass
        src, city = (by_jn, city_jn) if jan_nov else (by, city_full)
        B, A = c["before"], c["after"]
        tot = lambda d, ys, k: sum(d[y][k] for y in ys)
        cb, ca = tot(src, B, "n"), tot(src, A, "n")
        kb, ka = tot(src, B, "ksi"), tot(src, A, "ksi")
        bb, ba = tot(src, B, "bp"), tot(src, A, "bp")
        Cb, Ca = tot(city, B, "n"), tot(city, A, "n")
        CBb, CBa = tot(city, B, "bp"), tot(city, A, "bp")
        CKb, CKa = tot(city, B, "ksi"), tot(city, A, "ksi")
        nb, na = len(B), len(A)
        p, cp = pct(ca / na, cb / nb), pct(Ca / na, Cb / nb)
        R = (ca / na) / (cb / nb) / ((Ca / na) / (Cb / nb))
        se = math.sqrt(1 / ca + 1 / cb)
        # KSI: same net ratio, +0.5 continuity correction so zero counts still give a (wide) interval
        Rk = ((ka + .5) / na) / ((kb + .5) / nb) / ((CKa / na) / (CKb / nb))
        sek = math.sqrt(1 / (ka + .5) + 1 / (kb + .5))
        flags = []
        if cb / nb < 30: flags.append("small_n")
        if min(kb, ka) < 10: flags.append("few_ksi")
        if min(bb, ba) < 10: flags.append("few_bikeped")
        # COVID dip test: corridor 2020/2019 ratio far below the city's -> citywide control fits poorly
        dip = by[2020]["n"] / max(1, by[2019]["n"])
        if dip < 0.45: flags.append("control_fit_poor")
        if nb < 2 or na < 2: flags.append("short_window")
        if jan_nov: flags.append("jan_nov_months")
        if c.get("approx"): flags.append("install_year_inferred")
        flags += c.get("extra_flags", [])
        lab = lambda ys: (f"{ys[0]}" if len(ys) == 1 else ",".join(str(y) for y in ys)) + (" (Jan-Nov each yr)" if jan_nov else "")
        row = {
            "id": c["id"], "corridor": c["corridor"], "install_year": c["install_year"],
            "install_source": c["install_source"], "url": c["url"], "design": c["design"],
            "length_km": round(length_m / 1000, 2),
            "before_window": lab(B), "after_window": lab(A), "years_before": nb, "years_after": na,
            "crashes_before_avg": round(cb / nb, 1), "crashes_after_avg": round(ca / na, 1),
            "pct": p, "city_pct": cp, "diff_vs_city": round(p - cp, 1),
            "net_pct": round((R - 1) * 100, 1),
            "net_ci95": [round((R * math.exp(-1.96 * se) - 1) * 100), round((R * math.exp(1.96 * se) - 1) * 100)],
            "ksi_before": round(kb / nb, 1), "ksi_after": round(ka / na, 1), "ksi_n": [kb, ka],
            "ksi_city_pct": pct(CKa / na, CKb / nb),
            "ksi_net_pct": round((Rk - 1) * 100) if min(kb, ka) >= 10 else None,
            "ksi_net_ci95": [round((Rk * math.exp(-1.96 * sek) - 1) * 100), round((Rk * math.exp(1.96 * sek) - 1) * 100)] if min(kb, ka) >= 10 else None,
            "bikeped_before": round(bb / nb, 1), "bikeped_after": round(ba / na, 1), "bikeped_n": [bb, ba],
            "bikeped_pct": pct(ba / na, bb / nb) if min(bb, ba) >= 10 else None, "bikeped_city_pct": pct(CBa / na, CBb / nb),
            "crashes_n": [cb, ca], "covid_dip_2020_vs_2019": round(dip, 2),
            "_pool": {"b": cb, "a": ca, "scale": (na / nb) * (Ca / na) / (Cb / nb), "kb": kb, "ka": ka,
                      "kscale": (na / nb) * (CKa / na) / (CKb / nb)},
            "crashes_before_per_km": round(cb / nb / (length_m / 1000), 1),
            "n_flag": flags,
            "series": {(str(y) if y < 2026 else "2026_jan_nov"): [by[y]["n"], by[y]["ksi"], by[y]["bp"]] for y in range(2018, 2027)},
            "series_note": "[crashes, KSI, bike/ped] per calendar year; 2026 = Jan 1-Nov 30 only",
        }
        out.append(row)
        top = speeds.most_common(1)[0] if speeds else (None, 0)
        scatter.append({"id": c["id"], "modal_posted_speed": top[0],
                        "share_modal": round(top[1] / max(1, sum(speeds.values())), 2),
                        "speed_values": dict(speeds.most_common(4)),
                        "median_lane_cnt_2018_19": median(lanes) if lanes else None, "lane_cnt_n": len(lanes),
                        "ksi_per_km_yr_before": round(kb / nb / (length_m / 1000), 2)})
        print(f"{c['id']:32s} {row['crashes_before_avg']:6} -> {row['crashes_after_avg']:6} {p:+6}% city {cp:+5}% "
              f"net {row['net_pct']:+6}% CI{row['net_ci95']} ksi {kb}->{ka} bp {bb}->{ba} {flags}")

    # pooled: observed after vs expected-from-city-trend after, summed over distinct corridors
    def pooled(skip):
        # raw counts: observed after-window count vs expected = before count x (window-length ratio) x city change;
        # approx 95% CI: var(log O/E) = 1/O + sum(scale_i^2 * before_i)/E^2  (Poisson on both windows)
        rs = [r["_pool"] for r in out if r["id"] not in skip]
        def one(bk, ak, sk):
            O = sum(r[ak] for r in rs); E = sum(r[bk] * r[sk] for r in rs)
            se = math.sqrt(1 / O + sum(r[sk] ** 2 * r[bk] for r in rs) / E ** 2)
            R = O / E
            return {"observed": O, "expected": round(E, 1), "net_pct": round((R - 1) * 100, 1),
                    "ci95": [round((R * math.exp(-1.96 * se) - 1) * 100, 1), round((R * math.exp(1.96 * se) - 1) * 100, 1)]}
        return {"corridors": len(rs), "crashes": one("b", "a", "scale"), "ksi": one("kb", "ka", "kscale")}
    pool_rows = {r["id"]: r.pop("_pool") for r in out}
    for r in out: r["_pool"] = pool_rows[r["id"]]
    pooled_all = pooled({"clark_edgewater_devon_curb"})
    pooled_noarcher = pooled({"clark_edgewater_devon_curb", "archer_western_47th"})
    print("pooled", pooled_all, "\nno archer", pooled_noarcher)
    for r in out: r.pop("_pool")
    grand_ksi = grand_detail(routes)
    snap = snapshot_presence(routes)
    (OUT / "corridors.json").write_text(json.dumps(out, separators=(",", ":")))
    distinct_speeds = sorted({s["modal_posted_speed"] for s in scatter})
    meta = {
        "accessed": ACCESSED,
        "method": __doc__.split("Method (crash part)")[1].strip(),
        "data_through": "CPD crash reports to 2026-12-04; 2026 used only as Jan 1-Nov 30 (rows with jan_nov_months, and series '2026_jan_nov')",
        "sources": {"crashes": "https://data.cityofchicago.org/d/85ca-t3if",
                    "bike_routes_current": "https://data.cityofchicago.org/d/hvv9-38ut",
                    "bike_routes_snapshots": ["https://data.cityofchicago.org/d/auur-f9g5 (as of Nov 2018)",
                                              "https://data.cityofchicago.org/d/ard8-rcb7 (as of Feb 2020)",
                                              "https://data.cityofchicago.org/d/8ec2-eaj2 (as of Jan 2021)",
                                              "https://data.cityofchicago.org/d/9saw-v2cz (as of Nov 2021)"]},
        "n_flag_rules": {"small_n": "before-window average < 30 crashes/yr in buffer",
                         "few_ksi": "fewer than 10 KSI crashes in the smaller window; ksi_net_pct set to null",
                         "short_window": "before or after window is a single year",
                         "install_year_inferred": "install year inferred from Bike Routes snapshots, not an announcement",
                         "mixed_baseline": "before window already had a protection treatment",
                         "construction_overlap": "after window overlaps construction and the April 2026 modifications",
                         "control_fit_poor": "corridor 2020 crashes fell to < 45% of 2019 (city: 78%); traffic recovered differently from the city, so the citywide control fits poorly",
                         "few_bikeped": "fewer than 10 bike/ped crashes in the smaller window; bikeped_pct set to null",
                         "jan_nov_months": "windows use Jan-Nov of each year (corridor and city alike) so 2026 can be included"},
        "caveats": ["Crashes within 50 m include cross-street intersection crashes.",
                    "No traffic or bike volume data: changes are counts, not rates per trip.",
                    "Corridors are chosen for treatment because they had many crashes; regression to the mean biases simple before/after toward showing declines.",
                    "Single corridors have a handful of KSI crashes a year; KSI changes here are not statistically meaningful.",
                    "CPD citywide coverage begins Sept 2017; no corridor installed before 2019 can be evaluated with this data."],
        "pooled": {"definition": "distinct corridors (Clark upgrade row excluded): observed after-window crash counts vs expected = "
                                 "before count x window-length ratio x citywide change over the same windows (KSI uses citywide KSI change); "
                                 "approx Poisson 95% CI. Lead with excluding_archer (Archer's after window overlaps construction).",
                   "all": pooled_all, "excluding_archer": pooled_noarcher},
        "grand_ksi_after_install": grand_ksi,
        "snapshot_presence": snap,
        "city_full_year": city_full, "city_jan_nov": city_jn,
        "excluded": EXCLUDED,
        "scatter_test": {
            "decision": "SKIPPED speed/lane-width scatter" if len(distinct_speeds) < 3 else "speed values vary; see rows",
            "why": ("No street-level speed-limit, lane-count or lane-width dataset on the portal. Bike Routes has none of "
                    "those fields. Crash reports carry officer-entered posted_speed_limit (modal value per corridor = "
                    f"{distinct_speeds}) and lane_cnt (filled only 2015-mid 2019, then blank). With nearly every "
                    "corridor at 30 mph there is no x-axis variation, and lane width is not recorded anywhere. "
                    "Alternative scatter that real data supports: before-period crashes per km per year (x) vs "
                    "net change relative to city (y), from corridors.json, which also shows regression to the mean."),
            "per_corridor": scatter},
    }
    (OUT / "corridors_meta.json").write_text(json.dumps(meta, separators=(",", ":")))
    print("modal speeds", distinct_speeds)

if __name__ == "__main__":
    main()
    if "--no-evidence" not in sys.argv:
        import corridors_evidence  # noqa: F401  writes evidence_external.json


# ---------------------------------------------------------------- claims
def write_claims():
    rows = json.loads((OUT / "corridors.json").read_text())
    meta = json.loads((OUT / "corridors_meta.json").read_text())
    ev = json.loads((OUT / "evidence_external.json").read_text())
    C, A = [], ACCESSED
    crash_url = "https://data.cityofchicago.org/d/85ca-t3if"
    defn = ("CPD crash reports within 50 m of the protected-lane centerline (incl. cross-street intersections); annual averages; "
            "citywide control over identical windows; net = (corridor ratio / city ratio) - 1")
    def add(i, claim, value, window, label, note="", source="Chicago Data Portal, Traffic Crashes - Crashes (85ca-t3if); our analysis",
            url=crash_url, geography="", definition=defn):
        C.append({"id": i, "claim": claim, "value": value, "definition": definition, "geography": geography, "window": window,
                  "source": source, "url": url, "accessed": A, "label": label, "note": note})
    for r in rows:
        w = f"before {r['before_window']} vs after {r['after_window']}"
        per = "/Jan-Nov" if "partial_year_2026_jan_nov" in r["n_flag"] else "/yr"
        small = ", ".join(r["n_flag"])
        weak = {"short_window", "install_year_inferred", "mixed_baseline", "construction_overlap", "control_fit_poor", "small_n"}
        lab = "PARTIAL" if weak & set(r["n_flag"]) else "VERIFIED"
        add(f"corr_{r['id']}_crashes",
            f"{r['corridor']}: crashes {r['crashes_before_avg']:.0f}{per} -> {r['crashes_after_avg']:.0f}{per} ({r['pct']:+.0f}%) vs city {r['city_pct']:+.1f}% (net {r['net_pct']:+.0f}%, 95% CI {r['net_ci95'][0]:+d} to {r['net_ci95'][1]:+d}%)",
            {"before": r["crashes_before_avg"], "after": r["crashes_after_avg"], "pct": r["pct"], "city_pct": r["city_pct"],
             "diff_vs_city_pp": r["diff_vs_city"], "net_pct": r["net_pct"], "net_ci95": r["net_ci95"]},
            w, lab, f"install {r['install_year']} ({r['install_source']}); flags: {small or 'none'}", geography=r["corridor"])
        add(f"corr_{r['id']}_ksi",
            f"{r['corridor']}: KSI crashes {r['ksi_before']}{per} -> {r['ksi_after']}{per} (counts {r['ksi_n'][0]} -> {r['ksi_n'][1]}); city KSI {r['ksi_city_pct']:+.0f}%",
            {"before": r["ksi_before"], "after": r["ksi_after"], "n": r["ksi_n"], "city_pct": r["ksi_city_pct"],
             "net_pct": r["ksi_net_pct"], "net_ci95": r["ksi_net_ci95"]},
            w, "PARTIAL", "KSI = most severe injury fatal or incapacitating; single-digit counts, not statistically meaningful on one corridor",
            geography=r["corridor"])
        add(f"corr_{r['id']}_bikeped",
            f"{r['corridor']}: bike/ped crashes {r['bikeped_before']}{per} -> {r['bikeped_after']}{per}; city bike/ped {r['bikeped_city_pct']:+.0f}%",
            {"before": r["bikeped_before"], "after": r["bikeped_after"], "n": r["bikeped_n"], "city_pct": r["bikeped_city_pct"]},
            w, "PARTIAL", "first_crash_type PEDALCYCLIST or PEDESTRIAN; no bike-volume data, so a rise can reflect more riders",
            geography=r["corridor"])
    p = meta["pooled"]
    def ci(x): return f"95% CI {x['ci95'][0]:+.0f} to {x['ci95'][1]:+.0f}%"
    pa, pn = p["all"], p["excluding_archer"]
    add("corr_pooled_crashes", f"Across {pn['corridors']} Chicago protected-lane corridors installed 2019-2024, total crashes tracked the citywide trend: net {pn['crashes']['net_pct']:+.0f}% ({ci(pn['crashes'])}); with Archer {pa['crashes']['net_pct']:+.0f}%",
        p, "per-corridor windows (see corridors.json)", "PARTIAL", "observed vs city-trend-expected counts; corridors chosen for high crashes (regression to the mean)",
        geography=f"{pn['corridors']} Chicago corridors")
    add("corr_pooled_ksi", f"Across the same {pn['corridors']} corridors, KSI crashes were {pn['ksi']['observed']} observed vs {pn['ksi']['expected']:.0f} expected from the city trend (net {pn['ksi']['net_pct']:+.0f}%, {ci(pn['ksi'])}); with Archer {pa['ksi']['net_pct']:+.0f}% ({ci(pa['ksi'])})",
        p, "per-corridor windows", "PARTIAL", "if the CI spans 0 the change is not distinguishable from the city trend; Archer's after window overlaps construction",
        geography=f"{pn['corridors']} Chicago corridors")
    ck = {r["id"]: r for r in rows if r["id"].startswith("clark")}
    a_, b_ = ck["clark_edgewater_devon_posts"], ck["clark_edgewater_devon_curb"]
    add("corr_clark_window_dependence", f"Clark St (Edgewater-Devon) crashes did not fall relative to the city: net {a_['net_pct']:+.0f}% for {a_['before_window']} -> {a_['after_window']} and {b_['net_pct']:+.0f}% for {b_['before_window']} -> {b_['after_window']} (posts -> curb); KSI crashes {a_['ksi_n'][0]} -> {a_['ksi_n'][1]}",
        {"posts": a_["net_pct"], "curb": b_["net_pct"], "ksi_n": a_["ksi_n"]}, "two windows", "VERIFIED",
        "honest counterexample; earlier '+21%' figure (research/complete-streets) used a different, hand-drawn buffer and is superseded", geography="Clark St, Edgewater to Devon")
    gk = meta["grand_ksi_after_install"]["crashes"]
    mid_after = [x["date"] for x in gk if not x["end_junction"] and x["date"] > "2025-11-11"]
    mid_before = [x["date"] for x in gk if not x["end_junction"] and x["date"] <= "2025-11-11"]
    g_ = [r for r in rows if r["id"] == "grand_chicago_damen"][0]
    add("corr_grand_vs_cdot", f"Grand Ave (Chicago-Damen): our buffer finds {len(gk)} KSI crashes from Oct 2024 to Nov 2026, {len(mid_before) + len(mid_after)} of them mid-corridor ({len(mid_before)} before and {len(mid_after)} after CDOT's 2025-11-11 cutoff); CDOT's 'zero severe crashes' held only to its cutoff",
        gk, "2024-10-01 to 2026-11-30", "PARTIAL",
        f"KSI before-window avg {g_['ksi_before']} per Jan-Nov (CDOT says 4/yr; definitions differ). Mid-corridor dates after cutoff: {', '.join(mid_after) or 'none'}",
        geography="Grand Ave, Chicago Ave to Damen")
    add("corr_scatter_skipped", "No speed-limit / lane-width scatter: Chicago publishes no street speed-limit or lane-width layer, crash-report modal speed limit is 30 mph on all 12 evaluated corridors, and crash lane counts stop in 2019",
        meta["scatter_test"]["per_corridor"], "2018-2025", "VERIFIED", meta["scatter_test"]["why"], definition="modal posted_speed_limit in crash reports per corridor buffer")
    add("corr_excluded_bridgeport_lanes", "Bridgeport-area lanes on Halsted (26th-Lumber), Loomis (Eleanor-Cermak), 31st (LaSalle-King) and 18th (Canal-Clark) were protected before Nov 2018, so CPD data has no 'before' period for them",
        None, "Bike Routes snapshots Nov 2018-Dec 2025", "VERIFIED", "", source="Chicago Data Portal Bike Routes snapshots (auur-f9g5, ard8-rcb7, 8ec2-eaj2, 9saw-v2cz, hvv9-38ut)",
        url="https://data.cityofchicago.org/d/hvv9-38ut", definition="segment protected in snapshot if >=50% of its length lies within 25 m of a protected row")
    for e in ev["items"]:
        for f in e["figures"]:
            C.append({"id": f"ext_{e['id']}_{f['k']}", "claim": f["text"], "value": f["v"], "definition": e["scope"],
                      "geography": e["scope"].split(";")[0], "window": e["window"], "source": e["source"], "url": f.get("url", e["url"]),
                      "accessed": A, "label": f.get("label", e["label"].split(" ")[0]), "note": e["caveat"] + " Read: " + e["read"]})
    (ROOT / "report/web/claims/corridors.json").write_text(json.dumps(C, ensure_ascii=False, indent=0))
    print("claims", len(C))

if __name__ == "__main__":
    write_claims()
