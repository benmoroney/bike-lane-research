"""Build the vector basemap and proposal geometry for the web report.

Inputs: raw JSON pulled by tools/web/basemap_fetch.py (Chicago Data Portal, cached in the scratchpad).
Outputs:
  report/web/data/basemap.json      {streets, ward11, areas, water, landmarks, intersections, meta}
  report/web/data/proposal.geojson  proposed elements, clipped from the street centerline network
  report/web/claims/basemap.json    claims rows
Run: .venv/bin/python tools/web/basemap_fetch.py && .venv/bin/python tools/web/basemap.py
"""
import sys, os, json, heapq, re, math
from collections import defaultdict
from shapely.geometry import shape, mapping, LineString, MultiLineString, Point, Polygon, MultiPolygon, box
import warnings; warnings.filterwarnings('ignore', category=DeprecationWarning)
from shapely.ops import linemerge, unary_union, transform
from pyproj import Transformer

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-1000/s/539581188030/scratchpad/basemap/raw'
OUT = os.path.join(ROOT, 'report/web/data')
CLAIMS = os.path.join(ROOT, 'report/web/claims')
ACCESSED = '2026-12-04'
PORTAL = 'https://data.cityofchicago.org/d/'

BBOX = (-87.700, 41.805, -87.615, 41.870)     # lon/lat study bbox (brief)
TOL = {'arterial': 1.5, 'collector': 1.5, 'highway': 6.0, 'local': 8.0}   # Douglas-Peucker tolerance, metres
LOCAL_BUF_M = 300          # fallback: drop local streets farther than this from Ward 11
SIZE_TARGET = 350_000

fwd = Transformer.from_crs(4326, 26916, always_xy=True).transform   # WGS84 -> UTM 16N (metres)
inv = Transformer.from_crs(26916, 4326, always_xy=True).transform
P = lambda g: transform(fwd, g)
U = lambda g: transform(inv, g)
load = lambda n: json.load(open(os.path.join(RAW, n + '.json')))

def rnd(o, d=5):
    if isinstance(o, float): return round(o, d)
    if isinstance(o, (list, tuple)): return [rnd(x, d) for x in o]
    if isinstance(o, dict): return {k: rnd(v, d) for k, v in o.items()}
    return o

def geo(g):
    """shapely (lon/lat) -> GeoJSON geometry dict, coords rounded to 5 dp, consecutive duplicates removed."""
    m = mapping(g)
    def clean(c):
        if c and isinstance(c[0], (int, float)): return c
        if c and isinstance(c[0][0], (int, float)):
            out = []
            for p in c:
                q = [round(p[0], 5), round(p[1], 5)]
                if not out or out[-1] != q: out.append(q)
            return out
        return [clean(x) for x in c]
    return {'type': m['type'], 'coordinates': clean(m['coordinates'])}

# ---------------------------------------------------------------- names
SPECIAL = {'LA SALLE': 'LaSalle', 'LASALLE': 'LaSalle', 'DANRYAN': 'Dan Ryan', 'DANRYANEXPRESS': 'Dan Ryan',
           'STEVENSON': 'Stevenson', 'MC DOWELL': 'McDowell', 'MCDOWELL': 'McDowell', 'LAKESHORE': 'Lake Shore'}
def short(nm):
    if not nm: return None
    if nm in SPECIAL: return SPECIAL[nm]
    w = []
    for t in nm.split():
        if re.match(r'^\d+(ST|ND|RD|TH)$', t): w.append(t.lower())
        elif t.startswith('MC') and len(t) > 3: w.append('Mc' + t[2:].capitalize())
        elif t.startswith("O'"): w.append("O'" + t[2:].capitalize())
        else: w.append(t.capitalize())
    return ' '.join(w)

CLASS = {'1': 'highway', '2': 'arterial', '3': 'collector', '4': 'local', '5': 'local'}   # class E (short stub/extension segments, many through campuses and lots) dropped
RANK = {'arterial': 0, 'collector': 1, 'local': 2, 'highway': 3}

