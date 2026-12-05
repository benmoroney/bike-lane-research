"""Illustrative before/after street sections (plan view strips) for the web report.

Writes:
  report/web/sections/{halsted,35th,emerald}_{before,after}.svg
  report/web/data/sections.json
  report/web/claims/sections.json

Run: .venv/bin/python tools/web/sections.py

Drawing model: each SVG is a top-down slice of the street (street runs top-to-bottom), 800x300 viewBox.
Zones are listed left-to-right in pixels and must sum to 768 (16 px margins). Before/after of a pair share
sidewalk positions so the comparison slider registers. Nothing is to scale; no widths in feet are drawn.
All ids are prefixed per file so six SVGs can be inlined in one document. Inline attributes only (no <style>).
Colour vars: spec names (--asphalt --lane --paint --curb --hazard --green --sidewalk) plus private --sec-* names
(--sec-panel --sec-ink --sec-muted --sec-pill --sec-car --sec-center --sec-on-hazard --sec-on-green --sec-on-lane),
all with fallbacks. The SVG draws its own dark panel, so it reads the same on light and dark pages.

Lane-count evidence (2026-12-04) came from OpenStreetMap via Overpass (ODbL), query:
  [out:json][timeout:50];way["name"~"^(South Halsted Street|West 35th Street|South Emerald Avenue)$"]
  (41.818,-87.668,41.852,-87.641);out tags center;
Halsted mid-block ways near 27th-31st carry lanes=2; 35th has lanes tags only at the Ashland/Halsted approaches.
"""
import json
import math
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT_SVG = os.path.join(ROOT, 'report', 'web', 'sections')
OUT_DATA = os.path.join(ROOT, 'report', 'web', 'data', 'sections.json')
OUT_CLAIMS = os.path.join(ROOT, 'report', 'web', 'claims', 'sections.json')

W, H = 800, 300
X0, X1 = 16, 784
STRIP_Y0, STRIP_Y1 = 34, 214          # street strip
LABEL_Y = (237, 254)                  # two label lines
FOOT_Y = 287
FONT = 'Inter, system-ui, sans-serif'
CHAR_W = 7.3                          # estimated advance per char at 13px (Inter); used only for fit checks

C = {
    'panel': 'var(--sec-panel,#16191d)', 'ink': 'var(--sec-ink,#f1f3f5)', 'muted': 'var(--sec-muted,#adb5bd)',
    'asphalt': 'var(--asphalt,#2b2f36)', 'lane': 'var(--lane,#FF5F1F)', 'paint': 'var(--paint,#e9ecef)',
    'curb': 'var(--curb,#adb5bd)', 'hazard': 'var(--hazard,#d62839)', 'green': 'var(--green,#2fbf71)',
    'sidewalk': 'var(--sidewalk,#495057)', 'car': 'var(--sec-car,#ced4da)', 'center': 'var(--sec-center,#f2c94c)',
    'pill': 'var(--sec-pill,#343a40)', 'on_hazard': 'var(--sec-on-hazard,#ffffff)',
    'on_green': 'var(--sec-on-green,#08150e)', 'on_lane': 'var(--sec-on-lane,#16191d)',
}
DISCLAIMER = 'Illustrative: not to scale; CDOT has not published cross-sections.'


class Svg:
    def __init__(self, pid, title, desc):
        self.pid, self.title, self.desc = pid, title, desc
        self.defs, self.body, self.labels = [], [], []

    def id(self, s):
        return f'{self.pid}-{s}'

    def add(self, s):
        self.body.append(s)

    def render(self):
        t, d = self.id('title'), self.id('desc')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
                f'aria-labelledby="{t} {d}" font-family="{FONT}">\n'
                f'<title id="{t}">{esc(self.title)}</title>\n<desc id="{d}">{esc(self.desc)}</desc>\n'
                f'<defs>\n' + '\n'.join(self.defs) + '\n</defs>\n' + '\n'.join(self.body) + '\n</svg>\n')


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def text(x, y, s, size=13, fill=C['ink'], anchor='middle', weight=None):
    w = f' font-weight="{weight}"' if weight else ''
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{w}>{esc(s)}</text>'


# ------------------------------------------------------------------ drawing primitives
def car(cx, cy, facing='down', w=60, h=108, rot=0, fill=None):
    """Top-down car centred at (cx, cy). facing: 'down' or 'up' (front end). rot: extra rotation in degrees."""
    fill = fill or C['car']
    f = 1 if facing == 'down' else -1
    x, y = cx - w / 2, cy - h / 2
    # windshield sits toward the front, rear window toward the back
    ws_y = cy + f * h * 0.12 - (0 if f == 1 else h * 0.2)
    rw_y = cy - f * h * 0.30 - (0 if f == 1 else h * 0.12)
    g = (f'<g transform="rotate({rot} {cx:.1f} {cy:.1f})">'
         f'<rect x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="13" fill="{fill}" stroke="{C["asphalt"]}" stroke-width="2"/>'
         f'<rect x="{x + 7:.1f}" y="{ws_y:.1f}" width="{w - 14}" height="{h * 0.2:.1f}" rx="5" fill="{C["asphalt"]}" opacity="0.75"/>'
         f'<rect x="{x + 9:.1f}" y="{rw_y:.1f}" width="{w - 18}" height="{h * 0.12:.1f}" rx="4" fill="{C["asphalt"]}" opacity="0.6"/>'
         f'</g>')
    return g


