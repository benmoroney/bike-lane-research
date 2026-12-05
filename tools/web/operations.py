#!/usr/bin/env python3
"""Operations concerns for the web report (slug: operations): snow, emergency access, cost.

Outputs
  report/web/data/operations.json    page data (snow / emergency / cost)
  report/web/claims/operations.json  one claim row per printable number or fact

Portal data (Chicago Data Portal, pulled live, raw cached in the scratchpad):
  311 Service Requests (v6vf-nfxy), sr_short_code SNPBLBS = "Snow Removal - Protected Bike Lane or Bridge Sidewalk"
  311 Service Requests (v6vf-nfxy), sr_short_code SWSNOREM = "Snow - Uncleared Sidewalk Complaint" (Halsted strip only)
  Fire Stations (28km-gtjn, last updated 2011), Police Stations (z8bn-74gv, last updated 2016)
Crash counts are read from report/web/data/crash_by_year.json (built by tools/web/crashes.py); not re-pulled.
Web facts (CDOT statements, CFD, studies, costs, funding) are hand-entered below with source URL and label;
they were read on 2026-12-04 (full text where noted, else search excerpt -> PARTIAL).

Run: .venv/bin/python tools/web/operations.py [--refresh]
"""
import json, sys, os, base64, math, statistics, datetime, collections, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/chicago-data-mcp"))
import soda  # noqa: E402  (loads portal credentials from .env into os.environ)

SCRATCH = Path("/tmp/claude-1000/s/539581188030/scratchpad/operations")
SCRATCH.mkdir(parents=True, exist_ok=True)
OUT_DATA = ROOT / "report/web/data/operations.json"
OUT_CLAIMS = ROOT / "report/web/claims/operations.json"
ACC = "2026-12-04"
LAT0, LAT1, LON0, LON1 = 41.805, 41.870, -87.700, -87.615
REFRESH = "--refresh" in sys.argv

# corridor geometry (same centerlines as tools/web/crashes.py meta.centerlines)
HAL_LON, HAL_N, HAL_S = -87.646266, 41.84639, 41.823658      # Halsted 26th (2600 S) .. Pershing (3900 S)
TH35_LAT, ASH_LON = 41.83064, -87.665706                      # 35th St, Ashland .. Halsted


def _get(url, timeout=500):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    if os.environ.get("SODA_APP_TOKEN"):
        req.add_header("X-App-Token", os.environ["SODA_APP_TOKEN"])
    kid, sec = os.environ.get("SODA_KEY_ID"), os.environ.get("SODA_KEY_SECRET")
    if kid and sec:
        req.add_header("Authorization", "Basic " + base64.b64encode(f"{kid}:{sec}".encode()).decode())
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def q(ds, params, cache):
    f = SCRATCH / cache
    if f.exists() and not REFRESH:
        return json.loads(f.read_text())
    rows = _get(f"https://{soda.DOMAIN}/resource/{ds}.json?" + urllib.parse.urlencode(params))
    f.write_text(json.dumps(rows))
    return rows


def m_dist(lat1, lon1, lat2, lon2):
    x = (lon2 - lon1) * 111320 * math.cos(math.radians((lat1 + lat2) / 2))
    y = (lat2 - lat1) * 110574
    return math.hypot(x, y)


def dist_to_corridors(lat, lon):
    """metres to nearest point of the Halsted (26th-Pershing) or 35th (Ashland-Halsted) proposal segments"""
    d_h = m_dist(lat, lon, min(max(lat, HAL_S), HAL_N), HAL_LON)
    d_35 = m_dist(lat, lon, TH35_LAT, min(max(lon, ASH_LON), HAL_LON))
    return (round(d_h), "Halsted") if d_h <= d_35 else (round(d_35), "35th")


def winter_of(ts):
    """winter season label Jul-Jun, e.g. 2025-12-04 -> '2025-26'"""
    y, m = int(ts[:4]), int(ts[5:7])
    s = y if m >= 7 else y - 1
    return f"{s}-{str(s + 1)[2:]}"


def in_bbox(r):
    try:
        la, lo = float(r["latitude"]), float(r["longitude"])
    except (KeyError, TypeError, ValueError):
        return False
    return LAT0 <= la <= LAT1 and LON0 <= lo <= LON1


