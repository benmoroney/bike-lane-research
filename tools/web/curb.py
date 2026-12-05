"""Curb parking estimate (block face by block face) and the Halsted / 35th business strip, for the web report.

Agent slug: curb. NOT CDOT data: CDOT has published no space counts. Every space count here is our estimate.
Inputs (Chicago Data Portal, cached in the scratchpad):
  pr57-gg9e  Street Center Lines (geometry, address ranges, cross streets, class)
  qs84-j7wh  CTA Bus Stops (portal layer, last updated 2022-06-16)
  u9xt-hiju  Parking Permit Zones (residential)
  i6k4-giaj / mcad-r2g5  Snow route / winter overnight parking restrictions
  uupf-x98q  Business Licenses - Current Active;  r5kz-chrr  Business Licenses (history, for the trend)
  v6vf-nfxy  311 Service Requests (Vehicle Parked in Bike Lane Complaint)
  report/web/data/basemap.json  water layer (35th St crosses Bubbly Creek)
Outputs:
  report/web/data/parking.json, report/web/data/businesses.json, report/web/claims/curb.json
Run: .venv/bin/python tools/web/curb.py
"""
import sys, os, json, re, math, time, datetime
from collections import defaultdict, Counter
from shapely.geometry import shape, LineString, Point
from shapely.ops import transform, linemerge, unary_union
from pyproj import Transformer

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools/chicago-data-mcp'))
import soda

RAW = '/tmp/claude-1000/s/539581188030/scratchpad/curb/raw'
os.makedirs(RAW, exist_ok=True)
OUT = os.path.join(ROOT, 'report/web/data')
CLAIMS = os.path.join(ROOT, 'report/web/claims')
ACCESSED = '2026-12-04'
P = 'https://data.cityofchicago.org/d/'
fwd = Transformer.from_crs(4326, 26916, always_xy=True).transform
inv = Transformer.from_crs(26916, 4326, always_xy=True).transform
M2FT = 3.28084


def q(ds, soql):
    for i in range(5):
        try:
            return soda.query(ds, soql)
        except Exception as e:
            print('retry', ds, e); time.sleep(5 * (i + 1))
    raise RuntimeError(ds)


def paged(ds, soql, page=5000):
    out, off = [], 0
    while True:
        r = q(ds, f"{soql}&$limit={page}&$offset={off}")
        out += r
        if len(r) < page: return out
        off += page


def cached(name, fn):
    f = os.path.join(RAW, name + '.json')
    if os.path.exists(f): return json.load(open(f))
    d = fn(); json.dump(d, open(f, 'w')); print('fetched', name, len(d)); return d


# ======================================================================= 1. PARKING
# Centerlines: everything in a box around the three corridors, so cross-street legs are present.
BOX = "within_box(the_geom,41.8470,-87.6680,41.8210,-87.6415)"
cl = cached('centerlines', lambda: paged('pr57-gg9e',
    "$select=trans_id,fnode_id,tnode_id,pre_dir,street_nam,street_typ,class,status,f_cross,t_cross,l_f_add,l_t_add,r_f_add,r_t_add,oneway_dir,length,the_geom"
    f"&$where={BOX}&$order=trans_id"))
bus = cached('bus_stops', lambda: q('qs84-j7wh', "$where=street in('HALSTED','35TH STREET') AND within_box(the_geom,41.86,-87.675,41.815,-87.64)&$limit=1000"))
permit_corr = cached('permit_corridors', lambda: q('u9xt-hiju', "$where=street_name in('HALSTED','35TH','EMERALD') AND status='ACTIVE'&$limit=5000"))
permit_w11 = cached('permit_ward11', lambda: q('u9xt-hiju', "$select=zone,street_direction,street_name,street_type,odd_even,address_range_low,address_range_high,buffer&$where=status='ACTIVE' AND (ward_low=11 OR ward_high=11)&$limit=5000"))
snow = cached('snow_route', lambda: q('i6k4-giaj', "$select=on_street,from_stree,to_street,restrict_t&$where=upper(on_street) like '%HALSTED%' OR upper(on_street) like '%35TH%' OR upper(on_street) like '%EMERALD%'"))
winter = cached('winter_overnight', lambda: q('mcad-r2g5', "$select=on_street,from_stree,to_street,restrict_t&$where=upper(on_street) like '%HALSTED%' OR upper(on_street) like '%35TH%' OR upper(on_street) like '%EMERALD%'"))
basemap = json.load(open(os.path.join(OUT, 'basemap.json')))

segs = {}
node_xy = {}
inc = defaultdict(list)   # node -> segment ids
for r in cl:
    if r.get('status') not in ('N',) or 'the_geom' not in r: continue
    g = shape(r['the_geom'])
    if g.geom_type == 'MultiLineString':
        g = linemerge(list(g.geoms))
        if g.geom_type != 'LineString': g = max(g.geoms, key=lambda x: x.length)
    gm = transform(fwd, g)
    s = dict(id=r['trans_id'], f=r['fnode_id'], t=r['tnode_id'], name=r.get('street_nam'), typ=r.get('street_typ'),
             cls=r.get('class'), lf=int(float(r.get('l_f_add') or 0)), lt=int(float(r.get('l_t_add') or 0)),
             rf=int(float(r.get('r_f_add') or 0)), rt=int(float(r.get('r_t_add') or 0)),
             len_ft=float(r.get('length') or gm.length * M2FT), gm=gm, fc=r.get('f_cross'), tc=r.get('t_cross'))
    segs[s['id']] = s
    node_xy.setdefault(s['f'], gm.coords[0]); node_xy.setdefault(s['t'], gm.coords[-1])
    inc[s['f']].append(s['id']); inc[s['t']].append(s['id'])

ARTERIAL_CLASSES = {'1', '2', '3'}


def chain(name, typ, lo, hi):
    """Ordered list of segments of the corridor with address range within [lo, hi]; returns (nodes, segs) in
    increasing-address order."""
    ss = [s for s in segs.values() if s['name'] == name and s['typ'] == typ
          and lo <= min(s['lf'] or 99999, s['rf'] or 99999) and max(s['lt'], s['rt']) <= hi and s['cls'] in ('2', '3', '4')]
    if name == '35TH': ss = [s for s in ss if s['cls'] == '3']    # drop one-way class-4 frontage pieces
    ss.sort(key=lambda s: min(s['lf'] or 99999, s['rf'] or 99999))
    nodes, out = [], []
    for s in ss:
        a, b = s['f'], s['t']
        if not nodes:
            # orient first segment by the next one
            nodes = [a, b]
        else:
            if nodes[-1] == a: nodes.append(b)
            elif nodes[-1] == b: nodes.append(a)
            elif len(nodes) == 2 and nodes[0] in (a, b):   # first segment was reversed
                nodes = nodes[::-1]; nodes.append(b if nodes[-1] == a else a)
            else:
                raise RuntimeError(f'chain break {name} at {s}')
        out.append(s)
    return nodes, out


