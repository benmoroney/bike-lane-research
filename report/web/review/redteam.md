# Red-team review: "Close the Halsted Gap" draft (agent 20, 2026-12-04)

**Scope.** I read report/web/index.html, app.js and data/concerns.json, asks.json, talking_points.json and process.json, and checked them against report/web/claims/*.json and research/*/findings.md. I edited no page file and ran no web searches.

**File state reviewed.** Files changed while this review ran: index.html at 18:03:47, concerns.json at 18:04:06, asks.json at 18:00:32, curb.json at 18:02:57. The concurrent fixes already corrected the business counts, the language ask, the 66-70 mph wording, "nine days", the 3-3 sales split, and the traffic and emergency caveats in the concern cards. What follows is what is still live as of about 18:10.

**Brief decisions.** English only, no personal byline and an advocacy stance are decisions in the brief. Nothing below asks to reverse them.

## 0. Still-live contradictions and data issues

| # | Where | Issue | Fix |
|---|---|---|---|
| 1 | index.html hero h1 | "Halsted is protected north and south of Bridgeport." `net-02` is PARTIAL: only 0.34 mi is protected to the north (26th to Lumber). `asks-viaduct-gap`: the northbound lane under the viaduct was removed in 2021. | Change to "Halsted already has protected lanes just north and south of Bridgeport." |
| 2 | index.html Streets h2 and Traffic card | "Halsted keeps its travel lanes"; "12,100 cars a day, under FHWA's 20,000 screen". `traffic-halsted-adt-city` gives about 9,000 to 17,600 a day. The concerns `traffic` card already admits the 35th rush-hour question; the main scroll doesn't. | See change 4. |
| 3 | index.html Money h2 + $4.5M stat; concerns `cost` headline | "the curb costs less than one year of Halsted's serious crashes". The `ops-cost-compare` note says it is societal value across all modes, and a lane prevents only a share. | See change 5. |
| 4 | index.html Evidence section | "Halsted from Pershing to 59th is promising." `corr_halsted_pershing_59th_bikeped`: bike and pedestrian crashes there went from 7.7 to 14.0 a year. | See change 6. |
| 5 | index.html | The Chamber is never mentioned (0 hits), though `proc-chamber` is VERIFIED and the concerns `process` card cites it. | See change 2. |
| 6 | businesses.json / `biz-side` vs `biz-total` | The sides sum to 103 Halsted locations (E 65 + W 38), but the Halsted total is 105. The west count also moved from 40 to 38 during the session. | Explain the 2 unassigned locations, or print "65 east, 38 west" without "of 105". |
| 7 | sections/35th_before.svg vs the Streets Speed card | The SVG label says "up to 70 mph"; the card says "top recorded speed of 66 mph". | Use "66-70 mph" in both, as asks `speed-35th` now does. |
| 8 | 35th lane count | The 2017 state inventory (`traffic-35th-design-iris`) codes 4 rush-hour lanes with no rush-hour parking. The page's own drawing leaves the count unconfirmed (`sections-35th-lanes`) and shows parking on both sides. | Not strictly a contradiction (it is off-peak parking), but date it "2017 inventory" wherever it is used. |

## 1. Top 8 changes that would most raise persuasiveness to Ald. Lee's office

Ordered by impact. Every number below appears in the cited claim.

### 1. Asks intro (index.html, "What to ask Ald. Nicole Lee and CDOT for") and asks `build-halsted`: credit Lee; frame conditions, not a demand
The asks list opens with "Build curb-protected lanes", and the Act section says "Ask for the curb on Halsted". Staff will read that as a demand she can't grant before Dec 10. The main scroll never says the review was hers; only the concerns card does.
> Ald. Lee commissioned the CDOT safety review behind this plan after speeding complaints and Riley O'Neil's death [proc-lee-review]. In June she called for everyone to work together on physical protection for people on Halsted (Streetsblog, process.json quotes). We ask her to keep a curb on Halsted from 26th to Pershing as the fixed point and let parking, loading and police access be the parts that change.