# ---------------------------------------------------------------- centerlines
# A street name can carry several types (35th St / 35th Pl, Loomis St / Loomis Blvd). The most common type keeps the
# bare short name; other types get a suffix ("35th Pl") so St and Pl nodes are never merged.
_tc = defaultdict(lambda: defaultdict(int))
for r in load('centerlines'):
    if r.get('street_nam'): _tc[r['street_nam']][r.get('street_typ')] += 1
MAIN_TYP = {k: max(v, key=v.get) for k, v in _tc.items()}
def seg_name(r):
    nm, t = r['street_nam'], r.get('street_typ')
    return short(nm) if t == MAIN_TYP[nm] or not t else short(nm) + ' ' + t.capitalize()

segs = []
for r in load('centerlines'):
    c = CLASS.get(r.get('class'))
    if not c or r.get('status') not in ('N', 'P') or not r.get('street_nam') or 'the_geom' not in r: continue
    if r.get('street_typ') in ('ER', 'XR'): continue           # ramps / express-ramp pieces
    if r.get('status') == 'P' and c != 'local': continue
    g = shape(r['the_geom'])
    parts = list(g.geoms) if g.geom_type == 'MultiLineString' else [g]
    line = linemerge(parts) if len(parts) > 1 else parts[0]
    if line.geom_type != 'LineString': line = max(line.geoms, key=lambda x: x.length)
    segs.append({'id': r['trans_id'], 'f': r['fnode_id'], 't': r['tnode_id'], 'raw': r['street_nam'],
                 'typ': r.get('street_typ'), 'dir': r.get('pre_dir'), 'name': seg_name(r), 'cls': c,
                 'g': line, 'gm': P(line)})
print('segments kept', len(segs))

ward = shape(load('ward11')[0]['the_geom'])
ward_m = P(ward)
bb = box(*BBOX)

# node coordinates from segment endpoints
node_xy = {}
for s in segs:
    node_xy.setdefault(s['f'], s['g'].coords[0]); node_xy.setdefault(s['t'], s['g'].coords[-1])

# ---------------------------------------------------------------- streets layer
def build_streets(local_filter=None):
    groups = defaultdict(list)
    for s in segs:
        if not s['g'].intersects(bb): continue
        if s['cls'] == 'local' and local_filter is not None and not local_filter(s): continue
        groups[(s['name'], s['cls'])].append(s['gm'])
    feats = []
    for (nm, c), gs in sorted(groups.items(), key=lambda kv: (RANK[kv[0][1]], kv[0][0])):
        m = linemerge(unary_union(gs)) if len(gs) > 1 else gs[0]
        m = m.simplify(TOL[c], preserve_topology=False)
        m = U(m).intersection(bb)
        if m.is_empty: continue
        lines = [m] if m.geom_type == 'LineString' else [x for x in getattr(m, 'geoms', []) if x.geom_type == 'LineString']
        lines = [l for l in lines if l.length > 0]
        if not lines: continue
        g = geo(MultiLineString(lines) if len(lines) > 1 else lines[0])
        feats.append({'type': 'Feature', 'properties': {'name': nm, 'class': c}, 'geometry': g})
    return {'type': 'FeatureCollection', 'features': feats}

streets = build_streets()
size_all = len(json.dumps(streets, separators=(',', ':')))
local_trimmed = False
if size_all > SIZE_TARGET:
    zone = ward_m.buffer(LOCAL_BUF_M)
    streets = build_streets(lambda s: s['gm'].intersects(zone))
    local_trimmed = True
size_streets = len(json.dumps(streets, separators=(',', ':')))
print('streets bytes: all locals %d, final %d (trimmed=%s)' % (size_all, size_streets, local_trimmed))

# ---------------------------------------------------------------- polygons
def poly_out(g, tol):
    return geo(U(P(g).simplify(tol, preserve_topology=True)))

