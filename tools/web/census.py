"""Census ACS 2020-2024 5-year profile of Bridgeport / Armour Square / McKinley Park / Chinatown / 11th Ward / Chicago.

Run: .venv/bin/python tools/web/census.py
Outputs: report/web/data/census.json, report/web/data/tracts.geojson, report/web/claims/census.json

Data source notes
- api.census.gov now redirects keyless requests to missing_key.html (checked 2026-12-04), and no key is available,
  so ACS tables are read from the Census Reporter API (api.censusreporter.org), which republishes the Census Bureau's
  ACS 2024 5-year detailed tables unchanged (estimate + 90% margin of error). Release is pinned to acs2024_5yr.
  Values are cross-checked against CMAP Community Data Snapshots (June 2026, same ACS release) below.
- Tract shapes: TIGERweb, layer "Census 2020 / Census Tracts" (ACS 2024 uses 2020 tract geography).
- Community areas: Chicago Data Portal igwz-8jzy; 2023 ward map: p293-wvbd.
- Tract -> area assignment: tract geometric centroid inside the polygon (2020 tracts in this area nest in community
  areas: every assigned tract is >=95% inside its CA).
- Chinatown: no official boundary. Defined as the three Armour Square tracts from ~18th St to 31st St
  (17031841100, 17031340300, 17031340400), where 47-76% of residents 5+ speak Chinese at home. No Near South Side
  tract qualifies (all 1-7% Chinese-speaking), so Chinatown here is a subset of Armour Square.
"""
import json, math, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

from shapely.geometry import shape, mapping

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/chicago-data-mcp"))
import soda  # noqa: E402

RELEASE = "acs2024_5yr"
ACCESSED = "2026-12-04"
CR = "https://api.censusreporter.org/1.0/data/show/" + RELEASE
TIGER = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Tracts_Blocks/MapServer/10/query"
BBOX = (-87.700, 41.805, -87.615, 41.870)  # brief study-area bbox (lon/lat)
CHINATOWN = ["17031841100", "17031340300", "17031340400"]
CAS = {"Bridgeport": 60, "ArmourSquare": 34, "McKinleyPark": 59}
TABLES = ["B01003", "B01001", "B08201", "B08301", "B08303", "B08013", "B19001", "B19013", "C16001", "C16002", "B03002"]


def get_json(url, params=None):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "bike-lane-research/1.0"})
    for attempt in range(6):  # Census Reporter rate-limits bursts (HTTP 429)
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 5:
                raise
            time.sleep(15 * (attempt + 1))


def fetch_acs(geo_ids):
    """Return {geoid: {col: (est, moe)}} for all TABLES. geo_ids: list of Census Reporter geoids.
    Explicit lists in chunks (county-wide '140|05000US17031' requests fail with HTTP 400 for B08013)."""
    out = {}
    for tabs in TABLES:
        for i in range(0, len(geo_ids), 40):
            d = get_json(CR, {"table_ids": tabs, "geo_ids": ",".join(geo_ids[i:i + 40])})
            time.sleep(1)
            assert d["release"]["id"] == RELEASE, d["release"]
            for g, tbls in d["data"].items():
                row = out.setdefault(g, {})
                for t in tbls.values():
                    for c, e in t["estimate"].items():
                        row[c] = (e, t["error"].get(c))
    return out


# ---------- aggregation helpers ----------
def S(rows, cols):
    """Sum estimate and RSS MOE over rows and cols."""
    est, m2 = 0.0, 0.0
    for r in rows:
        for c in cols:
            e, m = r[c]
            est += e or 0
            m2 += (m or 0) ** 2
    return est, math.sqrt(m2)


def share(num, den):
    """ACS proportion with 90% MOE (proportion formula; ratio formula if radicand < 0). Returns pct, moe pct."""
    (n, mn), (d, md) = num, den
    if not d:
        return None, None
    p = n / d
    rad = mn ** 2 - p ** 2 * md ** 2
    if rad < 0:
        rad = mn ** 2 + p ** 2 * md ** 2
    return round(100 * p, 1), round(100 * math.sqrt(rad) / d, 1)


