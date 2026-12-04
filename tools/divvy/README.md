# tools/divvy — reusable Divvy trip-data tools

Source: Divvy public trip data, https://divvy-tripdata.s3.amazonaws.com/ (bucket index XML lists files;
monthly zips `YYYYMM-divvy-tripdata.zip` from 2020-04, quarterly `Divvy_Trips_2019_Q*.zip`,
`Divvy_Trips_2020_Q1.zip`). License: Divvy Data License Agreement (Lyft / City of Chicago).

Raw zips and normalized parquet live in the shared scratchpad, NOT the repo:
- raw: `/tmp/claude-0/s/466528581480/scratchpad/divvy/*.zip`
- normalized: `/tmp/claude-0/s/466528581480/scratchpad/divvy/parquet/*.parquet` (one per zip)

Dependencies: `pip install pandas pyarrow matplotlib`.

## Steps
```bash
# 1) download (skips files that already exist; safe to rerun / share)
python3 -I tools/divvy/divvy_loader.py download /tmp/claude-0/s/466528581480/scratchpad/divvy --from 2019
# 2) normalize all zips to a common schema (skips parquet files already built)
python3 -I tools/divvy/divvy_loader.py normalize /tmp/claude-0/s/466528581480/scratchpad/divvy \
        /tmp/claude-0/s/466528581480/scratchpad/divvy/parquet --workers 3
# 3) study-area aggregates used by research/divvy-ridership
python3 -I tools/divvy/analyze_area.py /tmp/claude-0/s/466528581480/scratchpad/divvy/parquet \
        data/processed/divvy-ridership
python3 -I tools/divvy/make_charts.py data/processed/divvy-ridership
```

## Library use (e.g. White Sox game-day analysis)
```python
import sys; sys.path.insert(0, "tools/divvy"); import divvy_loader as dl
PQ = "/tmp/claude-0/s/466528581480/scratchpad/divvy/parquet"
# trips ending near Rate Field during the 2026 postseason window
df = dl.load(PQ, start="2026-09-30", end="2026-10-31", area=dl.SOX_PARK, how="end")
# custom area: list of (lat_min, lat_max, lng_min, lng_max) rectangles
df = dl.load(PQ, start="2021-10-01", end="2021-10-31",
             area=[(41.826, 41.834, -87.639, -87.629)], how="either",
             columns=["started_at","ended_at","start_station_name","end_station_name",
                      "start_lat","start_lng","end_lat","end_lng","member_casual","rideable_type"])
```
`load()` returns the normalized columns plus `start_in` / `end_in` booleans when `area` is given.
Pass `columns=` to save memory (started_at and lat/lng are added automatically when needed).

Predefined areas in `divvy_loader.py`:
- `STUDY_AREA` — Bridgeport + Armour Square + Chinatown approximation (two rectangles:
  39th/Pershing to the river, Ashland-ish (-87.665) to the Dan Ryan (-87.629), excluding State St / IIT stations; plus Chinatown east of Halsted up to 18th St,
  which excludes Pilsen).
- `BRIEF_BBOX` — the simple bbox lat 41.82–41.86, lng -87.665 to -87.625 (sensitivity check).
- `SOX_PARK` — ~500 m box around Rate Field (35th & Shields), includes Sox-35th Red Line station area.

## Normalized schema
`started_at, ended_at, duration_s, rideable_type (classic_bike/electric_bike/electric_scooter),
rideable_raw (original label, e.g. docked_bike; 'legacy' for 2019), member_casual,
start/end_station_id, start/end_station_name, start/end_lat, start/end_lng, gender, birthyear, src`

## Caveats (read before quoting numbers)
1. **2019 coordinates are imputed**: 2019 files have only station ids/names. Coordinates come from the
   median 2020 coordinates of the same numeric station id (fallback: same name). Coverage is printed
   during `normalize`; a few retired stations stay unlocated.
2. **`docked_bike` = classic bike** (2020–2023 label for casual riders' classic rides); mapped to
   `classic_bike`.
3. **Dockless e-bike/scooter endpoints are rounded to 2 decimals** (~1.1 km N–S, ~0.8 km E–W), so
   area membership for station-less trips is approximate. Station-based trips use exact coordinates.
4. Gender/birth year exist only through 2019 (Q1 2020 dropped them).
5. Trips are not routes: Divvy publishes no GPS paths. "Corridor candidates" in `analyze_area.py` are
   trips whose two endpoints both lie near a street line and are ≥ ~1 km apart along it, overlapping
   the study area — consistent with, not proof of, using that street.
6. No cleaning of very short (<60 s) or very long trips is applied (Divvy says it already removes
   trips < 60 s and staff trips); filter yourself if needed.
7. `electric_scooter` appears in the 2024 files (in the study area: 3.8% of 2024 trips); none in other years.
