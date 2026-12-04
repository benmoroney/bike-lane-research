<!-- Agent hand-back report, saved by coordinator. Source accessed 2026-12-04. -->

## Divvy ridership report (slug: divvy-ridership)

**I could not save research/divvy-ridership/findings.md.** The harness blocks subagents from writing report files, so the full findings are below. Please save them to that path. Everything else is on disk: the tools, the CSV aggregates and 4 PNG charts.

**Source:** Divvy public trip data, https://divvy-tripdata.s3.amazonaws.com/, accessed 2026-12-04. It covers Jan 2019 to Oct 2026; 202610 is the latest file. The 84 zips (1.5 GB) are in /tmp/claude-0/s/466528581480/scratchpad/divvy/. Converted copies with one common schema are in /tmp/claude-0/s/466528581480/scratchpad/divvy/parquet/, and the Sox agent can reuse them. I did not delete anything there.

**Definitions**
- **Study area:** two rectangles that approximate Bridgeport, Armour Square and Chinatown:
  - Lat 41.8225–41.848, lon -87.665 to -87.629 (Pershing Rd to the river, roughly Ashland to the Dan Ryan).
  - Lat 41.848–41.860, lon -87.6466 to -87.629 (Chinatown east of Halsted, up to 18th St; this leaves out Pilsen).
  - I left out the State St stations (IIT, Douglas, South Loop) on purpose.
- **Area trips:** trips that start OR end in the study area.
- **Sensitivity check:** the brief's simple bbox gives about 1.8x the counts with the same trend.

### 1. Summary
1. **Claim 1, winter riding: PARTIAL, and wrong about "4 months".**
   - The 4 busiest months (Jun–Sep) carry 52.6% of area trips (2021–2025 pooled). Apr–Oct carries about 80%, and Dec–Feb about 8.7%.
   - Average winter day in the area: 145 trips (winter 2023), 144 (2024), 111 (2025), 100 (2026). Summer runs about 460–525 per day.
   - So a winter day is 20–28% of a summer day, almost the same as citywide (20–27%).
   - From winter 2022 on, at most one winter day per season had fewer than 10 area trips.
   - What is true in the claim: July/August is about 6x January.
2. **Growth.** Area trips went from 59,572 (2019) to 99,848 (2021), 127,086 (2023) and a peak of 129,422 (2024). They fell to 107,483 (2025), and Jan–Oct 2026 is 108,803.
   - 2019 to 2024: area +126% (corrected 2026-12-04 from +117%: the Halsted & 21st edge station was counted only in 2019), citywide +53% (3.82M to 5.86M).
   - The area's share of citywide trips went from 1.56% (2019) to 2.22% (2023), then 1.88% (2026).
   - Jan–Oct 2026 vs Jan–Oct 2025: area +11.4%, city +14.7%.
3. **The 2025 dip is unexplained.** Jan–Oct area trips fell 17.5% from 2024 to 2025, while the city fell 5.4%.
   - The drop was broad across Bridgeport stations: Emerald & 31st starts went from 4,279 to 2,405, and Shields & 28th Pl from 2,440 to 991.
   - Chinatown's Wentworth & Cermak grew over the same period.
   - Pricing, fleet or station changes are possible causes but I have not verified any of them. Don't tie the dip to the bike-lane project.
4. **E-bikes.** E-bike share of area trips went from 0% (2019) to 34% (2021), 54% (2024) and 77% (Jan–Oct 2026). Citywide it is 72%.
5. **Members vs casual riders.** Members were 79% of area trips in 2019, 60–71% since 2022, and 60% in 2026. The area's casual share (40%) is now above citywide (36%).
6. **Short local trips (2025 to Oct 2026).**
   - Median straight-line distance is 2.1 km; 67% of trips are under 3 km. Median duration is 11 minutes.
   - Of trips starting in the area, 41% end in the area. The rest end in:
     - Loop / West Loop / South Loop north of Roosevelt: 20%
     - East of the Dan Ryan (South Loop, Bronzeville, IIT): 16%
     - Pilsen / UIC: 8%
     - South of Pershing: 3%
7. **Corridors (claim 15).** The top station pairs (both directions combined, 2024 to Oct 2026) follow the proposed corridors:

   | Corridor | Station pair | Trips |
   |---|---|---|
   | 31st St | Shields & 31st – Wentworth & 33rd | 2,791 |
   | 31st St | Emerald & 31st – Shields & 31st | 2,615 |
   | 35th St | Halsted & 35th – Wentworth & 35th | 1,831 |
   | 35th St | Wallace & 35th – Wentworth & 35th | 1,669 |
   | Halsted / Archer | Halsted & Archer – Morgan & 31st | 1,210 |
   | Halsted / Archer | Emerald & 31st – Halsted & Archer | 1,169 |
   | Chinatown | McCormick Place – Wentworth & Cermak | 1,417 |

   - I also counted trips whose start and end both line up along a corridor. This is a rough rule based on endpoints only; Divvy publishes no routes.
     - Halsted/Emerald: about 5,600–6,300 a year since 2021 and stable; 71% members, which looks like commuting.
     - 31st St: peaked at 9,097 (2023), then fell to 3,901 (2025).
     - 35th St: 3,800–5,900 a year, about half members and half casual, which fits ballpark use.
     - 26th St: small, 300–1,000 a year.
   - This method cannot tell Halsted from Emerald; they are about one block apart.