INC_BINS = [(0, 10000), (10000, 15000), (15000, 20000), (20000, 25000), (25000, 30000), (30000, 35000),
            (35000, 40000), (40000, 45000), (45000, 50000), (50000, 60000), (60000, 75000), (75000, 100000),
            (100000, 125000), (125000, 150000), (150000, 200000), (200000, None)]


def median_income(rows):
    """Linear interpolation within the B19001 bin containing the 50th percentile (Census-style)."""
    counts = [S(rows, [f"B19001{i + 2:03d}"])[0] for i in range(16)]
    tot = sum(counts)
    half, cum = tot / 2, 0
    for (lo, hi), c in zip(INC_BINS, counts):
        if cum + c >= half:
            if hi is None:
                return 200000
            return round(lo + (half - cum) / c * (hi - lo))
        cum += c


def profile(rows):
    r = rows
    pop = S(r, ["B01003001"])
    age_tot = S(r, ["B01001001"])
    u18 = S(r, [f"B01001{i:03d}" for i in list(range(3, 7)) + list(range(27, 31))])
    o65 = S(r, [f"B01001{i:03d}" for i in list(range(20, 26)) + list(range(44, 50))])
    hh = S(r, ["B08201001"])
    nocar = S(r, ["B08201002"])
    w = S(r, ["B08301001"])
    modes = {"drive_alone": ["B08301003"], "carpool": ["B08301004"], "transit": ["B08301010"],
             "bike": ["B08301018"], "walk": ["B08301019"], "taxi_moto_other": ["B08301016", "B08301017", "B08301020"],
             "wfh": ["B08301021"]}
    commute = {}
    for k, cols in modes.items():
        n = S(r, cols)
        p, m = share(n, w)
        commute[k] = {"n": round(n[0]), "n_moe": round(n[1]), "pct": p, "moe": m}
    wbt = S(r, ["B08301010", "B08301018", "B08301019"])
    p, m = share(wbt, w)
    commute["walk_bike_transit"] = {"n": round(wbt[0]), "n_moe": round(wbt[1]), "pct": p, "moe": m}
    tt_agg = S(r, ["B08013001"])
    tt_den = S(r, ["B08303001"])
    long45 = S(r, ["B08303011", "B08303012", "B08303013"])
    lang_tot = S(r, ["C16001001"])
    chinese = S(r, ["C16001021"])
    chinese_lep = S(r, ["C16001023"])
    spanish = S(r, ["C16001003"])
    spanish_lep = S(r, ["C16001005"])
    lep_all = S(r, [f"C16001{i:03d}" for i in range(5, 39, 3)])
    hh_l = S(r, ["C16002001"])
    lephh = S(r, ["C16002004", "C16002007", "C16002010", "C16002013"])
    lephh_sp = S(r, ["C16002004"])
    lephh_api = S(r, ["C16002010"])
    asian = S(r, ["B03002006"])
    hisp = S(r, ["B03002012"])
    race_tot = S(r, ["B03002001"])

    def pct(n, d):
        p, m = share(n, d)
        return {"n": round(n[0]), "pct": p, "moe": m}

    out = {
        "pop": round(pop[0]), "pop_moe": round(pop[1]),
        "households": round(hh[0]), "hh_moe": round(hh[1]),
        "no_car_hh": pct(nocar, hh),
        "workers": round(w[0]), "workers_moe": round(w[1]),
        "commute": commute,
        "mean_travel_min": round(tt_agg[0] / tt_den[0], 1) if tt_den[0] else None,
        "travel_45plus": pct(long45, tt_den),
        "under18": pct(u18, age_tot),
        "age65plus": pct(o65, age_tot),
        "asian": pct(asian, race_tot),
        "hispanic": pct(hisp, race_tot),
        "pop5plus": round(lang_tot[0]),
        "chinese_speakers": pct(chinese, lang_tot),
        "chinese_lep": pct(chinese_lep, lang_tot),
        "spanish_speakers": pct(spanish, lang_tot),
        "spanish_lep": pct(spanish_lep, lang_tot),
        "english_lt_very_well": pct(lep_all, lang_tot),
        "lep_hh": pct(lephh, hh_l),
        "lep_hh_spanish": pct(lephh_sp, hh_l),
        "lep_hh_asian_pi": pct(lephh_api, hh_l),
        "median_hh_income_interp": median_income(r),
    }
    if len(r) == 1:
        e, m = r[0]["B19013001"]
        out["median_hh_income"] = e
        out["median_hh_income_moe"] = m
    return out


