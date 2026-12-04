#!/usr/bin/env python3
"""Run data/processed/corridors/pending_soda_queries.txt and write a tidy CSV:
corridor, subset (all | ped_bike), year, crashes, ksi_crashes, deaths, serious_inj.
Reads SODA_APP_TOKEN from .env via tools/chicago-data-mcp/soda.py."""
import csv, json, sys, urllib.request
sys.path.insert(0, 'tools/chicago-data-mcp'); import soda  # loads .env
src = 'data/processed/corridors/pending_soda_queries.txt'; out = 'data/processed/corridors/corridor_crashes_by_year.csv'
rows, name, n = [], None, 0
for line in open(src):
    line = line.strip()
    if line.startswith('#'):
        name = line[1:].split('(')[0].strip(); n = 0; continue
    if not line.startswith('http'): continue
    subset = 'all' if n == 0 else 'ped_bike'; n += 1
    if name.startswith('citywide'):
        continue  # whole-city aggregate times out; citywide control comes from u6pd-qa9d instead
    try:
        res = soda._get(line)
    except Exception as e:
        print('FAILED', name, subset, e, file=sys.stderr); continue
    for r in res:
        rows.append({'corridor': name, 'subset': subset, **r})
cols = ['corridor', 'subset', 'yr', 'crashes', 'ksi_crashes', 'deaths', 'serious_inj']
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
print('wrote', out, len(rows))