8. **Demographics (2019 only).** Divvy dropped gender and birth year after 2019.
   - Members on area trips: 23% female, 76% male (city: 25% / 75%).
   - Member ages skew younger than the city: 17% are 18–24 vs 9% citywide, probably IIT students.
   - About 60% of casual riders have no gender or age recorded.
   - Caveats: the data is self-reported, members only, pre-e-bike and pre-COVID, and has a known clump of default birth years. Use Census ACS for current demographics.

### 2. Seasonality table (area / city trips per day)

| Winter | Area trips/day | City trips/day | Area winter/summer | City winter/summer |
|---|---|---|---|---|
| 2019 (Jan–Feb only) | 43 | 3,381 | 0.155 | 0.192 |
| 2020 | 76 | 4,819 | 0.283 | 0.286 |
| 2021 (COVID, Feb cold snap) | 54 | 3,089 | 0.122 | 0.121 |
| 2022 | 100 | 5,188 | 0.195 | 0.201 |
| 2023 | 145 | 6,251 | 0.277 | 0.255 |
| 2024 | 144 | 6,507 | 0.275 | 0.270 |
| 2025 | 111 | 5,211 | 0.239 | 0.215 |
| 2026 | 100 | 5,331 | 0.201 | 0.196 |

Share of annual area trips by month (2021–2025 pooled): J 2.3, F 2.7, M 4.8, A 6.6, M 9.8, J 12.0, J 13.3, A 13.9, S 13.4, O 11.1, N 6.4, D 3.7 (%).

**No weather join:** the open-meteo and NOAA hosts were refused by the network proxy (403). A suggested follow-up is NOAA GHCN-D daily data for Midway (USW00014819) joined to `daily.csv`.

### 3. Annual table (area = starts or ends in study area)

| Year | Area trips | Citywide | Area share | Area e-bike share | Area member share |
|---|---|---|---|---|---|
| 2019 | 59,572 | 3,818,004 | 1.56% | 0% | 79.4% |
| 2020 | 58,192 | 3,541,683 | 1.64% | 14.1% | 66.0% |
| 2021 | 99,848 | 5,595,063 | 1.78% | 34.4% | 57.3% |
| 2022 | 114,643 | 5,667,717 | 2.02% | 50.7% | 64.2% |
| 2023 | 127,086 | 5,719,877 | 2.22% | 54.7% | 70.6% |
| 2024 | 129,422 | 5,860,621 | 2.21% | 53.9% (+3.8% scooter) | 67.6% |
| 2025 | 107,483 | 5,552,964 | 1.94% | 70.0% | 62.8% |
| 2026 (Jan–Oct) | 108,803 | 5,797,266 | 1.88% | 77.1% | 60.0% |

**For the Sox agent:** October 2026 had 15,564 area trips vs 13,238 in October 2025 (+17.6%). This may reflect the postseason; check against game days.

### 4. Files produced
**Tools** in /home/user/bike-lane-research/tools/divvy/:
- `README.md`: instructions and caveats.
- `divvy_loader.py`: downloads the files (skipping ones already there) and converts them all to one format. Its `load(parquet_dir, start, end, area, how='start|end|either|both', columns)` filters trips by area and date. It has preset areas `STUDY_AREA`, `BRIEF_BBOX` and `SOX_PARK`.
- `analyze_area.py`: builds the aggregates below.
- `make_charts.py`: draws the charts.

**Data** in /home/user/bike-lane-research/data/processed/divvy-ridership/ (1.2 MB):
- `monthly.csv`: trips by month, area scope, bike type and member/casual.
- `daily.csv`: trips per day, citywide and area.
- `seasonality_winter_vs_summer.csv`
- `od_pairs_by_year.csv`: station pairs with at least 20 trips a year.
- `top_od_pairs_2024_2026_undirected.csv`
- `corridor_candidates.csv`
- `destinations_of_area_trips_2025_2026.csv`
- `demographics_2019.csv`

**Charts** (same folder):
- `01_monthly_area_trips_by_biketype.png`
- `02_seasonality_share_by_month.png`
- `03_winter_vs_summer_daily_trips.png`
- `04_corridor_candidate_trips.png`

### 5. Gaps and pending queries
- **Study area is rectangles, not official boundaries.** Swap in the official polygons once data.cityofchicago.org is reachable:
  - Community areas: `https://data.cityofchicago.org/resource/igwz-8jzy.json?$where=community in('BRIDGEPORT','ARMOUR SQUARE','MCKINLEY PARK')`
  - 2023 ward: `https://data.cityofchicago.org/resource/p293-wvbd.json?ward=11`
  - Divvy stations: `https://data.cityofchicago.org/resource/bbyy-e7gq.json?$limit=2000`
- **E-bike locations are approximate.** For e-bike trips that don't start or end at a station, Divvy rounds coordinates to 2 decimals (about 1.1 km x 0.8 km). About 17–24% of 2024–26 trips lack a start or end station.
- **2019 station coordinates are borrowed** from the same stations in 2020 data (99.99% matched).
- **Divvy is not all cycling.** Private bikes aren't counted. Pair this with CDOT bike counters, and Strava Metro for actual street use.
- **The 2025 dip needs a check:** Divvy pricing and fleet announcements for 2025, and station changes at Shields & 31st, Shields & 28th Pl and Emerald & 28th.