def truck(cx, cy, facing='down', w=62):
    """Top-down semi: cab + long trailer. Front end per facing."""
    f = 1 if facing == 'down' else -1
    cab_h, gap, trl_h = 44, 6, 150
    if f == 1:
        trl_y = cy - (trl_h + gap + cab_h) / 2
        cab_y = trl_y + trl_h + gap
    else:
        cab_y = cy - (trl_h + gap + cab_h) / 2
        trl_y = cab_y + cab_h + gap
    x = cx - w / 2
    ws_y = cab_y + (cab_h - 14 if f == 1 else 4)
    return (f'<rect x="{x:.1f}" y="{trl_y:.1f}" width="{w}" height="{trl_h}" rx="4" fill="{C["car"]}" stroke="{C["asphalt"]}" stroke-width="2"/>'
            f'<rect x="{x + 3:.1f}" y="{cab_y:.1f}" width="{w - 6}" height="{cab_h}" rx="9" fill="{C["car"]}" stroke="{C["asphalt"]}" stroke-width="2"/>'
            f'<rect x="{x + 9:.1f}" y="{ws_y:.1f}" width="{w - 18}" height="10" rx="3" fill="{C["asphalt"]}" opacity="0.75"/>')


def cyclist(cx, cy, facing='down'):
    """Top-down person on a bike. Light fill with dark outline so it reads on asphalt and on orange."""
    f = 1 if facing == 'down' else -1
    head_y = cy + f * 4
    bar_y = cy + f * 13
    o = C['asphalt']
    return (f'<g>'
            f'<rect x="{cx - 3:.1f}" y="{cy - 22:.1f}" width="6" height="44" rx="3" fill="{o}"/>'
            f'<line x1="{cx - 11:.1f}" y1="{bar_y:.1f}" x2="{cx + 11:.1f}" y2="{bar_y:.1f}" stroke="{o}" stroke-width="3" stroke-linecap="round"/>'
            f'<path d="M{cx - 9:.1f} {cy - f * 2:.1f} L{cx - 10:.1f} {bar_y:.1f} M{cx + 9:.1f} {cy - f * 2:.1f} L{cx + 10:.1f} {bar_y:.1f}" '
            f'stroke="{C["paint"]}" stroke-width="3.5" stroke-linecap="round" fill="none"/>'
            f'<ellipse cx="{cx:.1f}" cy="{cy - f * 3:.1f}" rx="11" ry="6.5" fill="{C["paint"]}" stroke="{o}" stroke-width="1.5"/>'
            f'<circle cx="{cx:.1f}" cy="{head_y:.1f}" r="5.5" fill="{C["paint"]}" stroke="{o}" stroke-width="1.5"/>'
            f'</g>')


def bike_symbol(cx, cy, color=None, op=0.9):
    """Painted bike-lane symbol (flat pavement marking)."""
    color = color or C['paint']
    return (f'<g fill="none" stroke="{color}" stroke-width="2.2" opacity="{op}" stroke-linecap="round" stroke-linejoin="round">'
            f'<circle cx="{cx - 11:.1f}" cy="{cy + 4:.1f}" r="7"/><circle cx="{cx + 11:.1f}" cy="{cy + 4:.1f}" r="7"/>'
            f'<path d="M{cx - 11:.1f} {cy + 4:.1f} L{cx - 3:.1f} {cy - 7:.1f} L{cx + 7:.1f} {cy - 7:.1f} L{cx + 11:.1f} {cy + 4:.1f} '
            f'M{cx - 3:.1f} {cy - 7:.1f} L{cx + 1:.1f} {cy + 4:.1f} L{cx + 7:.1f} {cy - 7:.1f} M{cx - 5:.1f} {cy - 11:.1f} L{cx:.1f} {cy - 11:.1f}"/>'
            f'</g>')


def arrow(cx, cy, facing='down'):
    f = 1 if facing == 'down' else -1
    return (f'<path d="M{cx:.1f} {cy - f * 16:.1f} L{cx:.1f} {cy + f * 8:.1f} M{cx - 8:.1f} {cy:.1f} L{cx:.1f} {cy + f * 12:.1f} L{cx + 8:.1f} {cy:.1f}" '
            f'stroke="{C["paint"]}" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity="0.85"/>')


def vline(x, color=None, dash=None, width=2.5):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    return (f'<line x1="{x:.1f}" y1="{STRIP_Y0}" x2="{x:.1f}" y2="{STRIP_Y1}" stroke="{color or C["paint"]}" '
            f'stroke-width="{width}"{d}/>')


def pill(cx, y, s, kind):
    fill, ink = {'hazard': (C['hazard'], C['on_hazard']), 'good': (C['green'], C['on_green']),
                 'neutral': (C['pill'], C['ink'])}[kind]
    w = len(s) * CHAR_W + 22
    return (f'<rect x="{cx - w / 2:.1f}" y="{y:.1f}" width="{w:.1f}" height="23" rx="11.5" fill="{fill}"/>'
            + text(cx, y + 16, s, fill=ink, weight=600))


def door(hx, hy, length, side, svg, kind):
    """Open car door from above. side=+1 opens to the right (east), -1 to the left. Hinge at (hx, hy),
    door closed toward -y (rear of a car whose front is down). kind: 'hazard' (into bike lane) or 'good'."""
    a = math.radians(78)
    ex, ey = hx + side * length * math.sin(a), hy - length * math.cos(a)
    sweep = 1 if side == 1 else 0
    fill = f'url(#{svg.id("hatch")})' if kind == 'hazard' else C['green']
    op = '1' if kind == 'hazard' else '0.6'
    return (f'<path d="M{hx:.1f} {hy:.1f} L{hx:.1f} {hy - length:.1f} A{length} {length} 0 0 {sweep} {ex:.1f} {ey:.1f} Z" '
            f'fill="{fill}" opacity="{op}"/>'
            f'<line x1="{hx:.1f}" y1="{hy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{C["car"]}" stroke-width="5" stroke-linecap="round"/>')