# ------------------------------------------------------------------ sources
S = {
    "sb2025": ("Streetsblog Chicago, J. Greenfield, 2025-12-04: We asked CDOT what's on tap for properly maintaining protected bike lanes after snowstorms",
               "https://chi.streetsblog.org/2025/12/04/we-asked-cdot-whats-on-tap-for-properly-maintaining-chicagos-protected-bike-lanes-after-snowstorms"),
    "sb2018": ("Streetsblog Chicago, J. Greenfield, 2018-12-05: Blizzard of DOT: transpo officials provide deets on bike lane plowing protocols",
               "https://chi.streetsblog.org/2018/12/05/blizzard-of-dot-transpo-officials-provide-deets-on-bike-lane-plowing-protocols"),
    "axios2025": ("Axios Chicago, 2025-12-04: Snow lingers in bike lanes days after the storm",
                  "https://www.axios.com/local/chicago/2025/12/04/bike-lanes-unplowed-snowfall-chicago"),
    "sbmtl": ("Streetsblog Chicago, 2026-02-03: What Chicago can learn about winter bikeway maintenance from Montreal",
              "https://chi.streetsblog.org/2026/02/03/of-montreal-what-chicago-learn-about-winter-bikeway-maintenance-from-the-city-of-saints"),
    "cdot2025hl": ("CDOT Complete Streets 2025 Highlights / Bikeways page",
                   "https://www.chicago.gov/city/en/sites/complete-streets-chicago/home/featured-projects-and-innovations/CompleteStreets2025Highlights.html"),
    "p311": ("Chicago Data Portal, 311 Service Requests (v6vf-nfxy)", "https://data.cityofchicago.org/d/v6vf-nfxy"),
    "pfire": ("Chicago Data Portal, Fire Stations (28km-gtjn; data last updated 2011-08-21)", "https://data.cityofchicago.org/d/28km-gtjn"),
    "ppol": ("Chicago Data Portal, Police Stations (z8bn-74gv; data last updated 2016-06-10)", "https://data.cityofchicago.org/d/z8bn-74gv"),
    "sbcfd": ("Streetsblog Chicago, J. Greenfield, 2024-03-13: Fire department tells us they haven't heard of any problems with new Dearborn protected bike lanes",
              "https://chi.streetsblog.org/2024/03/13/fire-department-tells-us-they-havent-heard-of-any-problems-with-new-dearborn-protected-bike-lanes"),
    "trib": ("Chicago Tribune (T. Soglin) via Daily Herald, 2026-12-02: bike lanes on Halsted in Bridgeport",
             "https://www.dailyherald.com/2026/12/02/bike-lanes-halsted-bridgeport/"),
    "berk": ("Streetsblog USA, R. Rudick, 2025-08-20: Study: fire departments clash with street safety advocates (UC Berkeley 'Safety vs. Safety', Z. Lamb)",
             "https://usa.streetsblog.org/2025/08/20/study-fire-departments-clash-with-street-safety-advocates"),
    "nacto": ("NACTO Urban Bikeway Design Guide (3rd ed.), Designing protected bike lanes / Separating protected bike lanes",
              "https://nacto.org/publication/urban-bikeway-design-guide/designing-bikeways-for-all-ages-and-abilities/protected-bike-lanes/designing-protected-bike-lanes/"),
    "toronto": ("CBC Toronto: Doug Ford makes several exaggerated claims about Toronto bike lanes (city's 2023 corridor response-time figures; search excerpt)",
                "https://www.cbc.ca/news/canada/toronto/doug-ford-toronto-bike-lanes-1.7332276"),
    "sbcurb": ("Streetsblog Chicago, 2022-10-21: CDOT promises to get cracking on the crumbling concrete bike lane curb problem",
               "https://chi.streetsblog.org/2022/10/21/cdot-promises-to-get-cracking-on-the-crumbling-concrete-bike-lane-curb-problem"),
    "bikeways": ("CDOT Bikeways Program page (search excerpt; chicago.gov blocks fetch)", "https://www.chicago.gov/bikeways"),
    "limerick": ("Planetizen, 2025-12: Irish study shows bike lanes don't slow emergency response (Limerick)",
                 "https://www.planetizen.com/news/2025/12/136509-irish-study-shows-bike-lanes-dont-slow-emergency-response"),
    "fdny": ("Streetsblog NYC, 2019-09-19: FDNY: traffic, not bike lanes, is to blame for increased response times",
             "https://nyc.streetsblog.org/2019/09/19/fdny-traffic-not-bike-lanes-is-to-blame-for-increased-response-times"),
    "wardwise": ("WardWise Chicago, Protected bike lane menu item (cites 'CDOT's cost estimate', undated)",
                 "https://www.wardwisechicago.org/infrastructure-menu/protectedBikeLane"),
    "reader": ("Chicago Reader (On Transportation): Here's how we can build a citywide protected bike lane network",
               "https://chicagoreader.com/columns-opinion/on-transportation/heres-how-we-can-build-a-citywide-protected-bike-lane-network/"),
    "grid": ("Grid Chicago, 2012: Can Chicago reach 30 miles of green lanes before the snow flies?",
             "http://gridchicago.com/2012/can-chicago-reach-30-miles-of-green-lanes-before-the-snow-flies/"),
    "wttw2022": ("WTTW, 2022-06-29: City announces plan to upgrade all protected bike lanes to concrete",
                 "https://news.wttw.com/2022/06/29/city-announces-plan-upgrade-all-protected-bike-lanes-concrete-amid-outcry-over-cyclist"),
    "cbs2018": ("CBS Chicago, 2018-09-14: Dearborn bike path reconstruction project (corrected)",
                "https://www.cbsnews.com/chicago/news/dearborn-bike-path-reconstruction-project-to-cost-1-2-million/"),
    "doty": ("Streetsblog Chicago, 2024-04-15: Curb your enthusiasm: our FOIA request didn't solve the Doty dilemma",
             "https://chi.streetsblog.org/2024/04/15/curb-your-enthusiasm-our-foia-request-didnt-solve-the-doty-dilemma-but-we-got-some-interesting-intel"),
    "sbbond": ("Streetsblog Chicago, E. Steinke, 2025-12-10 (updated to 12-22): main funding source for crash prevention dropping from $791M to $212M",
               "https://chi.streetsblog.org/2025/12/10/documents-show-the-main-funding-source-for-crash-prevention-dropping-from-791m-to-212m-to-help-cover-firefighter-back-pay-and-police-misconduct-settlements"),
    "bca": ("USDOT, Benefit-Cost Analysis Guidance for Discretionary Grant Programs (Nov 2024; '2025 update'), Appendix A Table A-1, values in 2023 $",
            "https://www.transportation.gov/sites/dot.gov/files/2024-11/Benefit%20Cost%20Analysis%20Guidance%202025%20Update%20%28Final%29.pdf"),
    "fhwa": ("FHWA, Crash Costs for Highway Safety Analysis (FHWA-SA-17-071, Jan 2018), national KABCO crash unit costs, 2016 $ (via MassDOT reproduction, search excerpt)",
             "https://highways.dot.gov/sites/fhwa.dot.gov/files/2022-06/fhwasa17071.pdf"),
    "mndot": ("MnDOT, Table A.1 Recommended standard values for benefit-cost analysis, SFY 2025 (Sep 2024)",
              "https://dot.state.mn.us/planning/program/pdf/Table%20A.1%20SV%20L-ML-H%2016-Sep-2024.pdf"),
    "crash": ("Our crash pull: report/web/data/crash_by_year.json (Chicago Data Portal 85ca-t3if + u6pd-qa9d)",
              "https://data.cityofchicago.org/d/85ca-t3if"),
}


