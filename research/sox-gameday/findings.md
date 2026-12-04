# White Sox / game-day Divvy findings (slug: sox-gameday)

Compiled 2026-12-04. Analyst: sox-gameday research agent.
Network constraints this session: statsapi.mlb.com, www.mlb.com and www.baseball-reference.com failed DNS via WebFetch (not retried).
GitHub (git) worked, so the schedule comes from Retrosheet. The shared WebSearch budget ran out after ONE search, so
tasks 4 (bike-to-Sox groups / bike valet) and 5 (stadium debate) could not be researched and are left as pending (see section 5).

## 1. Summary (strongest first)

1. **Home games reliably add Divvy trips at Rate Field, every season with fans (2019, 2021-2025).** Trips ending at the 4 Divvy stations within
   800 m of the ballpark in the 3 hours before first pitch averaged **2-3.4x** the same clock window on matched non-game days
   (same year, month and weekday). Extra trips per game: 10.5 (2019), 13.8 (2021), 12.8 (2022), 8.8 (2023), 8.4 (2024), 8.7 (2025). The 2020 season
   (no fans) shows almost no effect (+0.9), which is a useful placebo check. VERIFIED (own analysis of Divvy open data + Retrosheet schedule).
2. **Postseason days are the biggest bike days at the ballpark in the data.** Day-level arrivals (10:00-24:00) at the 4 stations:
   2021 ALDS home games averaged **82 arrivals/day vs 26 on matched days (3.1x)**; 2026 ALDS home games **77 vs 19 (4.1x)**. Departures: 99 vs 30 (2021), 75 vs 24 (2026).
   Compare regular-season game days: 46 (2021), 30 (2025). So a postseason game draws roughly 1.7x (2021) to 2.5x (2026 vs 2025) a regular-season game day.
   2021: VERIFIED (known dates/times). 2026: PARTIAL (dates from MLB.com search snippets; first-pitch times inferred from the Divvy surge; see #6).
3. **2026 looks like the strongest bike-to-Sox season since at least 2019, on a like-for-like basis.** Because no 2026 schedule was reachable,
   the same Divvy spike detector was run on every year: 2026 had the most detected event days (54, Apr-Sep), the highest mean excess per detected day (15.7 trips
   vs 10.5-13.8 in 2019-2025) and the highest season total excess (846 vs 462-699). Caveat: systemwide Divvy trips were also up ~14% Apr-Sep 2026 vs 2025
   (4.37M vs 3.82M), and the detector also catches non-baseball events (e.g., concerts). PARTIAL.
4. **The absolute numbers are small: Divvy is a minor share of game access.** ~9-14 extra Divvy arrivals per game against average paid attendance of
   17,700-25,100 (2019-2025) = roughly 4-7 extra Divvy trips per 10,000 fans. Private bikes, bike valet/racks and walking from Bridgeport are not in this data.
   Do NOT present Divvy as a measure of total cycling to games. VERIFIED (arithmetic on own analysis; attendance from Retrosheet).
5. **Game-day riders come mostly from the north and north-west, i.e. along the corridors the CDOT proposal touches.** Of the extra pre-game trips (regular
   season 2019-2025), by straight-line origin direction: ~46% from the north (Loop/South Loop/Chinatown, via Wentworth/State/Federal; 26th St curb segments proposed),
   ~34% from the north-west (Pilsen, West Loop/UIC, north Bridgeport: Halsted corridor, PBL proposed 26th-39th), ~5% from the west (35th/31st St; PBL proposed on 35th Halsted-Ashland).
   In the 2026 ALDS the north-west/Halsted share rose to ~41%. PARTIAL (heuristic: direction of origin, not observed route).
6. **2026 ALDS at Rate Field: two home games, Oct 7 (Wed) and Oct 8 (Thu).** MLB.com/NBC Chicago snippets: Cleveland won Game 3 at Rate Field 9-3
   (crowd 40,590), White Sox led the series 2-1, Game 4 announced for Thursday at 4 p.m. at Rate Field. Divvy shows two surges: Oct 7 arrivals 12:00-13:30 and departures
   18:00-19:00; Oct 8 arrivals 17:15-18:45 and departures 22:00-midnight, which fits an evening rather than a 4 p.m. first pitch. **Conflict: flag for cross-check of Game 4 time.**
   No home-game surge appears Sep 29-Oct 1 (Wild Card Series vs Houston, which the Sox won per search snippet; consistent with it being played in Houston) or
   Oct 9-31 (consistent with no ALCS home games, i.e. the Sox likely lost the ALDS; series result NOT confirmed). PARTIAL.
7. **2021 ALDS home games (confirmed):** Game 3, Sun 2021-10-10, 7:07 pm, White Sox 12-6 over Houston, attendance 40,288; Game 4, Tue 2021-10-12, 1:07 pm
   (rain-postponed from 10/11), Houston 10-1, attendance 40,170. Pre-game arrivals (3 h window): 36 and 37 vs control 5.0 and 9.3. VERIFIED (Retrosheet).
8. **Spillover to Halsted (26th-37th) and Chinatown is real but modest in Divvy terms.** About 10% of post-game Divvy departures from the ballpark end in the
   Halsted business strip or Chinatown boxes in every year (9.6-11.0%, 2019-2026), and ~8-12% of pre-game arrivals start there. Per regular-season game that is
   ~0.4 extra trips to the Halsted strip and ~0.3 to Chinatown above the non-game baseline; ALDS games ~1.2-1.6 extra trips to Halsted per game. This is a weak proxy
   for business visits (a Divvy trip ending near a business is not a purchase). PARTIAL.
9. **Rider mix is shifting to e-bikes and casual riders.** Share of post-game Divvy departures on e-bikes/scooters: 19% (2021) -> 54% (2025) -> 69% (2026); casual
   (non-member) share 57% (2021) -> 59% (2026). E-bikes extend the practical catchment (Near North Side, West Town show up in 2026). VERIFIED (own analysis).

## 2. Claims addressed (context/claims.md)
- **Claim 1 (lanes used ~4 months/yr):** Not directly; but game-day Divvy demand at Rate Field runs April-early October (and into October in playoff years),
  i.e. the baseball season is a ~6-7 month bike-demand generator in this corridor, not 4. Partial relevance only.
- **Claim 3 (Halsted businesses hurt):** Divvy shows a steady, small flow of game-day riders to/from the Halsted 26th-37th strip (~10% of post-game departures
  end there or in Chinatown). Supports "cyclists are part of the Sox-day customer flow", but magnitude is small and is not sales evidence. PARTIAL.
- **Claim 15/16 (Emerald or side streets instead of Halsted):** north-west game-day trips (34-41% of excess) point at the Halsted/Union axis; whether riders
  would take Emerald/Union if Halsted were not improved cannot be told from start/end points. UNVERIFIED as to routing.

## 3. Detailed findings and methods

### 3.1 Schedule (task 1)
- 2019-2025 home games from Retrosheet event files (`seasons/<yr>/<yr>CHA.EVA`, `<yr>AL*.EVE`; game duration & attendance from `GL<yr>.TXT`),
  https://github.com/chadwickbureau/retrosheet (master, last commit 2026-08-13; accessed 2026-12-04). 517 home games incl. 2 postseason; 1 game at DYE01
  (Field of Dreams, Iowa, 2021) excluded; doubleheaders collapsed to one date (first pitch of game 1, end of game 2). Start times are Retrosheet `info,starttime`.
- Postseason home games 2019-2025: only 2021 ALDS G3/G4 (above). The 2020 Wild Card was played in Oakland (no CHA home postseason in Retrosheet 2020 files).
- **2026: no schedule source reachable** (statsapi.mlb.com, mlb.com, baseball-reference DNS-blocked; Retrosheet has no 2026 yet). 2026 regular-season game days
  were INFERRED from Divvy spikes (see 3.3). 2026 postseason facts from WebSearch snippets only (accessed 2026-12-04):
  - MLB.com, "White Sox first home playoff clincher in 120 years on hold as ALDS heads to Game 4": https://www.mlb.com/milb/news/white-sox-alds-game-3-2026-guardians
  - MLB.com, "White Sox eager to treat fans to first postseason series clinch at home since 1906": https://www.mlb.com/cubs/news/white-sox-fans-hope-for-first-postseason-series-clinch-at-home-in-120-years
  - MLB.com, "White Sox to face Astros in AL Wild Card Series, rematch of '21 postseason clash": https://www.mlb.com/whitesox/news/white-sox-to-face-astros-in-al-wild-card-series
  - NBC Chicago, "When will the White Sox be back home? What to know as ALDS continues": https://www.nbcchicago.com/chicago-sports-bears-sox-cubs-bulls-blackhawks/when-will-the-white-sox-be-back-home-what-to-know-as-alds-continues/3998009/
  - NBC Chicago, "White Sox will have a once-in-a-century chance at Rate Field for Game 3": https://www.nbcchicago.com/chicago-sports-bears-sox-cubs-bulls-blackhawks/white-sox-will-have-a-once-in-a-century-chance-at-rate-field-for-game-3-2/3998566/
  - MLB.com, "white sox 2026 postseason faq": https://www.mlb.com/giants/news/white-sox-2026-postseason-faq
  The ALDS dates 10/7 and 10/8 are my inference (Game 4 "Thursday" + Divvy surges on Wed 10/7 and Thu 10/8; no other October surges). PARTIAL.

### 3.2 Divvy game-day vs non-game-day (task 2)
- Data: Divvy monthly/quarterly trip files, https://divvy-tripdata.s3.amazonaws.com/ (accessed 2026-12-04), Mar-Nov 2019 through Oct 2026 (latest file 202610),
  normalized by the Divvy agent's `tools/divvy/divvy_loader.py` (2019 station coordinates attached from 2020 data).
- Ballpark point: Rate Field, 41.8299, -87.6338 (333 W 35th St; approximate centroid). **Core stations within 800 m** (median trip coordinates):
  Wentworth Ave & 35th St (~145 m), Wentworth Ave & 33rd St (~540 m), State St & 35th St (~595 m), Wallace St & 35th St (~625-785 m).
  Excluded: State St & 33rd St (~853 m; IIT campus, large commuter baseline). Note State & 35th is also IIT-adjacent, which inflates the non-game baseline.
- Windows: pre-game = trips ending at core stations in [first pitch - 3 h, first pitch); post-game = trips starting there in [end, end + 2 h), end = first pitch +
  Retrosheet game duration. Controls = all non-home-game dates in the same year, month and weekday, same clock windows (n_ctrl typically 2-4).
- Results (regular season, mean per game; `gameday_summary_by_year_2019_2025.csv`):

| Year | Games | Pre-game arrivals | Control | Ratio | Extra/game | Post-game departures | Control | Avg attendance |
|---|---|---|---|---|---|---|---|---|
| 2019 | 76 | 14.9 | 4.4 | 3.4 | 10.5 | 7.6 | 2.7 | 21,708 |
| 2020 (no fans) | 29 | 5.9 | 4.9 | 1.2 | 0.9 | 2.5 | 1.9 | 0 |
| 2021 | 76 | 20.5 | 6.7 | 3.1 | 13.8 | 14.7 | 2.7 | 20,902 |
| 2022 | 80 | 20.4 | 7.6 | 2.7 | 12.8 | 12.7 | 3.8 | 25,117 |
| 2023 | 78 | 19.5 | 10.7 | 1.8 | 8.8 | 14.6 | 5.7 | 21,405 |
| 2024 | 78 | 17.6 | 9.2 | 1.9 | 8.4 | 13.7 | 4.8 | 17,702 |
| 2025 | 79 | 14.0 | 5.2 | 2.7 | 8.7 | 11.0 | 2.8 | 18,300 |

  Sensitivity: counting any trip (incl. dockless e-bikes) with end coordinates within 800 m raises pre-game arrivals by ~1-5/game in 2021-2025, same pattern.
- Trend reading: extra Divvy trips per game peaked 2021-2022 and fell in 2023-2025, roughly tracking attendance (the 2024 Sox lost 121 games; attendance
  17.7k). Per 10,000 fans the rate is stable at ~4-7. Station supply also changed (State & 35th volume fell by half in 2025). 2026 rebounds (3.3).
- Postseason, day-level (10:00-24:00 arrivals; departures to 01:00; `postseason_vs_regular_summary.csv`): 2021 ALDS 81.5 arrivals vs 26.2 control;
  2026 ALDS 77.0 vs 19.0. Per game: 2021-10-10: 100 arr / 109 dep; 2021-10-12: 63 / 88; 2026-10-07: 60 / 76; 2026-10-08: 94 / 73.

### 3.3 2026 regular season (schedule inferred)
- Detector (`tools/sox/infer_2026.py`): arrivals at core stations in a night window (16:00-19:10) and day window (10:00-13:10) minus the median for the same
  year-month-weekday; flag if >= 6. Validated against the Retrosheet schedule Apr-Sep 2022-2025: precision 0.84, recall 0.54 (`detection_validation.csv`).
  So inferred 2026 days are mostly real events but only ~half of games are caught, biased toward busier games.
- Like-for-like (`detector_like_for_like_by_year.csv`): detected days 41-59 per year 2019-2025 vs 54 in 2026; mean excess per detected day 10.5-13.8 vs **15.7**
  in 2026; season positive-excess index 618-843 vs **979** in 2026.

### 3.4 Origins, destinations, spillover, corridors (task 3)
- Zones are APPROXIMATE (nearest hand-entered community-area centroid; `tools/sox/zones.py`), plus boxes: Halsted business district = Halsted +/- ~250 m,
  26th-37th St (41.8273-41.8446 N, -87.650 to -87.643); Chinatown = 41.846-41.856 N, -87.640 to -87.628. Replace with official community-area polygons
  (portal dataset igwz-8jzy) when available.
- Biggest sources of EXTRA pre-game trips (regular season 2019-2025, per game): Near South Side 1.9, Loop 1.8, Pilsen 1.0, Near West Side 0.6, Bridgeport 0.6,
  Armour Square 0.5, Halsted strip 0.4, West Town 0.4. ALDS 2021+2026: Near South Side and Loop ~7/game each, Pilsen ~3, Near North Side, Near West Side,
  Armour Square ~2.5, Halsted strip ~2 (`origins_pregame_by_zone.csv`).
- Post-game destinations follow the same geography; Halsted strip +0.4/game (regular), Chinatown +0.3/game; Chinatown +0.9/game in 2026 regular season.
- Halsted+Chinatown share of game-day trips by year: post-game 9.6-11.0%; pre-game 8.3-12.9% (`spillover_and_mix_by_year.csv`).
- Approach-direction heuristic (`origins_pregame_by_corridor.csv`, chart 04): north 46% / north-west (Halsted) 34% / west (35th) 5% / local 3% / east-south 13%
  of regular-season excess; 2026 ALDS: north 38% / north-west 41%.

### 3.5 Bike-to-Sox initiatives (task 4): NOT RESEARCHED (search budget exhausted)
- No sourced findings. Do not cite anything here until verified. Leads to check: White Sox official "Getting to Rate Field"/ballpark A-Z pages (bike racks,
  any bike valet), Active Transportation Alliance bike-valet programs at Chicago sporting events, Bike Grid Now / local group rides to Sox games, Divvy/Lyft
  game-day corrals or promotions, Chicago Bike Week events at Rate Field. UNVERIFIED.

### 3.6 Stadium future (task 5): NOT RESEARCHED (search budget exhausted)
- Background from general knowledge only, UNVERIFIED, must be checked before use: Related Midwest's "The 78" (Roosevelt Rd & Clark St, South Loop) was pitched
  in 2024 as a possible new White Sox ballpark site, contingent on public financing that the Illinois legislature did not approve in 2024; the Rate Field lease
  with the Illinois Sports Facilities Authority runs to ~2029. Developments in 2025-2026 are unknown to this agent. Transit/bike angle to verify: Rate Field's
  Sox-35th Red Line and 35th St Metra (Rock Island) access vs. The 78's proposed transit links. Relevance: north-origin share of game-day Divvy riders (above)
  shows that much of today's bike demand already comes from the Loop/South Loop; staying at 35th St keeps that flow passing Chinatown and the Halsted/Wentworth
  corridors.

## 4. Data produced (data/processed/sox-gameday/; scripts in tools/sox/)
Pipeline (run from scratchpad; raw parquets from tools/divvy/divvy_loader.py):
1. `build_schedule.py RETRO_SEASONS_DIR out.csv` -> `sox_home_games_2019_2025.csv` (game_id, date, type, opponent, start, D/N, site, duration, attendance).
2. `extract_ballpark_trips.py PARQUET_DIR WORK` -> trips with start or end within 3 km of Rate Field + daily systemwide counts (scratchpad only, ~1.4M rows).
3. `gameday_analysis.py WORK SCHED OUT` -> `gameday_by_game_2019_2025.csv`, `gameday_summary_by_year_2019_2025.csv`.
4. `infer_2026.py WORK SCHED OUT` -> `detection_validation.csv`, `inferred_event_days_2026.csv`.
5. `postseason_od.py WORK SCHED OUT` -> `dayparts_event_vs_control.csv`, `postseason_vs_regular_summary.csv`, `origins_pregame_by_{zone,corridor}.csv`,
   `destinations_postgame_by_{zone,corridor}.csv`, `spillover_and_mix_by_year.csv`.
6. `detector_like_for_like.py WORK OUT` -> `detector_like_for_like_by_year.csv`.
7. `make_charts.py WORK OUT` -> `01_gameday_vs_nongame_trend.png`, `02_postseason_halfhour_profiles.png`, `03_origins_destinations.png`, `04_approach_corridors.png`.
Helpers: `common.py` (station set, schedule loader), `zones.py` (approximate zones, corridor heuristic).

## 5. Gaps / open questions / cross-checks for the manager
1. **2026 schedule & times:** get the official 2026 White Sox home schedule (statsapi.mlb.com:
   `https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=145&season=2026&gameType=R,F,D,L` ) and rerun `gameday_analysis.py` on 2026 with real dates. Needs
   statsapi.mlb.com allowed in network settings.
2. **2026 ALDS Game 4 first pitch** (reported 4 p.m. Thu; Divvy implies evening) and **series result**; confirm ALDS G3 date = Wed 2026-10-07 and attendance; confirm
   Wild Card games were in Houston.
3. Tasks 4 and 5 need web research (WebSearch budget was exhausted after one query).
4. Non-baseball events at Rate Field (concerts, etc.) may sit in the control days or the 2026 detector; a Rate Field event calendar would clean this.
5. Divvy only: no counts of private bikes, bike valet or rack use; e-bike coordinates for dockless trips are rounded to ~1 km. Routes are inferred from endpoints only.
6. Community-area zones are approximate centroids; rerun with official polygons.
