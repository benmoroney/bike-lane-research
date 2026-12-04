# Vision Zero Chicago: plan, pre/post data, and the 11th Ward (slug: vision-zero)

Accessed 2026-12-04, by the coordinator. The data comes from running queries against data.cityofchicago.org (works locally). chicago.gov PDFs could not be fetched: the site blocks scripted access, so plan text comes from search results and news.

## 1. Summary
- **The plan: VERIFIED.** "Vision Zero Chicago Action Plan 2017-2019" was released June 2017 under Mayor Emanuel. It set a goal of eliminating traffic deaths and serious injuries by **2026**, with interim targets for 2020: **-20% deaths and -35% serious injuries**. The plan period has now ended (it was a 2026 goal). Sources: Block Club 2026-02-23, Sun-Times 2025-08-25, search results quoting the plan PDF.
- **The goal was missed: VERIFIED.** CDOT's own Vision Zero fatality list (gzaz-isa6, pulled 2026-12-04) shows:
  - 120 deaths in 2019, 153 in 2020, **186 in 2021 (the peak)**, 160 in 2022, 136 in 2023, 130 in 2024, **100 in 2025**.
  - **92 in 2026** through Oct 28 (the list's latest update).
  - 2025 is **46% below the 2021 peak**. Block Club calls it the lowest since 2016.
- **The 2020 interim targets were missed: VERIFIED.**
  - 2020 deaths (153) were *higher* than in 2019.
  - People killed or seriously injured citywide fell only about 8% from 2018 to 2020 (CPD people data), far short of -35%.
- **"Pre vs post", the honest version:**
  - Chicago's crash dataset only has complete citywide coverage from **Sept 2017**, the same time the plan began. So there is no clean "before Vision Zero" baseline in city data.
  - The Sun-Times (2025-08-25) says 2017 had about 127 deaths (2024's 109 was "18 fewer than 2017").
  - Sources count deaths differently: the Sun-Times counts 109 for 2024, the Vision Zero list 130.
  - Conclusion: deaths are now below their 2017 level. The improvement came mostly in **2024-2026**, after the pandemic spike.
- **The 11th Ward tracked the city.** People killed or seriously injured, indexed to the 2018-19 average = 100:

  | Year | Citywide | 11th Ward | Bridgeport |
  |---|---|---|---|
  | 2024 | 79 | 58 | 59 |
  | 2025 | 70 | 78 | 65 |
  | 2026 YTD | 67 | 51 | 65 |

  Chart: `data/processed/vision-zero/01_ksi_index_city_ward.png`. The ward's numbers are small (20-44 people a year), so they jump around from year to year.
- **What CDOT credits for the drop: PARTIAL.** Block Club (2026-02-23) quotes CDOT's David Smith. Complete Streets work in 2024-2025 included:
  - "2,100+ refuge islands, curb extensions, raised crosswalks, bus boarding islands, and bus bulbs"
  - "90+ miles of bikeways and bus lanes"

  CDOT says KSI fell 47% on protected-lane corridors vs 27% citywide; see safety-crashes. The method is still unpublished.
- **The funding cliff: VERIFIED as reported.** The Capital Improvement Program shows Complete Streets and Vision Zero bond funding going from about $40M (2026) to $19M (2028) to $6M (2029). Ald. La Spata and Active Trans cite these figures. The Office of Budget Management says the CIP is a planning document and later years simply aren't authorized yet (Block Club 2026-02-23).
- **State roads matter.** Per CDOT's 2024 crash report, cited by the Sun-Times, IDOT roads are 9% of city streets but had **45% of 2023 fatal crashes**. Whether Halsted, 35th or Archer in the ward are state routes has NOT been checked here.
- **Vision Zero list deaths inside the 11th Ward study box, 2020-2026:** 34 deaths. The list includes cause text from 2024 on. Notable entries:
  - **2026-06-05, 3234 S Halsted, cyclist: "UNIT 1 OPENED DOOR INTO BIKE LANE. PEDALCYCLIST SWERVED TO AVOID COLLISION AND WAS STRUCK BY UNIT 3."** This is Riley O'Neil, and it is the official city record.
  - 2025-05-16, 2151 S Ashland, pedestrian: right turn on red, struck in the crosswalk.
  - 2025-07-19, 2000 S Ashland, pedestrian: speeding driver overtook another vehicle and struck the pedestrian in the crosswalk.
  - 2025-11-02, 328 W 35th, 2 dead: a left-turning driver crossed into the oncoming lane.
  - 2023: five pedestrians killed on Cermak, Wentworth and Western in the study box (Chinatown/Armour Square edges).

## 2. Claims addressed
| # | Verdict | Evidence |
|---|---|---|
| 10 | **MOSTLY SUPPORTED** | Bridgeport community area (60), 2021-2025, CPD crash data:<br>• **3,747 crashes** (claim: 3,000+) ✔<br>• **68 people killed or seriously injured** (claim: 73)<br>• **4 under 18** (claim: 4) ✔<br>• **6 aged 65+** (claim: 9)<br>• **5 deaths** (claim: 7)<br>The differences are likely in method: CDOT may geocode differently, and age is missing in some records. The whole 11th Ward over the same years: 8,918 crashes, 160 KSI, 14 deaths (corrected 2026-12-04; 8,035/150 came from a clipped box). |
| 8/9 | VERIFIED (official) | The Vision Zero fatality list records the 2026-06-05 cyclist death at 3234 S Halsted as a dooring in the bike lane. |

## 3. Corridor data (proposal streets)
`data/processed/safety-crashes/corridor_trend_2018_2026.csv`, by address range. KSI = killed or seriously injured.
- **Halsted, 26th to Pershing:** about 110-175 crashes a year. 27 KSI people over 2018-2026, including 1 death (2026).
  - **Bike-involved crashes by year:** 7, 6, 3, 2, 2, **12, 8, 8, 12** (2018-2026). They tripled after 2022 as riding grew; compare the Divvy growth in research/divvy-ridership.
- **35th, Halsted to Ashland:** 25-49 crashes a year. 6 KSI people over 2018-2026, 0 deaths.
- **Caveat:** the street-address filter misses crashes coded only to the cross street. Treat these as lower bounds.

## 4. Data produced
- `data/processed/safety-crashes/crash_summary_2018_2026.csv`. Made by `tools/safety-crashes/crash_queries.py`, changed to use 10k pages and pull KSI people only.
- `data/processed/safety-crashes/ksi_by_year_{Bridgeport,Ward11,ArmourSquare,McKinleyPark,NearSouthSide}.csv`. Made by `tools/safety-crashes/summarize_ksi.py`.
- `data/processed/safety-crashes/corridor_trend_2018_2026.csv`. Made by `tools/safety-crashes/corridor_trend.py`.
- `data/processed/safety-crashes/vz_fatalities_raw.csv`: the full CDOT Vision Zero list (1,077 deaths, 2019 to Oct 2026).
- `data/processed/vision-zero/ksi_city_vs_ward_2018_2026.csv`, `01_ksi_index_city_ward.png`, `02_vz_deaths_by_year.png`.

## 5. Gaps
- Read the 2017 plan PDF directly for the 2012-2016 baseline. The search results quoted garbled figures: 533 deaths and 10,370 serious injuries, period unclear. Open it in a normal browser.
- Check whether the ward's Halsted, Archer or Cermak segments are on the 2018 High Crash Corridor list (HCC Framework Plan PDF).
- Find out whether CDOT has announced a successor plan ("Vision Zero 2.0"); nothing was found as of 2026-12-04.
- Get IDOT statewide crash data for the years before 2017, if a true pre-plan baseline is needed.

## 6. Update 2026-12-04: the 2017 Action Plan PDF (now in the repo at research/17_0612 VZ Action Plan_FOR WEB.pdf)
- **Baseline: VERIFIED.** IDOT 2010-2014, excluding expressways:
  - Killed: 120, 101, 122, 113, 98 (2010-2014). Total 554; average 111 a year.
  - Seriously injured: 1,844, 1,800, 1,826, 1,982, 2,028. Total 9,480; average 1,896 a year.
  - KSI rose 8% over 2010-2014.
- **Compared with the CDOT fatality list:** 2025 (100) is about 10% below the 2010-14 average. 2021 (186) was 68% above it. The two sources differ in definitions, so treat these comparisons as approximate.
- **High Crash Areas: VERIFIED.** There are 8, none covering the 11th Ward:
  1. Belmont-Cragin
  2. Austin
  3. Near Northwest Side
  4. West Side
  5. Near West Side
  6. Downtown
  7. Englewood
  8. Washington Park
- **High Crash Corridors: VERIFIED.** The plan lists 31 neighborhood corridors and 12 downtown corridors. None are in Bridgeport or Armour Square. The nearest are:
  - Western Ave/Blvd from 35th to Garfield (#20)
  - Roosevelt from Halsted to Michigan (#18)
  - Halsted, but only from Marquette (67th) to 79th (#26)
- The plan's 2020 targets were −20% deaths and −35% serious injuries, with elimination by 2026 (p. 6, 22).