def src(*keys):
    return {"source": " ; ".join(S[k][0] for k in keys), "url": " ; ".join(S[k][1] for k in keys)}


claims = []


def C(id_, claim, value, definition, geography, window, keys, label, note=""):
    claims.append({"id": f"ops-{id_}", "claim": claim, "value": value, "definition": definition,
                   "geography": geography, "window": window, **src(*keys), "accessed": ACC,
                   "label": label, "note": note})


# ================================================================== SNOW
snow_rows = q("v6vf-nfxy", {"$select": "sr_number,created_date,closed_date,status,street_address,latitude,longitude,"
                                       "ward,community_area,duplicate,origin",
                            "$where": "sr_short_code='SNPBLBS'", "$limit": "50000"}, "snpblbs_all.json")
snow_rows = [r for r in snow_rows if r.get("created_date")]
first_req = min(r["created_date"] for r in snow_rows)[:10]
last_req = max(r["created_date"] for r in snow_rows)[:10]

wins = collections.OrderedDict()
for r in sorted(snow_rows, key=lambda r: r["created_date"]):
    w = winter_of(r["created_date"])
    d = wins.setdefault(w, [0, 0, 0, 0])
    uniq = str(r.get("duplicate", "false")).lower() != "true"
    d[0] += 1; d[1] += uniq
    if in_bbox(r):
        d[2] += 1; d[3] += uniq

bbox_rows = [r for r in snow_rows if in_bbox(r)]
near = []
for r in bbox_rows:
    dm, which = dist_to_corridors(float(r["latitude"]), float(r["longitude"]))
    if dm <= 100:
        near.append({"date": r["created_date"][:10], "addr": r.get("street_address"), "d_m": dm, "corr": which})
# batch-close evidence: most common closed_date among bbox requests in winter 2025-26
closed = collections.Counter(r.get("closed_date", "")[:10] for r in bbox_rows if winter_of(r["created_date"]) == "2025-26")
batch_date, batch_n = closed.most_common(1)[0]
n_2526_bbox = sum(1 for r in bbox_rows if winter_of(r["created_date"]) == "2025-26")
top_streets = collections.Counter(" ".join((r.get("street_address") or "").split()[2:]) for r in bbox_rows).most_common(6)

# Uncleared-sidewalk complaints along the Halsted strip (sidewalk snow is a stated cause of re-blocked lanes)
sw = q("v6vf-nfxy", {"$select": "sr_number,created_date,street_address,latitude,longitude,duplicate",
                     "$where": f"sr_short_code='SWSNOREM' AND latitude between {HAL_S} and {HAL_N} "
                               f"AND longitude between {HAL_LON - 0.0012} and {HAL_LON + 0.0012}",
                     "$limit": "50000"}, "swsnorem_halsted.json")
sw = [r for r in sw if r.get("created_date") and "HALSTED" in (r.get("street_address") or "").upper()]
sw_w = collections.Counter(winter_of(r["created_date"]) for r in sw)
sw_first = min(r["created_date"] for r in sw)[:10] if sw else None

snow = {
    "r311_def": "311 type 'Snow Removal - Protected Bike Lane or Bridge Sidewalk' (sr_short_code SNPBLBS); includes bridge/viaduct "
                "sidewalks, so it over-counts bike-lane requests. Winter = Jul 1 - Jun 30. 'uniq' excludes rows flagged duplicate.",
    "r311_window": f"{first_req} to {last_req} (latest request of this type in the pull; winter 2026-27 has had none yet)",
    "r311_cols": ["winter", "city_all", "city_uniq", "bbox_all", "bbox_uniq"],
    "r311_by_winter": [[w] + v for w, v in wins.items()],
    "r311_near_proposal": {"def": "SNPBLBS requests within 100 m of Halsted (26th-Pershing) or 35th (Ashland-Halsted)",
                           "n": len(near), "rows": near,
                           "why_few": "Halsted and 35th have no protected lane today, so this CDOT protected-lane request type barely applies there yet."},
    "r311_bbox_top_streets": top_streets,
    "r311_batch_close": {"winter": "2025-26", "bbox_requests": n_2526_bbox, "closed_on": batch_date, "n_closed_that_day": batch_n,
                         "note": "Requests are closed in batches, so closed_date does not measure how fast snow was cleared."},
    "sidewalk_halsted": {"def": "311 'Snow - Uncleared Sidewalk Complaint' (SWSNOREM) with a HALSTED address between 26th St and Pershing Rd; all rows incl. duplicates",
                         "first": sw_first, "by_winter": sorted(sw_w.items())},
    "facts": [
        {"k": "who", "t": "CDOT's In-House Construction unit clears the ~70 miles of protected bike lanes; Streets & Sanitation clears streets and paint-only lanes.",
         "label": "VERIFIED", "src": "sb2025"},
        {"k": "standard_now", "t": "No current published clearing-time standard found: in Dec 2025 CDOT said crews rotate through 'designated routes' and work 'as quickly as conditions allow'.",
         "label": "PARTIAL", "src": "sb2025"},
        {"k": "standard_2018", "t": "In 2018 CDOT's stated goal was to clear protected lanes within 24 hours after snowfall ends.",
         "label": "VERIFIED", "src": "sb2018"},
        {"k": "equipment", "t": "Equipment named publicly: pickups with plows and small plows by Bombardier and Kubota (2018); CDOT says it has added more small sweep-and-plow vehicles. No fleet count is published.",
         "label": "PARTIAL", "src": "sb2018,bikeways"},
        {"k": "no_dump", "t": "Snow from protected lanes cannot be pushed into the street or onto sidewalks and must be hauled away, which slows clearing during continuous snow.",
         "label": "VERIFIED", "src": "sb2025"},
        {"k": "uneven", "t": "After the Nov 29-Dec 1, 2025 storm (8-10 in.), snow stayed in protected lanes for days; Streetsblog later called Chicago's practice 'somewhat hit-or-miss'.",
         "label": "PARTIAL", "src": "axios2025,sb2025,sbmtl"},
        {"k": "ordinance", "t": "Shoveling sidewalk snow into a bike lane violates the city's snow ordinance; CDOT re-clears and can warn or fine.",
         "label": "VERIFIED", "src": "sb2018"},
        {"k": "halsted_now", "t": "Halsted and 35th have no protected lane today, so they get no CDOT bike-lane clearing; Streets & Sanitation plows non-protected lanes with the street.",
         "label": "PARTIAL", "src": "sb2025"},
    ],
}