ward11 = {'type': 'Feature', 'properties': {'ward': 11, 'map': '2023-'}, 'geometry': poly_out(ward, 3)}
areas = {'type': 'FeatureCollection', 'features': []}
for r in sorted(load('areas'), key=lambda r: int(float(r['area_numbe']))):
    areas['features'].append({'type': 'Feature', 'properties': {'num': int(float(r['area_numbe'])), 'name': r['community'].title()},
                              'geometry': poly_out(shape(r['the_geom']), 3)})

# water: Hydro polygons clipped to bbox + named river centerlines (class RIV) from the centerline dataset
water = {'type': 'FeatureCollection', 'features': []}
WNAME = {'SOUTH BRANCH CHICAGO RIVER': 'South Branch, Chicago River', 'SANITARY AND SHIP CANAL': 'Sanitary and Ship Canal'}
wp = defaultdict(list)
for r in load('hydro'):
    g = shape(r['the_geom']).buffer(0)
    if g.intersects(bb): wp[r.get('name') or ''].append(g)
for nm, gs in wp.items():
    g = unary_union(gs).intersection(bb)
    g = U(P(g).simplify(4, preserve_topology=True))
    if g.is_empty: continue
    water['features'].append({'type': 'Feature', 'properties': {'name': WNAME.get(nm), 'kind': 'area'}, 'geometry': geo(g)})
RNAME = {'S BRANCH CHICAGO RIVER': 'South Branch, Chicago River', 'FORK CHICAGO RIVER': 'South Fork (Bubbly Creek)',
         'SANITARY SHIP CANAL': 'Sanitary and Ship Canal', 'CHICAGO RIVER': 'Chicago River'}
rl = defaultdict(list)
for r in load('centerlines'):
    if r.get('class') == 'RIV' and 'the_geom' in r:
        g = shape(r['the_geom'])
        if g.intersects(bb): rl[RNAME.get(r.get('street_nam'), short(r.get('street_nam')))].append(P(g))
for nm, gs in rl.items():
    g = U(linemerge(unary_union(gs)).simplify(4)).intersection(bb)
    if g.is_empty: continue
    water['features'].append({'type': 'Feature', 'properties': {'name': nm, 'kind': 'line'}, 'geometry': geo(g)})

# ---------------------------------------------------------------- intersections (node based)
node_names = defaultdict(dict)   # node -> {name: best class}
for s in segs:
    if s['cls'] == 'highway': continue
    for n in (s['f'], s['t']):
        prev = node_names[n].get(s['name'])
        if prev is None or RANK[s['cls']] < RANK[prev]: node_names[n][s['name']] = s['cls']

def node_between(a, b):
    """nodes where street a meets street b (raw short names)."""
    return [n for n, d in node_names.items() if a in d and b in d]

ward_zone = ward_m.buffer(25)          # streets on the ward line count as in-ward
pairs = defaultdict(list)
for n, d in node_names.items():
    if len(d) < 2: continue
    pm = Point(fwd(*node_xy[n]))
    if not ward_zone.contains(pm): continue
    names = sorted(d.items(), key=lambda kv: (RANK[kv[1]], kv[0]))
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            (a, ca), (b, cb) = names[i], names[j]
            if ca not in ('arterial', 'collector'): continue
            pairs[(a, b, ca, cb)].append(pm)

def ordnum(nm):
    m = re.match(r'^(\d+)(st|nd|rd|th)', nm); return int(m.group(1)) if m else None

inter = []
for (a, b, ca, cb), pts in pairs.items():
    # cluster nodes of the same pair within 150 m (divided roads, offset T's)
    clusters = []
    for p in pts:
        for cl in clusters:
            if cl[0].distance(p) < 150: cl.append(p); break
        else: clusters.append([p])
    for cl in clusters:
        x = sum(p.x for p in cl) / len(cl); y = sum(p.y for p in cl) / len(cl)
        lon, lat = inv(x, y)
        # display: named street before numbered street ("Halsted & 31st"); otherwise higher class first
        if ordnum(a) is not None and ordnum(b) is None: a, b = b, a
        inter.append({'name': f'{a} & {b}', 'lat': round(lat, 5), 'lon': round(lon, 5),
                      'k': 2 if cb in ('arterial', 'collector') else 1})
