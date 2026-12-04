"""Bike-network layers and growth timeline for the web report (slug: network).

Run:  .venv/bin/python tools/web/network.py [--refresh]
Reads every Chicago Data Portal "Bike Routes" snapshot (current + deprecated tables), caches raw
JSON in the session scratchpad (or $NETWORK_CACHE), and writes:
  report/web/data/network_current.geojson   current network clipped to the study bbox
  report/web/data/network_timeline.json     citywide + study-area centerline miles by type per snapshot
  report/web/data/network_growth.geojson    study-area segments with per-snapshot type history
Lengths: geometry length in EPSG:3435 (IL State Plane East, US ft) / 5280 = centerline miles.
"""
import json, os, sys, time
from pathlib import Path

from pyproj import Transformer
from shapely.geometry import shape, box, mapping, LineString, MultiLineString
import warnings
from shapely.ops import transform, unary_union, substring
warnings.filterwarnings("ignore", category=DeprecationWarning)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/chicago-data-mcp"))
import soda  # noqa: E402

CACHE = Path(os.environ.get("NETWORK_CACHE", "/tmp/claude-1000/s/539581188030/scratchpad/raw"))
OUT = ROOT / "report/web/data"
BBOX = (-87.700, 41.805, -87.615, 41.870)  # lon_min, lat_min, lon_max, lat_max (WEB-BRIEF study area)

# as_of = the dataset's own metadata "Time Period"; dep = the "Deprecated ..." label in its title.
SNAPSHOTS = [
    ("2012-06", "June 2012", ["qbbe-eqz7"], "Deprecated December 2014 (map view 2u3n-4ewv)"),
    ("2014-12", "December 2014", ["d6m3-6qzf", "s5am-iwmv"], "Deprecated March 2016 (map view kdt9-s6vu; table split in 2 parts)"),
    ("2016-04", "April 2016", ["s72g-kd5k"], "Deprecated November 2018"),
    ("2018-11", "November 2018", ["auur-f9g5"], "Deprecated February 2020"),
    ("2020-02", "February 2020", ["ard8-rcb7"], "Deprecated January 2021"),
    ("2021-01", "January 2021", ["8ec2-eaj2"], "Deprecated November 2021"),
    ("2021-11", "November 2021", ["9saw-v2cz"], "Deprecated December 2022"),
    ("2025-12", "December 2025", ["hvv9-38ut"], "Current (rows updated 2025-12-16)"),
]
TYPES = ["protected", "buffered", "painted", "shared", "greenway", "offstreet"]
ONSTREET = ["protected", "buffered", "painted", "shared", "greenway"]
CODE = {"protected": "P", "buffered": "B", "painted": "L", "shared": "S", "greenway": "G", "offstreet": "O"}
RANK = {t: i for i, t in enumerate(TYPES)}  # tie-break: higher protection wins


def classify(raw):
    r = (raw or "").upper().replace("EXISTING ", "").strip()
    if r.startswith("RECOMMENDED") or r.startswith("PROPOSED"):
        return None  # plans, not facilities
    if "CYCLE TRACK" in r or "PROTECTED" in r:
        return "protected"
    if "BUFFERED" in r:
        return "buffered"
    if r in ("BIKE LANE", "GREEN WAVE"):  # Green Wave = Wells St painted lane with signal timing (1 row, 2016)
        return "painted"
    if "SHARED" in r:
        return "shared"
    if "GREENWAY" in r:
        return "greenway"
    if "OFF-STREET" in r or "ACCESS PATH" in r:
        return "offstreet"
    raise ValueError(raw)


def fetch(ds, refresh=False):
    f = CACHE / f"{ds}.json"
    if f.exists() and not refresh:
        return json.loads(f.read_text())
    rows, off = [], 0
    while True:
        for a in range(5):
            try:
                r = soda.query(ds, f"$limit=1000&$offset={off}&$order=:id")
                break
            except Exception as e:  # portal 503s happen
                print(ds, "retry", e, file=sys.stderr)
                time.sleep(5 * (a + 1))
        else:
            raise SystemExit(f"download failed: {ds}")
        rows += r
        off += 1000
        if len(r) < 1000:
            break
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(rows))
    return rows


TO_FT = Transformer.from_crs(4326, 3435, always_xy=True).transform
TO_LL = Transformer.from_crs(3435, 4326, always_xy=True).transform
CLIP = box(*BBOX)


def lines(g):
    if g.is_empty:
        return []
    if isinstance(g, LineString):
        return [g]
    if isinstance(g, MultiLineString):
        return list(g.geoms)
    return [p for x in getattr(g, "geoms", []) for p in lines(x)]


