"""Build report/web/data/victims.json: every traffic death in the study box (2018 -> latest VZ list date),
flagged for the 11th Ward (2023 map), with names ONLY where the official list or mainstream news names them.

Sources (Chicago Data Portal):
  gzaz-isa6  CDOT Vision Zero traffic fatalities (2019-01 .. latest update)
  u6pd-qa9d  Traffic Crashes - People (injury_classification = FATAL)   -> cross-check + 2018 coverage
  85ca-t3if  Traffic Crashes - Crashes (location, first_crash_type, hit_and_run_i)
  68nd-jvt3  Traffic Crashes - Vehicles (unit_type / vehicle_type, to spot motorcyclists in CPD-only rows)
  p293-wvbd  Ward boundaries (2023-);  igwz-8jzy  Community areas
Note: the VZ list's own lat/lon is sometimes mis-geocoded (e.g. 400 W 26th St 2022-08-27 is placed in Albany Park),
so coordinates come from the CPD crash record when the VZ person_id joins to one; otherwise from the VZ list.

Run: .venv/bin/python tools/web/victims.py
"""
import json, re, sys, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/chicago-data-mcp"))
import soda  # noqa: E402

SCRATCH = Path("/tmp/claude-1000/s/539581188030/scratchpad/victims")
SCRATCH.mkdir(parents=True, exist_ok=True)
OUT = ROOT / "report/web/data/victims.json"
LAT0, LAT1, LON0, LON1 = 41.805, 41.870, -87.700, -87.615
START = "2018-01-01T00:00:00"


def q(ds, params):
    """Portal query with retries and an on-disk cache in the scratchpad (portal returns 503s/timeouts at times)."""
    import hashlib, time
    qs = "&".join(f"{k}={v}" for k, v in params.items())
    f = SCRATCH / "cache" / (ds + "-" + hashlib.sha1(qs.encode()).hexdigest()[:16] + ".json")
    if f.exists():
        return json.load(open(f))
    for i in range(5):
        try:
            r = soda.query(ds, qs)
            break
        except Exception as e:  # noqa: BLE001
            if i == 4:
                raise
            print("retry", ds, e, file=sys.stderr); time.sleep(10 * (i + 1))
    f.parent.mkdir(parents=True, exist_ok=True)
    json.dump(r, open(f, "w"))
    return r


def chunks(xs, n=80):
    xs = list(xs)
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


def inlist(col, vals):
    return f"{col} in(" + ",".join("'" + v.replace("'", "''") + "'" for v in vals) + ")"


# ---------- geometry ----------
def pip(x, y, ring):
    inside, j = False, len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]; xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def in_geom(lon, lat, g):
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    return any(pip(lon, lat, p[0]) and not any(pip(lon, lat, h) for h in p[1:]) for p in polys)


def in_box(lat, lon):
    return lat is not None and LAT0 <= lat <= LAT1 and LON0 <= lon <= LON1


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