C("snow-who", "CDOT's In-House Construction unit plows Chicago's ~70 mi of protected bike lanes; Streets & Sanitation plows paint-only lanes with the street.",
  70, "Statement by CDOT Asst. Commissioner Bill Higgins", "Chicago", "as of 2025-12-04", ["sb2025"], "VERIFIED", "Full article read 2026-12-04.")
C("snow-standard", "We found no current published snow-clearing time standard for protected lanes; in 2018 CDOT's stated goal was 24 hours after snowfall ends.",
  24, "Hours after snowfall ends (2018 goal)", "Chicago", "2018 goal; Dec 2025 statement gives no standard", ["sb2018", "sb2025"], "PARTIAL",
  "24-hour goal VERIFIED for 2018; 'no current standard' = none found. Do not present the 24-hour goal as current policy.")
C("snow-ordinance", "Shoveling sidewalk snow into a bike lane violates Chicago's snow ordinance; CDOT re-clears, warns, and can fine businesses.",
  None, "CDOT spokesperson statement", "Chicago", "2018-12", ["sb2018"], "VERIFIED")
C("snow-halsted-now", "Halsted and 35th have no protected lane today, so they get no CDOT bike-lane snow clearing; non-protected lanes are plowed with the street by Streets & Sanitation.",
  None, "CDOT statement on division of labor", "Halsted St, 35th St", "2025-12", ["sb2025"], "PARTIAL", "Applies the citywide division of labor to these streets.")
C("snow-equipment", "CDOT uses small plows (Bombardier, Kubota) and pickup plows for protected lanes and says it has added more small sweep-and-plow vehicles; no fleet count is published.",
  None, "Equipment named in news and CDOT pages", "Chicago", "2018-2025", ["sb2018", "bikeways"], "PARTIAL",
  "Earlier agent reported two 'Multihogs' bought in 2018; not confirmed in the article read here. Bikeways page read only via search excerpt.")
C("snow-uneven", "After the late-Nov 2025 storm (8-10 in.), snow lingered in Chicago protected bike lanes for days.",
  None, "News reports", "Chicago", "2025-11-29 to early Dec 2025", ["axios2025", "sb2025"], "PARTIAL",
  "A fair point for skeptics: clearing is real but uneven. Axios text via search excerpt; Streetsblog read in full.")
C("snow-haul", "Snow cleared from protected lanes must be hauled away (not pushed into the street or onto sidewalks), which CDOT says slows clearing during continuous snowfall.",
  None, "CDOT statement", "Chicago", "2025-12", ["sb2025"], "VERIFIED")
for w, v in wins.items():
    if w in ("2025-26",):
        C("snow-311-2526", f"Winter {w}: Chicagoans filed {v[0]} requests ({v[1]} non-duplicate) of 311 type 'Snow Removal - Protected Bike Lane or Bridge Sidewalk', {v[2]} of them in the study area.",
          v[0], snow["r311_def"], f"Chicago; study area = bbox {LAT0}-{LAT1} N, {LON0} to {LON1} W", f"Jul 2025-Jun 2026 (data to {last_req})",
          ["p311"], "VERIFIED", "Complaints, not conditions; also covers bridge sidewalks (many study-area rows are Roosevelt Rd bridge/viaduct).")
C("snow-311-trend", "Protected-lane snow requests vary widely by winter: " + ", ".join(f"{w}: {v[0]}" for w, v in wins.items()) + " (citywide, by winter).",
  None, snow["r311_def"], "Chicago", f"{first_req} to {last_req}", ["p311"], "VERIFIED", "Type first appears Sep 2019.")
C("snow-311-near", f"Only {len(near)} protected-lane snow request(s) since 2019 were within 100 m of the proposed Halsted or 35th segments, because those streets have no protected lane yet.",
  len(near), snow["r311_near_proposal"]["def"], "Halsted 26th-Pershing; 35th Ashland-Halsted", f"{first_req} to {last_req}", ["p311"], "VERIFIED")
C("snow-311-batch", f"311 bike-lane snow requests are closed in batches ({batch_n} of {n_2526_bbox} study-area requests from winter 2025-26 were closed on {batch_date}), so 311 data cannot show how fast lanes were cleared.",
  batch_n, "closed_date of SNPBLBS requests in the study bbox created Jul 2025-Jun 2026", "study bbox", "winter 2025-26", ["p311"], "VERIFIED")
if sw:
    C("snow-sidewalk-halsted", f"Residents filed {len(sw)} uncleared-sidewalk snow complaints on Halsted between 26th and Pershing since {sw_first[:4]}; sidewalk snow shoveled into the street is a known cause of re-blocked bike lanes.",
      len(sw), snow["sidewalk_halsted"]["def"], "Halsted 26th-Pershing", f"{sw_first} to {last_req}", ["p311", "sb2018"], "VERIFIED",
      "Counts include duplicate requests. 311 dataset v6vf-nfxy starts Dec 2018. By winter: " + ", ".join(f"{k}: {v}" for k, v in sorted(sw_w.items())))

# ================================================================== EMERGENCY
fire = q("28km-gtjn", {"$limit": "500"}, "fire_stations.json")
pol = q("z8bn-74gv", {"$limit": "100"}, "police_stations.json")