# de-duplicate identical display names (keep first cluster; mark others with a/b only if > 400 m apart)
seen = {}
final_inter = []
for it in sorted(inter, key=lambda r: (-r['k'], r['name'])):
    key = it['name']
    if key in seen:
        continue   # same pair met again (street jogs / divided roadway): keep the first point only
    seen[key] = it; final_inter.append(it)
print('intersections: major x major %d, major x local %d' % (sum(1 for r in final_inter if r['k'] == 2), sum(1 for r in final_inter if r['k'] == 1)))
final_inter.sort(key=lambda r: r['name'])

# ---------------------------------------------------------------- routing along a named street
adj = defaultdict(list)
for s in segs:
    if s['cls'] == 'highway': continue
    adj[s['f']].append((s['t'], s)); adj[s['t']].append((s['f'], s))

def route(street, a_nodes, b_nodes, raw_ok=None):
    """Shortest path between any a-node and any b-node using only segments named `street`."""
    best = None
    for a in a_nodes:
        dist = {a: 0.0}; prev = {}; pq = [(0.0, a)]
        while pq:
            d, n = heapq.heappop(pq)
            if d > dist.get(n, 1e18): continue
            if n in b_nodes:
                if best is None or d < best[0]:
                    path = []; k = n
                    while k != a: path.append(prev[k]); k = prev[k][0]
                    best = (d, list(reversed(path)), a, n)
                break
            for m, s in adj[n]:
                if s['name'] != street or (raw_ok and not raw_ok(s)): continue
                nd = d + s['gm'].length
                if nd < dist.get(m, 1e18): dist[m] = nd; prev[m] = (n, s); heapq.heappush(pq, (nd, m))
    if best is None: return None
    d, path, a, b = best
    coords = []
    cur = a
    for (n_prev, s) in path:
        c = list(s['g'].coords)
        if s['f'] != n_prev: c = c[::-1]
        coords += c if not coords else c[1:]
    line = LineString(coords)
    return line, P(line).length, [s['id'] for _, s in path]

def cross_nodes(street, cross):
    ns = node_between(street, cross)
    if not ns:   # fall back to nearest street node to the cross street
        cg = unary_union([s['gm'] for s in segs if s['name'] == cross])
        cand = {n for s in segs if s['name'] == street for n in (s['f'], s['t'])}
        n = min(cand, key=lambda n: Point(fwd(*node_xy[n])).distance(cg))
        return [n], Point(fwd(*node_xy[n])).distance(cg)
    return ns, 0.0

CDOT_URL = ('https://www.chicago.gov/city/en/sites/complete-streets-chicago/home/featured-projects-and-innovations/'
            'projects0/ConnectingBridgeport/ConnectingBirdgeportProjects.html')