# ---------- news / memorial annotations (mainstream outlets only; see report/web/claims/victims.json) ----------
# keyed by Vision Zero / CPD person_id.  age only where news and the CPD record agree (O'Neil: null by rule).
SB = "https://chi.streetsblog.org"
NEWS = {
    # ---- 11th Ward ----
    "O1207368": dict(name="Eldon Weng", age=59, url="https://chicago.suntimes.com/2021/10/17/22732152/eldon-weng-hit-run-bridgeport",
                     circumstance="Struck while crossing Archer Ave (3000 block) by a dark SUV; the driver left the scene. "
                                  "No arrest reported (police, via Sun-Times)."),
    "O1407517": dict(name="Fengan Yan", age=55,
                     url=SB + "/2022/08/30/unlicensed-driver-ran-stop-sign-killing-fengan-yan-55-on-bike-in-armour-square/",
                     more=["https://blockclubchicago.org/2022/08/29/driver-running-stop-sign-hits-kills-bicyclist-in-armour-square-police-say/",
                           "https://abc7chicago.com/chicago-bicyclist-killed-bike-accident-crash-police/12173411"],
                     ghost_src="No ghost bike found in Streetsblog/Block Club coverage or searches (2026-12-04); unconfirmed either way.",
                     circumstance="Riding west on 26th St after turning from Stewart Ave when an SUV driver went through the "
                                  "4-way stop and struck him from behind. Driver cited for the stop sign, no insurance and an "
                                  "expired license (police, via Streetsblog/Block Club). VZ list mis-geocodes this death to the North Side."),
    "O1538374": dict(name="Guo Ning Li", age=78,
                     url=SB + "/2023/03/28/guo-ning-li-78-killed-in-chinatown-crosswalk-by-van-driver-who-failed-to-yield",
                     circumstance="Struck in the crosswalk at 24th St & Wentworth Ave by a left-turning van; died later at "
                                  "Stroger. Driver cited for failure to exercise due care and an uninsured vehicle (crash report, via Streetsblog)."),
    "P424406": dict(more=["https://news.wttw.com/2024/10/01/1-dead-2-injured-overnight-crash-following-police-chase-mckinley-park",
                          "https://abc7chicago.com/15378589"],
                    circumstance="A car fleeing police ran the signal at 35th St & Ashland Ave and struck a turning SUV; a "
                                 "passenger in the fleeing car was thrown out and died (VZ list; WTTW, ABC7). Not named in ABC7 coverage (WTTW page blocked)."),
    # 35th St near Rate Field, 2025-11-02. ABC7 names the 21-year-old; CPD records the 21-year-old as the DRIVER,
    # WGN (not on the approved list, used only as a cross-check) says the 21-year-old was the passenger.
    "O2182398": dict(name="Natalia Andrea Acevedo Mendez", age=21,
                     url="https://abc7chicago.com/post/2-killed-injured-crash-35th-street-rate-field-chicago-police-say/18107355/",
                     circumstance="VZ list: a left-turning car drove on the opposite side of 35th St and struck an oncoming vehicle; "
                                  "its driver and passenger, two women, died. ABC7: the eastbound sedan crossed the median near Rate "
                                  "Field and hit a westbound SUV; two men in the SUV were hurt. Role uncertain: CPD lists the "
                                  "21-year-old as the driver; other coverage calls her the passenger."),
    "P481409": dict(age=24, more=["https://abc7chicago.com/post/2-killed-injured-crash-35th-street-rate-field-chicago-police-say/18107355/"],
                    circumstance="Second woman killed in the same 35th St crash near Rate Field (VZ list; ABC7). Not identified in "
                                 "coverage found. Role uncertain: CPD lists the 24-year-old as the passenger; ABC7 says the 24-year-old was driving."),
    "O2320265": dict(name="Riley O'Neil", age=None,
                     url="https://chicago.suntimes.com/news/2026/06/08/cyclists-hold-memorial-ride-for-city-employee-killed-while-biking-in-bridgeport",
                     more=["https://blockclubchicago.org/2026/06/07/city-worker-who-improved-bike-infrastructure-killed-while-biking-in-bridgeport/","https://chicago.suntimes.com/transportation/2026/06/07/cyclist-death-bridgeport-crash-chicagos-safe-streets-program",
                           SB + "/2026/06/06/after-car-driver-doors-man-35-on-bike-in-bridgeport-causing-his-death-advocates-demand-that-the-city-install-protected-bike-lanes-to-prevent-these-kinds-of-killings",
                           "https://abc7chicago.com/post/riley-oneil-cdot-chicago-employee-known-bike-safety-work-killed-semi-crash-cycling-halsted-street-bridgeport/19248650/"],
                     ghost_src="No ghost bike reported; memorial was flowers on a bike rack at the site ('Riley Rack'), a ride and a die-in "
                               "(CBS2, Streetsblog 2026-06-17, Sun-Times 2026-06-08).",
                     circumstance="Doored by a parked driver in the painted Halsted bike lane, then struck by a semi; the driver "
                                  "who opened the door was cited (CDOT Vision Zero list; ABC7)."),
    "O2426770": dict(mode="scooter", age=39,
                     url=None, more=["https://data.cityofchicago.org/resource/u6pd-qa9d.json?person_id=O2426770",
                                     "https://chicago.suntimes.com/crime/2026/11/06/electric-scooter-driver-67-killed-in-collision-with-speeding-suv-in-north-park"],
                     circumstance="CPD crash record: pedestrian, 39, killed at 3200 S Princeton Ave. A Sun-Times article headlined on a "
                                  "different (North Park) crash reports in a later paragraph that a marked police vehicle northbound on "
                                  "Princeton 'came into contact' with a stand-up e-scooter rider, 39, at 32nd St. Rider not identified."),
    # ---- study box, outside the 11th Ward (from Streetsblog fatality trackers) ----
    "O1517525": dict(name="Kevin Herrera", age=28, url=SB + "/2023/10/06/fatality-tracker",
                     circumstance="Struck by a CTA bus at 47th St & Ashland Ave, Back of the Yards (Streetsblog fatality tracker)."),
    "O1645344": dict(name="Irene Celestino Devillada", age=48,
                     url=SB + "/2023/08/24/turning-suv-driver-failed-to-yield-to-woman-48-in-pilsen-crosswalk-killing-her-in-front-of-25th-ward-office",
                     circumstance="Struck in the crosswalk at Hoyne & Cermak by a turning SUV whose driver failed to yield (Streetsblog)."),
    "O1763940": dict(age=52, more=[SB + "/2024/02/25/driver-fatally-struck-man-52-crossing-king-drive-at-47th-in-grand-boulevard"]),
    "O1819659": dict(name="Karl Hall", age=44,
                     url=SB + "/2024/05/20/hit-and-run-box-truck-driver-fatally-struck-karl-hall-44-as-he-crossed-halsted-in-university-village",
                     circumstance="Crossing Halsted near Maxwell St when struck by a box truck; the driver left the scene (Streetsblog; VZ list: 'struck by truck')."),
    "O1849767": dict(name="Patricia Mae Brzozowski", age=75, url=SB + "/2024/10/25/recent-pedestrian-fatality-cases-on-chicago-streets-2"),
    "O1879232": dict(more=[SB + "/2024/09/05/recent-pedestrian-fatality-cases-on-chicago-streets"],
                     circumstance="Struck in the roadway near Roosevelt & Ashland by a semi truck (VZ list; Streetsblog)."),
    "O1945709": dict(age=64, more=[SB + "/2024/11/11/hit-and-run-jeep-driver-fatally-struck-man-64-riding-bike-in-pilsen-3rd-chicago-bike-death-this-year"],
                     circumstance="Riding a bike on the 1900 block of S. Union Ave; struck by a Jeep whose driver left the scene (VZ list; Streetsblog)."),
    "O2037343": dict(more=[SB + "/2025/04/17/pickup-driver-who-killed-male-pedestrian-72-at-roosevelt-dlsd-cited-for-failure-to-exercise-due-care"]),
    "O2064302": dict(age=44, more=[SB + "/2025/05/19/turning-trucker-allegedly-disobeyed-signal-and-fatally-struck-man-44-next-to-juarez-high-in-pilsen"]),
    "O2105783": dict(name="Rosa Hernandez", age=69,
                     url=SB + "/2025/07/17/driver-killed-shaheen-muhammad-56-on-bike-at-63rd-halsted-fled-driver-killed-rosa-hernandez-69-at-roosevelt-halsted-in-alleged-dui"),
    "O2110359": dict(name="Marcela Herrera", age=22,
                     url=SB + "/2025/07/25/hit-and-run-driver-fatally-struck-marcela-herrera-22-and-seriously-injured-her-fiance-saturday-at-cullerton-ashland-in-pilsen",
                     circumstance="Struck in the crosswalk at Cullerton & Ashland by a driver overtaking another vehicle at high speed; "
                                  "the driver left the scene (VZ list text; Streetsblog)."),
    "O2291048": dict(name="Astrid Carrillo Noguera", age=17,
                     url=SB + "/2026/05/05/tragically-there-have-been-at-least-five-more-fatal-crashes-involving-vulnerable-road-users-on-chicago-streets"),
}