### 2. Parking section (index.html, after the business sentence): name the Chamber and give businesses the side decision
Lee's office is weighing the Chamber's statement, and the main scroll ignores it.
> The Greater Bridgeport and South Loop Chamber of Commerce opposes the proposals as lacking community input, though it took part in monthly talks with Ald. Lee and CDOT [proc-chamber]. On Halsted, 65 licensed businesses sit on the east side and 38 on the west [biz-side]. We ask that Halsted businesses and the Chamber choose, block by block, which side keeps parking, since CDOT says the side is not predetermined [proc-parking-side].

### 3. Streets "Emergency access" card (index.html): a police-access design for the 9th District block
Lee said police access "weighs heavy". The card names the station and offers no answer. The asks `cfd-review` item now includes a 9th District review, but the main scroll needs the design answer.
> The CPD 9th District station at 3120 S Halsted sits on the proposed lane, and Ald. Lee has raised police access [ops-emerg-police-9, ops-emerg-lee-police]. We ask CDOT to draw the station block first, with the 9th District and the Fire Department, showing driveway access and a separator that squad cars and fire trucks can mount. Austin, Texas uses mountable separators that fire trucks drive over to get past traffic, though mountable curbs also let cars in, so the choice is block by block [ops-emerg-austin, ops-emerg-nacto].

### 4. Streets h2 and Traffic card (index.html): use the full volume range and admit the 35th question
The city's own counts put north Halsted near 17,600 vehicles a day. A staffer who drives 35th at 5 pm will discount the whole page over "keeps its travel lanes".
> City camera counts put Halsted at about 9,000 to 17,600 vehicles a day, busiest near Archer; IDOT's figure is 12,100 [traffic-halsted-adt-city, traffic-halsted-aadt-idot]. Reports say Halsted and 35th lose parking, not travel lanes, but no source gives lane counts before and after, and the 2017 state inventory codes 35th as four lanes at rush hour [traffic-lane-removal, traffic-35th-design-iris]. We ask CDOT to publish cross-sections for both streets before the parking side is chosen.
New h2: "The open questions: lanes on 35th, snow, and police and fire access".

### 5. Money h2, $4.5M stat (index.html) and concerns `cost` headline: drop the crash-value-versus-cost comparison
The comparison sets all-mode crash value against lane cost, and the page's own corridor test shows no significant pooled effect. A budget office will read "costs less than one year of crashes" as advocacy math.
> Serious crashes on Halsted from 26th to Pershing incapacitated 18 people in 2021–2025, across all travel modes; USDOT values them at about $4.5M a year [ops-cost-halsted-ksi]. A curb would prevent only some of these, and CDOT has published no cost [ops-cost-compare, proc-cost]. We ask for the cost estimate and funding mix before final design.
New h2: "CDOT's own business study is a split decision, and the price tag isn't public yet".

### 6. Evidence section (index.html, "Results vary by street…"): lead with Archer, and disclose the bike and pedestrian rise on Halsted south
A skeptic will find the 7.7-to-14.0 figure quickly and use it to discredit the whole section. Archer is the nearest Southwest Side comparison, and Lee's colleagues lived through its politics.
> On Archer in Brighton Park, crashes fell 16% against the city trend, and serious or fatal crashes fell from about 8 a year to 1, though the after-period is under a year and overlaps the work [corr_archer_western_47th_crashes, corr_archer_western_47th_ksi]. Halsted south of Pershing is mixed: total crashes fell 8% against the city, but bike and pedestrian crashes rose from 7.7 to 14.0 a year while the city's rose 36% [corr_halsted_pershing_59th_crashes, corr_halsted_pershing_59th_bikeped]. Across 10 other corridors the pooled change was -3%, inside the noise, so we promise no percentage for Halsted [corr_pooled_crashes].
Labels: Archer crashes and serious-crash counts are PARTIAL, and the pooled 10 excludes Archer.

### 7. Asks list order and nav label: what Lee herself can do first; the rest under "Design details for CDOT"
There are 16 asks, most aimed at CDOT, and some sit outside the project (`viaduct-gap`, `glossary`, `game-day`). It reads as a wish list.
> Five things Ald. Lee can do this month: ask CDOT for block-by-block parking and loading counts and a Halsted occupancy count before a side is chosen [curb-no-cdot-counts, proxy-none]; bring Halsted businesses and the Chamber to a block walk to choose the parking side [proc-parking-side]; ask the 9th District and the Fire Department to review the station block [ops-emerg-police-9]. She can also host a session in Chinatown and ask CDOT to commit to published 6- and 12-month results, adjusting the design as the city did on Archer [asks-archer-edits].