# ------------------------------------------------------------------ zone layout
def layout(zones):
    xs, x = [], X0
    for name, w in zones:
        xs.append((name, x, x + w))
        x += w
    assert abs(x - X1) < 0.01, f'zones sum to {x - X0}, need {X1 - X0}'
    return xs


def base(svg, zones):
    """Background panel, strip clip, zone fills, curbs. Returns dict name->(x0,x1) (first occurrence suffixed)."""
    svg.defs.append(f'<clipPath id="{svg.id("strip")}"><rect x="{X0}" y="{STRIP_Y0}" width="{X1 - X0}" '
                    f'height="{STRIP_Y1 - STRIP_Y0}" rx="6"/></clipPath>')
    svg.defs.append(f'<pattern id="{svg.id("hatch")}" width="9" height="9" patternUnits="userSpaceOnUse" '
                    f'patternTransform="rotate(45)"><rect width="9" height="9" fill="{C["hazard"]}" opacity="0.35"/>'
                    f'<line x1="0" y1="0" x2="0" y2="9" stroke="{C["hazard"]}" stroke-width="4"/></pattern>')
    svg.add(f'<rect x="0" y="0" width="{W}" height="{H}" rx="12" fill="{C["panel"]}"/>')
    svg.add(f'<g clip-path="url(#{svg.id("strip")})">')
    out = {}
    for name, a, b in layout(zones):
        key = name
        i = 2
        while key in out:
            key = f'{name}{i}'; i += 1
        out[key] = (a, b)
        kind = name.split(':')[0]
        fill = {'sidewalk': C['sidewalk'], 'lane': C['lane'], 'curb': C['asphalt']}.get(kind, C['asphalt'])
        svg.add(f'<rect x="{a:.1f}" y="{STRIP_Y0}" width="{b - a:.1f}" height="{STRIP_Y1 - STRIP_Y0}" fill="{fill}"/>')
        if kind == 'sidewalk':   # paving joints
            for y in range(STRIP_Y0 + 30, STRIP_Y1, 45):
                svg.add(f'<line x1="{a:.1f}" y1="{y}" x2="{b:.1f}" y2="{y}" stroke="{C["panel"]}" stroke-width="1.5" opacity="0.45"/>')
        if kind == 'curb':       # raised concrete island
            svg.add(f'<rect x="{a + 7:.1f}" y="{STRIP_Y0 - 10}" width="{b - a - 14:.1f}" height="{STRIP_Y1 - STRIP_Y0 + 20}" '
                    f'rx="8" fill="{C["curb"]}" stroke="{C["paint"]}" stroke-width="1.5"/>')
    # curb lines between sidewalk and roadway
    names = [n for n, _, _ in layout(zones)]
    for (n1, a1, b1), (n2, a2, b2) in zip(layout(zones), layout(zones)[1:]):
        if (n1 == 'sidewalk') != (n2 == 'sidewalk'):
            svg.add(f'<line x1="{b1:.1f}" y1="{STRIP_Y0}" x2="{b1:.1f}" y2="{STRIP_Y1}" stroke="{C["curb"]}" stroke-width="4"/>')
    return out


def finish(svg, header_tag, header_text, labels, pills=()):
    svg.add('</g>')  # close clip group
    for p in pills:
        svg.add(pill(*p))
    # header: BEFORE tag top-left, AFTER tag top-right (so each half of a slider shows its own tag)
    after = header_tag.startswith('AFTER')
    tag_w = len(header_tag) * 8.2 + 18
    tag_x = X1 - tag_w if after else X0
    svg.add(f'<rect x="{tag_x:.1f}" y="7" width="{tag_w:.1f}" height="21" rx="4" '
            f'fill="{C["lane"] if after else C["pill"]}"/>')
    svg.add(text(tag_x + tag_w / 2, 22.5, header_tag, size=13, weight=700, fill=C['on_lane'] if after else C['ink']))
    if after:
        svg.add(text(tag_x - 10, 22.5, header_text, size=14, anchor='end', weight=600))
    else:
        svg.add(text(X0 + tag_w + 10, 22.5, header_text, size=14, anchor='start', weight=600))
    svg.add(text(X1, FOOT_Y, 'View from above', size=13, anchor='end', fill=C['muted']))
    # labels: (x0, x1, line1, line2)
    spans = sorted(labels)
    for (a0, a1, *_), (b0, b1, *_) in zip(spans, spans[1:]):
        assert a1 <= b0 + 0.01, f'{svg.pid}: label spans overlap {a0}-{a1} / {b0}-{b1}'
    for x0, x1, *lines in spans:
        for ln, y in zip(lines, LABEL_Y):
            est = len(ln) * CHAR_W
            assert est <= (x1 - x0) - 2, f'{svg.pid}: label "{ln}" (~{est:.0f}px) too wide for {x1 - x0:.0f}px'
            svg.add(text((x0 + x1) / 2, y, ln))
        svg.add(f'<line x1="{x0 + 4:.1f}" y1="{STRIP_Y1 + 6}" x2="{x1 - 4:.1f}" y2="{STRIP_Y1 + 6}" '
                f'stroke="{C["muted"]}" stroke-width="1.5" opacity="0.6"/>')
    svg.add(text(X0, FOOT_Y, DISCLAIMER, anchor='start', fill=C['muted']))
    return svg.render()


def mid(z):
    return (z[0] + z[1]) / 2