def leg_sides(node, corridor_name, axis):
    """Which curb sides at this node are interrupted by a cross street. axis 'ns' -> returns subset of {'W','E'};
    'ew' -> subset of {'N','S'}. Also returns the highest class of the crossing legs."""
    x0, y0 = node_xy[node]
    sides, cls, names = set(), '9', set()
    for sid in inc[node]:
        s = segs[sid]
        if s['name'] == corridor_name: continue
        c = list(s['gm'].coords)
        p = c[1] if s['f'] == node else c[-2]
        # use a point ~15 m along the leg for direction
        line = s['gm'] if s['f'] == node else LineString(c[::-1])
        p = line.interpolate(min(15, line.length))
        dx, dy = p.x - x0, p.y - y0
        if axis == 'ns':
            if dx < -3: sides.add('W')
            if dx > 3: sides.add('E')
        else:
            if dy > 3: sides.add('N')
            if dy < -3: sides.add('S')
        cls = min(cls, s['cls']); names.add(s['name'] + (' PL' if s.get('typ') == 'PL' else ''))
    return sides, cls, names


# --------------------------------------------------------------- assumptions (all cited in parking.json)
A = dict(
    par_hi=20.0, par_lo=22.0,               # ft of curb per parallel car (task: 20-22 ft)
    clr_hi=20.0, clr_lo=30.0,               # legal clearance per face end: 20 ft from crosswalk (9-64-100(f));
                                            # 30 ft on signal/stop approach (9-64-100(g)) used as the low case
    xwalk=10.0,                             # crosswalk width, ft (assumed)
    half_local=15.0, half_art=25.0,         # intersection-center to curb-line setback: half the cross street width (assumed)
    hydrant=30.0,                           # 15 ft each side of a hydrant (9-64-100(a)); low case: 1 hydrant per face
    bus_hi=70.0,                            # bus stop zone, high-spaces case: WMATA far-side minimum 70 ft
    bus_lo={'NS': 90.0, 'NT': 90.0, 'FS': 100.0, 'FT': 100.0, 'MB': 110.0, 'MT': 110.0},  # NACTO 90 near / 100 far; WMATA mid-block min 110
    ang60=10.4, ang45=12.7,                 # ft of curb per angled stall, 9-ft stall: 9/sin(60)=10.4, 9/sin(45)=12.7
    ang_end=10.0,                           # ft lost at each run end to the angled-stall triangle (assumed)
)


def face_list(name, typ, lo, hi, axis, sides):
    nodes, ss = chain(name, typ, lo, hi)
    # cumulative distance (ft) at each node, along the chain
    cum = [0.0]
    for s in ss: cum.append(cum[-1] + s['len_ft'])
    line = linemerge(unary_union([s['gm'] for s in ss]))
    info = [leg_sides(n, name, axis) for n in nodes]
    faces = []
    for side in sides:
        breaks = [i for i, (sd, c, nm) in enumerate(info) if side in sd or i in (0, len(nodes) - 1)]
        for a, b in zip(breaks, breaks[1:]):
            ca, cb = info[a], info[b]
            def cname(i):
                nm = sorted(n for n in info[i][2] if n)
                return nm
            faces.append(dict(street=name, side=side, ia=a, ib=b, d0=cum[a], d1=cum[b],
                              length_ft=cum[b] - cum[a], ends=[info[a][1], info[b][1]],
                              from_x=cname(a), to_x=cname(b), na=nodes[a], nb=nodes[b]))
    return nodes, ss, line, cum, faces


def pretty(names, corridor):
    if not names: return '?'
    def fmt(n):
        pl = n.endswith(' PL'); n = n[:-3] if pl else n
        m = re.match(r'^(\d+)(ST|ND|RD|TH)$', n)
        return (n.lower() if m else n.title()) + (' Pl' if pl else '')
    return '/'.join(fmt(n) for n in names[:2])


def setback(cls):
    return A['half_art'] if cls in ARTERIAL_CLASSES else A['half_local']


HALSTED = face_list('HALSTED', 'ST', 2600, 3899, 'ns', ['W', 'E'])
TH35 = face_list('35TH', 'ST', 800, 1599, 'ew', ['N', 'S'])
EMERALD = face_list('EMERALD', 'AVE', 2600, 3899, 'ns', ['W', 'E'])

# water crossing on 35th (Bubbly Creek bridge): no parking on the span
water = unary_union([transform(fwd, shape(f['geometry'])) for f in basemap['water']['features'] if f['properties'].get('kind') == 'area'])
def water_span(line, d0_ft, d1_ft):
    from shapely.ops import substring
    sub = substring(line, d0_ft / M2FT, d1_ft / M2FT)
    return sub.intersection(water.buffer(6)).length * M2FT   # +6 m each bank for abutments (assumed)

# bus stops: project to corridor line
DIRSIDE = {'HALSTED': {'NB': 'E', 'SB': 'W'}, '35TH': {'EB': 'S', 'WB': 'N'}}
def place_bus(corr, street_label):
    nodes, ss, line, cum, faces = corr
    # line direction must follow increasing addresses: check start point
    start = Point(node_xy[nodes[0]])
    if Point(line.coords[0]).distance(start) > Point(line.coords[-1]).distance(start):
        line = LineString(list(line.coords)[::-1])
    out = []
    for b in bus:
        if b['street'] != street_label: continue
        p = transform(fwd, shape(b['the_geom']))
        if line.distance(p) > 30: continue
        d = line.project(p) * M2FT
        # projected distance in ft uses geometry; rescale to attribute length
        d = d * cum[-1] / (line.length * M2FT)
        endpad = 5
        if line.project(p) <= 0.5 or line.project(p) >= line.length - 0.5:
            # beyond the ends of the corridor
            continue
        side = DIRSIDE['HALSTED' if street_label == 'HALSTED' else '35TH'][b['dir']]
        out.append(dict(side=side, d=d, pos=b['pos'], cross=b['cross_st'], dir=b['dir'], routes=b['routesstpg'],
                        lat=b['the_geom']['coordinates'][1], lon=b['the_geom']['coordinates'][0]))
    return out, line