NAMES = {"Bridgeport": "Bridgeport (community area 60)", "ArmourSquare": "Armour Square (community area 34)",
         "McKinleyPark": "McKinley Park (community area 59)",
         "Chinatown": "Chinatown (3 tracts: 841100, 340300, 340400; ~18th St to 31st St; part of Armour Square)",
         "Ward11": "11th Ward approx. (18 tracts with centroid in 2023 ward boundary)", "Chicago": "City of Chicago"}
WINDOW = "ACS 2020-2024 5-year estimates (survey period Jan 2020-Dec 2024)"
SRC = "U.S. Census Bureau, American Community Survey 2020-2024 5-year, table {t} (read via Census Reporter API; " \
      "tract aggregation by tools/web/census.py)"


def url_for(geos, k, table):
    ids = "16000US1714000" if k == "Chicago" else ",".join("14000US" + g for g in geos[k]["tracts"])
    return f"{CR}?table_ids={table}&geo_ids={ids}"


def fmt(x):
    return f"{x:,}"


SHORT = {"Bridgeport": "Bridgeport", "ArmourSquare": "Armour Square", "McKinleyPark": "McKinley Park",
         "Chinatown": "Chinatown", "Ward11": "11th Ward", "Chicago": "Chicago"}


def build_claims(geos):
    C = []

    def add(cid, claim, value, definition, k, table, label=None, note="", moe_rel=None):
        if label is None:
            label = "PARTIAL" if (moe_rel is not None and moe_rel > 0.5) else "VERIFIED"
            if label == "PARTIAL":
                note = (note + " " if note else "") + "Margin of error exceeds half the estimate; treat as approximate."
        C.append({"id": cid, "claim": claim, "value": value, "definition": definition, "geography": NAMES[k],
                  "window": WINDOW, "source": SRC.format(t=table), "url": url_for(geos, k, table),
                  "accessed": ACCESSED, "label": label, "note": note.strip()})

    rel = lambda d: (d["moe"] / d["pct"]) if d["pct"] else 9
    order = ["Bridgeport", "ArmourSquare", "Chinatown", "McKinleyPark", "Ward11", "Chicago"]
    agg_note = "Tract aggregate; MOE by root-sum-of-squares and Census proportion formula."
    for k in order:
        g, slug = geos[k], k.lower()
        note = "" if k == "Chicago" else agg_note
        nc = g["no_car_hh"]
        add(f"census-nocar-{slug}", f"{nc['pct']}% of {SHORT[k]} households have no car "
            f"({fmt(nc['n'])} of {fmt(g['households'])}).", f"{nc['pct']}% ±{nc['moe']}",
            "Households with no vehicle available / all households (B08201_002 / B08201_001); 90% MOE.", k, "B08201",
            note=note, moe_rel=rel(nc))
        c = g["commute"]
        wbt = c["walk_bike_transit"]
        add(f"census-wbt-{slug}", f"{fmt(wbt['n'])} {SHORT[k]} workers ({wbt['pct']}%) commute by "
            f"transit, walking or bike: transit {c['transit']['pct']}%, walk {c['walk']['pct']}%, bike {c['bike']['pct']}%.",
            f"{wbt['pct']}% ±{wbt['moe']} ({fmt(wbt['n'])} ±{fmt(wbt['n_moe'])} workers)",
            "Workers 16+ whose usual means to work is public transportation (excl. taxi), walked, or bicycle "
            "(B08301_010+018+019) / all workers 16+ (B08301_001).", k, "B08301", note=note, moe_rel=rel(wbt))
        add(f"census-modes-{slug}", f"{SHORT[k]} commute mode share: drive alone {c['drive_alone']['pct']}%, "
            f"carpool {c['carpool']['pct']}%, transit {c['transit']['pct']}%, walk {c['walk']['pct']}%, bike "
            f"{c['bike']['pct']}%, work from home {c['wfh']['pct']}%.",
            {m: [v["pct"], v["moe"]] for m, v in c.items()},
            "Share of workers 16+ by usual means of transportation to work (B08301); [pct, 90% MOE].", k, "B08301",
            note=note)
        b = c["bike"]
        add(f"census-bike-{slug}", f"About {fmt(b['n'])} {SHORT[k]} workers ({b['pct']}%) bike to work.",
            f"{fmt(b['n'])} ±{fmt(b['n_moe'])} ({b['pct']}% ±{b['moe']})",
            "Workers 16+ whose usual means to work is bicycle (B08301_018). Usual mode only; misses part-time, "
            "winter and non-work trips.", k, "B08301", note=note, moe_rel=rel(b))
        add(f"census-pop-{slug}", f"{SHORT[k]} has about {fmt(g['pop'])} residents.",
            f"{fmt(g['pop'])} ±{fmt(g['pop_moe'])}", "Total population (B01003_001).", k, "B01003", note=note)
        o = g["age65plus"]
        add(f"census-65-{slug}", f"{o['pct']}% of {SHORT[k]} residents are 65 or older "
            f"({fmt(o['n'])}).", f"{o['pct']}% ±{o['moe']}", "Population 65+ / total population (B01001).", k, "B01001",
            note=note, moe_rel=rel(o))
        u = g["under18"]
        add(f"census-u18-{slug}", f"{u['pct']}% of {SHORT[k]} residents are under 18 "
            f"({fmt(u['n'])}).", f"{u['pct']}% ±{u['moe']}", "Population under 18 / total population (B01001).", k,
            "B01001", note=note, moe_rel=rel(u))
        e = g["english_lt_very_well"]
        add(f"census-lep-{slug}", f"{e['pct']}% of {SHORT[k]} residents 5+ speak English less than "
            f"'very well' ({fmt(e['n'])} people).", f"{e['pct']}% ±{e['moe']}",
            "Persons 5+ who speak a language other than English at home and speak English less than very well / "
            "persons 5+ (C16001).", k, "C16001", note=note, moe_rel=rel(e))
        lh = g["lep_hh"]
        add(f"census-lephh-{slug}", f"{lh['pct']}% of {SHORT[k]} households are limited-English "
            f"households ({fmt(lh['n'])}); Asian/Pacific-language {g['lep_hh_asian_pi']['pct']}%, Spanish "
            f"{g['lep_hh_spanish']['pct']}%.", f"{lh['pct']}% ±{lh['moe']}",
            "Limited English speaking households (no member 14+ speaks only English or speaks English very well) / "
            "all households (C16002). C16002 does not separate Chinese from other Asian languages.", k, "C16002",
            note=note, moe_rel=rel(lh))
        ch, cl = g["chinese_speakers"], g["chinese_lep"]
        add(f"census-chinese-{slug}", f"{ch['pct']}% of {SHORT[k]} residents 5+ speak Chinese at home; "
            f"{cl['pct']}% speak Chinese and English less than 'very well'.",
            {"chinese": [ch["pct"], ch["moe"], ch["n"]], "chinese_lep": [cl["pct"], cl["moe"], cl["n"]]},
            "Persons 5+ speaking Chinese (incl. Mandarin, Cantonese) at home, and of those speaking English less "
            "than very well, / persons 5+ (C16001_021, _023).", k, "C16001", note=note, moe_rel=rel(ch))
        sp, sl = g["spanish_speakers"], g["spanish_lep"]
        add(f"census-spanish-{slug}", f"{sp['pct']}% of {SHORT[k]} residents 5+ speak Spanish at home; "
            f"{sl['pct']}% speak Spanish and English less than 'very well'.",
            {"spanish": [sp["pct"], sp["moe"], sp["n"]], "spanish_lep": [sl["pct"], sl["moe"], sl["n"]]},
            "Persons 5+ speaking Spanish at home, and of those speaking English less than very well, / persons 5+ "
            "(C16001_003, _005).", k, "C16001", note=note, moe_rel=rel(sp))
        if k == "Chicago":
            add("census-income-chicago", f"Chicago median household income is ${fmt(int(g['median_hh_income']))}.",
                f"${fmt(int(g['median_hh_income']))} ±{fmt(int(g['median_hh_income_moe']))}",
                "Median household income in 2024 inflation-adjusted dollars (B19013_001).", k, "B19013")
        else:
            add(f"census-income-{slug}", f"{SHORT[k]} median household income is about "
                f"${fmt(g['median_hh_income_interp'])}.", g["median_hh_income_interp"],
                "Median household income (2024 dollars) interpolated from B19001 income bins summed over tracts; "
                "no MOE.", k, "B19001", label="PARTIAL",
                note="Interpolated median (tract medians cannot be averaged). Method check: Bridgeport 74,635 vs "
                     "CMAP 74,610; Armour Square 45,212 vs CMAP 45,340.")
        add(f"census-travel-{slug}", f"{SHORT[k]} commuters average {g['mean_travel_min']} minutes "
            f"to work.", g["mean_travel_min"], "Aggregate travel time (B08013_001) / workers 16+ not working from "
            "home (B08303_001). Point estimate; MOE not computed.", k, "B08013", note=note)
        a = g["asian"]
        add(f"census-asian-{slug}", f"{a['pct']}% of {SHORT[k]} residents are Asian (non-Hispanic); "
            f"{g['hispanic']['pct']}% are Hispanic/Latino.", f"{a['pct']}% ±{a['moe']}",
            "Non-Hispanic Asian alone (B03002_006) and Hispanic or Latino (B03002_012) / total population.", k,
            "B03002", note=note, moe_rel=rel(a))

    # comparisons / counterevidence / resolutions of upstream items
    bp, ch, ar, ct, w = (geos[x] for x in ("Bridgeport", "Chicago", "ArmourSquare", "Chinatown", "Ward11"))
    add("census-carowners-ward11", f"Most 11th Ward households do own a car: {round(100 - w['no_car_hh']['pct'], 1)}% "
        f"have at least one vehicle.", f"{round(100 - w['no_car_hh']['pct'], 1)}% ±{w['no_car_hh']['moe']}",
        "1 - households with no vehicle share (B08201).", "Ward11", "B08201",
        note="Counterevidence to framing the area as car-free. Zero-car share (22.9%) is below the city's 26.6%.")
    add("census-bike-vs-city", f"Bridgeport's bike-to-work share ({bp['commute']['bike']['pct']}% ±"
        f"{bp['commute']['bike']['moe']}) is not statistically different from Chicago's "
        f"({ch['commute']['bike']['pct']}%).", [bp["commute"]["bike"]["pct"], ch["commute"]["bike"]["pct"]],
        "B08301_018 / B08301_001, 90% MOE.", "Bridgeport", "B08301",
        note="Counterevidence: commute-mode data does not show unusually high cycling here; ACS counts only the "
             "usual mode to work.")
    add("census-walk-chinatown-vs-city", f"Chinatown workers walk to work far more often than the city average "
        f"({ct['commute']['walk']['pct']}% ±{ct['commute']['walk']['moe']} vs {ch['commute']['walk']['pct']}%).",
        [ct["commute"]["walk"]["pct"], ch["commute"]["walk"]["pct"]], "B08301_019 / B08301_001.", "Chinatown",
        "B08301", note="Difference is significant (lower bound ~6.9% > 5.8%), but the exact ratio is uncertain; avoid 'twice'.")
    add("census-65-armoursq-vs-city", f"Armour Square's 65+ share ({ar['age65plus']['pct']}%) is well above the city's "
        f"({ch['age65plus']['pct']}%).", [ar["age65plus"]["pct"], ch["age65plus"]["pct"]], "B01001 65+ / total.",
        "ArmourSquare", "B01001", note=agg_note)
    add("census-nocar-armoursq-resolves", f"Armour Square zero-car households: {ar['no_car_hh']['pct']}% "
        f"(±{ar['no_car_hh']['moe']}), not the 4.0% in a CMAP search excerpt.",
        f"{ar['no_car_hh']['pct']}% ±{ar['no_car_hh']['moe']}", "B08201_002 / B08201_001.", "ArmourSquare",
        "B08201", note="Resolves the CONTRADICTED row in data/processed/community/neighborhood-profile.csv; the 4.0%/7.4% "
                       "excerpt pair matches no B08201 row; 7.4% equals the city's limited-English household share, suggesting a "
                       "misread row.")
    add("census-lephh-armoursq-62", "The '62% of Armour Square households are limited-English' figure is not "
        f"supported by ACS 2020-24, which gives {ar['lep_hh']['pct']}% ±{ar['lep_hh']['moe']}.", ar["lep_hh"]["pct"],
        "C16002 limited English speaking households / all households.", "ArmourSquare", "C16002",
        label="CONTRADICTED", note="The 62% figure is a secondhand citation of Chicago Health Atlas 2020-21; may "
        "use a different measure. Person-level: 50.5% of residents 5+ speak English less than very well.")
    add("census-carpool-city", f"Chicago's carpool commute share is {ch['commute']['carpool']['pct']}%; Armour Square's "
        f"is {ar['commute']['carpool']['pct']}%.", [ar["commute"]["carpool"]["pct"], ch["commute"]["carpool"]["pct"]],
        "B08301_004 / B08301_001.", "ArmourSquare", "B08301",
        note="Confirms the CMAP excerpt's 7.3% is the city comparison value, not an error.")
    add("census-chinatown-def", "No Near South Side tract qualifies as Chinatown: all five are under 7% Chinese-speaking, "
        "so Chinatown here is three Armour Square tracts (68% Chinese-speaking).", ct["chinese_speakers"]["pct"],
        "C16001_021 / C16001_001 by 2020 tract; Near South Side tracts 330101-330103, 330200, 841000 range 1.1-6.5%.",
        "Chinatown", "C16001", label="VERIFIED", note="Definitional choice by this analysis; Chinatown is a subset of "
        "Armour Square, so the two must not be added.")
    return C