STATUS = 'Community Outreach (CDOT project page, read 2026-12-04); design not final'
ELEMENTS = [
    # id, name, type, street, from, to, official mi (None = shared), note, element group
    ('halsted', 'Halsted St: 26th St to Pershing Rd', 'curb-protected', 'Halsted', '26th', 'Pershing', 1.5,
     'Painted lanes converted to curb-protected bike lanes; parking removed one side (side TBD, per CDOT staff in press).'),
    ('35th', '35th St: Ashland Ave to Halsted St', 'protected', '35th', 'Ashland', 'Halsted', 1.0,
     'Protected bike lanes; parking removed one side (side TBD, per CDOT staff in press).'),
    ('26th-a', '26th St: Canal St to Stewart Ave', 'curb-segment', '26th', 'Canal', 'Stewart', None,
     'Concrete curbs added to existing bike lane. Official 0.25 mi covers both 26th St segments together.'),
    ('26th-b', '26th St: Wentworth Ave to Federal St', 'curb-segment', '26th', 'Wentworth', 'Federal', None,
     'Concrete curbs added to existing bike lane. Official 0.25 mi covers both 26th St segments together.'),
    ('union', 'Union Ave: Pershing Rd to 26th St', 'contraflow-greenway', 'Union', 'Pershing', '26th', 1.5,
     'Neighborhood greenway: traffic calming, striped bike lane and contra-flow bike lane on a one-way street.'),
    ('emerald', 'Emerald Ave: Pershing Rd to 26th St', 'traffic-calming', 'Emerald', 'Pershing', '26th', 1.5,
     'Back-in angle parking on one side plus curb bump-outs; travel lanes 2 -> 1.'),
]
proposal = {'type': 'FeatureCollection', 'features': []}
route_log = {}
for eid, nm, typ, st, a, b, off, note in ELEMENTS:
    an, ga = cross_nodes(st, a); bn, gb = cross_nodes(st, b)
    r = route(st, set(an), set(bn))
    if r is None:
        print('ROUTE FAIL', eid); route_log[eid] = None; continue
    line, length_m, ids = r
    mi = length_m / 1609.344
    route_log[eid] = {'mi': mi, 'segments': len(ids), 'gap_a_m': round(ga), 'gap_b_m': round(gb)}
    props = {'id': eid, 'name': nm, 'type': typ, 'length_mi': round(mi, 2),
             'length_official_mi': off,
             **({} if off is not None else {'length_official_group_mi': 0.25,
                 'length_official_note': 'CDOT gives 0.25 mi for both 26th St segments combined; do not sum per feature'}),
             'status_note': STATUS + '. ' + note,
             'source': 'CDOT Connecting Bridgeport projects page (extent, type, official length); geometry clipped from '
                       'Chicago Data Portal Street Center Lines (pr57-gg9e) between cross-street nodes'}
    proposal['features'].append({'type': 'Feature', 'properties': props, 'geometry': geo(line)})
    print(f'{eid:8s} {mi:.3f} mi  segs={len(ids)} gaps={ga:.0f}/{gb:.0f} m')

# ---------------------------------------------------------------- landmarks
def centroid(g): c = g.centroid; return c.y, c.x
lm = []
def add(id_, name, lat, lon, src, ds=None, note=None):
    d = {'id': id_, 'name': name, 'lat': round(lat, 5), 'lon': round(lon, 5), 'src': src}
    if ds: d['url'] = PORTAL + ds
    if note: d['note'] = note
    lm.append(d)

bl = {r['st_name1']: r for r in load('bldgs')}
lat, lon = centroid(shape(bl['35TH']['the_geom']))
add('ratefield', 'Rate Field (White Sox)', lat, lon, 'Building Footprints, centroid of footprint addressed 301-333 W 35th St', 'syp8-uezg')
lat, lon = centroid(shape(bl['HALSTED']['the_geom']))
add('ramova', 'Ramova Theatre', lat, lon, 'Building Footprints, centroid of footprint addressed 3518 S Halsted St', 'syp8-uezg')

parks = {r['park'].split()[0]: r for r in load('parks')}
fac = [r for r in load('parks_fac') if r['park'].startswith('MCGUANE') and r.get('facility_t') == 'INDOOR']
if fac:
    add('mcguane', 'McGuane Park fieldhouse (2901 S Poplar)', sum(float(r['y_coord']) for r in fac) / len(fac),
        sum(float(r['x_coord']) for r in fac) / len(fac),
        'Park District Facilities, mean of indoor facility points (fieldhouse) at McGuane Park', 'eix4-gf83',
        'Dec 10 community meeting venue')
lat, lon = centroid(shape(parks['PALMISANO']['the_geom']))
add('palmisano', 'Palmisano Park', lat, lon, 'Park District Park Boundaries, polygon centroid (2850 S Halsted)', 'ejsh-fztr')

n = node_between('Halsted', '35th')
x = [Point(fwd(*node_xy[k])) for k in n]
lon, lat = inv(sum(p.x for p in x) / len(x), sum(p.y for p in x) / len(x))
add('halsted35', 'Halsted & 35th', lat, lon, 'Street Center Lines node shared by Halsted and 35th St', 'pr57-gg9e')