def load(snap):
    """-> list of dicts {raw, t, street, f, to, g (lon/lat geometry), gp (EPSG:3435), extra}"""
    out = []
    for ds in snap[2]:
        for r in fetch(ds, "--refresh" in sys.argv):
            raw = r.get("displayrou") or r.get("bikeroute")
            t = classify(raw)
            if t is None or not r.get("the_geom"):
                continue
            g = shape(r["the_geom"])
            out.append({"raw": raw, "t": t, "street": r.get("street"), "f": r.get("f_street"), "to": r.get("t_street"),
                        "g": g, "gp": transform(TO_FT, g), "mi_ctrline": r.get("mi_ctrline"),
                        "shape_leng": r.get("shape_leng"), "contraflow": r.get("contraflow"), "br_oneway": r.get("br_oneway")})
    return out


def miles(geoms):
    return sum(g.length for g in geoms) / 5280.0


def r2(x):
    return round(x, 2)


def rnd(coords):
    return [[round(x, 5), round(y, 5)] for x, y in coords]


def geojson_line(g):
    ls = [l for l in lines(g) if len(l.coords) >= 2]
    if len(ls) == 1:
        return {"type": "LineString", "coordinates": rnd(ls[0].coords)}
    return {"type": "MultiLineString", "coordinates": [rnd(l.coords) for l in ls]}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = {s[0]: load(s) for s in SNAPSHOTS}
    clipped = {}
    timeline = []
    for key, label, ids, dep in SNAPSHOTS:
        feats = data[key]
        cw = {t: r2(miles([x["gp"] for x in feats if x["t"] == t])) for t in TYPES}
        cw_tot = r2(sum(cw[t] for t in ONSTREET))
        # overlap check: length of the union of on-street geometry (double-digitised rows count once)
        cw_union = r2(unary_union([x["gp"] for x in feats if x["t"] in ONSTREET]).length / 5280)
        ctr = [float(x["mi_ctrline"]) for x in feats if x.get("mi_ctrline")]
        sl = [float(x["shape_leng"]) for x in feats if x.get("shape_leng")]
        cl = []
        for x in feats:
            c = x["g"].intersection(CLIP)
            if not c.is_empty and c.length > 0:
                cl.append(dict(x, g=c, gp=transform(TO_FT, c)))
        clipped[key] = cl
        ar = {t: r2(miles([x["gp"] for x in cl if x["t"] == t])) for t in TYPES}
        ar_tot = r2(sum(ar[t] for t in ONSTREET))
        ar_union = r2(unary_union([x["gp"] for x in cl if x["t"] in ONSTREET]).length / 5280) if cl else 0
        timeline.append({
            "snapshot": key, "as_of_date": label, "source_id": "+".join(ids), "portal_label": dep,
            "rows": len(feats), "citywide": cw, "area": ar,
            "citywide_onstreet": cw_tot, "area_onstreet": ar_tot,
            "citywide_onstreet_dissolved": cw_union, "area_onstreet_dissolved": ar_union,
            "check": {"sum_mi_ctrline": r2(sum(ctr)) if ctr else None,
                      "sum_shape_leng_mi": r2(sum(sl) / 5280) if sl else None,
                      "offstreet_in_dataset": any(x["t"] == "offstreet" for x in feats)},
        })
    meta = {
        "unit": "centerline miles (geometry length in EPSG:3435 / 5280); a two-way street counts once",
        "bbox": {"lat": [BBOX[1], BBOX[3]], "lon": [BBOX[0], BBOX[2]]},
        "types": {"protected": "Protected Bike Lane / Cycle Track", "buffered": "Buffered Bike Lane",
                  "painted": "Bike Lane (+1 'Green Wave' row 2016)", "shared": "Shared-Lane / Marked Shared Lane",
                  "greenway": "Neighborhood Greenway", "offstreet": "Off-Street Trail / Access Path (dropped from dataset from Nov 2021 on; not comparable)"},
        "excluded": "RECOMMENDED BIKE ROUTE and PROPOSED rows (2012, 2014 snapshots): plans, not facilities",
        "as_of_source": "each dataset's metadata 'Time Period' field; titles carry the later deprecation date",
        "onstreet_total": "sum of protected+buffered+painted+shared+greenway row lengths; onstreet_union = same after dissolving overlapping rows",
        "accessed": "2026-12-04",
    }
    (OUT / "network_timeline.json").write_text(json.dumps(timeline, separators=(",", ":")))  # meta documented in report/claims

    # ---- current network (study bbox), lightly simplified (~2 m) ----
    feats = []
    for x in clipped["2025-12"]:
        g = x["g"].simplify(0.00002, preserve_topology=False)
        p = {"t": x["t"], "raw": x["raw"], "st": x["street"], "f": x["f"], "to": x["to"],
             "mi": round(x["gp"].length / 5280, 3)}
        if x.get("contraflow") == "Y":
            p["cf"] = 1
        if x.get("br_oneway") == "1W":
            p["ow"] = 1
        feats.append({"type": "Feature", "properties": p, "geometry": geojson_line(g)})
    (OUT / "network_current.geojson").write_text(json.dumps(
        {"type": "FeatureCollection", "source": "hvv9-38ut, as of Dec 2025 (rows updated 2025-12-16)",
         "features": feats}, separators=(",", ":")))

    # ---- growth: per-segment history across snapshots ----
    BUF = 50.0      # ft (~15 m) matching tolerance between re-digitised snapshots
    PIECE = 500.0   # ft (~150 m) analysis piece length
    keys = [s[0] for s in SNAPSHOTS]
    bufs = {k: {t: unary_union([x["gp"] for x in clipped[k] if x["t"] == t]).buffer(BUF)
                for t in ONSTREET if any(x["t"] == t for x in clipped[k])} for k in keys}
    # base geometry: current network + any earlier facility not covered by it (removed/relocated segments)
    base = [(x["street"], l) for x in clipped["2025-12"] for l in lines(x["gp"])]
    seen = unary_union([l for _, l in base]).buffer(BUF)
    for k in reversed(keys[:-1]):
        for x in clipped[k]:
            if x["t"] not in ONSTREET:
                continue
            rem = x["gp"].difference(seen)
            for l in lines(rem):
                if l.length > 300:  # ignore slivers < ~90 m
                    base.append((x["street"], l))
        seen = unary_union([seen] + [x["gp"].buffer(BUF) for x in clipped[k] if x["t"] in ONSTREET])

    def hist(piece):
        # type covering >= 50% of the piece; among types within 5% of the best coverage, the most protective wins
        h = ""
        for k in keys:
            fr = {t: piece.intersection(b).length / piece.length for t, b in bufs[k].items()}
            ok = {t: f for t, f in fr.items() if f >= 0.5}
            if not ok:
                h += "-"
                continue
            top = max(ok.values())
            h += CODE[min((t for t, f in ok.items() if f >= top - 0.05), key=RANK.get)]
        return h

    growth = []
    for street, l in base:
        n = max(1, int(round(l.length / PIECE)))
        pieces = [substring(l, l.length * i / n, l.length * (i + 1) / n) for i in range(n)]
        runs = []
        for pc in pieces:
            if pc.length == 0:
                continue
            h = hist(pc)
            if runs and runs[-1][0] == h:
                runs[-1][1].extend(list(pc.coords)[1:])
            else:
                runs.append([h, list(pc.coords)])
        for h, cs in runs:
            if set(h) == {"-"}:
                continue
            g = LineString(cs)
            first = next(i for i, c in enumerate(h) if c != "-")
            fp = next((i for i, c in enumerate(h) if c == "P"), None)
            gl = transform(TO_LL, g).simplify(0.00002)
            growth.append({"type": "Feature", "properties": {
                "st": street, "h": h, "first_seen": keys[first], "fy": int(keys[first][:4]),
                "first_protected": keys[fp] if fp is not None else None,
                "now": {v: k2 for k2, v in CODE.items()}.get(h[-1], "none"),
                "mi": round(g.length / 5280, 3)}, "geometry": geojson_line(gl)})
    (OUT / "network_growth.geojson").write_text(json.dumps(
        {"type": "FeatureCollection",
         "snapshots": keys,
         "codes": {**{v: k for k, v in CODE.items()}, "-": "none"},
         "note": "h = facility type at each snapshot (oldest->newest, matched within ~15 m). first_seen = earliest snapshot "
                 "showing a facility: an upper bound ('existed by'), not a build date. 2012/2014 'recommended routes' excluded. "
                 "On-street facilities only: off-street trails are excluded because the dataset dropped them from Nov 2021 on.",
         "features": growth}, separators=(",", ":")))

    for t in timeline:
        print(t["snapshot"], t["rows"], "city", t["citywide"], t["citywide_onstreet"], "\n        area", t["area"], t["area_onstreet"], t["check"])
    for f in ["network_current.geojson", "network_timeline.json", "network_growth.geojson"]:
        print(f, (OUT / f).stat().st_size, "bytes")


if __name__ == "__main__":
    main()