### 8. New paragraph closing the Parking section: a phasing option and conditions attached to Halsted
Lee said the final plan will differ, and a phased option lets her say yes to part of it. Every concern she has on record is about Halsted, though (parking on one side, businesses, the 9th District), so "Halsted first" is the harder yes for her. Pair it with the conditions in changes 2, 3 and 7.
> Halsted is the 1.5-mile paint-only gap between existing protected lanes, and every bike crash there since 2018 that killed or seriously injured someone happened in 2023 or later [net-01, crashes-07]. On 35th, CDOT counted parking only 19% full on weekdays and 29% on weekends, but its rush-hour lane count is unresolved [proc-35-parking-occ, traffic-lane-removal]. Build Halsted first, with parking side, loading and the station block settled with businesses and police, and settle 35th once CDOT publishes cross-sections.

## 2. Reader A (Lee's staffer)

**Persuasive (keep):**
- Halsted bike crashes went from 2-7 a year to 10-14 a year, and 6 of 6 serious or fatal ones came in 2023 or later [crashes-04, crashes-07].
- Doorings: 13 of 70 Halsted bike crashes [crashes-05].
- The paint-only gap [net-01, net-03].
- CDOT's own 35th occupancy counts: 19% weekday, 29% weekend [proc-35-parking-occ].
- No permit zone is removed [curb-no-permit-zone, proc-35-noresidential].
- The Archer correction [asks-archer-edits].
- The concern cards' honesty: "True: real tradeoff" on parking, the 3-3 sales split, brokers wanting parking, Toronto +30 s, 77.1% car ownership, and bonds as debt.

**Discounted:**
- Every row in section 0.
- The hero "1 in 3 own no car" uses Chinatown and Armour Square, but Halsted runs through Bridgeport, where the share is 20.3% [census-nocar-bridgeport].
- The Sox section: about 15 extra Divvy riders a game is small [sox-2026-pre].
- The Daley heritage card reads as rhetoric.
- The parking range of 79-339 [curb-net-full] is honest but, on its own, says "we don't know". Pair it with the ask for counts every time.

**Missing (they will ask):**
- Halsted occupancy and turnover: none exists [proxy-none].
- A loading-zone and meter inventory: none is public [curb-meters-unknown].
- A design for the police station block (change 3).
- Chinese-language outreach. What exists: the survey is in Spanish and Traditional Chinese, and Dec 10 has Chinese, Spanish and ASL interpretation [proc-survey, proc-meeting]. What is missing: a session held in Chinatown, a Simplified Chinese option, and results by language. 43.8% of Chinatown households are limited-English [census-lephh-chinatown]. The page itself is English-only by brief decision; the Cantonese and Mandarin flyers cover print.
- Who supports this. "Prepared by Bridgeport residents" has no count or group name. Within the no-byline rule, a count of resident signers by block, or a group name, answers "outsiders". The CBCAC 2025 letter asking for protected lanes (research/community/findings.md) needs a claim row before it is printed.
- Lee's own CDOT traffic study, Pershing to 29th (June 7 newsletter; process.json timeline).
- Construction staging. CDOT's own study names construction as the likeliest real loss (research/economics/findings.md).
- A compromise design (section 5).
- Her ward office at 3659 S Halsted sits on the corridor [proc-ward-office]. Staff will picture their own visitors' parking.

**Realistic for an alderperson to commit to:**
- **Yes:** requesting counts and cross-sections; convening businesses and the Chamber; requesting a CPD and CFD review; a Chinatown session; requesting the cost, the evaluation and the snow standard; a game-day conversation with the Sox.
- **Maybe:** stated support for Halsted protection with conditions; phasing.
- **Not hers to give:** citywide snow standards, the viaduct lane (an Amazon turn lane outside the project), CDOT's glossary, and a guaranteed curb before design is done.

## 3. Reader B (skeptical Bridgeport driver): overclaims, cherry-picks, tone, ignored costs

"Card only" means a concern card concedes the point but the main scroll does not.