# ------------------------------------------------------------------ Halsted
def halsted_before():
    s = Svg('hb', 'Halsted Street today: painted bike lanes in the door zone',
            'Top-down slice of a typical painted-lane block of Halsted Street. From west to east: sidewalk, parked cars, painted bike '
            'lane, southbound lane, northbound lane, painted bike lane, parked cars, sidewalk. An open '
            'car door and a red hatched door zone cover much of the painted bike lane. Illustrative, not to scale.')
    z = base(s, [('sidewalk', 90), ('parking', 88), ('bike', 72), ('travel', 134), ('travel', 134), ('bike', 72),
                 ('parking', 88), ('sidewalk', 90)])
    pw, pe = z['parking'], z['parking2']
    bw, be = z['bike'], z['bike2']
    tw, te = z['travel'], z['travel2']
    # door-zone bands (hatched) along each parking lane edge
    car_w, door_len = 60, 50
    cw_x = pw[0] + 16 + car_w / 2                      # west parked car centre
    ce_x = pe[1] - 16 - car_w / 2
    s.add(f'<rect x="{cw_x + car_w / 2:.1f}" y="{STRIP_Y0}" width="{door_len}" height="{STRIP_Y1 - STRIP_Y0}" '
          f'fill="url(#{s.id("hatch")})" opacity="0.55"/>')
    s.add(f'<rect x="{ce_x - car_w / 2 - door_len:.1f}" y="{STRIP_Y0}" width="{door_len}" height="{STRIP_Y1 - STRIP_Y0}" '
          f'fill="url(#{s.id("hatch")})" opacity="0.55"/>')
    # markings
    for x in (bw[0], bw[1], be[0], be[1]):
        s.add(vline(x))
    s.add(vline(tw[1] - 3, C['center'], width=2.5)); s.add(vline(tw[1] + 3, C['center'], width=2.5))
    s.add(bike_symbol(mid(bw), 190)); s.add(bike_symbol(mid(be), 104))
    s.add(arrow(mid(tw) - 28, 60, 'down')); s.add(arrow(mid(te) + 28, 190, 'up'))
    # parked cars (west face south, east face north)
    s.add(car(cw_x, 50, 'down')); s.add(car(cw_x, 176, 'down'))
    s.add(car(ce_x, 70, 'up')); s.add(car(ce_x, 196, 'up'))
    # open driver door into the west bike lane (car front is down, hinge near front)
    s.add(door(cw_x + car_w / 2, 176 + 2, door_len, +1, s, 'hazard'))
    # cyclist approaching the door
    s.add(cyclist(mid(bw) + 6, 96, 'down'))
    s.add(car(mid(tw) + 20, 128, 'down'))
    s.add(car(mid(te), 70, 'up'))
    s.add(cyclist(mid(be) - 6, 160, 'up'))
    labels = [(*z['sidewalk'], 'Sidewalk'), (*pw, 'Parking'), (*bw, 'Painted', 'bike lane'),
              (*tw, 'Southbound', 'travel lane'), (*te, 'Northbound', 'travel lane'), (*be, 'Painted', 'bike lane'),
              (*pe, 'Parking'), (*z['sidewalk2'], 'Sidewalk')]
    pills = [(mid((pw[0], bw[1])), 40, 'Door zone', 'hazard'), (mid((be[0], pe[1])), 40, 'Door zone', 'hazard')]
    return finish(s, 'BEFORE', 'Halsted St, 31st St to Pershing Rd, today', labels, pills)


def halsted_after():
    s = Svg('ha', 'Halsted Street as proposed: curb-protected bike lanes, parking one side',
            'Top-down slice of Halsted Street as proposed. From west to east: sidewalk, orange curb-protected bike lane, '
            'concrete curb, parked cars, southbound lane, northbound lane, concrete curb, orange curb-protected bike lane, '
            'sidewalk. A parked car door opens onto the concrete curb instead of the bike lane. The side that keeps '
            'parking is not decided. Illustrative, not to scale.')
    z = base(s, [('sidewalk', 90), ('lane', 72), ('curb', 44), ('parking', 88), ('travel', 134), ('travel', 134),
                 ('curb', 44), ('lane', 72), ('sidewalk', 90)])
    lw, cw, p = z['lane'], z['curb'], z['parking']
    tw, te, ce, le = z['travel'], z['travel2'], z['curb2'], z['lane2']
    s.add(vline(tw[1] - 3, C['center'])); s.add(vline(tw[1] + 3, C['center']))
    s.add(vline(p[1]))
    s.add(bike_symbol(mid(lw), 190)); s.add(bike_symbol(mid(le), 62))
    s.add(arrow(mid(tw) - 28, 60, 'down')); s.add(arrow(mid(te) + 28, 190, 'up'))
    car_w, door_len = 60, 40
    cx = p[0] + 12 + car_w / 2
    s.add(car(cx, 50, 'down')); s.add(car(cx, 176, 'down'))
    # passenger door (west side of a south-facing car) opens onto the curb island, not the bike lane
    s.add(door(cx - car_w / 2, 176 + 2, door_len, -1, s, 'good'))
    s.add(cyclist(mid(lw), 100, 'down'))
    s.add(car(mid(tw) + 20, 128, 'down'))
    s.add(car(mid(te), 70, 'up'))
    s.add(cyclist(mid(le), 150, 'up'))
    labels = [(*z['sidewalk'], 'Sidewalk'), (lw[0], cw[1], 'Protected lane', '+ concrete curb'),
              (*p, 'Parking', '(side TBD)'), (*tw, 'Southbound', 'travel lane'), (*te, 'Northbound', 'travel lane'),
              (ce[0], le[1], 'Protected lane', '+ concrete curb'), (*z['sidewalk2'], 'Sidewalk')]
    pills = [(mid((lw[0], p[1])) + 10, 40, 'Doors open onto curb', 'good'),
             (mid((ce[0], X1)), 186, 'No parking this side', 'neutral')]
    return finish(s, 'AFTER (proposed)', 'Halsted St, 26th St to Pershing Rd', labels, pills)