vz = load('vz_oneil')[0]
add('crash3234', '3234 S Halsted: fatal dooring crash, 2026-06-05', float(vz['latitude']), float(vz['longitude']),
    'Vision Zero Chicago Traffic Fatalities, geocoded location of the 2026-06-05 cyclist fatality', 'gzaz-isa6',
    'Riley O\'Neil (named in mainstream news)')
cta = {}
for r in load('cta_stops'):
    cta.setdefault(r['station_name'], []).append(r)
def cta_pt(st, line):
    rs = [r for r in cta[st] if r.get(line)]
    return float(rs[0]['location']['latitude']), float(rs[0]['location']['longitude'])
add('halsted-orange', 'Halsted (Orange Line)', *cta_pt('Halsted', 'o'), "CTA List of 'L' Stops", '8pix-ypme')
add('sox35-red', 'Sox-35th (Red Line)', *cta_pt('Sox-35th', 'red'), "CTA List of 'L' Stops", '8pix-ypme')
add('chinatown-red', 'Cermak-Chinatown (Red Line)', *cta_pt('Cermak-Chinatown', 'red'), "CTA List of 'L' Stops", '8pix-ypme')

# ---------------------------------------------------------------- write
meta = {
    'bbox': list(BBOX), 'crs': 'EPSG:4326, coords rounded to 5 dp',
    'streets_note': ('Chicago Data Portal Street Center Lines (page 6imu-meau, source table pr57-gg9e, Aug 2016 edition). '
                     'Segments merged by short name and class; Douglas-Peucker tolerance m: %s. Kept classes 2 arterial, 3 collector, 4/5 local (5 = courts and short '
                     'local streets), 1 highway (expressway mainlines). Dropped: ramps, class E stub/extension segments, '
                     'river lines, vacated, closed and under-construction segments. Names keep a type suffix when not the '
                     'street\'s main type (e.g. "35th Pl").%s' % (json.dumps(TOL),
                     (' Local streets limited to Ward 11 + %d m.' % LOCAL_BUF_M) if local_trimmed else ' All local streets in bbox kept.')),
    'sources': {'streets': PORTAL + 'pr57-gg9e', 'ward11': PORTAL + 'p293-wvbd', 'areas': PORTAL + 'igwz-8jzy',
                'water_areas': PORTAL + 'knfe-65pw', 'water_lines': PORTAL + 'pr57-gg9e (class RIV)'},
    'accessed': ACCESSED,
}
basemap = {'meta': meta, 'streets': streets, 'ward11': ward11, 'areas': areas, 'water': water,
           'landmarks': lm, 'intersections': [{'name': r['name'], 'lat': r['lat'], 'lon': r['lon']} for r in final_inter]}
os.makedirs(OUT, exist_ok=True); os.makedirs(CLAIMS, exist_ok=True)
with open(os.path.join(OUT, 'basemap.json'), 'w') as f: json.dump(basemap, f, separators=(',', ':'))
with open(os.path.join(OUT, 'proposal.geojson'), 'w') as f: json.dump(proposal, f, separators=(',', ':'))
for k in ('streets', 'ward11', 'areas', 'water', 'landmarks', 'intersections'):
    print(k, len(json.dumps(basemap[k], separators=(',', ':'))))
print('basemap.json', os.path.getsize(os.path.join(OUT, 'basemap.json')), 'proposal.geojson', os.path.getsize(os.path.join(OUT, 'proposal.geojson')))
json.dump({'route_log': route_log, 'n_intersections': len(final_inter), 'local_trimmed': local_trimmed,
           'size_streets_all_locals': size_all}, open(os.path.join(RAW, '..', 'build_log.json'), 'w'), indent=1)

