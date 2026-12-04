"""Minimal Socrata (SODA) client for the Chicago Data Portal. Usable as a library or CLI.

CLI:
  python soda.py query 85ca-t3if "$select=count(*)&$where=crash_date>'2025-01-01'"
  python soda.py search "traffic crashes"
  python soda.py meta 85ca-t3if
  python soda.py pending research/   # run every ```soda block found in findings files
Credentials (optional, raise rate limits) are read from the environment or from the repo's .env file:
  SODA_KEY_ID + SODA_KEY_SECRET   (portal API key, sent as HTTP Basic auth), and/or
  SODA_APP_TOKEN                  (portal app token, sent as X-App-Token)
"""
import base64, json, os, re, sys, urllib.parse, urllib.request
from pathlib import Path

def _load_dotenv():
    """Load KEY=VALUE lines from the repo-root .env without overriding existing env vars."""
    env = Path(__file__).resolve().parents[2] / ".env"
    if not env.exists():
        return
    for line in env.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip("'\""))

_load_dotenv()

DOMAIN = "data.cityofchicago.org"
KNOWN = {
    "crashes": "85ca-t3if", "crash_people": "u6pd-qa9d", "crash_vehicles": "68nd-jvt3",
    "business_licenses": "r5kz-chrr", "311": "v6vf-nfxy",
}

def _get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    tok = os.environ.get("SODA_APP_TOKEN")
    if tok:
        req.add_header("X-App-Token", tok)
    kid, sec = os.environ.get("SODA_KEY_ID"), os.environ.get("SODA_KEY_SECRET")
    if kid and sec:
        req.add_header("Authorization", "Basic " + base64.b64encode(f"{kid}:{sec}".encode()).decode())
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)

def query(dataset, soql="", limit=None):
    """soql: either a '$select=...&$where=...' string or a full SoQL '$query' statement."""
    dataset = KNOWN.get(dataset, dataset)
    base = f"https://{DOMAIN}/resource/{dataset}.json"
    if soql and not soql.lstrip().startswith("$"):
        params = {"$query": soql}
        qs = urllib.parse.urlencode(params)
    else:
        parts = dict(urllib.parse.parse_qsl(soql.lstrip("?"), keep_blank_values=True))
        if limit and "$limit" not in parts:
            parts["$limit"] = str(limit)
        qs = urllib.parse.urlencode(parts)
    return _get(f"{base}?{qs}" if qs else base)

def search(text, limit=10):
    url = ("https://api.us.socrata.com/api/catalog/v1?" +
           urllib.parse.urlencode({"domains": DOMAIN, "q": text, "limit": limit}))
    res = _get(url)
    return [{"id": r["resource"]["id"], "name": r["resource"]["name"],
             "updated": r["resource"].get("data_updated_at"),
             "description": (r["resource"].get("description") or "")[:300]}
            for r in res.get("results", [])]

def meta(dataset):
    dataset = KNOWN.get(dataset, dataset)
    m = _get(f"https://{DOMAIN}/api/views/{dataset}.json")
    return {"id": dataset, "name": m.get("name"), "rows_updated": m.get("rowsUpdatedAt"),
            "columns": [{"field": c.get("fieldName"), "type": c.get("dataTypeName"),
                         "desc": (c.get("description") or "")[:150]} for c in m.get("columns", [])]}

PENDING_RE = re.compile(r"```soda\s+(\S+)\s+(.+?)```", re.S)

def run_pending(root):
    """Run fenced blocks like:
    ```soda 85ca-t3if
    $select=count(*)&$where=...
    ```
    found in markdown under root; writes results next to each file."""
    out = {}
    for md in Path(root).rglob("*.md"):
        for i, (ds, q) in enumerate(PENDING_RE.findall(md.read_text())):
            key = f"{md}#{i}"
            try:
                out[key] = {"dataset": ds, "query": q.strip(), "result": query(ds, q.strip())}
            except Exception as e:
                out[key] = {"dataset": ds, "query": q.strip(), "error": str(e)}
    return out

if __name__ == "__main__":
    cmd, *args = sys.argv[1:] or ["help"]
    if cmd == "query":
        print(json.dumps(query(args[0], args[1] if len(args) > 1 else ""), indent=1))
    elif cmd == "search":
        print(json.dumps(search(" ".join(args)), indent=1))
    elif cmd == "meta":
        print(json.dumps(meta(args[0]), indent=1))
    elif cmd == "pending":
        print(json.dumps(run_pending(args[0] if args else "research"), indent=1))
    else:
        print(__doc__)