# ------------------------------------------------------------------ 35th
def th35_before():
    s = Svg('tb', '35th Street today: no bike lane between Ashland and Halsted',
            'Top-down slice of a typical block of 35th Street between Ashland Avenue and Halsted Street. From north to '
            'south: sidewalk, parked cars, westbound travel lane or lanes, eastbound travel lane or lanes, parked cars, '
            'sidewalk. There is no bike lane; a person on a bike rides in the travel lane. Illustrative, not to scale.')
    z = base(s, [('sidewalk', 90), ('parking', 88), ('travel', 206), ('travel', 206), ('parking', 88), ('sidewalk', 90)])
    pn, ps, tw, te = z['parking'], z['parking2'], z['travel'], z['travel2']
    s.add(vline(pn[1])); s.add(vline(ps[0]))
    s.add(vline(tw[1] - 3, C['center'])); s.add(vline(tw[1] + 3, C['center']))
    s.add(arrow(mid(tw) - 60, 120, 'down')); s.add(arrow(mid(te) - 20, 190, 'up'))
    s.add(car(pn[0] + 40, 70, 'down')); s.add(car(pn[0] + 40, 196, 'down'))
    s.add(car(ps[1] - 40, 50, 'up')); s.add(car(ps[1] - 40, 176, 'up'))
    s.add(car(mid(tw) + 30, 140, 'down'))
    s.add(cyclist(te[0] + 50, 165, 'up'))
    s.add(car(mid(te) + 40, 135, 'up'))
    labels = [(*z['sidewalk'], 'Sidewalk'), (*pn, 'Parking'), (*tw, 'Westbound', 'travel lane(s)'),
              (*te, 'Eastbound', 'travel lane(s)'), (*ps, 'Parking'), (*z['sidewalk2'], 'Sidewalk')]
    pills = [(mid(te), 40, 'No bike lane', 'hazard'), (mid(tw) - 12, 40, 'CDOT: up to 70 mph recorded', 'neutral')]
    return finish(s, 'BEFORE', '35th St, Ashland to Halsted, today', labels, pills)


def th35_after():
    s = Svg('ta', '35th Street as proposed: protected bike lanes, parking one side',
            'Top-down slice of 35th Street as proposed between Ashland Avenue and Halsted Street. From north to south: '
            'sidewalk, orange protected bike lane, concrete curb, parked cars, westbound travel lane or lanes, eastbound '
            'travel lane or lanes, concrete curb, orange protected bike lane, sidewalk. The side that keeps parking is '
            'not decided. Illustrative, not to scale.')
    z = base(s, [('sidewalk', 90), ('lane', 72), ('curb', 44), ('parking', 88), ('travel', 134), ('travel', 134),
                 ('curb', 44), ('lane', 72), ('sidewalk', 90)])
    lw, cw, p = z['lane'], z['curb'], z['parking']
    tw, te, ce, le = z['travel'], z['travel2'], z['curb2'], z['lane2']
    s.add(vline(p[1]))
    s.add(vline(tw[1] - 3, C['center'])); s.add(vline(tw[1] + 3, C['center']))
    s.add(arrow(mid(tw), 190, 'down')); s.add(arrow(mid(te), 62, 'up'))
    s.add(bike_symbol(mid(lw), 190)); s.add(bike_symbol(mid(le), 62))
    cx = p[0] + 12 + 30
    s.add(car(cx, 70, 'down')); s.add(car(cx, 196, 'down'))
    s.add(car(mid(tw), 95, 'down'))
    s.add(car(mid(te), 150, 'up'))
    s.add(cyclist(mid(lw), 110, 'down'))
    s.add(cyclist(mid(le), 150, 'up'))
    labels = [(*z['sidewalk'], 'Sidewalk'), (lw[0], cw[1], 'Protected lane', '+ concrete curb'),
              (*p, 'Parking', '(side TBD)'), (*tw, 'Westbound', 'travel lane(s)'), (*te, 'Eastbound', 'travel lane(s)'),
              (ce[0], le[1], 'Protected lane', '+ concrete curb'), (*z['sidewalk2'], 'Sidewalk')]
    pills = [(mid((lw[0], p[1])) + 10, 40, 'Separated bike lane', 'good'),
             (mid((ce[0], X1)), 186, 'No parking this side', 'neutral')]
    return finish(s, 'AFTER (proposed)', '35th St, Ashland to Halsted', labels, pills)