MODE = {"CYCLIST": "cyclist", "PEDESTRIAN": "pedestrian", "DRIVER": "driver", "PASSENGER": "passenger",
        "MOTORCYCLIST": "motorcyclist", "SCOOTER": "scooter"}


def main():
    wards = q("p293-wvbd", {"$select": "ward,the_geom", "$limit": 60})
    w11 = [w["the_geom"] for w in wards if str(w["ward"]) == "11"][0]
    cas = q("igwz-8jzy", {"$select": "area_numbe,community,the_geom", "$limit": 100})

    def community(lat, lon):
        for c in cas:
            if in_geom(lon, lat, c["the_geom"]):
                return c["community"].title().replace("Mckinley", "McKinley").replace("Ohare", "O'Hare")
        return None

    vz = q("gzaz-isa6", {"$select": "person_id,crash_date,crash_location,victim,crash_circumstances,latitude,longitude",
                         "$limit": 5000, "$order": "crash_date"})
    for i, r in enumerate(vz):  # a few rows (other police agencies) have no person_id
        r.setdefault("person_id", "VZ-NOID-" + r["crash_date"][:10] + "-" + "".join(ch for ch in (r.get("crash_location") or "")[:12] if ch.isalnum()))
    vz_latest = max(r["crash_date"] for r in vz)[:10]
    json.dump(vz, open(SCRATCH / "vz_all.json", "w"))

    # CPD fatal crashes in the box since 2018 and their fatal people
    crashes_box = q("85ca-t3if", {
        "$select": "crash_record_id,crash_date,street_no,street_direction,street_name,latitude,longitude,"
                   "first_crash_type,hit_and_run_i,injuries_fatal",
        "$where": f"injuries_fatal>0 AND crash_date>='{START}' AND latitude between {LAT0} and {LAT1} "
                  f"AND longitude between {LON0} and {LON1}", "$limit": 5000})
    crashes = {c["crash_record_id"]: c for c in crashes_box}
    people = {}
    for ch in chunks(crashes):
        for p in q("u6pd-qa9d", {"$select": "person_id,crash_record_id,vehicle_id,person_type,age,injury_classification,crash_date",
                                 "$where": inlist("crash_record_id", ch) + " AND injury_classification='FATAL'",
                                 "$limit": 5000}):
            people[p["person_id"]] = p
    # people rows for every VZ person (to get crash_record_id / coordinates for VZ rows geocoded elsewhere)
    for ch in chunks([r["person_id"] for r in vz if not r["person_id"].startswith("VZ-NOID")]):
        for p in q("u6pd-qa9d", {"$select": "person_id,crash_record_id,vehicle_id,person_type,age,injury_classification,crash_date",
                                 "$where": inlist("person_id", ch), "$limit": 5000}):
            people.setdefault(p["person_id"], p)
    missing = {p["crash_record_id"] for p in people.values()} - set(crashes)
    for ch in chunks(missing):
        for c in q("85ca-t3if", {"$select": "crash_record_id,crash_date,street_no,street_direction,street_name,latitude,"
                                            "longitude,first_crash_type,hit_and_run_i,injuries_fatal",
                                 "$where": inlist("crash_record_id", ch), "$limit": 5000}):
            crashes[c["crash_record_id"]] = c
    vids = {p["vehicle_id"] for p in people.values() if p.get("vehicle_id")}
    vehicles = {}
    for ch in chunks(vids):
        for v in q("68nd-jvt3", {"$select": "vehicle_id,unit_type,vehicle_type", "$where": inlist("vehicle_id", ch),
                                 "$limit": 5000}):
            vehicles[v["vehicle_id"]] = v
    json.dump({"crashes": crashes, "people": people, "vehicles": vehicles}, open(SCRATCH / "cpd.json", "w"))

    def km(a, b, c, d):
        if None in (a, b, c, d):
            return 99.0
        return (((a - c) * 111.0) ** 2 + ((b - d) * 83.0) ** 2) ** 0.5

    def street_key(c):
        return (str(c.get("street_no") or ""), (c.get("street_name") or "").split(" ")[0])

    def same_street(vzloc, c):
        no, nm = street_key(c)
        t = (vzloc or "").upper().split()
        return bool(nm) and nm in t and (no in t or not no)

    def mode_of(p):
        veh = vehicles.get(p.get("vehicle_id") or "", {})
        m = {"PEDESTRIAN": "pedestrian", "BICYCLE": "cyclist", "NON-MOTOR VEHICLE": "cyclist",
             "DRIVER": "driver", "PASSENGER": "passenger"}.get(p.get("person_type"), (p.get("person_type") or "").lower())
        if m in ("driver", "passenger") and "MOTORCYCLE" in (veh.get("vehicle_type") or ""):
            m = "motorcyclist"
        return m

    def ddays(a, b):
        return abs((datetime.date.fromisoformat(a[:10]) - datetime.date.fromisoformat(b[:10])).days)

    # 1) every VZ row, with a validated CPD join: crash date within 10 days, and same street or within 1 km.
    #    The CPD people record is often not upgraded to FATAL (e.g. INCAPACITATING at the scene), so do not require it.
    vzrows, used = [], set()
    for r in vz:
        pid, d = r["person_id"], r["crash_date"][:10]
        vlat, vlon = fnum(r.get("latitude")), fnum(r.get("longitude"))
        p = people.get(pid); c = crashes.get(p["crash_record_id"]) if p else None
        ok = bool(p and c and ddays(c["crash_date"], d) <= 10 and
                  (same_street(r.get("crash_location"), c) or km(vlat, vlon, fnum(c.get("latitude")), fnum(c.get("longitude"))) < 1.0))
        vzrows.append(dict(pid=pid, date=d, location=r.get("crash_location"), vlat=vlat, vlon=vlon,
                           mode=MODE.get(r["victim"], r["victim"].lower()), vz_text=r.get("crash_circumstances"),
                           crash=c if ok else None, person=p if ok else None, on_vz=True))
        if ok:
            used.add(pid)
    # 2) CPD fatal people not joined above: merge into a same-day VZ row if same street / within 1 km, else CPD-only
    cpd_only = []
    for pid, p in people.items():
        if pid in used or p.get("injury_classification") != "FATAL":
            continue
        c = crashes.get(p["crash_record_id"])
        if not c:
            continue
        clat, clon = fnum(c.get("latitude")), fnum(c.get("longitude"))
        d = c["crash_date"][:10]
        match = [v for v in vzrows if ddays(v["date"], d) <= 2 and (same_street(v["location"], c) or km(v["vlat"], v["vlon"], clat, clon) < 1.0
                 or (v["crash"] and v["crash"]["crash_record_id"] == c["crash_record_id"]))]
        if match:
            v = next((m for m in match if m["crash"] is None), None)
            if v is not None:  # VZ row whose own person_id did not join: attach this CPD record
                v["crash"], v["person"] = c, p
            continue  # otherwise a duplicate CPD person record of an already-joined VZ death
        if in_box(clat, clon):
            loc = " ".join(x for x in [c.get("street_no"), c.get("street_direction"), c.get("street_name")] if x)
            cpd_only.append(dict(pid=pid, date=d, location=loc, lat=clat, lon=clon, mode=mode_of(p), vz_text=None,
                                 crash=c, person=p, on_vz=False))
    rows = []
    for v in vzrows:
        c = v["crash"]
        lat, lon = (fnum(c.get("latitude")), fnum(c.get("longitude"))) if c else (None, None)
        if not lat:
            lat, lon = v["vlat"], v["vlon"]
        if in_box(lat, lon):
            rows.append({**v, "lat": lat, "lon": lon, "coord_vz": not (c and fnum(c.get("latitude")))})
    rows += cpd_only

    out = []
    for r in sorted(rows, key=lambda r: (r["date"], r["pid"])):
        c, p = r["crash"] or {}, r["person"] or {}
        oid = (p.get("person_id") or r["pid"]) if p else r["pid"]
        n = NEWS.get(oid, NEWS.get(r["pid"], {}))
        try:
            cpd_age = int(p.get("age")) if p.get("age") not in (None, "", "0") else None
        except ValueError:
            cpd_age = None
        age = n.get("age") if (n.get("age") is not None and (cpd_age is None or cpd_age == n["age"])) else None
        mode = n.get("mode", r["mode"])
        lat, lon = r["lat"], r["lon"]
        circ = n.get("circumstance") or plain(r["vz_text"], c, r["mode"])
        if not r["on_vz"] and "2019-01-01" <= r["date"] <= vz_latest:
            circ += " Not on CDOT's Vision Zero list (CPD crash data only)."
        elif r["date"] > vz_latest:
            circ += f" After the Vision Zero list's latest update ({vz_latest}); CPD crash data only."
        out.append({
            "id": oid, "date": r["date"], "location": r["location"], "lat": round(lat, 5), "lon": round(lon, 5),
            "mode": mode, "circumstance": circ,
            "name": n.get("name"), "name_source_url": n.get("url"), "age": age,
            "ghost_bike": n.get("ghost_bike"), "ghost_bike_source": n.get("ghost_src"),
            "in_ward11": in_geom(lon, lat, w11), "community_area": community(lat, lon),
            "official": ("vz+cpd" if (r["on_vz"] and r["person"]) else "vz") if r["on_vz"] else "cpd",
            "hit_and_run": c.get("hit_and_run_i") == "Y" or None,
            "news_urls": n.get("more") or None,
            "coord_src": "vz_list" if r.get("coord_vz") else None,
            "after_vz_update": True if r["date"] > vz_latest else None,
        })
    for o in out:  # drop empty optional keys to keep the file small
        for k in ("hit_and_run", "news_urls", "ghost_bike_source", "coord_src", "after_vz_update"):
            if o[k] is None:
                del o[k]
    inwin = [o for o in out if not o.get("after_vz_update")]
    meta = {"generated": datetime.date.today().isoformat(), "window": f"2018-01-01..{max(o['date'] for o in out)}",
            "vz_latest_update": vz_latest,
            "box": [LAT0, LAT1, LON0, LON1], "n": len(out), "n_ward11": sum(o["in_ward11"] for o in out),
            "n_thru_vz_update": len(inwin), "n_ward11_thru_vz_update": sum(o["in_ward11"] for o in inwin),
            "named": sum(1 for o in out if o["name"]),
            "notes": "official: vz = CDOT Vision Zero list gzaz-isa6 (2019+); cpd = CPD crash people u6pd-qa9d FATAL only. "
                     "2018 rows are CPD-only because the VZ list starts 2019-01-03. Names only from the VZ list (it has none) "
                     "or mainstream news. Age null unless news and CPD agree. mode 'scooter' = VZ category SCOOTER "
                     "(or a stand-up e-scooter per news). after_vz_update rows are CPD-only deaths after the VZ list's last update. "
                     "coord_src vz_list = CPD crash record has no coordinates, so the VZ list's point is used."}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump({"meta": meta, "victims": out}, open(OUT, "w"), separators=(",", ":"), ensure_ascii=False)
    print(json.dumps(meta, indent=1))
    for o in out:
        print(o["date"], "W11" if o["in_ward11"] else "   ", o["official"], o["mode"][:5], o["location"], "|",
              o["community_area"], "|", o["name"] or "", "|", o["circumstance"][:90])


