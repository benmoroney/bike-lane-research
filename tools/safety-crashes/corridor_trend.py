#!/usr/bin/env python3
"""Crashes / injuries / KSI by year on the two proposed protected-lane corridors, from the
Chicago Traffic Crashes dataset (85ca-t3if), using address ranges:
  Halsted:  S HALSTED ST, 2600-3999 (26th St to Pershing Rd)
  35th:     W 35TH ST, 800-1599 (Halsted to Ashland)
Crash-level KSI = injuries_fatal + injuries_incapacitating (people in the crash).
Data are citywide-complete from Sept 2017; 2026 is year-to-date.
Usage: python corridor_trend.py OUTDIR"""
import json, sys, urllib.parse, urllib.request, csv
B = "https://data.cityofchicago.org/resource/85ca-t3if.json?"
CORR = {
 "Halsted 26th-Pershing": "street_name='HALSTED ST' AND street_direction='S' AND street_no between 2600 and 3999",
 "35th Halsted-Ashland": "street_name='35TH ST' AND street_direction='W' AND street_no between 800 and 1599",
}
def q(where):
    p = {"$select": "date_extract_y(crash_date) as yr, count(*) as crashes, sum(injuries_total) as inj,"
                    " sum(injuries_fatal) as fatal, sum(injuries_incapacitating) as serious,"
                    " sum(case(first_crash_type='PEDALCYCLIST',1,true,0)) as bike_crashes,"
                    " sum(case(first_crash_type='PEDESTRIAN',1,true,0)) as ped_crashes",
         "$where": where + " AND crash_date >= '2018-01-01'", "$group": "yr", "$order": "yr"}
    return json.load(urllib.request.urlopen(B + urllib.parse.urlencode(p), timeout=120))
out = sys.argv[1]
rows = []
for name, w in CORR.items():
    for r in q(w):
        rows.append({"corridor": name, **r})
with open(f"{out}/corridor_trend_2018_2026.csv", "w", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0].keys())); wr.writeheader(); wr.writerows(rows)
for r in rows: print(r)