# ------------------------------------------------------------------ Emerald
def emerald_before():
    s = Svg('eb', 'Emerald Avenue today: two wide southbound lanes, parallel parking both sides',
            'Top-down slice of Emerald Avenue, a one-way southbound street. From west to east: sidewalk, parallel '
            'parked cars, two southbound travel lanes, parallel parked cars, sidewalk. Illustrative, not to scale.')
    z = base(s, [('sidewalk', 130), ('parking', 96), ('travel', 158), ('travel', 158), ('parking', 96),
                 ('sidewalk', 130)])
    pw, pe, t1, t2 = z['parking'], z['parking2'], z['travel'], z['travel2']
    s.add(vline(t1[1], dash='18 16'))
    s.add(arrow(mid(t1), 56, 'down')); s.add(arrow(mid(t2), 56, 'down'))
    s.add(car(pw[0] + 42, 60, 'down')); s.add(car(pw[0] + 42, 186, 'down'))
    s.add(car(pe[1] - 42, 80, 'down')); s.add(car(pe[1] - 42, 206, 'down'))
    s.add(car(mid(t1) + 8, 126, 'down')); s.add(car(mid(t2) - 8, 120, 'down'))
    labels = [(*z['sidewalk'], 'Sidewalk'), (*pw, 'Parallel', 'parking'), (*t1, 'Southbound', 'travel lane'),
              (*t2, 'Southbound', 'travel lane'), (*pe, 'Parallel', 'parking'), (*z['sidewalk2'], 'Sidewalk')]
    pills = [(mid((t1[0], t2[1])), 186, 'Two lanes, one way', 'neutral')]
    return finish(s, 'BEFORE', 'Emerald Ave (one-way southbound), today', labels, pills)


def emerald_after():
    s = Svg('ea', 'Emerald Avenue as proposed: one lane, back-in angle parking, bump-outs',
            'Top-down slice of Emerald Avenue as proposed. From west to east: sidewalk, back-in angle parked cars, one '
            'southbound travel lane, parallel parked cars, sidewalk. At the corner, curb bump-outs extend the sidewalk '
            'across the parking lanes. Which side gets angle parking is not published. Illustrative, not to scale.')
    z = base(s, [('sidewalk', 130), ('angle', 240), ('travel', 172), ('parking', 96), ('sidewalk', 130)])
    a, t, p = z['angle'], z['travel'], z['parking']
    s.add(vline(a[1], dash='0'))
    s.add(arrow(mid(t), 150, 'down'))
    # back-in angle parking: rear toward the curb, front pointing out and downstream (south)
    ang, cw_, ch_ = 50, 62, 120
    d = (math.sin(math.radians(ang)), math.cos(math.radians(ang)))   # front direction after rotate(-ang)
    acx = a[0] + 104
    for ymid in (88, 176):                                          # stall lines between cars
        t0 = (acx - a[0]) / d[0]
        x1, y1 = acx - t0 * d[0], ymid - t0 * d[1]
        x2, y2 = acx + 72 * d[0], ymid + 72 * d[1]
        s.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{C["paint"]}" stroke-width="2.5" opacity="0.8"/>')
    for cy in (132, 220):
        s.add(car(acx, cy, 'down', w=cw_, h=ch_, rot=-ang))
    s.add(car(mid(t), 175, 'down'))
    s.add(car(p[1] - 42, 160, 'down'))
    # corner bump-outs (top of strip = an intersection corner)
    bo_h = 48
    s.add(f'<path d="M{a[0]:.1f} {STRIP_Y0 - 2} H{a[1]:.1f} V{STRIP_Y0 + bo_h - 18} Q{a[1]:.1f} {STRIP_Y0 + bo_h} '
          f'{a[1] - 18:.1f} {STRIP_Y0 + bo_h} H{a[0]:.1f} Z" fill="{C["sidewalk"]}" stroke="{C["curb"]}" stroke-width="4"/>')
    s.add(f'<path d="M{p[1]:.1f} {STRIP_Y0 - 2} H{p[0]:.1f} V{STRIP_Y0 + bo_h - 18} Q{p[0]:.1f} {STRIP_Y0 + bo_h} '
          f'{p[0] + 18:.1f} {STRIP_Y0 + bo_h} H{p[1]:.1f} Z" fill="{C["sidewalk"]}" stroke="{C["curb"]}" stroke-width="4"/>')
    labels = [(*z['sidewalk'], 'Sidewalk'), (*a, 'Back-in angle parking', '(side not published)'),
              (*t, 'Southbound', 'travel lane'), (*p, 'Parallel', 'parking'), (*z['sidewalk2'], 'Sidewalk')]
    pills = [(mid(a), 44, 'Corner bump-out', 'good'), (mid(t), 60, 'One lane', 'good')]
    return finish(s, 'AFTER (proposed)', 'Emerald Ave, 26th St to Pershing Rd', labels, pills)


# ------------------------------------------------------------------ data + claims
ACC = '2026-12-04'
SUN = 'https://chicago.suntimes.com/transportation/2026/12/02/bridgeport-bike-lane-greenway-cdot'
SBC = ('https://chi.streetsblog.org/2026/12/02/six-months-after-cdot-planner-riley-oneils-halsted-bike-crash-'
       'his-colleagues-hope-to-install-protected-lanes-there')
CDOT = 'https://www.chicago.gov/bridgeport2027'
BIKE = 'https://data.cityofchicago.org/d/hvv9-38ut'
BIKE_SRC = 'Chicago Data Portal Bike Routes (hvv9-38ut), as processed into report/web/data/network_current.geojson'
OSM = 'https://www.openstreetmap.org/way/'


def claim(i, c, value, definition, geo, window, source, url, label, note=''):
    return {'id': f'sections-{i}', 'claim': c, 'value': value, 'definition': definition, 'geography': geo,
            'window': window, 'source': source, 'url': url, 'accessed': ACC, 'label': label, 'note': note}


