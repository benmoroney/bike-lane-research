"""Build report/web/claims/victims.json from report/web/data/victims.json (run tools/web/victims.py first).
Run: .venv/bin/python tools/web/victims_claims.py
"""
import json, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
d = json.load(open(ROOT / "report/web/data/victims.json")); v = d["victims"]; m = d["meta"]
LAST = m["vz_latest_update"]
w = [x for x in v if x["in_ward11"]]
w_vz = [x for x in w if x["date"] <= LAST]
by_mode = collections.Counter(x["mode"] for x in w_vz)
missed = [x for x in w if x["official"] == "cpd" and "2019-01-01" <= x["date"] <= LAST]
A = "2026-12-04"
VZ = "https://data.cityofchicago.org/resource/gzaz-isa6.json"
PPL = "https://data.cityofchicago.org/resource/u6pd-qa9d.json"
G = "11th Ward, 2023 ward map (p293-wvbd), point-in-polygon on CPD crash coordinates"
SRC3 = "CDOT Vision Zero traffic fatalities (gzaz-isa6) + CPD Traffic Crashes People (u6pd-qa9d) + Crashes (85ca-t3if)"

C = [
    dict(id="victims-01", claim=f"{len(w_vz)} people died in traffic crashes in the 11th Ward from Jan 2018 through {LAST}",
         value=len(w_vz),
         definition="Deaths on CDOT's Vision Zero fatality list (2019+) plus CPD crash-people FATAL records not on that list "
                    "(all of 2018, and a few later CPD-only deaths); duplicate records merged",
         geography=G, window=f"2018-01-01..{LAST}", source=SRC3, url=VZ, accessed=A, label="VERIFIED",
         note="Count depends on the merge rules in tools/web/victims.py. 2018 is CPD-only (VZ list starts 2019-01-03). "
              "Excludes expressway mainline crashes handled by state police. Reconciliation with research/vision-zero "
              "(14 ward deaths 2021-25, CPD people FATAL only) vs 18 here: +2 Wentworth pedestrians (2023-03-19 Guo Ning Li, "
              "2023-09-21) whose CPD record still says INCAPACITATING; +1 VZ-only driver at the 28th St/I-94 ramp (2022-05-14, "
              "no CPD record); +1 driver at 3098 S Pitney Ct (2023-12-15) whose CPD crash record has no coordinates (VZ point used). "
              "The Pitney row is also why Bridgeport (CA 60) shows 6 deaths 2021-25 here vs the brief's 5. Keep using 5 for the "
              "Bridgeport CPD statistic; cite this file only for the memorial list."),
    dict(id="victims-02", claim=f"Mode of 11th Ward traffic deaths, 2018 to {LAST}: " + ", ".join(f"{k} {n}" for k, n in by_mode.most_common()),
         value=dict(by_mode), definition="VZ 'victim' category; CPD person_type (plus vehicle type for motorcyclists) for CPD-only rows",
         geography=G, window=f"2018-01-01..{LAST}", source="gzaz-isa6, u6pd-qa9d", url=VZ, accessed=A, label="VERIFIED",
         note="Small numbers; do not compute rates or trends."),
    dict(id="victims-03", claim="One more 11th Ward death after the VZ list's last update: a 39-year-old was killed at 3200 S Princeton (Princeton & 32nd) on Nov 5, 2026, "
                                "per CPD crash records",
         value=1, definition="CPD crash-people FATAL record dated 2026-11-05 at 3200 S Princeton; Sun-Times describes the crash",
         geography="Armour Square, 11th Ward", window="2026-11-05", source="CPD Traffic Crashes - People (u6pd-qa9d), person_id O2426770",
         url="https://data.cityofchicago.org/resource/u6pd-qa9d.json?person_id=O2426770",
         accessed=A, label="PARTIAL",
         note="CPD record (FATAL, age 39, 3200 S Princeton) is VERIFIED; it codes him as PEDESTRIAN. The scooter and police-vehicle "
              "details come only from one later paragraph of a Sun-Times article headlined on a different crash (67-year-old, North "
              "Park): https://chicago.suntimes.com/crime/2026/11/06/electric-scooter-driver-67-killed-in-collision-with-speeding-suv-in-north-park "
              "(read 2026-12-04). No dedicated article found. Rider not identified. Not yet on the VZ list."),
    dict(id="victims-04", claim=f"{len(v)} traffic deaths in the wider study box (lat 41.805-41.870, lon -87.700 to -87.615), 2018 to Nov 5, 2026",
         value=len(v), definition="Same merge as victims-01, study bounding box from WEB-BRIEF", geography="Study bbox",
         window="2018-01-01..2026-11-05", source=SRC3, url=VZ, accessed=A, label="VERIFIED",
         note="Includes UIC/Near West Side, Pilsen, Brighton Park and Bronzeville edges; most are outside the 11th Ward."),
    dict(id="victims-05", claim="Riley O'Neil, CDOT Complete Streets planner, was killed riding his bike at 3234 S Halsted on June 5, 2026 "
                                "after a parked driver opened a door into the painted bike lane",
         value="2026-06-05",
         definition="VZ text: 'UNIT 1 OPENED DOOR INTO BIKE LANE. PEDALCYCLIST SWERVED TO AVOID COLLISION AND WAS STRUCK BY UNIT 3.'",
         geography="3234 S Halsted, Bridgeport, 11th Ward", window="2026-06-05",
         source="CDOT VZ list; Block Club 2026-06-07; Sun-Times; Streetsblog; ABC7",
         url="https://blockclubchicago.org/2026/06/07/city-worker-who-improved-bike-infrastructure-killed-while-biking-in-bridgeport/",
         accessed=A, label="VERIFIED",
         note="Do not print his age (35 in June coverage, 31 in some December coverage). News says the second vehicle was a "
              "semi truck; the driver who opened the door was cited."),
    dict(id="victims-06", claim="Fengan Yan, 55, was killed riding his bike at 26th & Stewart (Armour Square) on Aug 27, 2022 when an "
                                "SUV driver ran the 4-way stop and hit him from behind",
         value="2022-08-27", definition="Police account via Block Club and Streetsblog; CPD age 55 matches",
         geography="400 W 26th St, Armour Square, 11th Ward", window="2022-08-27",
         source="Block Club 2022-08-29; Streetsblog 2022-08-30; ABC7",
         url="https://blockclubchicago.org/2022/08/29/driver-running-stop-sign-hits-kills-bicyclist-in-armour-square-police-say/",
         accessed=A, label="VERIFIED",
         note="Driver cited for the stop sign, no insurance, expired license. The VZ list's own coordinates for this death are "
              "wrong (41.96 N, Albany Park) and its time reads 03:35 vs 15:35; the CPD crash record places it at 26th/Stewart."),
    dict(id="victims-07", claim="Guo Ning Li, 78, was struck in the crosswalk at 24th & Wentworth (Chinatown) by a left-turning van on "
                                "March 19, 2023 and died later",
         value="2023-03-19",
         definition="Crash report via Streetsblog; CPD age 78 matches; CPD record still says INCAPACITATING (never updated to FATAL)",
         geography="2400 S Wentworth, Armour Square, 11th Ward", window="2023-03-19",
         source="Streetsblog Chicago 2023-03-28; CDOT VZ list",
         url="https://chi.streetsblog.org/2023/03/28/guo-ning-li-78-killed-in-chinatown-crosswalk-by-van-driver-who-failed-to-yield",
         accessed=A, label="VERIFIED", note="Driver cited for failure to exercise due care and an uninsured vehicle."),
    dict(id="victims-08", claim="Eldon Weng, 59, was killed by a hit-and-run SUV driver while crossing Archer Ave (3000 block, Bridgeport) "
                                "on Oct 17, 2021",
         value="2021-10-17", definition="Police account via Sun-Times; CPD age 59 and hit-and-run flag match",
         geography="3031 S Archer, Bridgeport, 11th Ward", window="2021-10-17", source="Chicago Sun-Times 2021-10-17; CDOT VZ list",
         url="https://chicago.suntimes.com/2021/10/17/22732152/eldon-weng-hit-run-bridgeport", accessed=A, label="VERIFIED",
         note="No arrest reported in the coverage found."),
    dict(id="victims-09", claim=f"{sum(1 for x in w if x['name'])} of {len(w)} 11th Ward traffic victims (2018 to Nov 5, 2026) are named in "
                                "mainstream reporting; the others were not identified in coverage found",
         value=sum(1 for x in w if x["name"]),
         definition="Named only if the VZ list (it carries no names) or Sun-Times, Tribune, Block Club, Streetsblog, WTTW, ABC7, "
                    "NBC5, WBEZ or CBS2 names them",
         geography=G, window="2018-01-01..2026-11-05", source="news search, ~20 queries, 2026-12-04",
         url="https://chi.streetsblog.org/category/fatality-tracker", accessed=A, label="PARTIAL",
         note="Search budget limited; most driver/passenger deaths were not searched individually. Unnamed is not proof that no outlet named them."),
    dict(id="victims-10", claim="No ghost bike was found in coverage for either cyclist killed in the 11th Ward (O'Neil on Halsted, Yan on 26th); "
                                "O'Neil's memorial was flowers on a bike rack, a vigil, a ride and a die-in",
         value=None, definition="Searches of Streetsblog, Sun-Times, CBS2 and Block Club coverage", geography="Halsted, 26th, 31st, 35th",
         window="2018-2026", source="Streetsblog 2026-06-17; Sun-Times 2026-06-08; CBS2",
         url="https://chi.streetsblog.org/2026/06/17/complete-streets-planner-riley-oneil-died-in-a-paint-only-bike-lane-protesters-demand-we-value-people-over-parking",
         accessed=A, label="UNVERIFIED",
         note="Absence in coverage is not proof of absence. Do not print 'no ghost bike'. Confirm on the ground or with Chicago Ghost Bikes."),
    dict(id="victims-11", claim=f"{len(missed)} CPD-recorded deaths in the ward (2019 to {LAST}) are not on CDOT's Vision Zero list, "
                                "and the list places one ward death (Yan) about 14 km away",
         value=len(missed),
         definition="CPD crash-people FATAL records in the ward with no VZ entry on the same street or within 1 km, +/-2 days",
         geography=G, window=f"2019-01-01..{LAST}", source="gzaz-isa6 vs u6pd-qa9d", url=PPL, accessed=A, label="PARTIAL",
         note="Dates: " + ", ".join(x["date"] for x in missed) + ". The VZ list has its own inclusion rules (e.g. death within "
              "30 days, traffic-related, not on expressways); CPD-only rows may be medical events or other exclusions. A data note, not an accusation."),
]
C.append(dict(id="victims-12", claim="Natalia Andrea Acevedo Mendez, 21, was one of two women killed in a crash on 35th St near Rate Field on Nov 2, 2025",
               value="2025-11-02", definition="ABC7 names her (medical examiner ID); CPD age 21 matches", geography="328 W 35th St, Armour Square, 11th Ward",
               window="2025-11-02", source="ABC7 Chicago; CDOT VZ list",
               url="https://abc7chicago.com/post/2-killed-injured-crash-35th-street-rate-field-chicago-police-say/18107355/", accessed=A,
               label="PARTIAL", note="Role conflict: CPD/VZ record the 21-year-old as the driver; WGN (cross-check only) says passenger. "
                                     "Do not print her role. The second woman, 24, was not identified in coverage found."))
for x in v:
    if not x["name"] or x["in_ward11"]:
        continue
    age = f", {x['age']}" if x["age"] else ""
    C.append(dict(id=f"victims-n-{x['id']}",
                  claim=f"{x['name']}{age}, {x['mode']}, killed {x['date']} at {x['location']} ({x['community_area']})",
                  value=x["date"], definition="Named in mainstream reporting; matched to the VZ/CPD record by date, location and age",
                  geography=f"{x['community_area']} (study box, outside the 11th Ward)", window=x["date"],
                  source="Streetsblog Chicago; CDOT VZ list", url=x["name_source_url"], accessed=A,
                  label="VERIFIED" if x["age"] else "PARTIAL", note="Outside the 11th Ward."))
out = ROOT / "report/web/claims/victims.json"
out.parent.mkdir(parents=True, exist_ok=True)
json.dump(C, open(out, "w"), indent=1, ensure_ascii=False)
print(len(C), "claims ->", out)
for c in C:
    print(c["id"], c["label"], "|", c["claim"])
