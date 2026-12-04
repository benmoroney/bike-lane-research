import sys, re, cv2, pytesseract, numpy as np
from pytesseract import Output
NAMES = set(w.lower() for w in """Mary Bridget OHare O'Hare Andrew Mack Ross Valenti Dave Santiago Michael Murray David Nonato
Robert Hague Julie Sawicki Giorgio Munizzo Nick Tassone Jessica Fong Jenna Rebekkah Fab Riv Ed Kochaney
Chris Buie-Gentry Buie Gentry Jacky Liu Ernie Prohaska Sean Chambers Bubba Gonzalez Gyro Morenopopolis Sharon Seleb Kodi
Vanderpoel Matthew Stuikys Janice Devon Valenzuela Matt O'Heir OHeir Hunter Heyman Abby Davis Maryann Wells Molina Liv Bizz
Sara Josephina Angelique Opsenica Sarah Winblad Ben Moroney pickledburner007 jeanbeeean chloebcanderson
lumberjackvalentine mattfromchicago rios_world nonniesonthegram deadmansreach tahdig.pictures""".split())
ORGS = {"bikegridnow","11thwardipo","bridgeportenviros","chicagosuntimes"}
TIME = re.compile(r"^(\d+[hdmw]|\d+(min|hr)s?)$")

def blur(img, x0, y0, x1, y1):
    h, w = img.shape[:2]
    x0, y0, x1, y1 = max(0,int(x0)), max(0,int(y0)), min(w,int(x1)), min(h,int(y1))
    if x1 <= x0 or y1 <= y0: return
    roi = img[y0:y1, x0:x1]
    small = cv2.resize(roi, (max(1,(x1-x0)//18), max(1,(y1-y0)//18)), interpolation=cv2.INTER_LINEAR)
    img[y0:y1, x0:x1] = cv2.GaussianBlur(cv2.resize(small, (x1-x0, y1-y0), interpolation=cv2.INTER_NEAREST), (31,31), 0)

def lines(img):
    d = pytesseract.image_to_data(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), output_type=Output.DICT)
    L = {}
    for i, t in enumerate(d["text"]):
        if not t.strip(): continue
        k = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
        L.setdefault(k, []).append((d["left"][i], d["top"][i], d["width"][i], d["height"][i], t.strip()))
    out = [sorted(v) for v in L.values()]
    return sorted(out, key=lambda v: (min(w[1] for w in v), v[0][0]))

def is_blue(px):  # BGR link blue (FB/IG)
    b, g, r = [int(c) for c in px]
    return b > 170 and r < 140 and b - r > 70

def blue_run(img, y0, y1, x_start):
    """(start, end) x of a leading blue text run (mention) within ~260px of x_start."""
    h, w = img.shape[:2]
    band = img[max(0,y0):min(h,y1), x_start:w].astype(int)
    m = (band[:,:,0] > 150) & (band[:,:,0] - band[:,:,2] > 50) & (band[:,:,0] - band[:,:,1] > 30)
    cols = m.any(axis=0)
    idx = np.flatnonzero(cols)
    if len(idx) == 0 or idx[0] > 260: return None
    start = idx[0]; end = start; gap = 0
    for c in range(start, len(cols)):
        if cols[c]: end, gap = c, 0
        else:
            gap += 1
            if gap > 30: break
    rows = np.flatnonzero(m[:, start:end+1].any(axis=1))
    return x_start + start - 4, x_start + end + 6, y0 + rows[0], y0 + rows[-1]

def redact(path, out, kind):
    img = cv2.imread(path); h, w = img.shape[:2]
    S = w / 920.0
    def B(x0, y0, x1, y1): blur(img, x0*S, y0*S, x1*S, y1*S)
    if kind == "fb":
        B(100, 160, 640, 260)                 # post author avatar + name
    if kind == "ig":
        B(0, 250, 920, 630)                    # stories bar + post author
    if kind == "ig2":                          # no stories bar: keep headline
        kind = "ig"
    if kind == "ig":
        B(15, 1800, 150, 1920)                 # own avatar
    B(20, 1810, 720, 1915) if kind == "fb" else None   # "Comment as <name>"
    L = lines(img)
    for i, ln in enumerate(L):
        toks = [t[4] for t in ln]
        tidx = next((j for j, t in enumerate(toks) if TIME.match(t.strip("·.")) and j > 0), None)
        if tidx is None or tidx > 7: continue
        nxt = toks[tidx+1] if tidx + 1 < len(toks) else ""
        if nxt and not re.match(r"^(·|-|\*|Author|by|Edited|[^A-Za-z0-9]+)$", nxt): continue
        tt = ln[tidx]; th = tt[3]
        y0 = tt[1] - int(0.45 * th); y1 = tt[1] + th + int(0.45 * th)
        name_toks = [t for t in ln[:tidx] if t[4] not in "·"]
        if not name_toks: continue
        if kind == "ig" and len(name_toks) == 1 and name_toks[0][4].lower() in ORGS: continue
        x0 = name_toks[0][0] - 6; x1 = max(t[0]+t[2] for t in name_toks) + 6
        blur(img, x0, y0, x1, y1)
        # avatar to the left of the header
        blur(img, max(0, x0-135), y0-22, x0-6, y0+105)
        # mention at start of the next text line (geometric band below header)
        tb = tt[1] + th
        ny0, ny1 = tb + int(0.2 * th), tb + int(2.6 * th)
        r = blue_run(img, ny0, ny1, max(0, x0 - 4))
        if r: blur(img, r[0], r[2] - int(0.35 * th), r[1] + int(0.5 * th), r[3] + int(0.35 * th))
    for ln in L:                       # known private names anywhere
        for (x, y, tw, tht, t) in ln:
            if t.strip("@.,:;!?'\"()").lower() in NAMES:
                blur(img, x - 8, y - int(0.4*tht), x + tw + 10, y + tht + int(0.4*tht))
    for ln in L:                       # any @handle (not orgs)
        for (x, y, tw, tht, t) in ln:
            if t.startswith("@") and t.strip("@.,:").lower() not in ORGS:
                blur(img, x - 8, y - int(0.4*tht), x + tw + 10, y + tht + int(0.4*tht))
    cv2.imwrite(out, img)

if __name__ == "__main__":
    redact(sys.argv[1], sys.argv[2], sys.argv[3])