1. **Halsted south of Pershing is called "promising"**, but its bike and pedestrian crashes rose from 7.7 to 14.0 a year [corr_halsted_pershing_59th_bikeped]. No card concedes this.
2. **"160 killed or seriously injured" is ward-wide and covers every mode** [crashes-03]. Halsted's own 2021-25 figure is 18 incapacitated and 0 killed [ops-cost-halsted-ksi]. No 11th Ward street was a 2017 High Crash Corridor [hist-vz-hcc-local]. Not conceded anywhere.
3. **Shifting windows.** 2018-2026, 2021-2025, "since 2023" and "since 2018" look chosen to maximize each number. Explain once why each window is used.
4. **"The street did not change."** Ridership did: area Divvy trips rose 126% from 2019 to 2024 [divvy-growth-2019-2024]. No crash rate per rider is shown.
5. **Car ownership.** Bridgeport's no-car share (20.3%) is below the city's 26.6% [census-nocar-bridgeport, census-nocar-chicago]. The 77.1% ward car ownership and the bike-to-work parity are card only (`outsider`), while the hero leans on Chinatown.
6. **Foreign merchant-perception studies** (Bristol in the main scroll; Berlin in the business card) tell Halsted owners they are wrong about their own customers, which reads as condescending. Ask for a Halsted shopper intercept survey instead.
7. **Business trend.** The business card says 149 (2016) to 150 (2026), which hides the 171 peak in 2021 [biz-trend]. Brokers wanting parking is card only. Clark support falling from 47% to 37% when parking is reduced [econ-cdot-clark-biz-support] appears nowhere. "Jobs +37% vs 9%" right after "sales trailed" looks like a cherry-pick.
8. **Toronto fire response +30 s** [ops-emerg-toronto] is card only. The Streets card cites only the Fire Department saying it had no complaints.
9. **Snow.** 509 protected-lane snow requests last winter [ops-snow-311-2526] are presented as a footnote to "own plows".
10. **Bonds as debt, and the same package funding settlements** [ops-cost-separate-pot, ops-cost-bond-1p8] is card only. The main scroll says only "separate from the operating deficit".
11. **Game-day parking.** With no permit zone on Halsted or 35th [curb-no-permit-zone], these are among the few unrestricted curbs on Sox days. Losing one side pushes fans onto what is left and onto side streets. The page uses "no permit zone" only as reassurance. Not conceded anywhere.
12. **Outsider tone.**
    - "Close the Halsted Gap", "Act", "Ask for the curb", the protest ride in the timeline and an unsigned page all sound like a citywide campaign.
    - Opening with a CDOT planner's death invites "CDOT is building a memorial to its own staffer". Keep O'Neil, but pair him with the neighborhood record: in Bridgeport in 2021-25, 4 children and 6 people aged 65 or older were killed or seriously injured [crashes-18].
13. **Emerald offset.** That the spaces are a block from Halsted doors is card only. The reversing needed for back-in angle parking, and the Fremont pilot that reverted (research/parking-curb/findings.md), appear nowhere.
14. **Construction disruption** to Halsted storefronts is not raised anywhere.

## 4. Top 5 objections no card answers, with the best evidence-based answer available

1. **"More riders, more crashes, and the protected stretch next door got worse for bikes and pedestrians."**
   Answer:
   - The mechanism on this stretch is specific: 13 of 70 Halsted bike crashes were doorings [crashes-05], and a curb moves riders out of the door zone.
   - Concede the evidence is mixed. South of Pershing, bike and pedestrian crashes went from 7.7 to 14.0 a year, while the city's rose 36% [corr_halsted_pershing_59th_bikeped]. The 10-corridor pooled change is -3%, not significant [corr_pooled_crashes].
   - Archer shows -16% against the city (PARTIAL, short after-period) [corr_archer_western_47th_crashes].
   - Promise no percentage. Commit to published 12- and 24-month counts, including bike volumes, so a crash rate per rider can be computed.
2. **"Sox fans will take whatever parking is left."**
   Answer:
   - Concede the risk: Halsted and 35th have no permit zone [curb-no-permit-zone], and no one has counted Halsted parking use [proxy-none].
   - Emerald could add 175-188 spaces at 45 degrees or about 294 at 60 degrees [curb-emerald-gain], and 35th runs 19% full on weekdays and 29% on weekends [proc-35-parking-occ].
   - Ask for a game-day occupancy count before the side is chosen, and a game-day plan with the team [sox-valet].