def pts(rows, kind):
    out = []
    for r in rows:
        loc = r.get("location") or {}
        la, lo = loc.get("latitude") or r.get("latitude"), loc.get("longitude") or r.get("longitude")
        if la is None:
            continue
        la, lo = float(la), float(lo)
        if not (LAT0 <= la <= LAT1 and LON0 <= lo <= LON1):
            continue
        dm, which = dist_to_corridors(la, lo)
        if kind == "fire":
            nm = r.get("name") or ""
            nm = f"Engine {nm[1:]}" if nm[:1] == "E" and nm[1:].isdigit() else nm
        else:
            d = str(r.get("district") or "")
            nm = f"CPD District {d} ({r.get('district_name')})" if d.isdigit() else f"CPD {r.get('district_name')}"
        out.append({"type": kind, "name": nm, "addr": (r.get("address") or "").strip(), "lat": round(la, 5), "lon": round(lo, 5), "d_m": dm, "near": which})
    return sorted(out, key=lambda x: x["d_m"])


stations = pts(fire, "fire")
police = pts(pol, "police")
fire_on = [s for s in stations if s["d_m"] <= 150]

emergency = {
    "stations_def": "Fire stations (28km-gtjn, 2011 vintage) and police district stations (z8bn-74gv, 2016) inside the study bbox; "
                    "d_m = straight-line metres to the nearest proposed Halsted (26th-Pershing) or 35th (Ashland-Halsted) segment.",
    "points": stations + police,
    "facts": [
        {"k": "cfd_dearborn", "t": "CFD on Dearborn's curb-side protected lane (2024): 'To the best of our knowledge, no problems have been brought to our attention.' CDOT: not aware of any emergency-access problems on such routes.",
         "label": "VERIFIED", "src": "sbcfd"},
        {"k": "no_study", "t": "No published Chicago response-time study of protected bike lanes was found; the CFD statement is an absence of complaints, not a measurement.",
         "label": "PARTIAL", "src": "sbcfd"},
        {"k": "lee_police", "t": "Ald. Nicole Lee has raised police access along Halsted, home of the 9th District station.",
         "label": "VERIFIED", "src": "trib"},
        {"k": "nacto", "t": "NACTO suggests letting emergency vehicles such as ambulances use wide protected bike lanes instead of keeping wide travel lanes; it also says mountable curbs do not keep cars out of the bikeway.",
         "label": "PARTIAL", "src": "nacto"},
        {"k": "austin", "t": "Austin uses mountable-curb templates so fire trucks can drive over the separators to get around traffic (UC Berkeley 'Safety vs. Safety' study of Austin, Baltimore, Nashville, Berkeley).",
         "label": "VERIFIED", "src": "berk"},
        {"k": "toronto", "t": "Toronto (2023): fire response near new bike-lane corridors rose ~30 s vs ~2 s city-wide in an early 2-month comparison; the city called the sample 'very small'. A later Jul-Sep 2023 figure (-13 s at the 90th percentile) is unsourced.",
         "label": "PARTIAL", "src": "toronto"},
        {"k": "limerick", "t": "A 2025 Limerick, Ireland study reported protected bike lanes did not slow emergency vehicles.",
         "label": "UNVERIFIED", "src": "limerick"},
        {"k": "fdny", "t": "FDNY (2019) attributed rising response times to traffic, not bike lanes (as reported by Streetsblog NYC).",
         "label": "UNVERIFIED", "src": "fdny"},
        {"k": "curbs_low", "t": "Chicago's early precast concrete separators crumbled when drivers drove over them (2022); that they can be driven over suggests (our inference) they are mountable in an emergency, at the cost of damage.",
         "label": "PARTIAL", "src": "sbcurb"},
    ],
    "asks": ["CFD and CPD 9th District sign-off on the Halsted and 35th drawings before construction",
             "Mountable or gapped separators at the firehouse and police-station approaches and at hydrants",
             "Documented clear width for apparatus on each block, and pull-over space where parking is removed",
             "Publish post-install response-time data for the corridor (CFD/OEMC) at 12 months"],
}

C("emerg-cfd-dearborn", "Chicago Fire Department on Dearborn's protected lane (2024): 'To the best of our knowledge, no problems have been brought to our attention.'",
  None, "CFD spokesperson Larry Merritt, asked after a neighbor objected to a lane reduction plus curbside bike lane north of Chicago Ave",
  "Dearborn St, Near North Side", "statement 2024-03-13", ["sbcfd"], "VERIFIED", "An absence of complaints, not a response-time study. Full article read.")
C("emerg-no-study", "No published Chicago study measures fire or EMS response times before and after protected bike lanes.",
  None, "Search of CFD, CDOT and news sources", "Chicago", "through 2026-12-04", ["sbcfd"], "PARTIAL", "Absence of evidence within a ~15-search budget.")
C("emerg-lee-police", "Ald. Nicole Lee raised police access along Halsted, where the CPD 9th District station sits.",
  None, "Quote in Tribune article", "Halsted St, Bridgeport", "2026-12-02", ["trib"], "VERIFIED", "Lee: 'the ability of the police to sort of get to where they need to go'.")
C("emerg-nacto", "NACTO's bikeway guide suggests letting ambulances use wide protected bike lanes instead of keeping wide car lanes, and warns mountable curbs don't keep cars out.",
  None, "Design guidance", "national guidance", "UBDG 3rd ed. (2025)", ["nacto"], "PARTIAL",
  "From search excerpts of NACTO pages (direct fetch blocked). Do not claim NACTO recommends mountable curbs.")
C("emerg-austin", "Austin, TX uses mountable-curb templates so fire trucks can mount bike-lane separators to bypass traffic.",
  None, "UC Berkeley / Center for Pedestrian and Bicyclist Safety study as reported", "Austin, TX", "reported 2025-08-20", ["berk"], "VERIFIED",
  "The study (forthcoming at the time) has no response-time data; it is about institutions and design.")
C("emerg-toronto", "Toronto's early check of a new bike-lane corridor found fire response up ~30 s vs ~2 s city-wide over two months of 2023, a sample the city called 'very small'.",
  30, "City of Toronto corridor response-time comparison vs same period 2022", "Toronto bike-lane corridor", "2 months of 2023", ["toronto"], "PARTIAL",
  "From search excerpts only (CBC not fetched). A reported later -13 s (90th pct, Jul-Sep 2023) has no identified source: do not print. Present as small and inconclusive.")
