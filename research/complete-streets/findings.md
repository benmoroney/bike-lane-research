# Complete Streets results: Chicago and elsewhere (slug: complete-streets)

Accessed 2026-12-04 by the coordinator. City pages were read in the built-in browser; crash data was queried from data.cityofchicago.org.

## 1. Summary

**Citywide (CDOT Complete Streets 2025 Highlights page) — VERIFIED, CDOT's own claims**
- Traffic deaths in 2024 were **30% below the 2021 peak**, against a **9% drop nationwide**.
- Serious injuries in 2024 were **18% below 2021**, the lowest since 2012.
- Chicago now has 500+ miles of bikeways, about 70 miles of them protected. Over 100 miles were built in 2023-2025.
- The fatality list (research/vision-zero) agrees: 186 deaths in 2021, 100 in 2025.

**Grand Ave, Chicago Ave to Damen (built summer 2024): VERIFIED as CDOT reports it**
- Changes: protected bike lanes, bus boarding islands, refuge islands, raised crosswalks.
- **Zero severe crashes since installation**, against about 4 a year before (crash data through 2025-11-11).
- Injuries down 13%; bike riding up 52%.
- 1.7× fewer injuries than the untreated segment from Damen to Ogden.
- Caveat: the before/after window is short and the numbers are small.

**Long Ave greenway: VERIFIED as CDOT reports it**
- A one-way conversion at Addison plus traffic calming produced a **97% drop in the share of drivers going over 20 mph**.
- This is the closest Chicago comparison for the proposed **Union Ave greenway**.

**35th St speeds: VERIFIED**
- CDOT's Connecting Bridgeport page says speeds of **up to 70 mph** have been recorded on 35th.

**Our own corridor before/after check — mixed, and important not to overclaim**
- Method: CPD crash reports in a 50 m buffer around each corridor (`data/processed/corridors/corridor_crashes_by_year.csv`). Full citywide coverage starts in 2018, so only corridors built after that have a "before" period.
- **Milwaukee Ave, Western to California (2020):** crashes averaged 100 a year in 2018-19 and 83 a year in 2021-25, **−17%**. Citywide crashes fell only 7% over the same periods. Severe crashes stayed flat (2.0 → 2.2 a year), too few to show a trend.
  - CDOT's poster figure of −56% crashes has no stated time window and is **not reproduced** by this check.
- **Clark St, Hollywood to Devon** (flex posts in 2021, concrete curb in 2023): crashes rose from 122 to 148 a year when comparing 2021-22 with 2024-25 (+21%), while the city was +2%.
  - This is inconclusive: the "before" period already had the 2021 posts.
- **Bottom line:** on a single 1-2 mile corridor, severe crashes number only a handful a year, so year-to-year noise swamps any effect. The strongest evidence is aggregate and multi-site: CDOT's network-wide results, NYC DOT's 100+ mile study, and the research literature. Do not promise Halsted-specific percentages.

**Elsewhere**
- **NYC DOT, "Safe Streets for Cycling" (2021): PARTIAL** (read via search). Protected lanes cut cyclists' injury risk by **34%** on streets where they were installed; conventional lanes cut it by 32%. A separate DOT analysis found pedestrian injuries fell about 22% on streets with bike lanes.
- **Hoboken, NJ: VERIFIED.** The city went 7 years without a traffic death (city release, 2024-01-31) and 9 years per Planetizen (2026-06). Its approach includes daylighting (no parking near crosswalks), lower speed limits and signal timing. It is several measures at once, so no single measure can be credited.

**Counterpoints to note**
- CDOT's own 2026 economic study flagged Ewing (crash costs +63%, needs verification) and Clybourn (sales tax down).
- 18th St protected-lane elements are being removed by aldermanic request (Streetsblog, 2025-12).
- Some 2025 West Side crash declines also coincided with curb extensions and raised crosswalks, not bike lanes alone.

## 2. Sources
- CDOT Complete Streets 2025 Highlights: https://www.chicago.gov/city/en/sites/complete-streets-chicago/home/featured-projects-and-innovations/CompleteStreets2025Highlights.html
- Grand Ave project page: https://www.chicago.gov/city/en/sites/complete-streets-chicago/home/featured-projects-and-innovations/projects0/GrandAveChicagotoOgden.html
- Connecting Bridgeport project page and project list: https://www.chicago.gov/bridgeport2027
- NYC DOT, Safe Streets for Cycling (2021): https://www.nyc.gov/html/dot/downloads/pdf/safe-streets-for-cycling.pdf
- Hoboken release (2024-01-31): https://hobokennj.gov/news/city-of-hoboken-reaches-new-vision-zero-milestone-seven-consecutive-years-without-a-traffic-death
- Streetsblog Chicago, crash report summary (2025-11-25): https://chi.streetsblog.org/2025/11/25/key-findings-from-cdots-annual-chicago-traffic-crashes-report

## 3. Data produced
- `tools/corridors/run_pending.py` → `data/processed/corridors/corridor_crashes_by_year.csv`: 10 corridors, 2016-2026, all crashes and ped/bike crashes.
  - The Archer ped/bike query failed with a 503 error; rerun it.
- The citywide crash counts used as the control were queried separately (crashes dataset, count by year).

## 4. Notes for CDOT and Lee
- **The Connecting Bridgeport glossary page has copy-paste errors.**
  - "Protected bike lane" is defined as shared-lane markings.
  - "Back-in angle parking" is defined as bike parking.
  - "Neighborhood greenway" repeats the contraflow definition.

  Opponents could point to these as sloppiness. Ask CDOT to fix them before Dec 10.
- **The project page does not mention parking removal.** That detail comes only from CDOT staff quotes in the press. Ask CDOT to put it, with counts, on the page.