3. **"A concrete curb in front of the 9th District slows police."**
   Answer:
   - No Chicago response-time study exists [ops-emerg-no-study]. The Fire Department reported no problems on Dearborn [ops-emerg-cfd-dearborn]. Toronto's small early sample showed +30 s [ops-emerg-toronto].
   - The station sits on the lane [ops-emerg-police-9], so ask for the station block to be designed with the 9th District: open driveways, a mountable separator there (Austin's practice [ops-emerg-austin]), and the tradeoff that mountable curbs let cars in [ops-emerg-nacto].
4. **"Construction will hurt shops on a strip that's already down from 2021."**
   Answer:
   - Licensed locations peaked at 171 in 2021 and stood at 150 in 2026 [biz-trend]. The decline predates any lane, and no bike-lane effect can be inferred from it.
   - CDOT's study is split 3-3 on sales tax and says it cannot separate cause from correlation [econ-cdot-sales-split, econ-cdot-design]. A 23-study review finds mostly positive or non-significant effects, with auto-oriented businesses the likely losers [econ-volker-handy].
   - Ask for block-by-block construction staging with storefront access, avoiding peak season, and sales-tax and vacancy baselines published now.
5. **"You're borrowing ward-wide numbers; Bridgeport was never a high-crash area, and this page is a campaign."**
   Answer:
   - True that no 11th Ward street was a 2017 High Crash Corridor [hist-vz-hcc-local].
   - The Halsted-specific record stands on its own: 10-14 bike crashes a year since 2023, and 6 of 6 serious or fatal ones in 2023 or later [crashes-04, crashes-07].
   - Neighbors asked Lee before June [proc-prior-request, PARTIAL], and Lee commissioned the review [proc-lee-review].
   - Use Halsted numbers in the hero, and say who the residents are, by count or by block.

## 5. A "compromise design" ask list Lee could realistically accept

These are proposals, not CDOT designs. No cross-section or curb-to-curb width is published, so no dimensions are implied.

**Ward-office actions Lee can commit to:**
1. Support curb protection on Halsted from 26th to Pershing as the fixed element. Parking side, loading, curb type and phasing stay open [net-01, crashes-07].
2. Before a side is chosen, ask CDOT for block-by-block parking and loading counts, a Halsted occupancy count and a game-day count [curb-no-cdot-counts, proxy-none].
3. Convene a walk with Halsted businesses and the Chamber to choose the parking side block by block. CDOT already describes 35th as keeping parking on one side of each block [proc-35-noresidential, biz-side].
4. Ask for a station-block review with the CPD 9th District and the Fire Department before final drawings [ops-emerg-police-9, ops-emerg-lee-police].
5. Host a second session in Chinatown. Ask CDOT for a Simplified Chinese survey option, survey results by language and a published list of changes [census-lephh-chinatown, proc-survey].
6. Ask CDOT to publish the cost and funding mix before final design [proc-cost, proc-funding].

**Design requests to CDOT:**
1. Keep parking on the side with more storefronts on commercial blocks. Put loading, ADA and 15-30 minute spaces on the parking side of every block [asks-loading-fhwa].
2. Build and count Emerald's back-in angled parking before Halsted parking is removed. Prefer the stall angle that adds more spaces where Emerald's width allows [curb-emerald-gain, curb-net-halsted-emerald].
3. Use concrete separators where they fit. Use mountable curbs or flex posts at the police station, driveways, hydrants and intersections, with a documented clear width, and accept that these sections need enforcement against parked cars [ops-emerg-austin, ops-emerg-nacto].
4. Phase the work: Halsted first, then 35th once cross-sections settle its rush-hour lanes (2017 inventory: four) [traffic-35th-design-iris, traffic-lane-removal]. Build block by block and keep storefront access.
5. Publish an evaluation at 6, 12 and 24 months covering bike and car counts, speeds, crashes, sales tax and vacancies. Commit in advance to adjusting the design, as on Archer, rather than removing it [asks-archer-edits].
6. Adopt a written snow-clearing standard for Halsted and 35th [ops-snow-standard] and a Sox game-day parking and bike plan [sox-valet].