C("emerg-fdny", "FDNY (2019) attributed rising response times to traffic, not bike lanes, per Streetsblog NYC.",
  None, "FDNY spokesperson as reported", "New York City", "2019", ["fdny"], "UNVERIFIED", "Advocacy outlet; article not read.")
C("emerg-curbs-low", "Chicago's early precast concrete bike-lane separators crumbled when drivers drove over them (2022).",
  None, "News report", "Chicago", "2022", ["sbcurb"], "PARTIAL",
  "Search excerpt. Implication that they are mountable by fire apparatus is our inference; ask CDOT/CFD to confirm the Bridgeport curb profile.")
C("emerg-limerick", "A 2025 Limerick, Ireland study reported protected bike lanes did not slow emergency vehicles.",
  None, "As summarized by Planetizen", "Limerick, Ireland", "2025", ["limerick"], "UNVERIFIED", "Original study not read.")
close = [s for s in stations if s["d_m"] <= 500]
if close:
    C("emerg-near-fire", f"{len(close)} firehouses sit within 500 m of the proposed lanes: " +
      "; ".join(f"{s['name']} ({s['addr']}, ~{s['d_m']} m from {s['near']})" for s in close) + ".",
      len(close), emergency["stations_def"], "study bbox", "station list last updated 2011", ["pfire"], "PARTIAL",
      f"{len(stations)} fire stations in the bbox. Dataset is 2011 vintage; confirm stations and companies are current. "
      "Neither firehouse fronts Halsted or 35th directly. Engine 18 is listed at '1360 N Blue Island' (dataset typo; coordinates are on the Near West Side).")
for p in police:
    if p["d_m"] <= 100:
        C("emerg-police-9", f"{p['name']} station ({p['addr']}) sits on the proposed Halsted lane ({p['d_m']} m).",
          p["d_m"], emergency["stations_def"], "Halsted St", "police station list last updated 2016", ["ppol"], "VERIFIED")

# ================================================================== COST
cb = json.loads((ROOT / "report/web/data/crash_by_year.json").read_text())
cols = cb["meta"]["cols"]
ix = {c: i for i, c in enumerate(cols)}


def agg(geo, y0, y1):
    rows = [r for r in cb["by_year"][geo] if y0 <= r[0] <= y1]
    return {k: sum(r[ix[k]] for r in rows) for k in ("total", "ksi", "ksi_people", "deaths")}


BCA = {"K": 13_200_000, "A": 1_254_700, "B": 246_900, "C": 118_000, "O": 5_300,
       "fatal_crash": 14_806_000, "injury_crash": 329_500, "pdo_crash": 9_500}   # USDOT BCA Nov 2024, 2023 $, per person (KABCO)
FHWA16 = {"K": 11_295_400, "A": 655_000}  # FHWA-SA-17-071, 2016 $, per crash (via MassDOT reproduction)
MN = {"K": 15_900_000, "A": 1_700_000}    # MnDOT Table A.1 (Sep 2024) per-crash, most likely; dollar year not stated

cc_rows = []
for geo, lab in (("halsted_26th_pershing", "Halsted 26th-Pershing"), ("bridgeport", "Bridgeport (CA 60)")):
    for y0, y1, wl in ((2021, 2025, "2021-2025"), (2026, 2026, "2026 through 2026-12-03")):
        a = agg(geo, y0, y1)
        yrs = y1 - y0 + 1
        a_people = a["ksi_people"] - a["deaths"]
        bca_total = a["deaths"] * BCA["K"] + a_people * BCA["A"]
        # crash-level cross-check (FHWA 2016 $): fatal crashes approximated by deaths (one death per fatal crash here)
        a_crash = a["ksi"] - min(a["deaths"], a["ksi"])
        fhwa_total = min(a["deaths"], a["ksi"]) * FHWA16["K"] + a_crash * FHWA16["A"]
        cc_rows.append({"geo": lab, "window": wl, "crashes": a["total"], "ksi_crashes": a["ksi"], "k_people": a["deaths"],
                        "a_people": a_people, "bca_2023usd": bca_total, "bca_per_year": round(bca_total / yrs) if y0 != 2026 else None,
                        "fhwa_2016usd_crash_level": fhwa_total})

hal = cc_rows[0]
hal26 = cc_rows[1]
bp = cc_rows[2]

