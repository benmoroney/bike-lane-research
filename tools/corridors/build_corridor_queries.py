#!/usr/bin/env python3
"""Build Chicago Data Portal SODA queries for corridor before/after crash comparisons.

Creates a rectangle-ish polygon buffer (default 50 m each side) around each
corridor's straight-line centerline. It then prints SODA URLs for yearly counts of
all crashes and KSI crashes (most_severe_injury FATAL or INCAPACITATING INJURY) in
Traffic Crashes - Crashes (85ca-t3if), plus a citywide control query.

Endpoint coordinates are APPROXIMATE (hand-placed at intersections) and must be
checked on a map before the results are used. Diagonal streets (Milwaukee, Archer,
Clybourn) are not perfectly straight, so add vertices or widen the buffer if needed.

Usage: python3 build_corridor_queries.py [buffer_m]  > queries.txt
Caveat: CPD reporting to this dataset is citywide only from Sept 2017. Corridors
installed before ~2020 (Kinzie 2011, Dearborn 2012, Broadway 2014) cannot get a
3-year "before" window from this dataset; use IDOT crash extracts for those.
"""
import math, sys, urllib.parse

BASE = "https://data.cityofchicago.org/resource/85ca-t3if.json"
CORRIDORS = {
    # name: [(lat, lon), (lat, lon)], install year
    "milwaukee_western_california": ([(41.9176, -87.6874), (41.9218, -87.6969)], 2020),
    "milwaukee_wickerpark_division_north": ([(41.9035, -87.6670), (41.9104, -87.6774)], 2017),
    "clark_lawrence_edgewater": ([(41.9689, -87.6676), (41.9835, -87.6688)], None),
    "clark_hollywood_devon": ([(41.9855, -87.6694), (41.9982, -87.6713)], 2023),
    "clybourn_division_north": ([(41.9036, -87.6393), (41.9107, -87.6487)], None),
    "broadway_montrose_foster": ([(41.9615, -87.6556), (41.9761, -87.6600)], 2014),
    "dearborn_polk_kinzie": ([(41.8721, -87.6293), (41.8892, -87.6295)], 2012),
    "kinzie_milwaukee_wells": ([(41.8893, -87.6444), (41.8892, -87.6340)], 2011),
    "archer_brightonpark_western_kedzie": ([(41.8226, -87.6848), (41.8146, -87.7045)], 2025),
    "halsted_26th_pershing_PROPOSED": ([(41.8455, -87.6465), (41.8236, -87.6463)], None),
}

def buffer_polygon(p1, p2, m):
    (la1, lo1), (la2, lo2) = p1, p2
    lat0 = math.radians((la1 + la2) / 2)
    mlat, mlon = 111_320.0, 111_320.0 * math.cos(lat0)
    dx, dy = (lo2 - lo1) * mlon, (la2 - la1) * mlat
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L          # along-street unit
    nx, ny = -uy, ux                  # normal
    def off(la, lo, ax, ay):
        return (la + ay / mlat, lo + ax / mlon)
    a = off(la1, lo1, -ux * m + nx * m, -uy * m + ny * m)
    b = off(la2, lo2, ux * m + nx * m, uy * m + ny * m)
    c = off(la2, lo2, ux * m - nx * m, uy * m - ny * m)
    d = off(la1, lo1, -ux * m - nx * m, -uy * m - ny * m)
    ring = [a, b, c, d, a]
    return "MULTIPOLYGON (((" + ", ".join(f"{lo:.6f} {la:.6f}" for la, lo in ring) + ")))"

def url(select, where, group):
    q = {"$select": select, "$where": where, "$group": group, "$order": group, "$limit": "5000"}
    return BASE + "?" + urllib.parse.urlencode(q, safe="(),' *")

if __name__ == "__main__":
    m = float(sys.argv[1]) if len(sys.argv) > 1 else 50.0
    sel = ("date_extract_y(crash_date) as yr, count(*) as crashes, "
           "sum(case(most_severe_injury in ('FATAL','INCAPACITATING INJURY'),1,true,0)) as ksi_crashes, "
           "sum(injuries_fatal) as deaths, sum(injuries_incapacitating) as serious_inj")
    print("# citywide control trend")
    print(url(sel, "crash_date >= '2016-01-01'", "yr"))
    for name, (pts, yr) in CORRIDORS.items():
        poly = buffer_polygon(pts[0], pts[1], m)
        print(f"\n# {name} (install {yr}), buffer {m:.0f} m")
        print(url(sel, f"within_polygon(location, '{poly}')", "yr"))
        # bike/ped-involved crashes, via first_crash_type
        print(url(sel, f"within_polygon(location, '{poly}') AND first_crash_type in ('PEDALCYCLIST','PEDESTRIAN')", "yr"))
