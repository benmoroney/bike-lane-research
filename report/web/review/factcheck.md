# Fact check: report/web (agent 17, 2026-12-04)

Scope: every number, name, date and factual assertion in index.html, plus text that app.js prints from data files (concerns.json, asks.json, victims.json, sections.json, timeline.json, process.json). Checked against cited claim ids in data/claims_all.json and the underlying data files. All claim ids cited in index.html exist in claims_all.json.

AI-rewrite sites (bytewire.news, focalnews.org, memesita.com, crashdaily.com, news-usa.today, wisevoter.com): no URL from any of them in claims_all.json, data/*.json, claims/*.json, index.html or app.js. Pass.

## Must-fix

| # | Location | Problem | Correct value / source | Sev |
|---|---|---|---|---|
| 1 | #parking: "135 licensed businesses ... 60 of Halsted's 96 sit on the east side" | Stale counts. The cited claims say something else. | 145 locations (Halsted 105, 35th 40); Halsted east 65, west 40. `biz-total`, `biz-side`; data/businesses.json total/by_side | must-fix |
| 2 | concerns.json `business`: "hold 135 licensed business locations ... 138 in mid-2016 and 140 in mid-2026" | Same stale counts, and the trend numbers are wrong | 145 now; trend 149 (2016), peak 171 (2021), 150 (2026). `biz-total`, `biz-trend`; businesses.json trend | must-fix |
| 3 | concerns.json `business` mitigation "(60 of 96 Halsted locations are on the east side)"; asks.json `business-side`: "60 of 96 ... versus 36 on the west" | Stale | E 65 / W 40 of 105. `biz-side` | must-fix |
| 4 | concerns.json `business` headline: "6 Chicago bike-lane corridors matched or beat control streets" | Contradicts #money: sales tax trailed the control on 3 of 6. The source is a snippet-only PARTIAL claim that the PDF-read claims replace. | "Sales tax beat control on 3 of 6, trailed on 3 (Milwaukee, Clybourn, Ewing)". `econ-cdot-sales-split`; economics.json cdot_study | must-fix |
| 5 | concerns.json `traffic`: "No traffic counts for Halsted or 35th have been published" | False. #ops prints IDOT counts. | IDOT AADT 12,100 (Halsted) and 13,100 (35th), count year 2022; city camera count 13,579 at 29th-31st (2026). `traffic-halsted-aadt-idot`, `traffic-35th-aadt-idot` | must-fix |
| 6 | #oneil (Riley O'Neil): "he fell and was struck by a semi" | No source says "fell". The VZ text says he swerved to avoid the door; news says he was doored. process.json oneil.note: print only "doored, then struck by a semi". | "...opened a door into it, and he was struck by a semi" (drop "fell"; don't pick swerved vs. hit). `victims-05`, `proc-oneil` | must-fix |
| 7 | victims.json O'Neil `circumstance` (printed in #remember memorial): "riding north in the painted Halsted bike lane ... he swerved to avoid it" | Gives direction of travel, which outlets dispute, and uses the swerve version | Drop "north"; use "doored, then struck by a semi (VZ text: swerved to avoid the door)" | must-fix |
| 8 | 35th top speed: #ops "top recorded speed of 66 mph"; sections.json 35th caption "speeds up to 70 mph"; asks.json `speed-data` "reach 70 mph ... no speed study is public" | Inconsistent across sections; CDOT pages disagree. The asks "why" also reads as if CDOT published nothing, while #ops prints CDOT's 46% / 66 mph summary. | Use "up to 66-70 mph (two CDOT pages differ)" everywhere. `proc-35-speed` note, `asks-35th-speed`; process.json proposal.cdot_page_errors | must-fix |
| 9 | #evidence headline: "Milwaukee Ave got safer, Clark St got worse" | Neither is significant. Milwaukee net -10% (95% CI -23 to +4). Clark net +6.6% (CI -6 to +21) and +6.7% (CI -11 to +28). The only significant "worse" is Dearborn (+23%, CI +8 to +40). The other Milwaukee segment (California-Logan) is +15%. Clark has no citation. | e.g. "Results vary by street: Dearborn got worse, most changes are inside the noise". `corr_dearborn_kinzie_north_crashes`; corridors.json | must-fix |
| 10 | victims-03 URL (cited in #remember) `chicago.suntimes.com/crime/2026/11/06/electric-scooter-driver-67-killed-in-collision-with-speeding-suv-in-north-park` | The slug describes a different crash (67-year-old, North Park, speeding SUV). The claim is a 39-year-old hit by a CPD vehicle at Princeton & 32nd (Armour Square). The same URL is in victims.json news_urls. | Find the right Sun-Times URL, or cite CPD u6pd-qa9d only | must-fix |

## Should-fix

| # | Location | Problem | Correct value / source | Sev |
|---|---|---|---|---|
| 11 | Hero: "Halsted is protected north and south of Bridgeport"; #gap "North of 26th ... already has protected lanes"; asks `build-halsted`; app.js STEPS.gap note | `net-02` is PARTIAL. The northbound lane north of 26th was removed in Dec 2021 (riders signed to the sidewalk), and the page's own asks `viaduct-gap` and timeline say so. Some sections south of Pershing lacked barriers (Jan 2025). | Qualify: "protected lanes north of 26th (southbound; northbound removed under the viaduct in 2021) and south of Pershing". `net-02` note, `asks-viaduct-gap` | should-fix |
| 12 | #remember "24 people died ... since 2018" vs hero/#crashes "14 of them killed" (2021-25) | Readers can't reconcile the two. The memorial list shows 18 ward deaths in 2021-25 (VZ+CPD merge); 14 is CPD people FATAL only. crash_by_year ward11 deaths 2018-26 add up to 20, not 24. | Add one line: "14 counts CPD crash records; the memorial adds VZ-only deaths (18 in 2021-25)". `victims-01` note | should-fix |
| 13 | Masthead "CDOT proposal posted Dec 1, 2026"; concerns.json `process` "The proposal came out Dec 2, eight days before"; timeline 2026-12-02 | Release date differs across sections. No citation. | process.json: posted online Tue Dec 1 (Sun-Times), press Wed Dec 2. `hist-proposal` says 12-02. Pick one wording everywhere ("posted Dec 1, announced Dec 2") | should-fix |
| 14 | #ops traffic "only Union and Emerald drop from two lanes to one"; headline "Halsted keeps its travel lanes"; concerns `traffic` | "Only" is unsupported for 35th. IRIS codes 35th as 4 peak lanes with no rush-hour parking, and process.json proposal says CDOT's 35th plan removes the "rush-hour parking restrictions", which implies 35th loses its peak-hour lanes. | Add "35th may lose rush-hour lanes; CDOT has not published lane counts". `traffic-lane-removal` note, `traffic-35th-design-iris`, `traffic-emerald-union-lanes` (PARTIAL) | should-fix |
| 15 | #money: "At CDOT's cited ~$0.5M per mile, the Halsted lane is on the order of $0.75-1.2M" | $0.5M/mi x 1.5 mi = $0.75M only. $1.2M uses the $0.8M/mi 2016 31st St rate (Chicago Reader), not CDOT's figure, and WardWise is the source of the "CDOT" rate. | "At $0.5-0.8M per mile (undated CDOT estimate via WardWise; 2016 31st St cost)". `ops-cost-compare` def | should-fix |
| 16 | #money headline: "the curb costs less than one year of Halsted's serious crashes" | Stated as flat fact. It compares USDOT societal value (PARTIAL, our estimate, no safety effect applied) with a rough build cost for the Halsted segment only. The whole project has no published cost. | "the Halsted curb would likely cost less than USDOT's value of one year of its serious injuries (our estimate)". `ops-cost-halsted-ksi`, `ops-cost-compare` (both PARTIAL) | should-fix |
| 17 | #ops speed: "9 fatal or life-altering crashes there in 2021-25" | Attributed to CDOT, but our own pull shows 5 KSI crashes (6 people) on 35th Ashland-Halsted in 2021-25. The claim note asks for this check. | Add "our crash pull finds 5". crash_by_year.json 35th_ashland_halsted ksi 2021-25 = 1,1,0,0,3 | should-fix |
| 18 | #ops: "The #8 Halsted bus carries 16,586 riders a weekday" | Route-wide 2025 average, not the Bridgeport segment | "averaged 16,586 weekday riders route-wide in 2025". `traffic-bus8` | should-fix |
| 19 | #ops snow: "Snow requests for protected lanes hit 509 citywide last winter" | The 311 type also covers bridge sidewalks, and 509 includes duplicates | "509 requests (373 non-duplicate) of a type that also covers bridge sidewalks". `ops-snow-311-2526` | should-fix |
| 20 | concerns.json `snow`: "snow lingering for days after the early-December storm" vs #ops "the November 2025 storm" | Storm date conflicts | `ops-snow-uneven`: late-Nov 2025 storm (Nov 29), reported Dec 4. `asks-snow-uneven` ("early-December") looks wrong | should-fix |
| 21 | #ride: "then dipped 17% in 2025 before rising 11% in 2026" | The 2026 window is missing (partial year) | "+11% in Jan-Oct 2026 vs Jan-Oct 2025". `divvy-ytd-latest` | should-fix |
| 22 | #ride Sox: "The Halsted/Union direction carried 36% of the extra riders" | PARTIAL (heuristic straight-line origin direction) stated as fact. The app.js arc tooltip and STEPS.sox show 2019-25 shares (34%) next to this 2026 figure. | "Trips from the Halsted/Union direction (by origin, not route) were 36% of 2026's extra riders". `sox-approach-2026` | should-fix |
| 23 | #ops emergency: "no Chicago response-time study exists" | PARTIAL, based on absence within a ~15-search budget | "we found no Chicago response-time study". `ops-emerg-no-study` | should-fix |
| 24 | #evidence: "Halsted from Pershing to 59th is promising but only two years old" | No citation. Net -8%, CI -19 to +3 (not significant). | Cite `corr_halsted_pershing_59th_crashes` | should-fix |
| 25 | #rise: "More riders explain part of this; the street did not change." | Inference stated as fact, with no citation. The claim says only that the rise "coincides" with Divvy/e-bike growth and that exposure is not controlled. | "More riders likely explain part of this (not measured)". `crashes-04` note | should-fix |
| 26 | asks.json `language`: "Confirm and publish the survey and video in Chinese and Spanish" | The survey is already in Spanish and Traditional Chinese (process.json survey.languages), and app.js prints that in #act | Ask for the video and interpreters only | should-fix |
| 27 | #money: "That pot is shrinking: ... fell from $791M to $212M" | Ties the project's funding to the CIP line, but `ops-cost-funding` note says the bond issue is not confirmed. The OBM counter-figure ($424-430M) is omitted. | Soften: "The main bond line for safety projects fell ...; the budget office counts ~$430M from all sources". `ops-cost-cs-vz-cut` note | should-fix |
| 27a | Hero: "CDOT's plan would put a curb between bikes and traffic on Halsted ... and on 35th" | proposal.geojson types 35th as "protected", not curb-protected (Halsted is "curb-protected"). The cited ids cover only Halsted. | "a curb on Halsted ... and protected lanes on 35th" | should-fix |
| 27b | #ride headline: "People ride here in January: a winter day keeps 23% of summer's trips" | 23% is the Dec-Feb average (111.5/493.7). January alone is 87.5/day, about 18% (1/5.8). | "A winter day keeps about 23% of a summer day's trips" or "January: about 1/6 of a summer day". divvy.json season; `divvy-jul-aug-vs-jan` | should-fix |
| 27c | concerns.json / asks.json citing snippet-only claims (note: "re-check against full text before print") | These are printed as flat fact. Swap to the full-text twin: `asks-cfd-dearborn`->`ops-emerg-cfd-dearborn`, `asks-funding`->`ops-cost-funding`, `asks-cs-capital-cut`->`ops-cost-cs-vz-cut`, `asks-snow-cdot-clears`->`ops-snow-who`, `asks-lee-not-final`->`proc-lee-notfinal`, `asks-econ-study`/`asks-econ-clybourn`->`econ-cdot-*`. No twin, so attribute or hedge: `asks-archer-edits`, `asks-archer-sb-lane`, `asks-portland-traffic`, `asks-snow-24h`, `asks-snow-uneven`, `asks-prerogative`, `asks-daley-bridgeport` ("grew up in Bridgeport"), `asks-pre-request`, `asks-lanes-kept`. | Swap ids or add "reported by ..." | should-fix |
| 27d | asks.json `parking-counts`: "its project page does not mention parking removal" (+ `proxy-none` "no occupancy counts") | #parking prints CDOT's 35th page: occupancy 19%/29%, parking stays on one side. The claim covers only chicago.gov/bridgeport2027. | "the Connecting Bridgeport page does not mention it (the 35th St page does)"; drop or qualify `proxy-none`. `asks-page-no-parking`, `proc-35-parking-occ` | should-fix |

## Nits

| # | Location | Problem | Fix / source | Sev |
|---|---|---|---|---|
| 28 | #growth method: "There is no snapshot between Nov 2021 and Dec 2025 ... [net-08]" | Wrong citation. net-08 is the Jan 2021 method cross-check. | Cite `net-04`/`net-05` (windows) | nit |
| 29 | #growth: "Halsted from 26th to Pershing never changed" | 26th-31st went from painted to buffered in Dec 2014 (`net-03`). True within 2021-25 only. | "never got protection" | nit |
| 30 | #growth: "In the blocks around Bridgeport, protected lanes went from 4.1 to 11.7" | The bbox includes Pilsen, Chinatown and Bronzeville edges; no window in the sentence | "In the study area (incl. Pilsen/Bronzeville edges), Nov 2021-Dec 2025". `net-04` | nit |
| 31 | #ward: "Five of the injured or killed were children and 19 were 65 or older" | 10 ages unknown, so both are floors | "at least 5 ... at least 19". `crashes-17` | nit |
| 32 | #neighbors: "In the 11th Ward, 6,295 workers (21.5%)" | The ward is approximated by 18 tracts | "11th Ward (approx.)". `census-wbt-ward11` | nit |
| 33 | #ride: "June-September carries 53%" / "23% of summer's trips" | No window given | "2021-25 pooled". `divvy-jun-sep-share`, `divvy-winter-summer-ratio` | nit |
| 34 | #ops: "12,100 cars a day" (heading) | It is vehicles (AADT, count year 2022), not cars | "vehicles a day (IDOT, 2022 count)" | nit |
| 35 | #asks intro: "the plan can change based on the survey and the Dec 10 meeting" | Lee's quote is about "community response", not the survey or meeting specifically | Paraphrase as "community response". `proc-lee-notfinal` | nit |
| 36 | #history: "the city missed it" | No citation | Cite the VZ fatality list (timeline 2026-10: 92 deaths Jan 1-Oct 28, 2026, gzaz-isa6) | nit |
| 37 | #act "Thu Dec 10, 6:00-7:30 pm"; masthead "Open house Thu Dec 10" | No citation | Cite `hist-hearing` | nit |
| 38 | #parking: "Emerald could add 158-324, roughly offsetting Halsted" | The net is -155 to +108. The claim says "half to all". | "offsetting roughly half to all of Halsted's loss". `curb-net-halsted-emerald` | nit |
| 39 | app.js memorial: "N more deaths in the ward, names not reported" | `victims-09` says names were not found within a limited search | "names not found in coverage we searched" | nit |
| 40 | app.js fmb: "trips at nearest Divvy" | No window (t12 = Nov 2025-Oct 2026) | Add "Nov 2025-Oct 2026" | nit |
| 41 | app.js fmb mapnote: "orange ring is 250 m around the intersection is approximate" | Garbled sentence | "Orange ring: about 250 m around the intersection" | nit |
| 42 | concerns.json `emergency`: "already draw 311 complaints (10 in 2023)" | The request type was retired in March 2024, so present tense is misleading | "drew 10 complaints in 2023 (type retired 2024)". `proxy-311-bikelane` | nit |
| 43 | #evidence: "Pooled across 10 corridors" | The chart plots all 12 corridors.json rows, including Archer (construction overlap) and the Clark curb upgrade (mixed baseline), which the pooled figure excludes | Say so in the chart note | nit |
| 44 | #act: "Three things to do before Dec 10" (includes the survey) | process.json: no survey deadline; don't imply it closes Dec 10 | Keep the app.js deadline line visible next to it, or reword | nit |

## Checked and correct (no action)

Verified against data files (crash_by_year, divvy, sox by_year/postseason, network_timeline, census, parking, businesses, traffic, operations, corridors, economics), not only claim text. The crash widget measure "Killed or seriously injured" maps to `ksi_people` (consistent with 160). Superseded values (8,035/150, +117%/59,572, 198-277/132-185/162-273, 13.97) and template numbers (73, 42%, 240 mi, 40%) do not appear in rendered text.

- Hero 160 KSI / 14 deaths / 8,918 crashes (ward11, 2021-25): matches crash_by_year sums (36+32+36+25+31; 5+6+0+1+2).
- Halsted bike crashes 7,6,3,2,3 | 13,12,10,14: "2-7" and "10-14" correct. "Roughly tripled": 2018-22 avg 4.2 vs 2023-26 avg 12.25 = 2.9x (2.8x excluding partial 2026). OK. 2026 labelled through Dec 3 in the chart tooltip and readout.
- Doorings 13/70 (19%), 6/6 KSI bike crashes 2023+, Bridgeport ped crashes 37 in 2026 (previous max 30): OK.
- O'Neil: 3234 S Halsted, June 5 2026, dooring flag, 12 m from centerline; no age printed anywhere (victims.json age null).
- "1 in 3" no-car: Chinatown 32.6%, Armour Square 35.3% (Bridgeport 20.3%): OK.
- Divvy +126% vs +53%, -17% (2025), 100-145/day winters, 23% winter/summer: OK and consistent across #ride and concerns.
- Sox 20.06 vs 5.43 (2026), ALDS (35+63)/2 = 49 vs 4.25: OK (sox.json).
- Network 178 to 446 mi; 35.2 to 68.8 protected; 4.1 to 11.7 study area: OK.
- Pooled corridors -3% (CI -8.5 to +2.5), Milwaukee -17% vs city -7%: OK.
- Parking 216-313, 157-201, 158-324, net -49 to -356: OK, matches parking.json.
- CDOT econ 3/3 split, Milwaukee +66% vs +111% sales and +37% vs +9% jobs, Bristol 41% vs 22%: OK.
- $4.5M/yr: 18 incapacitated x $1.2547M = $22.58M / 5 years: OK.
- IDOT AADT, camera 3,759 tickets, CFD Dearborn, 9th District 12 m, McGuane 0.12 mi, Daley 1991/Bike 2015: OK.
- Census 6,295 / 21.5%, 22.5% 65+ Armour Square: OK.