cost = {
    "status": "No cost has been published for Connecting Bridgeport; CDOT says it depends on final 'scope and design'.",
    "funding": {"t": "City capital bond money set aside for traffic safety plus 'other local funding sources' (CDOT spokesperson Erica Schroeder).",
                "label": "VERIFIED", "src": "trib"},
    "bond_context": [
        {"t": "Complete Streets / Vision Zero capital category ('Other Neighborhood Improvements'): $791M in the 2022-26 plan vs $212M in the 2025-29 plan.", "label": "VERIFIED", "src": "sbbond"},
        {"t": "City Council approved a $1.8B general-obligation bond package on 2025-12-19; it also covers ~$166M firefighter/paramedic back pay and ~$280M police settlements and judgments.", "label": "VERIFIED", "src": "sbbond"},
        {"t": "Mayor's Office/OBM: combining bonds, federal/state grants, TIF and carryover, funding for 'safer, more accessible streets' rises from $424M to $430M in FY26.", "label": "VERIFIED", "src": "sbbond"},
        {"t": "The city projects 23 bikeway miles in 2026 (7 protected) vs 50+ in each of 2023 and 2024 and 33 in 2025.", "label": "VERIFIED", "src": "sbbond"},
        {"t": "Capital bonds are formally separate from the operating budget, so dropping the project would not close the operating deficit; but the same 2025 bond package also pays back pay and settlements, and bonds are debt repaid with interest.", "label": "PARTIAL", "src": "sbbond"},
    ],
    "benchmarks_cols": ["item", "usd", "unit", "year", "label", "src", "note"],
    "benchmarks": [
        ["CDOT cost estimate as cited by WardWise", 250_000, "per half-mile protected lane (~$0.5M/mi)", "undated", "PARTIAL", "wardwise",
         "WardWise says prices vary with amount of concrete and cross-section"],
        ["31st St curb-protected lane", 400_000, "per half-mile (~$0.8M/mi)", "2016", "UNVERIFIED", "reader", "from earlier agent's search excerpt; article not read"],
        ["Post-protected lanes, CDOT", 170_000, "per mile", "~2012", "UNVERIFIED", "grid", "paint + flex posts; not comparable to concrete"],
        ["Concrete-curb upgrade of existing protected lanes", 7_000_000, "program total (not per mile)", "2022", "PARTIAL", "wttw2022",
         "mileage covered reported inconsistently; do not divide"],
        ["Five bike-lane upgrades incl. Dearborn (Polk-Kinzie) concrete barrier", 1_200_000, "total for five projects (not per mile)", "2018", "VERIFIED", "cbs2018",
         "federal grant; CBS correction: $1.2M is for five projects"],
        ["Doty Ave protection installed then removed", 692_000, "project total", "2024", "UNVERIFIED", "doty", "earlier agent's search excerpt"],
    ],
    "estimate": {"t": "No current official per-mile figure is published. At the undated CDOT/WardWise rate (~$0.5M/mi), the ~2.5 protected miles would be at least ~$1.25M; at the 2016 31st St curb rate (~$0.8M/mi) ~$2M; plus greenway, 26th St segments and bump-outs.",
                 "label": "PARTIAL", "method": "2.5 mi x $250,000 per half-mile (floor; rate undated, not concrete-specific) and x ~$400,000 per half-mile (2016, UNVERIFIED); excludes greenway, 26th St curb segments, Emerald work, engineering and inflation."},
    "crash_cost_units": {"bca_2023usd_per_person": BCA, "fhwa_2016usd_per_crash": FHWA16, "mndot_per_crash_most_likely": MN},
    "crash_cost_cols": list(cc_rows[0].keys()),
    "crash_cost": [list(r.values()) for r in cc_rows],
    "crash_cost_method": ("PARTIAL estimate. Value of the corridor's deaths and serious injuries at USDOT's recommended monetized "
                          "value of preventing them (Table A-1 'Value of Reduced Fatalities, Injuries, and Crashes', derived from the VSL; "
                          "2023 dollars, BCA guidance Nov 2024): people killed x K ($13.2M) + people with incapacitating injuries x A "
                          "($1.2547M), per-person KABCO values. Counts from crash_by_year.json "
                          "(Halsted = HALSTED ST 2600-3900 by address OR within 25 m of the centerline). KSI only: omits B, C and "
                          "no-injury crashes, so it understates the total. Not a forecast of savings: it values the corridor's serious "
                          "crashes before any safety effect is applied. 2026 is shown separately "
                          "because one death dominates the total."),
}

C("cost-none", "CDOT has not published a cost for Connecting Bridgeport; a spokesperson said it depends on the final 'scope and design'.",
  None, "Tribune report quoting CDOT spokesperson Erica Schroeder", "Connecting Bridgeport", "as of 2026-12-02", ["trib"], "VERIFIED")
C("cost-funding", "CDOT says Connecting Bridgeport would be paid for with city capital bond money set aside for traffic safety plus other local funds.",
  None, "CDOT spokesperson statement", "Connecting Bridgeport", "2026-12-02", ["trib"], "VERIFIED",
  "Not confirmed which bond issue; do not tie it to the specific $1.8B package.")
C("cost-cs-vz-cut", "Chicago's main bond-funded Complete Streets / Vision Zero capital category fell from $791M (2022-26 plan) to $212M (2025-29 plan).",
  212_000_000, "'Other Neighborhood Improvements' category of the Capital Improvement Program", "Chicago", "CIP 2022-26 vs 2025-29", ["sbbond"], "VERIFIED",
  "OBM counters that bonds + federal/state + TIF + carryover give $424M -> $430M for 'safer, more accessible streets' in FY26.")
C("cost-bond-1p8", "City Council approved a $1.8B bond package on Dec 19, 2025 that also covers ~$166M firefighter back pay and ~$280M police settlements.",
  1_800_000_000, "General-obligation bond authorization", "Chicago", "2025-12-19", ["sbbond"], "VERIFIED")
C("cost-2026-miles", "Chicago projects 23 bikeway miles in 2026 (7 protected), down from 50+ in each of 2023 and 2024 and 33 in 2025.",
  23, "City projection as reported", "Chicago", "2023-2026", ["sbbond"], "VERIFIED")
C("cost-wardwise", "CDOT's cost estimate for a protected bike lane, as cited by WardWise: $250,000 per half-mile (about $0.5M per mile).",
  250_000, "Per half-mile; undated; varies with concrete amount and cross-section", "Chicago", "undated", ["wardwise"], "PARTIAL")
C("cost-estimate", "At ~$0.5M per mile (undated CDOT rate, a floor), the plan's ~2.5 protected miles would cost at least ~$1.25M, plus the greenway, 26th St segments and bump-outs (our rough estimate, not a city figure).",
  1_250_000, cost["estimate"]["method"], "Halsted 26th-Pershing + 35th Ashland-Halsted", "rate undated", ["wardwise"], "PARTIAL")
C("cost-concrete-7m", "In 2022 CDOT put the cost of upgrading existing protected lanes to concrete curbs at about $7M (program total, not per mile).",
  7_000_000, "Program estimate", "Chicago", "2022", ["wttw2022"], "PARTIAL", "Via search excerpts; mileage covered reported inconsistently.")
C("cost-unit-bca", "USDOT values preventing one traffic death at $13.2M and one incapacitating (A) injury at $1.25M (2023 dollars).",
  13_200_000, "USDOT BCA guidance Table A-1, per-person KABCO values (K, A, B $246,900, C $118,000, O $5,300)", "United States",
  "2023 dollars; guidance dated Nov 2024", ["bca"], "VERIFIED", "Read from the PDF (Wayback copy). A Dec 2025 update reportedly exists; its values were not found (Feb 2026 BUILD webinar deck has none).")