def main():
    # boundaries
    cas = soda.query("igwz-8jzy", "$select=area_numbe,community,the_geom&$limit=100")
    ca_poly = {int(c["area_numbe"]): shape(c["the_geom"]) for c in cas}
    w11 = shape(soda.query("p293-wvbd", "$select=ward,the_geom&$where=ward='11'")[0]["the_geom"])
    tg = get_json(TIGER, {"where": "STATE='17' AND COUNTY='031'", "geometry": ",".join(map(str, BBOX)),
                          "geometryType": "esriGeometryEnvelope", "inSR": 4326, "spatialRel": "esriSpatialRelIntersects",
                          "outFields": "GEOID", "outSR": 4326, "f": "geojson"})
    tracts = {}
    for f in tg["features"]:
        g = shape(f["geometry"])
        c = g.centroid
        ca = next((n for n, p in ca_poly.items() if p.contains(c)), None)
        tracts[f["properties"]["GEOID"]] = {"geom": g, "c": c, "ca": ca, "w11": w11.contains(c),
                                            "w11_share": round(g.intersection(w11).area / g.area, 2)}

    # ACS
    acs = fetch_acs(["14000US" + g for g in sorted(tracts)])
    city = fetch_acs(["16000US1714000"])["16000US1714000"]
    row = lambda g: acs["14000US" + g]

    groups = {k: [g for g, t in tracts.items() if t["ca"] == n] for k, n in CAS.items()}
    groups["Chinatown"] = CHINATOWN
    groups["Ward11"] = [g for g, t in tracts.items() if t["w11"]]
    geos = {}
    for k, gl in groups.items():
        p = profile([row(g) for g in gl])
        p["tracts"] = sorted(gl)
        geos[k] = p
    geos["Chicago"] = profile([city])
    # how good is the centroid approximation of the ward?
    geos["Ward11"]["approx"] = {
        "included_partly_outside": {g: t["w11_share"] for g, t in tracts.items() if t["w11"] and t["w11_share"] < 0.9},
        "excluded_partly_inside": {g: t["w11_share"] for g, t in tracts.items() if not t["w11"] and t["w11_share"] >= 0.05},
        "note": "values = share of tract area inside the 2023 11th Ward"}

    # cross-checks against CMAP Community Data Snapshots (June 2026, ACS 2020-24)
    ch = geos["Chicago"]
    assert ch["no_car_hh"]["n"] == 308497, ch["no_car_hh"]
    assert ch["median_hh_income"] == 77902, ch["median_hh_income"]
    assert abs(geos["Bridgeport"]["commute"]["drive_alone"]["pct"] - 46.4) <= 0.2, geos["Bridgeport"]["commute"]
    assert abs(geos["ArmourSquare"]["pop"] - 13860) < 100, geos["ArmourSquare"]["pop"]
    print("cross-checks vs CMAP OK; Bridgeport interp median", geos["Bridgeport"]["median_hh_income_interp"],
          "(CMAP 74610); Armour Sq", geos["ArmourSquare"]["median_hh_income_interp"], "(CMAP 45340)")

    # tract table + geojson (tracts intersecting the brief bbox)
    tl, feats = [], []
    for g, t in sorted(tracts.items()):
        r = row(g)
        hh, nocar, w = S([r], ["B08201001"]), S([r], ["B08201002"]), S([r], ["B08301001"])
        z = share(nocar, hh)
        b, wk, tr = (share(S([r], [c]), w) for c in ("B08301018", "B08301019", "B08301010"))
        rec = {"geoid": g, "ca": t["ca"], "w11": int(t["w11"]), "ct": int(g in CHINATOWN),
               "lat": round(t["c"].y, 5), "lon": round(t["c"].x, 5),
               "pop": round(S([r], ["B01003001"])[0]), "hh": round(hh[0]), "workers": round(w[0]),
               "zero_car_pct": z[0], "zero_car_moe": z[1],
               "bike_pct": b[0], "bike_moe": b[1], "walk_pct": wk[0], "walk_moe": wk[1],
               "transit_pct": tr[0], "transit_moe": tr[1]}
        tl.append(rec)
        geom = t["geom"].simplify(0.0001, preserve_topology=True)
        gj = json.loads(json.dumps(mapping(geom)), parse_float=lambda s: round(float(s), 5))
        feats.append({"type": "Feature", "properties": {k: rec[k] for k in
                      ("geoid", "ca", "w11", "ct", "pop", "hh", "zero_car_pct", "zero_car_moe")}, "geometry": gj})

    out_dir = ROOT / "report/web/data"
    out_dir.mkdir(parents=True, exist_ok=True)
    census = {
        "vintage": "ACS 2020-2024 5-year (release acs2024_5yr)",
        "source": "U.S. Census Bureau ACS 5-year detailed tables B01001 B01003 B03002 B08013 B08201 B08301 B08303 "
                  "B19001 B19013 C16001 C16002, read via Census Reporter API (api.census.gov needs a key); "
                  "tracts: TIGERweb 2020; CA: Chicago Data Portal igwz-8jzy; 2023 wards: p293-wvbd",
        "accessed": ACCESSED,
        "notes": {
            "moe": "All moe are 90% margins of error in the same units (pct points or counts). Aggregates: root-sum-of-"
                   "squares for sums, Census proportion formula for shares.",
            "assign": "Tract in an area if its geometric centroid is inside the area polygon (2023 ward map for Ward11).",
            "Chinatown": "Tracts 841100, 340300, 340400 (Armour Square, ~18th St to 31st St). Subset of ArmourSquare; "
                         "do not add the two. No Near South Side tract is >7% Chinese-speaking.",
            "median_hh_income_interp": "Aggregates: interpolated from B19001 bins (no MOE). Chicago also has the "
                                       "published B19013 median.",
            "language": "chinese_*, spanish_*, english_lt_very_well: persons 5+ (C16001). lep_hh*: households where "
                        "no one 14+ speaks only English or speaks English very well (C16002).",
            "commute": "Workers 16+ (B08301). transit excludes taxi. wfh = worked from home. mean_travel_min "
                       "excludes people who work from home.",
            "tract_reliability": "Tract-level bike/walk shares are mostly within their MOE of zero; do not print "
                                 "individual tract bike figures.",
        },
        "geos": geos,
        "tracts": tl,
    }
    (out_dir / "census.json").write_text(json.dumps(census, separators=(",", ":")))
    (out_dir / "tracts.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats},
                                                       separators=(",", ":")))
    claims = build_claims(geos)
    cdir = ROOT / "report/web/claims"
    cdir.mkdir(parents=True, exist_ok=True)
    (cdir / "census.json").write_text(json.dumps(claims, indent=1, ensure_ascii=False))
    print("wrote", len(tl), "tracts,", len(claims), "claims")
    json.dump(geos, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
