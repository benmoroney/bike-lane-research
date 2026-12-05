"""Merge report/web/claims/*.json into report/web/data/claims_all.json for the page's citations.

Run: .venv/bin/python tools/web/build_claims.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "report" / "web"
FIELDS = ["id", "claim", "value", "definition", "geography", "window", "source", "url", "accessed", "label", "note"]
out, seen = [], set()
for f in sorted((ROOT / "claims").glob("*.json")):
    data = json.loads(f.read_text())
    if isinstance(data, dict):
        data = data.get("claims") or next(v for v in data.values() if isinstance(v, list))
    for c in data:
        if not isinstance(c, dict) or c.get("id") in seen:
            continue
        seen.add(c["id"])
        row = {k: c.get(k) for k in FIELDS}
        row["area"] = f.stem
        out.append(row)
(ROOT / "data" / "claims_all.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
print(len(out), "claims from", len(list((ROOT / "claims").glob("*.json"))), "files")