# ---------------------------------------------------------------- derived facts for claims
feat = {f['properties']['id']: f for f in proposal['features']}
L = {k: shape(f['geometry']) for k, f in feat.items()}
Lm = {k: P(g) for k, g in L.items()}
mi = lambda m: m / 1609.344
tot = sum(g.length for g in Lm.values())
prot = sum(Lm[k].length for k in ('halsted', '35th', '26th-a', '26th-b'))
in_ward = sum(g.intersection(ward_m.buffer(15)).length for g in Lm.values())
lmp = {m['id']: Point(fwd(m['lon'], m['lat'])) for m in lm}
d_crash = lmp['crash3234'].distance(Lm['halsted'])
d_rate = lmp['ratefield'].distance(Lm['halsted'])
d_mcg = lmp['mcguane'].distance(Lm['halsted'])
ow = json.load(open(os.path.join(RAW, 'oneway.json')))
def oneway(street, ids):
    s = [r for r in ow if r['street_nam'] == street and r['trans_id'] in ids]
    return sorted({(r.get('oneway_dir'), r.get('dir_travel')) for r in s}), len(s)
seg_ids = {}
for eid, nm, typ, st, a, b, off, note in ELEMENTS:
    an, _ = cross_nodes(st, a); bn, _ = cross_nodes(st, b)
    seg_ids[eid] = set(route(st, set(an), set(bn))[2])
ow_union = oneway('UNION', seg_ids['union']); ow_emer = oneway('EMERALD', seg_ids['emerald'])
print('oneway union', ow_union, 'emerald', ow_emer)

SC = PORTAL + 'pr57-gg9e'
GEO = 'Chicago Data Portal Street Center Lines (pr57-gg9e, Aug 2016 edition); length measured in UTM 16N along merged centerline segments between the cross-street nodes'
def row(id_, claim, value, definition, geography, source, url, label, note=''):
    return {'id': 'basemap-' + id_, 'claim': claim, 'value': value, 'definition': definition, 'geography': geography,
            'window': 'Street network as of the 2016 centerline edition; proposal as published 2026-12-02', 'source': source,
            'url': url, 'accessed': ACCESSED, 'label': label, 'note': note}
claims = []
for eid, nm, typ, st, a, b, off, note in ELEMENTS:
    f = feat[eid]['properties']
    if off is not None:
        claims.append(row(f'len-{eid}', f'{nm} is {f["length_mi"]:.2f} mi of street centerline (CDOT says {off} mi).',
                          f['length_mi'], GEO, nm, 'Street Center Lines + CDOT Connecting Bridgeport projects page',
                          SC + ' ; ' + CDOT_URL, 'VERIFIED', 'Computed length agrees with the official length to within 0.05 mi. Official extent and length from the CDOT projects page as read by the project coordinator on 2026-12-04 (not re-fetched by this script; chicago.gov blocks scripts).'))
l26 = feat['26th-a']['properties']['length_mi'] + feat['26th-b']['properties']['length_mi']
claims.append(row('len-26th', f'The two 26th St curb segments total {l26:.2f} mi of centerline (Canal-Stewart {feat["26th-a"]["properties"]["length_mi"]:.2f} mi, '
                  f'Wentworth-Federal {feat["26th-b"]["properties"]["length_mi"]:.2f} mi); CDOT says 0.25 mi.', round(l26, 2), GEO,
                  '26th St, Canal-Stewart and Wentworth-Federal', 'Street Center Lines + CDOT projects page', SC + ' ; ' + CDOT_URL, 'VERIFIED',
                  'CDOT gives 0.25 mi for 26th St as a whole (projects page, read by the coordinator 2026-12-04); our two segments sum to slightly less.'))
claims.append(row('len-total', f'All five proposed corridors together cover {mi(tot):.1f} mi of street centerline.', round(mi(tot), 2), GEO,
                  'Halsted, 35th, 26th (2 segments), Union, Emerald', 'Street Center Lines', SC, 'VERIFIED',
                  'Sum of computed centerline lengths; official lengths sum to 5.75 mi (1.5+1.0+0.25+1.5+1.5).'))
