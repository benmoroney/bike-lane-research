<!-- Agent hand-back report, saved by coordinator. -->

The Divvy analysis (tasks 1–3) is done. Tasks 4 (bike-to-Sox groups and bike valet) and 5 (the stadium debate) were not researched: the shared web-search limit ran out after one search. MLB's stats API, mlb.com and baseball-reference all failed DNS lookup, so I used them once each and did not retry. The 2019–2025 schedule comes from Retrosheet's public GitHub repo. No 2026 schedule source was reachable, so 2026 regular-season game days are inferred from spikes in Divvy trips.

**Findings**
1. **Home games reliably add Divvy trips.** I counted trips ending at the 4 stations within 800 m of Rate Field in the 3 hours before first pitch. These were 1.8–3.4x the same window on matched non-game days (same year, month and weekday). That is about 9–14 extra trips per game in 2019 and 2021–2025.
   - The effect peaked in 2021–22 (+13.8 and +12.8 per game) and was +8–9 in 2023–25, roughly tracking attendance.
   - The 2020 no-fans season shows almost nothing (+0.9), which supports the method.
2. **Postseason days are the biggest bike days at the ballpark.** Counting all arrivals from 10:00 to 24:00:
   - 2021 ALDS home games: 82 a day vs 26 on matched days (3.1x).
   - 2026 ALDS home games: 77 a day vs 19 (4.1x).
   - Regular-season game days: 46 a day in 2021 and 30 in 2025. A playoff game draws roughly 1.7–2.5x a regular-season game.
3. **2026 looks like the strongest bike-to-Sox season since 2019.** I ran the same spike detector on every year for a like-for-like comparison. 2026 had the most extra trips per detected day (15.7, vs 10.5–13.8 before) and the highest season total (979, vs 618–843).
   - Systemwide Divvy trips were also up about 14% in April–September 2026.
   - Checked against the known 2022–25 schedules, the detector is right 84% of the time when it flags a day but finds only about half of games.
4. **Divvy is a small share of how fans get there.** It works out to about 4–7 extra Divvy trips per 10,000 fans. Private bikes, bike valet and walking are not in this data, so this should not be presented as total cycling to games.
5. **Postseason game dates:**
   - **2021 ALDS (confirmed from Retrosheet):** Game 3 on Sun 10/10 at 7:07 pm, Sox won 12-6 (attendance 40,288). Game 4 on Tue 10/12 at 1:07 pm, Houston won 10-1 (40,170).
   - **2026 ALDS (from search snippets):** Cleveland won Game 3 at Rate Field 9-3 (40,590) and the Sox led the series 2-1. Game 4 was announced for Thursday at 4 pm. Divvy shows surges on Wed 10/7 (midday) and Thu 10/8 (evening), so I inferred those as the two dates.
6. **Riders come mostly from the north and north-west.** Judged by the direction of each trip's starting point, not observed routes, the extra pre-game trips break down as:
   - About 46% from the Loop, South Loop and Chinatown (Wentworth/State; the proposal's 26th St curb segments).
   - About 34% from Pilsen, the West Loop and north Bridgeport. That is the Halsted corridor, where the proposal has protected lanes from 26th to 39th. It rose to about 41% in the 2026 ALDS.
   - About 5% from the west along 35th St, where protected lanes are proposed from Halsted to Ashland.
7. **Spending spillover is real but small in Divvy terms.** About 10% of post-game departures end on the Halsted strip (26th–37th) or in Chinatown, every year from 2019 to 2026. That is about 0.4 extra trips to Halsted and 0.3 to Chinatown per regular-season game, and about 1.5 to Halsted per ALDS game. A trip ending near a business is not a purchase, so this is a weak stand-in for business visits.
8. **The rider mix is shifting.** E-bikes made up 19% of post-game departures in 2021, 54% in 2025 and 69% in 2026. The share of non-member riders went from 57% to 59%.

**Conflicts and gaps to cross-check**
- **2026 Game 4 start time:** it was reported as 4 pm, but the Divvy surge points to an evening first pitch.
- **2026 ALDS result:** not confirmed. There is no home-game surge from Oct 9 on, which suggests no ALCS home games and therefore an ALDS loss.
- **2026 Wild Card:** no surge at Rate Field from Sep 29 to Oct 1, which fits the series against Houston being played in Houston.
- **Neighborhood labels are approximate:** each trip is assigned to the nearest hand-entered neighborhood center point. They should be rerun with the official community-area boundaries.
- **Task 5 background is unverified:** the note on The 78 site and the Rate Field lease (to about 2029) comes from general knowledge only.
- **To finish:** allow statsapi.mlb.com and rerun with the real 2026 schedule; the exact query is in the findings. Tasks 4 and 5 need a session with web-search budget.

Files are in /home/user/bike-lane-research:
- research/sox-gameday/findings.md (in the brief's format)
- data/processed/sox-gameday/: 4 PNG charts (01_gameday_vs_nongame_trend, 02_postseason_halfhour_profiles, 03_origins_destinations, 04_approach_corridors), plus 14 CSVs including sox_home_games_2019_2025.csv
- tools/sox/: the scripts; they reuse the Divvy agent's parquet files in the shared scratchpad