CLAIMS = [
    claim('halsted-painted', 'Halsted between 31st St and Pershing Rd has a painted (unprotected) bike lane today; '
          '26th-31st is buffered.', 'Bike Lane 31st-Pershing; Buffered Bike Lane 26th-31st',
          'Facility type in the city bike-route layer', 'Halsted St, 26th St-Pershing Rd',
          'Current bike network as published on the data portal', BIKE_SRC,
          BIKE, 'VERIFIED', 'The before drawing depicts the painted stretch (crash site 3234 S Halsted), not the whole 1.5 mi.'),
    claim('halsted-lanes', 'Halsted in Bridgeport has one general travel lane each way mid-block, with turn lanes '
          'added at major intersections.', '1 per direction mid-block',
          'OpenStreetMap lanes tags: lanes=2 on mid-block ways near 27th-31st St; 3-5 lane approaches (left|through|right) '
          'at 31st St and Pershing Rd', 'Halsted St, 26th St-Pershing Rd', 'OSM data as of 2026-12-04',
          'OpenStreetMap (ODbL), ways 1124214778, 1124214779, 1124214781, 435332284, 435331449',
          OSM + '1124214778', 'PARTIAL',
          'Crowd-sourced; the 3200 block itself has no lanes tag. Confirm with CDOT drawings. OSM data (c) OpenStreetMap contributors, ODbL.'),
    claim('halsted-parking-cut', 'The proposal removes parking from one side of Halsted; CDOT has not chosen the side.',
          'one side removed; side TBD', 'Press description of the proposal', 'Halsted St, 26th St-Pershing Rd',
          'Proposal released 2026-12-02', 'Chicago Sun-Times 2026-12-02 (CDOT staff quoted); Streetsblog; Tribune', SUN,
          'VERIFIED', 'The drawing keeps parking on the west side only because it has to pick one.'),
    claim('halsted-parking-today', 'Halsted has curb parking on both sides today.', 'both sides',
          'Inferred from "parking removed from one side" in press descriptions', 'Halsted St, 26th St-Pershing Rd',
          'Proposal released 2026-12-02', 'Chicago Sun-Times 2026-12-02', SUN, 'PARTIAL',
          'Inference, not a stated fact; may not hold on every block (bus stops, hydrants, turn bays).'),
    claim('halsted-travel-kept', 'Reported tradeoff on Halsted and 35th is parking on one side, not travel lanes.',
          'no lane removal reported', 'Absence of any travel-lane change in press descriptions of the proposal',
          'Halsted St and 35th St', 'Proposal released 2026-12-02', 'Sun-Times, Streetsblog Chicago 2026-12-02; '
          'research/traffic-emergency/findings.md', SUN, 'PARTIAL',
          'No source states how many travel lanes Halsted keeps; ask CDOT on Dec 10.'),
    claim('halsted-curb', 'The proposal converts Halsted\'s painted lanes (26th-Pershing) to curb-protected bike lanes.',
          'curb-protected', 'Proposal element description', 'Halsted St, 26th St-Pershing Rd',
          'Proposal released 2026-12-02', 'CDOT Connecting Bridgeport project page; Sun-Times; Streetsblog', CDOT,
          'VERIFIED', 'Placement of the bike lane relative to parking (curbside, parking outside) is drawn as typical '
          'CDOT practice, not from a published drawing.'),
    claim('door-zone', 'Riley O\'Neil was killed on 2026-06-05 after a parked car\'s door opened into the paint-only '
          'Halsted bike lane and he fell into the path of a semi.', '2026-06-05, 3200 block S Halsted',
          'Crash description in police statements as reported', '3200 block S Halsted St', '2026-06-05',
          'ABC7; Streetsblog Chicago 2026-06-06; Vision Zero fatality list', 'https://abc7chicago.com/post/riley-oneil-'
          'cdot-chicago-employee-known-bike-safety-work-killed-semi-crash-cycling-halsted-street-bridgeport/19248650/',
          'VERIFIED', 'Direction of travel conflicts across outlets (southbound vs northbound); the drawing does not '
          'depict the crash itself. Do not state his age.'),
    claim('35th-none', '35th St between Ashland and Halsted has no bike facility today; the existing 35th St bike lane '
          'starts at Halsted and runs east.', 'none', 'City bike-route layer segments on 35th St',
          '35th St, Ashland Ave-Halsted St', 'Current bike network as published on the data portal',
          BIKE_SRC, BIKE, 'VERIFIED'),
    claim('35th-lanes', '35th St travel-lane count between Ashland and Halsted is unconfirmed.', None,
          'OpenStreetMap lanes tags exist only at intersection approaches (left + 1 lane at Ashland; left + 2 at Halsted); '
          'mid-block ways untagged', '35th St, Ashland Ave-Halsted St', 'OSM data as of 2026-12-04',
          'OpenStreetMap (ODbL), ways 479991255, 435498971, 435345855, 435345856', OSM + '435345856', 'UNVERIFIED',
          'Drawn as "travel lane(s)" with the same count before and after.'),
    claim('35th-protected', 'The proposal adds about 1 mile of protected bike lanes on 35th St from Ashland to Halsted, '
          'removing parking from one side.', '1.0 mi', 'Proposal element description',
          '35th St, Ashland Ave-Halsted St', 'Proposal released 2026-12-02',
          'CDOT Connecting Bridgeport project page; Sun-Times; Streetsblog', SBC, 'VERIFIED', 'Side not chosen.'),
    claim('35th-bridge', '35th St crosses Bubbly Creek (South Fork of the Chicago River) on a bridge between Ashland '
          'and Halsted.', 'bridge between Ashland and Halsted', 'OSM bridge=yes way on W 35th St at about -87.657',
          '35th St, Ashland Ave-Halsted St', 'OSM data as of 2026-12-04', 'OpenStreetMap (ODbL), way 126547859',
          OSM + '126547859', 'VERIFIED', 'The drawing shows a typical block; the bridge section will differ.'),
    claim('emerald-oneway', 'Emerald Ave between 26th St and Pershing Rd is one-way southbound.', 'S',
          'oneway_dir field of Street Center Lines', 'Emerald Ave, 26th St-Pershing Rd', '2016 centerline edition',
          'Chicago Data Portal Street Center Lines (see basemap claims)', 'https://data.cityofchicago.org/d/pr57-gg9e',
          'VERIFIED'),
    claim('emerald-before', 'Emerald Ave today has two southbound lanes with parallel parking on both sides, and is '
          'unusually wide.', '2 lanes', 'Press description of existing conditions', 'Emerald Ave',
          'Proposal released 2026-12-02', 'Chicago Sun-Times 2026-12-02 (summarised fetch)', SUN, 'PARTIAL',
          'Single outlet; proposal.md notes lane details differ across sources.'),
    claim('emerald-after', 'The proposal cuts Emerald to one southbound lane, converts one side to back-in angle '
          'parking and adds curb bump-outs; CDOT says this adds spaces.', '2 -> 1 lanes',
          'Proposal element description', 'Emerald Ave, Pershing Rd-26th St', 'Proposal released 2026-12-02',
          'CDOT Connecting Bridgeport project page (via basemap agent); Sun-Times; Streetsblog', CDOT, 'PARTIAL',
          'Space counts and which side gets angle parking are not published.'),
]