def plain(vz_text, c, mode):
    """Plain-language circumstance from the official text (VZ 2024+) or the CPD crash type (earlier)."""
    if vz_text:
        t = re.sub(r"\bUNIT (\d)", r"vehicle \1", vz_text.strip()).lower()
        t = t.replace("pedalcyclist", "bicyclist").replace("cta", "CTA")
        sents = [x.strip() for x in t.split(".") if x.strip()]
        return " ".join(x[0].upper() + x[1:] + "." for x in sents) + " (CDOT Vision Zero list text.)"
    ft = (c.get("first_crash_type") or "").lower()
    s = {"pedestrian": "Pedestrian struck by a vehicle", "pedalcyclist": "Bicyclist struck by a vehicle",
         "fixed object": "Vehicle struck a fixed object", "angle": "Angle collision between vehicles",
         "turning": "Collision involving a turning vehicle", "rear end": "Rear-end collision",
         "head on": "Head-on collision", "sideswipe same direction": "Sideswipe collision",
         "sideswipe opposite direction": "Sideswipe collision (opposite directions)",
         "parked motor vehicle": "Vehicle struck a parked vehicle", "other object": "Vehicle struck an object",
         "overturned": "Vehicle overturned", "other noncollision": "Non-collision crash"}.get(ft, f"Crash ({ft})" if ft else "Crash")
    if c.get("hit_and_run_i") == "Y":
        s += "; driver left the scene (hit-and-run)"
    return s + ". Official text not published for this year; crash type from CPD record."


if __name__ == "__main__":
    main()