C("cost-halsted-ksi", f"Serious crashes on Halsted (26th-Pershing) in 2021-2025 ({hal['a_people']} people incapacitated, {hal['k_people']} killed) are valued at about ${hal['bca_2023usd']/1e6:.1f}M, or ${hal['bca_per_year']/1e6:.1f}M a year, at USDOT's value of preventing them.",
  hal["bca_2023usd"], cost["crash_cost_method"], "Halsted St, 26th St to Pershing Rd", "2021-01-01 to 2025-12-31", ["crash", "bca"], "PARTIAL")
C("cost-halsted-2026", f"In 2026 (through Dec 3) Halsted's serious crashes ({hal26['k_people']} death, {hal26['a_people']} incapacitating injuries) are valued at about ${hal26['bca_2023usd']/1e6:.1f}M at USDOT values.",
  hal26["bca_2023usd"], cost["crash_cost_method"], "Halsted St, 26th St to Pershing Rd", "2026-01-01 to 2026-12-03 (partial year)", ["crash", "bca"], "PARTIAL",
  "The death is Riley O'Neil (doored near 32nd St, Jun 2026).")
C("cost-bridgeport-ksi", f"Serious crashes in Bridgeport in 2021-2025 ({bp['k_people']} deaths, {bp['a_people']} incapacitating injuries) are valued at about ${bp['bca_2023usd']/1e6:.0f}M, about ${bp['bca_per_year']/1e6:.0f}M a year, at USDOT values.",
  bp["bca_2023usd"], cost["crash_cost_method"].replace("(Halsted = HALSTED ST 2600-3900 by address OR within 25 m of the centerline)", "(community area 60)"),
  "Bridgeport community area (60)", "2021-01-01 to 2025-12-31", ["crash", "bca"], "PARTIAL")
C("cost-compare", f"Halsted's serious crashes alone (26th-Pershing) are valued at ~${hal['bca_per_year']/1e6:.1f}M a year; the Halsted lane itself (~1.5 mi) would cost on the order of ~$0.75-1.2M once.",
  None, "Halsted-only on both sides: USDOT-valued KSI 2021-25 per year vs 1.5 mi x $0.5-0.8M/mi (undated CDOT rate to 2016 31st St rate)",
  "Halsted 26th-Pershing", "2021-2025", ["crash", "bca", "wardwise", "reader"], "PARTIAL",
  "Societal value, not city budget; all travel modes; the lane would prevent only a share of these crashes (safety effect not applied). Build-cost range is rough.")
C("cost-obm", "The Mayor's budget office says total funding for 'safer, more accessible streets' rises from $424M to $430M in FY26 when bonds, grants, TIF and carryover are combined.",
  430_000_000, "OBM memo as reported", "Chicago", "FY2026", ["sbbond"], "VERIFIED", "City's counterpoint to the $791M -> $212M figure.")
C("cost-separate-pot", "Capital bonds are separate from the operating budget, so dropping the lanes would not close the operating deficit; but the same 2025 bond package also funds back pay and settlements, and bonds are debt.",
  None, "Budget structure", "Chicago", "2025-26", ["sbbond"], "PARTIAL")
C("cost-31st", "Chicago's 31st St curb-protected lane reportedly cost ~$400,000 per half-mile (2016).",
  400_000, "Per half-mile", "31st St, Chicago", "2016", ["reader"], "UNVERIFIED", "From earlier agent's search excerpt; article not read (HTTP 429).")
C("cost-dearborn-2018", "Chicago's 2018 concrete upgrades of five bike lanes including Dearborn (Polk-Kinzie) cost ~$1.2M in total, paid by a federal grant.",
  1_200_000, "Total for five projects (CBS correction)", "Chicago", "2018", ["cbs2018"], "VERIFIED", "Not a per-mile figure.")
C("cost-unit-mndot", "Cross-check: Minnesota DOT values a serious-injury crash at $1.7M and a fatal crash at $15.9M (most-likely, per crash).",
  1_700_000, "MnDOT Table A.1 per-crash comprehensive costs, Minnesota crash history + FHWA 2018 method; dollar year not stated", "Minnesota", "SFY 2025 table (Sep 2024)", ["mndot"], "VERIFIED",
  "State-DOT cross-check only; not used in our estimate.")
C("cost-fhwa-crosscheck", f"Cross-check with FHWA's older per-crash values (2016 $): Halsted 2021-25 KSI crashes = ${hal['fhwa_2016usd_crash_level']/1e6:.1f}M.",
  hal["fhwa_2016usd_crash_level"], "KSI crashes x FHWA-SA-17-071 K $11.2954M / A $655,000 per crash, 2016 dollars", "Halsted 26th-Pershing", "2021-2025",
  ["crash", "fhwa"], "PARTIAL", "FHWA values via search excerpt of MassDOT reproduction; not inflated.")

# ------------------------------------------------------------------ write
data = {
    "meta": {"accessed": ACC, "bbox": [LAT0, LAT1, LON0, LON1],
             "sources": {k: {"t": v[0], "url": v[1]} for k, v in S.items()},
             "note": "facts[].src lists source keys (comma-separated). Labels per WEB-BRIEF."},
    "snow": snow, "emergency": emergency, "cost": cost,
}
OUT_DATA.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False))
OUT_CLAIMS.write_text(json.dumps(claims, indent=1, ensure_ascii=False))
print("wrote", OUT_DATA, OUT_DATA.stat().st_size // 1024, "KB;", OUT_CLAIMS, len(claims), "claims")
print("311 by winter", snow["r311_by_winter"])
print("near", near)
print("batch", batch_date, batch_n, "of", n_2526_bbox, "top streets", top_streets)
print("sidewalk halsted", len(sw), sorted(sw_w.items()))
print("stations", [(s["name"], s["addr"], s["d_m"], s["near"]) for s in stations + police])
print("crash cost", json.dumps(cc_rows, indent=0))