SECTIONS = [
    {'id': 'halsted', 'title': 'A curb keeps car doors out of the bike lane',
     'caption': 'Today a parked car\'s door can swing into Halsted\'s painted lane, where Riley O\'Neil was doored and killed '
                'in June 2026. As drawn here, the bike lane sits at the curb behind a concrete island, so doors open onto concrete.',
     'note': 'CDOT has published no drawings: curbside placement, one travel lane each way and parking on the west side are '
             'assumptions. Parking stays on one side only; CDOT has not chosen which.',
     'lanes_before': {'general_per_direction': 1, 'bike': 'painted (buffered 26th-31st)', 'parking_sides': 2},
     'lanes_after': {'general_per_direction': 1, 'bike': 'curb-protected both sides', 'parking_sides': 1},
     'before_svg': 'sections/halsted_before.svg', 'after_svg': 'sections/halsted_after.svg',
     'sources': [BIKE, OSM + '1124214778', SUN, SBC, CDOT], 'label': 'PARTIAL',
     'claims': ['sections-halsted-painted', 'sections-halsted-lanes',                 'sections-halsted-curb', 'sections-door-zone', 'sections-halsted-parking-cut', 'sections-halsted-parking-today',
                'sections-halsted-travel-kept']},
    {'id': '35th', 'title': '35th St west of Halsted gets protected bike lanes',
     'caption': 'Between Ashland and Halsted, 35th has no bike lane today, and CDOT says speeds up to 70 mph have been '
                'recorded. The proposal adds protected lanes in both directions and removes parking from one side.',
     'note': 'Travel-lane count is unconfirmed, so it is drawn the same before and after. The side losing parking is not '
             'chosen, and the Bubbly Creek bridge will differ from this typical block.',
     'lanes_before': {'general_per_direction': None, 'bike': 'none', 'parking_sides': 2},
     'lanes_after': {'general_per_direction': None, 'bike': 'protected both sides', 'parking_sides': 1},
     'before_svg': 'sections/35th_before.svg', 'after_svg': 'sections/35th_after.svg',
     'sources': [BIKE, OSM + '435345856', SUN, SBC, CDOT], 'label': 'PARTIAL',
     'claims': ['sections-35th-none', 'sections-35th-lanes', 'sections-35th-protected', 'asks-35th-speed',
                'sections-35th-bridge']},
    {'id': 'emerald', 'title': 'Emerald trades one travel lane for angle parking',
     'caption': 'Emerald goes from two southbound lanes to one, and one side switches to back-in angle parking, which CDOT says '
                'adds spaces to offset Halsted. Corner bump-outs shorten the walk across.',
     'note': 'Space counts and which side gets angle parking are not published; the drawing puts it on the west side.',
     'lanes_before': {'general_per_direction': 2, 'direction': 'southbound one-way', 'parking': 'parallel both sides'},
     'lanes_after': {'general_per_direction': 1, 'direction': 'southbound one-way',
                     'parking': 'back-in angle one side + parallel other side'},
     'before_svg': 'sections/emerald_before.svg', 'after_svg': 'sections/emerald_after.svg',
     'sources': ['https://data.cityofchicago.org/d/pr57-gg9e', SUN, SBC, CDOT], 'label': 'PARTIAL',
     'claims': ['sections-emerald-oneway', 'sections-emerald-before', 'sections-emerald-after']},
]


def main():
    os.makedirs(OUT_SVG, exist_ok=True)
    files = {'halsted_before': halsted_before, 'halsted_after': halsted_after, '35th_before': th35_before,
             '35th_after': th35_after, 'emerald_before': emerald_before, 'emerald_after': emerald_after}
    for name, fn in files.items():
        with open(os.path.join(OUT_SVG, f'{name}.svg'), 'w') as f:
            f.write(fn())
    for sct in SECTIONS:
        assert len(sct['title'].split()) <= 10, sct['title']
        assert sct['caption'].count('. ') + 1 <= 2 and ';' not in sct['caption'], sct['id']
        sct['illustrative_note'] = DISCLAIMER
    with open(OUT_DATA, 'w') as f:
        json.dump(SECTIONS, f, indent=1)
    with open(OUT_CLAIMS, 'w') as f:
        json.dump(CLAIMS, f, indent=1)
    print('wrote', len(files), 'svgs,', len(SECTIONS), 'sections,', len(CLAIMS), 'claims')


if __name__ == '__main__':
    main()