bus_h, line_h = place_bus(HALSTED, 'HALSTED')
bus_35, line_35 = place_bus(TH35, '35TH STREET')


def estimate(corr, buses, label, line_dir=None):
    nodes, ss, line, cum, faces = corr
    rows = []
    for f in faces:
        L = f['length_ft']
        sb = [setback(f['ends'][0]), setback(f['ends'][1])]
        geo = sum(sb) + 2 * A['xwalk']
        fb = [b for b in buses if b['side'] == f['side'] and f['d0'] <= b['d'] <= f['d1']]
        bus_hi = bus_lo = 0.0
        for b in fb:
            at_end = min(b['d'] - f['d0'], f['d1'] - b['d']) < 130   # within ~40 m of a corner -> corner stop
            zl_hi, zl_lo = A['bus_hi'], A['bus_lo'].get(b['pos'], 100.0)
            bus_hi += max(0, zl_hi - (A['clr_hi'] if at_end else 0))
            bus_lo += max(0, zl_lo - (A['clr_lo'] if at_end else 0))
        wspan = water_span(line_dir or line, f['d0'], f['d1']) if f['street'] == '35TH' else 0.0
        u_hi = max(0.0, L - geo - 2 * A['clr_hi'] - bus_hi - wspan)
        u_lo = max(0.0, L - geo - 2 * A['clr_lo'] - bus_lo - wspan - A['hydrant'])
        r = dict(street={'HALSTED': 'Halsted', '35TH': '35th', 'EMERALD': 'Emerald'}[f['street']],
                 side=f['side'], **{'from': pretty(f['from_x'], f['street'])}, _drop=pretty(f['from_x'], f['street']), to=pretty(f['to_x'], f['street']),
                 length_ft=round(L), usable_ft_low=round(u_lo), usable_ft_high=round(u_hi),
                 est_spaces_low=int(u_lo // A['par_lo']), est_spaces_high=int(u_hi // A['par_hi']),
                 meters=None, loading_zones=None, bus_stops=len(fb), water_ft=round(wspan) if wspan else 0,
                 a=[round(c, 5) for c in inv(*node_xy[f['na']])], b=[round(c, 5) for c in inv(*node_xy[f['nb']])])
        if f['street'] == 'EMERALD':
            # one side converted to back-in angle; same usable curb as today; gain computed within each assumption set
            for ang in (45, 60):
                per = A['ang45'] if ang == 45 else A['ang60']
                a_lo = int(max(0, u_lo - 2 * A['ang_end']) // per)
                a_hi = int(max(0, u_hi - 2 * A['ang_end']) // per)
                r[f'ang{ang}'] = [a_lo, a_hi]
                r[f'gain{ang}'] = [a_lo - r['est_spaces_low'], a_hi - r['est_spaces_high']]
        r.pop('_drop')
        rows.append(r)
    return rows


blocks_h = estimate(HALSTED, bus_h, 'Halsted')
blocks_35 = estimate(TH35, bus_35, '35th', line_35)
blocks_em = estimate(EMERALD, [], 'Emerald')


def side_tot(rows, side, k):
    return sum(r[k] for r in rows if r['side'] == side)

tot = {}
for nm, rows, sides in (('halsted', blocks_h, 'WE'), ('th35', blocks_35, 'NS'), ('emerald', blocks_em, 'WE')):
    for s in sides:
        tot[f'{nm}_{s}'] = [side_tot(rows, s, 'est_spaces_low'), side_tot(rows, s, 'est_spaces_high')]
        tot[f'{nm}_{s}_len_ft'] = round(side_tot(rows, s, 'length_ft'))
for s in 'WE':
    for ang in (45, 60):
        tot[f'emerald_gain{ang}_{s}'] = [sum(r[f'gain{ang}'][0] for r in blocks_em if r['side'] == s),
                                         sum(r[f'gain{ang}'][1] for r in blocks_em if r['side'] == s)]

def span(*keys):
    v = [x for k in keys for x in tot[k]]; return [min(v), max(v)]

totals = dict(
    halsted_one_side=span('halsted_W', 'halsted_E'),
    halsted_by_side={'W': tot['halsted_W'], 'E': tot['halsted_E']},
    th35_one_side=span('th35_N', 'th35_S'),
    th35_by_side={'N': tot['th35_N'], 'S': tot['th35_S']},
    emerald_gain=span('emerald_gain45_W', 'emerald_gain45_E', 'emerald_gain60_W', 'emerald_gain60_E'),
    emerald_gain_45deg=span('emerald_gain45_W', 'emerald_gain45_E'),
    emerald_gain_60deg=span('emerald_gain60_W', 'emerald_gain60_E'),
    emerald_gain_by_side={s: {'45': sorted(tot[f'emerald_gain45_{s}']), '60': sorted(tot[f'emerald_gain60_{s}'])} for s in 'WE'},
    emerald_today_by_side={'W': tot['emerald_W'], 'E': tot['emerald_E']},
    lengths_ft={k: v for k, v in tot.items() if k.endswith('_len_ft')},
)
H, T, E = totals['halsted_one_side'], totals['th35_one_side'], totals['emerald_gain']
# Net within each assumption set (i=0 conservative, i=1 generous); range taken over sets x side choices (x Emerald side)
def net_range(ang, with_h, with_t):
    vals = []
    for i in (0, 1):
        for hs_ in 'WE':
            for ts_ in 'NS':
                for es_ in 'WE':
                    g = tot[f'emerald_gain{ang}_{es_}'][i] if ang else 0
                    vals.append(g - (tot[f'halsted_{hs_}'][i] if with_h else 0) - (tot[f'th35_{ts_}'][i] if with_t else 0))
    return [min(vals), max(vals)]
net = []
for ang in (45, 60):
    net.append(dict(id=f'halsted_vs_emerald_{ang}', angle=ang,
                    label=f'Halsted one side removed, Emerald one side converted to {ang}-deg back-in angle (CDOT\'s stated offset)',
                    removed=H, added=totals[f'emerald_gain_{ang}deg'], net=net_range(ang, True, False)))
for ang in (45, 60):
    net.append(dict(id=f'full_plan_{ang}', angle=ang,
                    label=f'Halsted one side + 35th one side removed, Emerald {ang}-deg back-in angle added',
                    removed=[H[0] + T[0], H[1] + T[1]], added=totals[f'emerald_gain_{ang}deg'], net=net_range(ang, True, True)))
net.append(dict(id='th35_only', angle=None, label='35th one side removed (no offset on 35th has been published)',
                removed=T, added=[0, 0], net=net_range(None, False, True)))
NETD = {n['id']: n for n in net}

# permit zones near the corridors (ward 11 rows)
pz_near = sorted({(r['zone'], r['street_direction'] + ' ' + r['street_name'] + ' ' + r['street_type'],
                   f"{r['address_range_low']}-{r['address_range_high']}") for r in permit_w11
                  if r.get('buffer') == 'N' and (
                      (r['street_direction'] == 'W' and 600 <= float(r['address_range_low']) <= 1600
                       and re.match(r'^(2[6-9]|3[0-8])(TH|ST|ND|RD)$', r['street_name'])) or
                      (r['street_direction'] == 'S' and 2600 <= float(r['address_range_low']) <= 3899))})
_g = defaultdict(list)
for z, st, rg in pz_near:
    lo, hi = (int(float(x)) for x in rg.split('-')); _g[(z, st)] += [lo, hi]
pz_near = sorted((z, st, f"{min(v)}-{max(v)}") for (z, st), v in _g.items())
pz_on_corr = [r for r in permit_corr if r['street_direction'] in ('S', 'W') and (
    (r['street_name'] in ('HALSTED', 'EMERALD') and r['street_direction'] == 'S' and float(r['address_range_high']) >= 2600 and float(r['address_range_low']) <= 3899) or
    (r['street_name'] == '35TH' and float(r['address_range_high']) >= 800 and float(r['address_range_low']) <= 1599))]

parking = dict(
    label='PARTIAL: our estimate from street geometry and code clearances. CDOT has published no space counts.',
    method=('Block faces built per side from Chicago street centerlines (pr57-gg9e): a face runs between cross-street legs '
            'that meet that side of the street (offset T-intersections break only their own side). Face length = centerline '
            'length between intersection centers. Usable curb = length minus, at each end, the cross-street half-width, a '
            '10-ft crosswalk and the legal clearance (20 ft high case, 30 ft low case); minus CTA bus stop zones on that side; '
            'minus the Bubbly Creek bridge span on 35th; low case also minus one 30-ft hydrant zone per face. Spaces = usable '
            '/ 20 ft (high) or / 22 ft (low) per parallel car. Emerald: one side converted to back-in angle at 60 deg (10.4 ft '
            'of curb per 9-ft stall, high) or 45 deg (12.7 ft, low), minus 10 ft at each run end; gain = angled minus parallel '
            'on that side.'),
    assumptions=[
        'Both sides of Halsted (26th-Pershing), 35th (Halsted-Ashland) and Emerald (26th-Pershing) allow parallel parking today, except at bus stops. Not field-checked.',
        'Driveways, alley aprons, existing no-parking/tow zones (e.g. police or fire station frontage), loading zones and hydrant locations are NOT in any portal dataset; they are not deducted (high case) or only one hydrant per face is deducted (low case). Both cases are therefore ceilings: real legal spaces are likely fewer.',
        'Chicago Municipal Code 9-64-100: no parking within 15 ft of a hydrant (a), within 20 ft of a crosswalk where signed (f), within 30 ft of a signal or stop sign on the approach (g).',
        'Cross-street half-width: 15 ft (local) / 25 ft (arterial or collector); crosswalk 10 ft. Assumed, not measured.',
        'Parallel space: 20-22 ft of curb per car (brief; unmarked curb).',
        'Back-in angle stall: 9 ft wide; curb length per stall = 9 / sin(angle): 10.4 ft at 60 deg, 12.7 ft at 45 deg (standard stall-layout geometry; Bloomfield CT and Salt Lake City tables; SLC permits on-street angle parking only at 45 deg). The 9-10 ft per stall in the brief would require angles of about 65-90 deg and would overstate the Emerald gain.',
        'Emerald roadway width was not measured; whether 60 deg stalls fit beside one travel lane is unverified.',
        'Bus stop zones: 70 ft (high case; WMATA far-side minimum) or 90 ft near-side / 100 ft far-side / 110 ft mid-block (low case; NACTO, WMATA). A corner stop absorbs that corner\'s clearance. CTA stop layer last updated 2022-06-16.',
        'Which side of Halsted, 35th and Emerald is affected is not decided (CDOT); totals are given per side and as a range across sides.',
        'Code subsections (9-64-100) and the NACTO, WMATA, Bloomfield and Salt Lake City figures were read from search-result summaries, not the full documents; verify before quoting them as standards.',
        'Protected-lane design may also remove some spaces on the remaining side (corner clearances, loading, bus boarding islands); not estimated.',
    ],
    sources=[
        dict(name='Street Center Lines', url=P + 'pr57-gg9e'), dict(name='CTA Bus Stops (2022)', url=P + 'qs84-j7wh'),
        dict(name='Parking Permit Zones', url=P + 'u9xt-hiju'), dict(name='Snow Route Parking Restrictions', url=P + 'i6k4-giaj'),
        dict(name='Winter Overnight Parking Restrictions', url=P + 'mcad-r2g5'),
        dict(name='Chicago Municipal Code 9-64-100', url='https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2645970'),
        dict(name='NACTO Transit Street Design Guide: stop length', url='https://nacto.org/publication/transit-street-design-guide/stations-stops/stop-design-factors/platform-length-pull-out-stops/'),
        dict(name='WMATA bus stop guidance (2020)', url='https://www.wmata.com/about/board/meetings/upload/031120_3ABusStops.pdf'),
        dict(name='Angle stall geometry (Bloomfield CT table)', url='https://bloomfieldct.gov/DocumentCenter/View/2226'),
        dict(name='Salt Lake City on-street angle parking policy', url='https://www.slc.gov/transportation/wp-content/uploads/sites/11/2022/10/F1.b2.pdf'),
        dict(name='Univ. of Idaho stall layout', url='https://www.webpages.uidaho.edu/niatt_labmanual/chapters/parkinglotdesign/theoryandconcepts/ParkingStallLayoutConsiderations.htm'),
    ],
    keys=dict(street='corridor', side='curb side (W/E on Halsted & Emerald, N/S on 35th)', **{'from': 'from cross street'},
              to='to cross street', length_ft='face length, intersection center to center',
              usable_ft_low='usable curb, low case', usable_ft_high='usable curb, high case',
              est_spaces_low='parallel spaces, low case', est_spaces_high='parallel spaces, high case (ceiling)',
              meters='null = no portal dataset (unknown, not zero)', loading_zones='null = no portal dataset (unknown, not zero)',
              bus_stops='CTA stops on this face (2022 layer)', water_ft='bridge span deducted',
              a='[lon,lat] face start', b='[lon,lat] face end',
              ang45='Emerald: [low, high] back-in stalls if this side converted at 45 deg', ang60='same at 60 deg',
              gain45='Emerald: [low, high] net gain vs today on this side, 45 deg', gain60='same at 60 deg',
              ranges='[low, high] pairs are the conservative and generous assumption sets; net scenarios are computed within a set, then the range is taken across sets and side choices'),
    blocks=blocks_h + blocks_35 + blocks_em,
    totals=totals,
    net_scenarios=net,
    bus_stops=[dict(street='Halsted' if b in bus_h else '35th', side=b['side'], cross=b['cross'], dir=b['dir'], pos=b['pos'],
                    lat=round(b['lat'], 5), lon=round(b['lon'], 5)) for b in bus_h + bus_35],
    curb_rules=dict(
        permit_zones_on_corridors=len(pz_on_corr),
        permit_zones_nearby_note='Ward 11 residential permit blocks with addresses 2600-3899 S or on 26th-38th streets, 600-1600 W (u9xt-hiju, buffer rows excluded)',
        permit_zones_nearby=[dict(zone=z, street=s, range=rg) for z, s, rg in pz_near],
        snow_route=[f"{r['on_street']} {r['from_stree']} to {r['to_street']}: {r['restrict_t']}" for r in snow],
        winter_overnight=[f"{r['on_street']} {r['from_stree']} to {r['to_street']}" for r in winter],
        meters='No parking-meter inventory on the Chicago Data Portal (catalog searched 2026-12-04). Unknown whether Halsted 26th-Pershing or 35th is metered.',
        loading_zones='No loading-zone inventory on the Chicago Data Portal. Unknown.',
    ),
)

# ======================================================================= 2. BUSINESSES
def corridor_of(addr):
    a = (addr or '').upper().strip()
    m = re.match(r'^(\d+)(?:\s*-\s*\d+)?\s+([NSEW])\s+(HALSTED|35TH)\s+ST\b', a)   # '3506-3520 S HALSTED ST' -> 3506
    if not m: return None, None
    n = int(m.group(1))
    if m.group(3) == 'HALSTED' and m.group(2) == 'S' and 2600 <= n <= 3899: return 'Halsted', n
    if m.group(3) == '35TH' and m.group(2) == 'W' and 800 <= n <= 1599: return '35th', n
    return None, None

LIQ = ('Tavern', 'Consumption on Premises', 'Package Goods', 'Outdoor Patio', 'Late Hour', 'Caterer\'s Liquor')
def categorize(lics):
    descs = [l.get('license_description') or '' for l in lics]
    acts = ' | '.join(l.get('business_activity') or '' for l in lics)
    liquor = any(d.startswith(LIQ) for d in descs)
    if any(d == 'Retail Food Establishment' or d.startswith('Food - Shared') for d in descs):
        return 'food', liquor
    if any(d == 'Tavern' for d in descs) or (liquor and not acts.replace('Consumption of Liquor on Premises', '').strip(' |')):
        return 'bar', liquor
    if any(d in ('Motor Vehicle Services License', 'Filling Station') for d in descs) or 'Motorized Vehicles' in acts:
        return 'auto', liquor
    if any(d in ('Wholesale Food Establishment', 'Manufacturing Establishments') for d in descs) or 'Wholesale' in acts:
        return 'industrial', liquor
    first = acts.strip(' |').split('|')[0].strip() if acts.strip(' |') else ''
    if re.search(r'Retail Sales|Sale of Furniture|Sale of Used|Rental of General', first):
        return 'retail', liquor
    if first or any(d in ("Children's Services Facility License", 'Regulated Business License', 'Public Place of Amusement') for d in descs):
        return 'services', liquor
    return 'unspecified', liquor

active = cached('licenses_active', lambda: paged('uupf-x98q',
    "$select=account_number,site_number,address,license_description,business_activity,license_start_date,expiration_date,license_status,latitude,longitude"
    "&$where=upper(address) like '% S HALSTED ST%' OR upper(address) like '% W 35TH ST%'", 2000))
biz = defaultdict(list)
for r in active:
    c, n = corridor_of(r['address'])
    if c: biz[(r['account_number'], r['site_number'])].append(dict(r, corridor=c, num=n))

addr_count = Counter()
for k, ls in biz.items(): addr_count[(ls[0]['corridor'], ls[0]['num'])] += 1

# side from address parity, confirmed against geometry below
def side_of(corr, n):
    if corr == 'Halsted': return 'W' if n % 2 == 0 else 'E'
    return 'N' if n % 2 == 0 else 'S'

points, cat_counts, liquor_n, home_based = [], Counter(), Counter(), 0
side_counts = Counter(); cat_side = defaultdict(Counter)
cat_by_corr = defaultdict(Counter)
parity_check = defaultdict(list)
for k, ls in biz.items():
    cat, liq = categorize(ls)
    l0 = ls[0]
    corr, n = l0['corridor'], l0['num']
    side = side_of(corr, n)
    cat_counts[cat] += 1; cat_by_corr[corr][cat] += 1
    if liq: liquor_n[corr] += 1
    hb = any('Home Based' in (l.get('business_activity') or '') for l in ls)
    if hb:
        home_based += 1; continue          # home-based licences: counted in totals, kept off the map and side counts
    side_counts[(corr, side)] += 1; cat_side[(corr, side)][cat] += 1
    lat, lon = l0.get('latitude'), l0.get('longitude')
    if lat and lon:
        lat, lon = float(lat), float(lon)
        parity_check[(corr, n % 2)].append(lon if corr == 'Halsted' else lat)
        points.append(dict(lat=round(lat, 5), lon=round(lon, 5), c=corr, s=side, cat=cat, liq=int(liq),
                           blk=(n // 100) * 100, mt=int(addr_count[(corr, n)] >= 4)))
# confirm parity -> side using coordinates
pc = {k: sum(v) / len(v) for k, v in parity_check.items() if v}
halsted_even_is_west = pc.get(('Halsted', 0), 0) < pc.get(('Halsted', 1), 0)
th35_even_is_north = pc.get(('35th', 0), 0) > pc.get(('35th', 1), 0)
assert halsted_even_is_west and th35_even_is_north, pc


# license counts by description (licenses, not businesses)
lic_desc = defaultdict(Counter)
for k, ls in biz.items():
    for l in ls: lic_desc[l['corridor']][l['license_description']] += 1

# ---- trend 2016-2026 from the full license history (r5kz-chrr)
def hist_fetch():
    pats = [f"upper(address) like '{h}__ S HALSTED ST%'" for h in range(26, 39)]
    pats += [f"upper(address) like '{h}__ W 35TH ST%'" for h in range(8, 16)]
    pats += ["upper(address) like '%-% S HALSTED ST%'", "upper(address) like '%-% W 35TH ST%'"]   # range addresses
    out = []
    for p in pats:
        out += paged('r5kz-chrr', "$select=account_number,site_number,address,license_description,license_start_date,expiration_date,"
                     "license_status,license_status_change_date,application_type&$where=" + p, 5000)
    return out
hist = cached('licenses_history', hist_fetch)
iv = defaultdict(list)
for r in hist:
    c, n = corridor_of(r.get('address'))
    if not c or not r.get('license_start_date') or not r.get('expiration_date'): continue
    s = r['license_start_date'][:10]; e = r['expiration_date'][:10]
    if r.get('license_status') in ('AAC', 'REV') and r.get('license_status_change_date'):
        e = min(e, r['license_status_change_date'][:10])
    iv[(r['account_number'], r['site_number'], c)].append((s, e))
trend = []
for y in range(2016, 2027):
    snap = f'{y}-07-01'
    cnt = Counter()
    for (a, si, c), ivs in iv.items():
        if any(s <= snap <= e for s, e in ivs): cnt[c] += 1
    trend.append(dict(year=y, snapshot=snap, halsted=cnt['Halsted'], th35=cnt['35th'], total=cnt['Halsted'] + cnt['35th']))

businesses = dict(
    label='VERIFIED counts of licensed business locations (portal data); category assignment is our classification.',
    definition=('Business location = unique (account_number, site_number) with at least one license in "Business Licenses - Current Active" '
                '(uupf-x98q, expiration date in the future, pulled 2026-12-04) at 2600-3899 S Halsted St or 800-1599 W 35th St. '
                'One primary category per location (precedence: food [any retail food license: restaurants, cafes, food shops] > bar [tavern, no food license] > auto > industrial [wholesale, manufacturing] > retail > services > unspecified [license with no activity listed]); '
                'liquor = holds any liquor-type license (tavern, consumption on premises, package goods, outdoor patio). '
                'Owner and business names are deliberately omitted.'),
    trend_definition=('Locations (account+site) with a license term covering July 1 of each year, from the full license history (r5kz-chrr); '
                      'terms end early at cancellation/revocation. Mid-year snapshot avoids renewal lag. Older records may lack addresses '
                      '(the portal back-filled addresses in Sept 2025), so early years may be undercounted.'),
    keys=dict(lat='latitude', lon='longitude', c='corridor (Halsted / 35th)', s='side (W/E Halsted, N/S 35th) from address parity',
              cat='primary category', liq='1 = holds a liquor-type license', blk='hundred block', mt='1 = address with 4+ licensed locations (multi-tenant building, often not a storefront)'),
    total=len(biz),
    by_corridor={c: sum(v.values()) for c, v in cat_by_corr.items()},
    categories={c: dict(v) for c, v in cat_by_corr.items()},
    categories_all=dict(cat_counts),
    liquor_locations=dict(liquor_n),
    by_side={f'{c}_{s}': n for (c, s), n in side_counts.items()},
    categories_by_side={f'{c}_{s}': dict(v) for (c, s), v in cat_side.items()},
    licenses_by_type={c: dict(v.most_common()) for c, v in lic_desc.items()},
    licenses_total=sum(len(v) for v in biz.values()),
    multi_tenant_locations=sum(p['mt'] for p in points),
    home_based_locations=home_based,
    side_note='by_side excludes home-based licences. 35th north (33) vs south (7) is driven by two multi-tenant buildings (1010 and 1200 W 35th).',
    trend=trend,
    points=points,
    sources=[dict(name='Business Licenses - Current Active', url=P + 'uupf-x98q'), dict(name='Business Licenses', url=P + 'r5kz-chrr')],
)
assert sum(cat_counts.values()) == len(biz)

# ======================================================================= 3. "WHO PARKS HERE" proxy
def bl_fetch():
    return paged('v6vf-nfxy', "$select=sr_number,sr_type,created_date,street_number,street_direction,street_name,duplicate,latitude,longitude"
                 "&$where=sr_type='Vehicle Parked in Bike Lane Complaint' AND street_name in('HALSTED','35TH')", 5000)
bl = cached('bikelane_311', bl_fetch)
bl_year = defaultdict(Counter)
bl_block = Counter()
for r in bl:
    if str(r.get('duplicate')).lower() == 'true': continue
    try: n = int(float(r.get('street_number') or 0))
    except ValueError: continue
    c = None
    if r.get('street_name') == 'HALSTED' and r.get('street_direction') == 'S' and 2600 <= n <= 3899: c = 'Halsted'
    if r.get('street_name') == '35TH' and r.get('street_direction') == 'W' and 800 <= n <= 1599: c = '35th'
    if not c: continue
    y = int(r['created_date'][:4]); bl_year[c][y] += 1
    if c == 'Halsted': bl_block[(n // 100) * 100] += 1
city_bl = cached('bikelane_311_city', lambda: q('v6vf-nfxy', "$select=date_extract_y(created_date) as y,count(*) as n&$where=sr_type='Vehicle Parked in Bike Lane Complaint' AND duplicate=false&$group=y&$order=y"))
years = sorted({y for v in bl_year.values() for y in v} | {int(r['y']) for r in city_bl})
proxy = dict(
    label='PARTIAL proxy. No parking occupancy, turnover, ticket or tow-origin data exist on the portal for these streets.',
    what='311 "Vehicle Parked in Bike Lane Complaint" requests (non-duplicate) by year: a signal of curb/loading pressure on the painted Halsted lane, not a measure of who parks.',
    by_year=[dict(year=y, halsted=bl_year['Halsted'].get(y, 0), th35=bl_year['35th'].get(y, 0),
                  city=next((int(r['n']) for r in city_bl if int(r['y']) == y), None)) for y in years],
    halsted_by_block={str(k): v for k, v in sorted(bl_block.items())},
    window='2019-03-15 to 2024-03-31 (the request type appears on the portal only in this window; 2019 and 2024 are partial years)',
    gaps=['Parking tickets: not on the Chicago Data Portal.',
          'Towed Vehicles (ygr5-vcbg): last 90 days only, no tow-origin location.',
          'Occupancy/turnover counts: none published; CDOT says it is analyzing demand.',
          'Car ownership: see census.json (households with no vehicle), not repeated here.'],
    sources=[dict(name='311 Service Requests', url=P + 'v6vf-nfxy'), dict(name='Towed Vehicles', url=P + 'ygr5-vcbg')],
)
parking['proxy_311'] = proxy


# ======================================================================= write
def dump(obj, path):
    s = json.dumps(obj, separators=(',', ':'))
    open(path, 'w').write(s); print(path, len(s), 'bytes')

dump(parking, os.path.join(OUT, 'parking.json'))
dump(businesses, os.path.join(OUT, 'businesses.json'))

# ======================================================================= claims
def C(id, claim, value, definition, geography, window, source, url, label, note=''):
    return dict(id=id, claim=claim, value=value, definition=definition, geography=geography, window=window,
                source=source, url=url, accessed=ACCESSED, label=label, note=note)

hs, ts = totals['halsted_by_side'], totals['th35_by_side']
E45, E60 = totals['emerald_gain_45deg'], totals['emerald_gain_60deg']
N45, N60, F45, F60 = (NETD[k]['net'] for k in ('halsted_vs_emerald_45', 'halsted_vs_emerald_60', 'full_plan_45', 'full_plan_60'))
CATL = dict(food='food (restaurants, cafes, food shops)', services='services', retail='retail', industrial='wholesale/industrial',
            auto='auto', bar='bars', unspecified='license with no activity listed')
fn = lambda a: f'{a[0]}-{a[1]}' if a[0] != a[1] else f'about {a[0]}'
OWN = 'Own estimate: tools/web/curb.py (street centerlines pr57-gg9e, CTA bus stops qs84-j7wh, Chicago code 9-64-100)'
GEO_DEF = 'Legal parallel spaces = usable curb / 20-22 ft, usable = face length minus intersection, crosswalk and 20-30 ft code clearances, bus stops; hydrants (1/face, low case only); driveways not deducted'
claims = [
    C('curb-no-cdot-counts', 'CDOT has published no count of parking spaces removed or added; every count on this page is our estimate.',
      'none published', 'Space counts in CDOT materials or press coverage', 'Halsted, 35th, Emerald', 'through 2026-12-04',
      'research/parking-curb/findings.md; research/process-media/proposal.md', 'https://chicago.suntimes.com/transportation/2026/12/02/bridgeport-bike-lane-greenway-cdot',
      'PARTIAL', 'Based on press coverage and the CDOT projects page; chicago.gov/bridgeport2027 was not readable by script. Re-check before Dec 10.'),
    C('curb-halsted-one-side', f"One side of Halsted (26th-Pershing) holds roughly {fn(H)} legal curb spaces today, by our estimate.",
      fn(H), GEO_DEF, 'S Halsted St, 26th St to Pershing Rd, one curb side', 'geometry 2016 centerlines; bus stops 2022',
      OWN, P + 'pr57-gg9e', 'PARTIAL', f"West side {fn(hs['W'])}, east side {fn(hs['E'])}. Ceiling: driveways, alley aprons and existing no-parking zones not deducted."),
    C('curb-35th-one-side', f"One side of 35th (Halsted-Ashland) holds roughly {fn(T)} legal curb spaces, by our estimate.",
      fn(T), GEO_DEF + '; Bubbly Creek bridge span excluded', 'W 35th St, Halsted to Ashland, one curb side', 'geometry 2016 centerlines; bus stops 2022',
      OWN, P + 'pr57-gg9e', 'PARTIAL', f"North side {fn(ts['N'])}, south side {fn(ts['S'])}. Industrial frontage west of Racine may already have little legal parking."),
    C('curb-emerald-gain', f"Back-in angled parking on one side of Emerald (26th-Pershing) would add roughly {fn(E45)} spaces at 45 degrees or {fn(E60)} at 60 degrees, by our estimate.",
      f"45 deg {fn(E45)}; 60 deg {fn(E60)}", 'Angled stalls (9 ft wide: 12.7 ft of curb at 45 deg, 10.4 ft at 60 deg) minus today\'s parallel spaces on the same side, same usable curb, same assumption set',
      'S Emerald Ave, 26th St to Pershing Rd, one side', 'geometry 2016 centerlines', OWN, 'https://bloomfieldct.gov/DocumentCenter/View/2226', 'PARTIAL',
      "Both sides of Emerald give the same result (full cross streets). Stall angle is CDOT's to choose; Salt Lake City allows on-street angle parking only at 45 deg. Emerald width not measured. Ceiling: driveways not deducted."),
    C('curb-net-halsted-emerald', f"At 45 degrees, Emerald's angled parking replaces much but not all of one Halsted side (net {N45[0]:+d} to {N45[1]:+d}); at 60 degrees it roughly breaks even ({N60[0]:+d} to {N60[1]:+d}).",
      f"45 deg {N45[0]:+d} to {N45[1]:+d}; 60 deg {N60[0]:+d} to {N60[1]:+d}", 'Emerald gain minus Halsted one-side spaces, computed within each assumption set; range across sets and side choices',
      'Halsted + Emerald, 26th-Pershing', 'estimate', OWN, P + 'pr57-gg9e', 'PARTIAL',
      'Spaces on Emerald are one block east; not equivalent for people with limited mobility or for deliveries.'),
    C('curb-net-full', f"Counting 35th, which has no published offset, the plan is a net loss of roughly {-F45[1]}-{-F45[0]} curb spaces at 45 degrees or {-F60[1]}-{-F60[0]} at 60 degrees.",
      f"45 deg {F45[0]:+d} to {F45[1]:+d}; 60 deg {F60[0]:+d} to {F60[1]:+d}", 'Emerald gain minus (Halsted one side + 35th one side), within each assumption set',
      'Halsted, 35th, Emerald', 'estimate', OWN, P + 'pr57-gg9e', 'PARTIAL',
      'These figures replace the earlier order-of-magnitude figures in data/processed/parking-curb (Halsted 198-277, 35th 132-185, Emerald +162-273), which used a flat 55-70% usable share and 10-12 ft angled stalls.'),
    C('curb-bus-stops', f"{len(bus_h)} CTA bus stops sit on Halsted 26th-Pershing and {len(bus_35)} on 35th Halsted-Ashland; their curb is already no-parking.",
      f"{len(bus_h)} / {len(bus_35)}", 'CTA bus stop points within 30 m of the corridor, between the corridor end intersections',
      'Halsted 26th-Pershing; 35th Halsted-Ashland', 'portal layer updated 2022-06-16', 'CTA Bus Stops (Chicago Data Portal)', P + 'qs84-j7wh', 'PARTIAL',
      'Stop layer is from 2022; current CTA stops may differ.'),
    C('curb-no-permit-zone', 'No residential permit parking zone covers Halsted (2600-3899 S), 35th (800-1599 W) or Emerald (2600-3899 S).',
      '0 active zone segments', 'Active rows in Parking Permit Zones', 'the three corridors', 'as of portal update 2026-11-26',
      'Parking Permit Zones (Chicago Data Portal)', P + 'u9xt-hiju', 'VERIFIED',
      'Sox event-day restrictions may be set by separate ordinance and may not appear in this dataset. Nearby zoned blocks: ' +
      '; '.join(f"zone {z} {s} {rg}" for z, s, rg in pz_near)),
    C('curb-meters-unknown', 'The Chicago Data Portal has no dataset of parking meters or loading zones, so neither is counted here.',
      'unknown', 'Chicago Data Portal catalog search for meters / loading zones', 'Halsted, 35th', '2026-12-04',
      'Chicago Data Portal catalog', 'https://data.cityofchicago.org/', 'VERIFIED',
      'If Halsted is metered, removing metered spaces can trigger payments to Chicago Parking Meters LLC unless replaced (research/parking-curb).'),
    C('curb-snow-route', 'Halsted is already a 2-inch snow route: parking on it is banned after 2 inches of snow.',
      '2 INCH', 'Snow Route Parking Restrictions', 'S Halsted St, 127th to Grace', 'dataset 2021-12-06',
      'Snow Route Parking Restrictions (Chicago Data Portal)', P + 'i6k4-giaj', 'VERIFIED' if snow else 'UNVERIFIED'),
    C('biz-total', f"{len(biz)} licensed business locations are active on Halsted (2600-3899 S) and 35th (800-1599 W).",
      str(len(biz)), businesses['definition'], 'Halsted 26th-Pershing; 35th Halsted-Ashland (address ranges)', 'active licenses as of 2026-12-04',
      'Business Licenses - Current Active', P + 'uupf-x98q', 'VERIFIED',
      f"Halsted {businesses['by_corridor'].get('Halsted')}, 35th {businesses['by_corridor'].get('35th')}. {businesses['multi_tenant_locations']} are in multi-tenant buildings (e.g. 1200 W 35th), often not storefronts."),
    C('biz-categories-halsted', 'Halsted business mix: ' + ', '.join(f"{v} {CATL[k]}" for k, v in cat_by_corr['Halsted'].most_common()) + '.',
      json.dumps(dict(cat_by_corr['Halsted'])), businesses['definition'], 'S Halsted 2600-3899', 'active 2026-12-04',
      'Business Licenses - Current Active', P + 'uupf-x98q', 'PARTIAL', 'Counts are VERIFIED; category assignment is our classification of license type and activity text.'),
    C('biz-liquor', f"{liquor_n['Halsted']} Halsted and {liquor_n['35th']} 35th locations hold a liquor-type license.",
      f"{liquor_n['Halsted']} / {liquor_n['35th']}", 'Locations holding tavern, consumption-on-premises, package goods or outdoor patio license',
      'Halsted 2600-3899 S; 35th 800-1599 W', 'active 2026-12-04', 'Business Licenses - Current Active', P + 'uupf-x98q', 'VERIFIED'),
    C('biz-side', f"Halsted businesses by side: west (even) {side_counts[('Halsted','W')]}, east (odd) {side_counts[('Halsted','E')]}.",
      f"W {side_counts[('Halsted','W')]} / E {side_counts[('Halsted','E')]}", 'Active locations by address parity, excluding home-based licences; parity-to-side checked against coordinates',
      'S Halsted 2600-3899', 'active 2026-12-04', 'Business Licenses - Current Active', P + 'uupf-x98q', 'VERIFIED',
      'Relevant to which side keeps parking; loading needs per business are not in the data.'),
    C('biz-trend', f"Licensed business locations on the two strips held roughly steady: {trend[0]['total']} in mid-2016, peak {max(t['total'] for t in trend)} in {max(trend, key=lambda t: t['total'])['year']}, {trend[-1]['total']} in mid-2026.",
      ', '.join(f"{t['year']}:{t['total']}" for t in trend), businesses['trend_definition'], 'Halsted 2600-3899 S + 35th 800-1599 W', '2016-07-01 to 2026-07-01',
      'Business Licenses (history)', P + 'r5kz-chrr', 'PARTIAL', 'Address back-fill and license-term rules can shift early years; trend, not exact counts. No bike lane effect can be inferred.'),
    C('proxy-311-bikelane', "Only " + str(sum(bl_year['Halsted'].values())) + " 311 'vehicle parked in bike lane' complaints were filed for Halsted 26th-Pershing (" +
      ', '.join(f"{r['year']}: {r['halsted']}" for r in proxy['by_year']) + "); too few to show a trend.",
      json.dumps({r['year']: r['halsted'] for r in proxy['by_year']}), proxy['what'], 'S Halsted 2600-3899', proxy['window'],
      '311 Service Requests', P + 'v6vf-nfxy', 'PARTIAL', 'No rows of this type appear on the portal after 2024-03-31 (first row 2019-03-15); 2019 and 2024 are partial. Complaint counts reflect who reports, not only how often it happens.'),
    C('proxy-none', 'The Chicago Data Portal has nothing that shows who parks on Halsted or 35th: no occupancy counts, no ticket data, no tow origins.',
      'none', 'Portal catalog search (tickets, meters, tows, occupancy)', 'Halsted, 35th', '2026-12-04', 'Chicago Data Portal catalog',
      'https://data.cityofchicago.org/', 'VERIFIED', 'Ask CDOT to publish its parking/loading demand counts before choosing the side.'),
]
dump(claims, os.path.join(CLAIMS, 'curb.json'))

# console summary
print(json.dumps(totals, indent=1))
for n in net: print(n)
print('bus', len(bus_h), len(bus_35))
print('biz', len(biz), dict(cat_counts), dict(liquor_n), dict(side_counts))
print('trend', trend)
print('311', proxy['by_year'])