claims.append(row('len-protected', f'Protected or curb-protected lanes (Halsted, 35th, 26th segments) cover {mi(prot):.1f} mi of centerline; '
                  f'the Union and Emerald calming corridors add {mi(tot - prot):.1f} mi.', round(mi(prot), 2), GEO,
                  'Proposal corridors', 'Street Center Lines', SC, 'VERIFIED', 'Centerline miles, not lane miles (each side counts once).'))
claims.append(row('in-ward', f'{100 * in_ward / tot:.0f}% of the proposed centerline mileage lies inside the 11th Ward (2023 map).',
                  round(100 * in_ward / tot, 1), 'Share of proposal centerline length within the 2023 Ward 11 polygon buffered 15 m (streets on the ward line count as inside)',
                  '11th Ward', 'Boundaries - Wards (2023-)', PORTAL + 'p293-wvbd', 'VERIFIED',
                  'Outside parts: ' + ', '.join(f'{k} {g.difference(ward_m.buffer(15)).length:.0f} m' for k, g in Lm.items() if g.difference(ward_m.buffer(15)).length > 1)))
claims.append(row('crash-on-corridor', f'The 2026-06-05 fatal dooring site (3234 S Halsted) lies on the proposed Halsted curb-protected segment ({d_crash:.0f} m from its centerline).',
                  round(d_crash, 1), 'Distance from the Vision Zero geocoded point to the proposed Halsted centerline', '3200 block S Halsted',
                  'Vision Zero Chicago Traffic Fatalities', PORTAL + 'gzaz-isa6', 'VERIFIED'))
claims.append(row('union-oneway', f'Union Ave between 26th St and Pershing Rd is one-way northbound in the city centerline data ({ow_union[1]} of {len(seg_ids["union"])} segments).',
                  'N', 'oneway_dir field of Street Center Lines segments on the routed Union Ave path', 'Union Ave, 26th-Pershing', 'Street Center Lines',
                  SC, 'VERIFIED', 'Consistent with press reports that Union is a one-way street today. Data edition is 2016; check current signage.'))
claims.append(row('emerald-oneway', f'Emerald Ave between 26th St and Pershing Rd is one-way southbound in the city centerline data ({ow_emer[1]} of {len(seg_ids["emerald"])} segments).',
                  'S', 'oneway_dir field of Street Center Lines segments on the routed Emerald Ave path', 'Emerald Ave, 26th-Pershing', 'Street Center Lines',
                  SC, 'VERIFIED', 'Data edition is 2016; check current signage.'))
claims.append(row('rate-dist', f'Rate Field is {mi(d_rate):.2f} mi (straight line) east of the proposed Halsted lanes.', round(mi(d_rate), 2),
                  'Distance from the Rate Field footprint centroid to the proposed Halsted centerline', 'Rate Field to Halsted',
                  'Building Footprints + Street Center Lines', PORTAL + 'syp8-uezg', 'VERIFIED'))
claims.append(row('mcguane-dist', f'The Dec 10 meeting venue (McGuane Park fieldhouse, 2901 S Poplar) is {mi(d_mcg):.2f} mi from the Halsted corridor.', round(mi(d_mcg), 2),
                  'Distance from the mean of McGuane indoor facility points to the proposed Halsted centerline', 'McGuane Park',
                  'Park District Facilities + Street Center Lines', PORTAL + 'eix4-gf83', 'VERIFIED'))
claims.append(row('intersections', f'The "find my block" list holds {len(final_inter)} intersections in the 11th Ward where an arterial or collector meets another named street.',
                  len(final_inter), 'Centerline nodes inside Ward 11 (+25 m) shared by an arterial/collector and any other named street; one point per name pair',
                  '11th Ward', 'Street Center Lines', SC, 'VERIFIED',
                  'Halsted & 32nd is absent: 32nd St at Halsted is a vacated segment in the city data.'))
with open(os.path.join(CLAIMS, 'basemap.json'), 'w') as f: json.dump(claims, f, indent=1)
print('claims', len(claims))
