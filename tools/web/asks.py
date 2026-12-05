"""Persuasion layer for the web report (agent 16, slug: asks).

Writes:
  report/web/claims/asks.json          claims for facts that had no claim id elsewhere
  report/web/data/concerns.json        resident concerns with sourced answers
  report/web/data/asks.json            prioritized design/policy asks for Ald. Lee and CDOT
  report/web/data/talking_points.json  8 x 30-second advocate talking points

Then validates: every claim_id resolves (re-globbed at run time), no cited claim is
CONTRADICTED/UNVERIFIED, word/sentence caps, counts, mandated counterevidence, banned domains.

Run: .venv/bin/python tools/web/asks.py
No network access; all content is hand-written from repo research files (see claim sources).
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ACC = "2026-12-04"

# ---------------------------------------------------------------------------
# 1. New claims (facts that no other agent's claims file carried as of 2026-12-04)
# ---------------------------------------------------------------------------
SNIP = "Read through search-result snippets only (research/{}); re-check against full text before print."


def C(id, claim, value, definition, geography, window, source, url, label, note=""):
    return dict(id=id, claim=claim, value=value, definition=definition, geography=geography,
                window=window, source=source, url=url, accessed=ACC, label=label, note=note)


CLAIMS = [
    C("asks-page-no-parking",
      "CDOT's Connecting Bridgeport project page does not mention parking removal on Halsted or 35th; that detail comes from staff quotes in the press.",
      "not mentioned", "Text of the project page as read in browser by the coordinator", "chicago.gov/bridgeport2027",
      "read 2026-12-04", "research/complete-streets/findings.md", "https://www.chicago.gov/bridgeport2027", "VERIFIED",
      "chicago.gov blocks scripts; page read in the built-in browser. CDOT's 35th St page does give occupancy (proc-35-parking-occ). Re-check before Dec 10."),
    C("asks-glossary",
      "The project page's glossary defines 'protected bike lane' as shared-lane markings and 'back-in angle parking' as bike parking.",
      "2 mis-defined terms (3 incl. greenway repeating the contraflow definition)",
      "Infrastructure Glossary on the project page", "chicago.gov/bridgeport2027", "read 2026-12-04",
      "research/complete-streets/findings.md; report/lee-meeting/brief.md", "https://www.chicago.gov/bridgeport2027", "VERIFIED",
      "'Neighborhood greenway' also repeats the contraflow definition. Re-check before Dec 10; CDOT may fix it."),
    C("asks-prerogative",
      "Ald. Lee is described as the ultimate decision-maker on the project under Chicago's informal 'aldermanic prerogative'; no council vote on the lanes themselves was found.",
      "informal prerogative", "Press description; Municipal Code not checked", "11th Ward", "2026-12-02",
      "Streetsblog Chicago 2026-12-02",
      "https://chi.streetsblog.org/2026/12/02/six-months-after-cdot-planner-riley-oneils-halsted-bike-crash-his-colleagues-hope-to-install-protected-lanes-there",
      "PARTIAL", "Parking or one-way changes may need routine ward ordinances (unconfirmed). " + SNIP.format("process-media")),
    C("asks-archer-edits",
      "Brighton Park did not tear out Archer's lanes: in April 2026 the city restored 17 parking spaces, removed a short barrier section near 38th St and kept protected lanes throughout; Block Club corrected its first headline.",
      "17 spaces restored; lanes kept", "Post-installation edits to Archer Ave (47th-Western) protected lanes",
      "Archer Ave, Brighton Park (12th Ward)", "April 2026",
      "Block Club Chicago 2026-04-30 (corrected); Streetsblog Chicago 2026-04-24 and 2026-04-30",
      "https://chi.streetsblog.org/2026/04/30/anatomy-of-a-correction-kudos-to-block-club-chicago-for-fixing-todays-archer-project-article-after-feedback-from-officials-readers-and-streetsblog",
      "PARTIAL",
      "Block Club article: https://blockclubchicago.org/2026/04/30/city-removes-brand-new-concrete-bike-lanes-pedestrian-islands-in-brighton-park-amid-protests/ (slug still says 'removes'). One island moved; parking end cap near Pershing/Rockwell removed. Continuing pressure to remove the lanes: 12th Ward candidate campaign, Block Club 2026-02-18 https://blockclubchicago.org/2026/02/18/fight-over-bike-lanes-in-brighton-park-propels-claudia-zuno-to-run-for-12th-ward-alderperson/ . " + SNIP.format("traffic-emergency, corridors")),
    C("asks-archer-sb-lane",
      "The April 2026 Archer edits added a second southbound lane approaching Pershing/Rockwell 'to improve traffic flow'.",
      "1 lane added back", "Edits signed off by Ald. Julia Ramirez", "Archer Ave at Pershing/Rockwell", "2026-04-24",
      "Streetsblog Chicago 2026-04-24",
      "https://chi.streetsblog.org/2026/04/24/archer-edits-ald-julia-ramirez-signs-off-on-reasonable-edits-to-traffic-safety-plan-says-theyre-not-a-win-for-archer-guardians-nimbys-like-claudia-zuno",
      "PARTIAL", SNIP.format("traffic-emergency")),
    C("asks-portland-traffic",
      "Travel-time effects of street reallocations are usually small but real in some cases: Portland's NE 16th Ave saw a significant increase of under 1 minute per mile on average.",
      "<1 min/mile", "Before/after travel time on a roadway reallocation", "Portland, OR", "study period per report",
      "Portland State TREC report 887", "https://ppms.trec.pdx.edu/media/project_files/887_Evaluation_of_Roadway_Reallocation_Projects.pdf",
      "PARTIAL", "Counterevidence. Orlando AM northbound +25% in the same literature. " + SNIP.format("traffic-emergency")),
    C("asks-loading-fhwa",
      "FHWA's Chicago case study documents CDOT pairing protected lanes with curbside loading zones since 2012.",
      "since 2012", "Federal case study", "Chicago", "2016 publication",
      "FHWA-HOP-16-080", "https://ops.fhwa.dot.gov/publications/fhwahop16080/index.htm",
      "PARTIAL", SNIP.format("economics")),
    C("asks-viaduct-gap",
      "In Dec 2021 CDOT removed Halsted's northbound bike lane under the Orange Line/Metra viaduct, north of 26th St, for an Amazon truck turn lane and signed cyclists onto the sidewalk.",
      "Dec 2021", "Facility change", "Halsted, river to Archer/26th", "Dec 2021-present",
      "Streetsblog Chicago 2022-02-16",
      "https://chi.streetsblog.org/2022/02/16/cdot-replaced-halsted-bike-lane-with-sidewalk-route-many-advocates-arent-lovin-it",
      "VERIFIED", "Article text fetched directly (research/history-daley). The portal still codes 26th-Lumber as protected (net-02 note)."),
    C("asks-daley-bridgeport",
      "Mayor Richard M. Daley grew up in Bridgeport, in the family bungalow at 3536 S Lowe Ave.",
      "3536 S Lowe", "Biographical fact", "Bridgeport", "childhood",
      "Choose Chicago listing 'Former Richard J. Daley House'",
      "https://www.choosechicago.com/listing/former-richard-j-daley-house/", "PARTIAL",
      "Search snippet only (1 search, 2026-12-04). Do not confuse with Richard J. Daley (mayor 1955-76), also of Bridgeport."),
]

# ---------------------------------------------------------------------------
# 2. Concerns
# ---------------------------------------------------------------------------
VERDICTS = ["True: real tradeoff", "Partly true", "Unproven", "Mostly false", "False as stated",
            "Already in the plan", "Not supported locally", "Historically false"]
AUD_ALL = ["resident", "lee", "advocate"]

CONCERNS = [
    dict(id="parking",
         concern_fair="Halsted and 35th lose a whole side of parking, and people without garages or shop customers feel it first.",
         verdict_label="True: real tradeoff",
         answer_headline="Our estimate: net loss of 79 to 339 spaces",
         answer=("CDOT has published no space counts; by our estimate one side of Halsted (26th-Pershing) holds 216-313 legal spaces and one side of 35th (Halsted-Ashland) holds 157-201. "
                 "Back-in angled parking on Emerald could add 175-188 spaces at 45 degrees or about 294 at 60 degrees, so Halsted plus Emerald nets -138 to -28 or -19 to +78, but counting 35th the plan loses 185-339 or 79-220 spaces. "
                 "CDOT's own counts found parking on 35th only 19% full on weekdays and 29% on weekends; no such figures exist for Halsted."),
         where_valid=("Parking is the real cost of this plan, and Emerald's new spaces are a block away from Halsted's front doors, which matters for people with limited mobility and for deliveries. "
                      "Which side loses parking is still undecided."),
         mitigation="Publish block-by-block counts before choosing a side; let Halsted businesses help choose; keep ADA, loading and 15-30 minute spaces on the parking side of every block; count Emerald's angled spaces in the published total.",
         claim_ids=["curb-no-cdot-counts", "curb-halsted-one-side", "curb-35th-one-side", "curb-emerald-gain",
                    "curb-net-halsted-emerald", "curb-net-full", "proc-35-parking-occ", "proxy-none", "proc-parking-side"],
         audience_tags=AUD_ALL),
    dict(id="business",
         concern_fair="Halsted shops depend on customers who drive in; less parking could cut their sales.",
         verdict_label="Partly true",
         answer_headline="Chicago study: bike-lane streets split 3-3 on sales tax",
         answer=("Halsted (2600-3899 S) and 35th (800-1599 W) hold 145 licensed business locations (105 on Halsted, 40 on 35th), and the two strips counted 149 in mid-2016, a peak of 171 in 2021, and 150 in mid-2026. "
                 "CDOT's 2026 study found sales tax beat the control street on 3 of 6 corridors and trailed on 3, including the two with Halsted-style protected lanes: Milwaukee (+66% vs +111%) and Clybourn (-28% vs -10%). "
                 "Milwaukee's private-sector jobs still rose 37% against 9% on its control, and CDOT says the study cannot separate cause from correlation."),
         where_valid=("Chicago's two closest examples trailed their controls on sales tax, and brokers told CDOT retail tenants want parking. "
                      "Merchants also tend to overestimate driving customers: Berlin retailers guessed 22% drove, but 7% did."),
         mitigation="Survey Halsted customers on how they arrive before choosing the side; loading zones and short-term spaces on each block; let businesses help pick the parking side (65 Halsted locations are on the east side, 38 on the west); set sales-tax and vacancy baselines now and publish 6- and 12-month results; phase construction to keep storefront access.",
         claim_ids=["biz-total", "biz-trend", "econ-cdot-sales-split", "econ-cdot-protected-only2", "econ-cdot-milwaukee-sales",
                    "econ-cdot-clybourn-sales", "econ-cdot-milwaukee-jobs", "econ-cdot-design", "econ-cdot-tenants-parking",
                    "econ-merchant-berlin", "biz-side"],
         audience_tags=AUD_ALL),
    dict(id="traffic",
         concern_fair="Losing curb space and adding concrete could slow Halsted and 35th at rush hour and on Sox game days.",
         verdict_label="Partly true",
         answer_headline="Halsted (12,100 vehicles/day) keeps its travel lanes, as reported",
         answer=("As reported, Halsted (12,100 vehicles a day, per IDOT) loses parking on one side, not a travel lane, while one-way Union (about 2,000 a day) and Emerald (about 1,000) drop from two lanes to one. "
                 "Halsted and 35th (13,100 a day) are both well under the 20,000-a-day level FHWA uses to screen streets for lane reductions. "
                 "On Archer in Brighton Park, the city added back a southbound lane near Pershing in April 2026, so a design can be tuned after it opens."),
         where_valid=("35th may lose rush-hour lanes: state data show four through lanes there at rush hour, CDOT's 35th plan removes the rush-hour parking restrictions, and no lane counts are published. "
                      "Studies elsewhere find travel-time effects usually small but sometimes real; a Portland State report found NE 16th Ave in Portland under 1 minute per mile slower."),
         mitigation="Publish lane counts and cross-sections for Halsted and 35th; publish before/after traffic counts and travel times; keep left-turn bays at major intersections; retime signals; write a Sox game-day traffic and bike-valet plan.",
         claim_ids=["traffic-lane-removal", "traffic-halsted-aadt-idot", "traffic-side-streets-adt", "traffic-emerald-union-lanes",
                    "traffic-35th-aadt-idot", "traffic-fhwa-screen", "asks-archer-sb-lane", "traffic-35th-design-iris",
                    "asks-portland-traffic", "sox-valet"],
         audience_tags=AUD_ALL),
    dict(id="emergency",
         concern_fair="Concrete curbs could block fire trucks and ambulances, or leave drivers nowhere to pull over.",
         verdict_label="Unproven",
         answer_headline="Chicago Fire: no problems reported on Dearborn's protected lanes (2024)",
         answer=("The Chicago Fire Department said in 2024 that no problems with Dearborn's protected lanes had been brought to its attention, but we found no Chicago study of response times before and after protected lanes. "
                 "Engine 29 (3509 S Lowe) sits about 343 m from Halsted, and the CPD 9th District station at 3120 S Halsted sits on the proposed lane. "
                 "Ald. Lee has raised police access along Halsted, and CDOT has published no lane counts or clear widths for the new design."),
         where_valid=("Toronto's early check of one new bike-lane corridor found fire response about 30 seconds slower, a sample the city called very small. "
                      "No Fire Department review of the Bridgeport design has been published."),
         mitigation="Fire Department and CPD 9th District review of the drawings before construction; mountable curbs at intersections, hydrants and driveways (Austin, TX uses mountable-curb templates so fire trucks can cross separators); a documented clear width.",
         claim_ids=["ops-emerg-cfd-dearborn", "ops-emerg-no-study", "ops-emerg-near-fire", "ops-emerg-police-9",
                    "ops-emerg-lee-police", "traffic-lane-removal", "ops-emerg-toronto", "ops-emerg-austin"],
         audience_tags=AUD_ALL),
    dict(id="snow",
         concern_fair="Plows can't get into curb-protected lanes, so they'll be full of snow and ice all winter.",
         verdict_label="Partly true",
         answer_headline="Chicago already plows about 70 miles of protected lanes",
         answer=("CDOT's In-House Construction unit plows Chicago's roughly 70 miles of protected lanes, while Streets & Sanitation plows paint-only lanes with the street. "
                 "Clearing was uneven after the late-November 2025 storm, when snow lingered in Chicago's protected lanes for days. "
                 "Halsted is already a 2-inch snow route, and residents have filed 49 uncleared-sidewalk complaints on Halsted (26th-Pershing) since 2020; sidewalk snow shoveled into the street is a known cause of re-blocked lanes."),
         where_valid=("We found no current published clearing-time standard; the 24-hour goal dates from 2018. "
                      "Snow cleared from protected lanes must be hauled away, which CDOT says slows clearing during continuous snowfall."),
         mitigation="A written CDOT and Streets & Sanitation clearing standard for Halsted and 35th; mini-plow routes assigned to Bridgeport; enforce the sidewalk-snow ordinance on the Halsted strip; publish 311 protected-lane snow requests each winter.",
         claim_ids=["ops-snow-who", "ops-snow-uneven", "curb-snow-route", "ops-snow-sidewalk-halsted", "ops-snow-standard",
                    "ops-snow-haul", "ops-snow-ordinance"],
         audience_tags=AUD_ALL),
    dict(id="cost",
         concern_fair="The city is broke and facing a deficit; this money should go to something else.",
         verdict_label="Partly true",
         answer_headline="No cost published; Halsted's serious crashes valued $4.5M/year",
         answer=("CDOT has published no cost for Connecting Bridgeport and says it depends on final scope and design. "
                 "CDOT says it would be paid from city capital bonds set aside for traffic safety plus other local funds, which are separate from the operating budget that carries the deficit. "
                 "At USDOT values, serious crashes on Halsted (26th-Pershing) in 2021-2025 cost about $4.5M a year, against the roughly $0.75-1.2M one-time cost we estimate for the Halsted lane."),
         where_valid=("Bonds are still debt, and the same 2025 bond package also covers firefighter back pay and police settlements. "
                      "Chicago's main Complete Streets and Vision Zero capital category fell from $791M to $212M between plans, though the budget office counts $424-430M with grants and other sources."),
         mitigation="Publish the cost estimate and funding mix (bonds, grants, TIF) before final design.",
         claim_ids=["proc-cost", "proc-funding", "ops-cost-separate-pot", "ops-cost-halsted-ksi", "ops-cost-compare",
                    "ops-cost-bond-1p8", "ops-cost-cs-vz-cut", "ops-cost-obm"],
         audience_tags=AUD_ALL),
    dict(id="winter-use",
         concern_fair="Nobody rides in winter; the lanes sit empty about four months a year.",
         verdict_label="False as stated",
         answer_headline="Winter days still average 100-145 local Divvy trips",
         answer=("June-September carries 53% of Divvy trips in Bridgeport, Armour Square and Chinatown, so the other 8 months carry 47%. "
                 "Every winter since 2022-23 averaged 100-145 area Divvy trips a day, about 23% of a summer day. "
                 "Area trips rose 126% from 2019 to 2024, fell 17% in 2025, then rose 11.4% in Jan-Oct 2026 over the same months of 2025."),
         where_valid=("Riding does drop sharply in winter: a July or August day sees about 6 times a January day's area trips. "
                      "Divvy counts only bike-share, and the 2025 dip is unexplained."),
         mitigation="Install year-round bike counters on Halsted and 35th and publish seasonal counts; keep the lanes plowed so winter riders keep riding.",
         claim_ids=["divvy-jun-sep-share", "divvy-winter-per-day", "divvy-winter-summer-ratio", "divvy-growth-2019-2024",
                    "divvy-dip-2025", "divvy-ytd-latest", "divvy-jul-aug-vs-jan"],
         audience_tags=AUD_ALL),
    dict(id="side-streets",
         concern_fair="Put bikes on Emerald or quieter side streets and leave Halsted for cars and trucks.",
         verdict_label="Already in the plan",
         answer_headline="Plan already calms 3.0 miles of Union and Emerald",
         answer=("The proposal calms 3.0 miles of side streets on Union and Emerald alongside 2.7 miles of protected lanes on Halsted, 35th and 26th. "
                 "Halsted is where the storefronts and the bike crashes are: 105 licensed business locations, and 70 bike crashes from 2018 through Dec 3, 2026. "
                 "Halsted is protected south of Pershing and southbound north of 26th (the northbound lane under the viaduct was removed in 2021), so the 1.5 miles through Bridgeport is the paint-only gap."),
         where_valid=("Quiet streets do suit many riders, which is why Union's contraflow greenway and Emerald's calming are in the same plan. "
                      "The busiest local Divvy trip runs along 31st St between Emerald and Shields, not along Halsted."),
         mitigation="Build the network as one package: Halsted protected lanes plus the Union greenway, with Emerald's angled parking counted in the parking total.",
         claim_ids=["basemap-len-protected", "biz-side", "crashes-09", "crashes-01", "net-01", "net-02", "asks-viaduct-gap", "divvy-top-route"],
         audience_tags=AUD_ALL),
    dict(id="process",
         concern_fair="It's already decided, it was rushed out after one death, and the alderman isn't really listening.",
         verdict_label="Partly true",
         answer_headline="Plan is 'not final'; parking side still undecided",
         answer=("Ald. Lee says she commissioned CDOT's review after speeding complaints and in particular after Riley O'Neil was killed at 3234 S Halsted on June 5, 2026, and that the proposals are not final. "
                 "The need predates June: the 11th Ward had 8,918 crashes, 160 people killed or seriously injured and 14 deaths in 2021-2025. "
                 "CDOT says the Halsted parking side is not predetermined, and the Dec 10 meeting offers Spanish, Chinese and ASL interpretation."),
         where_valid=("The plan was posted Dec 1 and announced Dec 2, nine days before the only scheduled meeting, with no survey deadline or space counts, and the Greater Bridgeport and South Loop Chamber of Commerce opposes it as lacking community input. "
                      "Streetsblog describes the final say as resting on informal aldermanic prerogative, not a public vote."),
         mitigation="Publish the survey deadline and results by language; show what changed because of input; keep real choices open (parking side, loading, curb details); hold a second session in Chinatown.",
         claim_ids=["proc-lee-review", "victims-05", "crashes-03", "proc-lee-notfinal", "proc-parking-side", "proc-meeting",
                    "proc-release", "proc-survey", "curb-no-cdot-counts", "proc-chamber", "asks-prerogative"],
         audience_tags=AUD_ALL),
    dict(id="cyclist-behavior",
         concern_fair="Cyclists run lights and stop signs; why build special lanes for people who ignore the rules?",
         verdict_label="Not supported locally",
         answer_headline="Both ward cyclist deaths since 2018: drivers were cited",
         answer=("Both cyclists killed in the 11th Ward since 2018 died after driver violations: the driver who opened a door into Riley O'Neil on Halsted was cited, and the driver who killed Fengan Yan at 26th and Stewart in 2022 was cited for running the stop sign. "
                 "About 1 in 5 Halsted bike crashes since 2018 (13 of 70) was a dooring. "
                 "On foot, Guo Ning Li, 78, was struck in the 24th and Wentworth crosswalk in 2023 by a van driver cited for failing to exercise due care."),
         where_valid="Some cyclists do break rules, and we found no citywide fault statistic that settles it either way.",
         mitigation="Design that makes the legal move the easy one (door-zone buffer, clear intersections, signal timing), plus rules-of-the-road outreach in English, Chinese and Spanish when the lanes open.",
         claim_ids=["victims-02", "victims-05", "proc-oneil-cited", "victims-06", "crashes-05", "victims-07"],
         audience_tags=AUD_ALL),
    dict(id="brighton-park",
         concern_fair="Brighton Park tore out its new concrete bike lanes; Bridgeport would just waste money repeating that mistake.",
         verdict_label="Mostly false",
         answer_headline="Archer kept its lanes; 17 parking spaces were restored",
         answer=("Block Club and Streetsblog report that on Archer in Brighton Park, the city restored 17 parking spaces in April 2026 and removed a short barrier section near 38th St, but the protected lanes stayed. "
                 "Block Club corrected its first Archer headline, which said the lanes were removed. "
                 "Our check of Archer (Western-47th) shows crashes down 16% against the city trend, though the after-period is only Jan-Nov 2026 and overlaps the work."),
         where_valid=("The edits were real, and political pressure to remove Archer's lanes continues. "
                      "Fixing design details after building costs time and goodwill."),
         mitigation="Settle parking, loading and turn-lane details with residents before construction, using Archer's edits as the checklist.",
         claim_ids=["asks-archer-edits", "asks-archer-sb-lane", "corr_archer_western_47th_crashes"],
         audience_tags=AUD_ALL),
    dict(id="outsider",
         concern_fair="Bike lanes are for newcomers and outsiders; Bridgeport has always been a driving neighborhood.",
         verdict_label="Historically false",
         answer_headline="Bridgeport's own Mayor Daley started Chicago's bike push in 1991",
         answer=("Richard M. Daley, who grew up in Bridgeport, created the Mayor's Bicycle Advisory Council in 1991, and his 2006 Bike 2015 Plan aimed to cut bike injuries in half. "
                 "Today 20.3% of Bridgeport households have no car, and 22.1% of Bridgeport workers commute by transit, walking or bike. "
                 "Area Divvy trips grew 126% from 2019 to 2024, against 53% citywide."),
         where_valid=("Most 11th Ward households (77.1%) own a car, and Bridgeport's bike-to-work share (1.9%) is not statistically different from the city's 1.4%. "
                      "Some residents link bike lanes to development pressure, and that worry deserves a direct answer."),
         mitigation="Use local messengers (parish, park, business and Chinatown leaders) and lead with safety for existing residents, including seniors and children.",
         claim_ids=["asks-daley-bridgeport", "hist-1991", "hist-2006", "census-nocar-bridgeport", "census-wbt-bridgeport",
                    "divvy-growth-vs-city", "census-carowners-ward11", "census-bike-vs-city"],
         audience_tags=AUD_ALL),
    dict(id="evidence",
         concern_fair="The safety numbers are cherry-picked; protected lanes haven't clearly cut crashes anywhere in Chicago.",
         verdict_label="Partly true",
         answer_headline="10 Chicago corridors: crashes -3% vs city, not significant",
         answer=("Across 10 Chicago protected-lane corridors built 2019-2024, total crashes tracked the citywide trend (net -3%, 95% CI -8% to +2%), and Dearborn rose 23% against the city. "
                 "Milwaukee Ave (Western-California, net -10%) and Halsted from Pershing to 59th (net -8%) improved, though neither result rules out no effect. "
                 "The local need is clear: Halsted bike crashes went from 2-7 a year (2018-22) to 10-14 a year (2023 through Dec 3, 2026), and all 6 serious or fatal ones came in 2023 or later."),
         where_valid=("FHWA dropped bike lanes and road diets from its Proven Safety Countermeasures list by July 2026, though it published no new safety evidence. "
                      "CDOT's figure of a 47% drop in deaths and serious injuries on new protected-lane streets has no published method."),
         mitigation="A before/after evaluation with bike counts, traffic counts, speeds and crashes published at 12 and 24 months; no promise of a Halsted-specific percentage.",
         claim_ids=["corr_pooled_crashes", "corr_dearborn_kinzie_north_crashes", "corr_milwaukee_western_california_crashes",
                    "corr_halsted_pershing_59th_crashes", "crashes-04", "crashes-07", "crashes-01",
                    "ext_fhwa_psc_removed_list_now", "proc-47pct", "crashes-15"],
         audience_tags=AUD_ALL),
]

# ---------------------------------------------------------------------------
# 3. Asks for Ald. Lee and CDOT
# priority 1 = before/at the Dec 10 meeting or before choosing a parking side;
#          2 = in final design; 3 = follow-up / adjacent
# ---------------------------------------------------------------------------
ASKS = [
    dict(id="build-halsted", priority=1, who=["CDOT", "Ward"],
         ask="Build curb-protected lanes on Halsted from 26th to Pershing to close the gap between existing protected lanes.",
         why="The 1.51 miles through Bridgeport are paint only, between protected Halsted to the south and a southbound protected lane north of 26th (the northbound lane there was removed in 2021); Riley O'Neil was doored there at 3234 S Halsted on June 5, 2026.",
         claim_ids=["net-01", "net-02", "asks-viaduct-gap", "basemap-crash-on-corridor", "victims-05", "sections-door-zone"]),
    dict(id="parking-counts", priority=1, who=["CDOT"],
         ask="Publish block-by-block existing and proposed parking and loading counts for Halsted, 35th and Emerald, plus Halsted occupancy, and post the parking plan on the Connecting Bridgeport page (CDOT's separate 35th St page already covers 35th), before choosing which side loses parking.",
         why="The Connecting Bridgeport page does not mention parking removal, and CDOT's 35th St page gives occupancy (19% weekdays, 29% weekends) but no space counts; the city data portal has no Halsted occupancy data, and our estimate is a net loss of 79-339 spaces, depending on Emerald's stall angle.",
         claim_ids=["curb-no-cdot-counts", "asks-page-no-parking", "proc-35-parking-occ", "proxy-none", "curb-net-full"]),
    dict(id="business-side", priority=1, who=["CDOT", "Ward"],
         ask="Let Halsted businesses help choose which side keeps parking, based on frontage, loading needs and bus stops.",
         why="CDOT says the side is not predetermined, and 65 licensed Halsted business locations are on the east side versus 38 on the west.",
         claim_ids=["proc-parking-side", "biz-side", "curb-bus-stops"]),
    dict(id="glossary", priority=1, who=["CDOT"],
         ask="Fix the project glossary before Dec 10: it defines 'protected bike lane' as shared-lane markings and 'back-in angle parking' as bike parking.",
         why="Both errors are on CDOT's own Connecting Bridgeport page as read Dec 4, 2026, and opponents can cite them.",
         claim_ids=["asks-glossary"]),
    dict(id="language", priority=1, who=["CDOT", "Ward"],
         ask="Keep Cantonese/Mandarin, Spanish and ASL interpreters on Dec 10; add a translated video, a Simplified Chinese option alongside the existing Spanish and Traditional Chinese survey, and a session in Chinatown; report survey responses by language.",
         why="43.8% of Chinatown households are limited-English, and the survey is offered in English, Spanish and Traditional Chinese only.",
         claim_ids=["census-lephh-chinatown", "proc-survey", "proc-meeting", "hist-vz-lang", "census-spanish-mckinleypark"]),
    dict(id="loading-ada", priority=2, who=["CDOT"],
         ask="Keep loading zones, ADA spaces and 15-30 minute pickup spaces on the parking side of every block of Halsted and 35th.",
         why="No public dataset lists loading zones or meters on Halsted or 35th, and 15.6% of Bridgeport residents (5,256) are 65 or older.",
         claim_ids=["curb-meters-unknown", "census-65-bridgeport", "asks-loading-fhwa"]),
    dict(id="emerald-count", priority=2, who=["CDOT"],
         ask="Count Emerald's added back-in angled spaces in the published parking total, and say how far they are from Halsted storefronts.",
         why="By our estimate Emerald's angled parking adds 175-294 spaces, depending on stall angle, but nothing offsets the 157-201 spaces lost on one side of 35th.",
         claim_ids=["curb-emerald-gain", "curb-35th-one-side", "curb-net-full"]),
    dict(id="emerald-60", priority=2, who=["CDOT"],
         ask="Use 60-degree back-in stalls on Emerald if the street width allows, instead of 45-degree stalls.",
         why="By our estimate 60-degree stalls add about 294 spaces and roughly offset one side of Halsted (net -19 to +78), against 175-188 spaces (net -138 to -28) at 45 degrees; Emerald's width has not been measured.",
         claim_ids=["curb-emerald-gain", "curb-net-halsted-emerald"]),
    dict(id="snow", priority=2, who=["CDOT", "Streets & San"],
         ask="Put a written snow-clearing standard for Halsted and 35th in the project, with mini-plow routes, sidewalk-snow enforcement on the Halsted strip, and public reporting of 311 protected-lane snow requests.",
         why="We found no current published clearing standard (the 24-hour goal dates from 2018), and clearing was uneven after the late-November 2025 storm.",
         claim_ids=["ops-snow-standard", "ops-snow-uneven", "ops-snow-who", "ops-snow-ordinance"]),
    dict(id="cfd-review", priority=2, who=["CFD", "CPD", "CDOT"],
         ask="Have the Fire Department and CPD's 9th District review the drawings before construction, with mountable curbs at intersections, hydrants and driveways and a documented clear width.",
         why="The Fire Department reported no problems on Dearborn, but we found no Chicago response-time study, and the CPD 9th District station (3120 S Halsted) sits on the proposed lane.",
         claim_ids=["ops-emerg-cfd-dearborn", "ops-emerg-no-study", "ops-emerg-police-9", "ops-emerg-austin"]),
    dict(id="speed-35th", priority=2, who=["CDOT"],
         ask="Publish the 35th St speed data and design 35th to bring speeds down.",
         why="CDOT reports 46% of vehicles on 35th exceed the speed limit, with top recorded speeds of 66-70 mph across its pages, and 35th has no speed camera.",
         claim_ids=["proc-35-speed", "traffic-cam-none-35th"]),
    dict(id="evaluation", priority=2, who=["CDOT"],
         ask="Commit to a before/after evaluation: bike and traffic counts, speeds, crashes, sales tax and vacancies, published at 6, 12 and 24 months.",
         why="Our pooled check of 10 Chicago corridors found no clear crash effect against the city trend (-3%, CI -8% to +2%), and CDOT's 47% figure has no published method.",
         claim_ids=["corr_pooled_crashes", "proc-47pct", "crashes-15"]),
    dict(id="process", priority=2, who=["CDOT", "Ward"],
         ask="Publish the survey closing date, response counts by language and a list of what changed because of public input.",
         why="No survey closing date is published, and the plan was posted Dec 1 and announced Dec 2, nine days before the only scheduled meeting.",
         claim_ids=["proc-survey", "proc-release", "proc-meeting"]),
    dict(id="cost", priority=2, who=["CDOT"],
         ask="Publish the cost estimate and funding mix before final design.",
         why="No cost is published; CDOT says funding would be capital bonds for traffic safety plus other local funds.",
         claim_ids=["proc-cost", "proc-funding"]),
    dict(id="viaduct-gap", priority=3, who=["CDOT"],
         ask="Restore a northbound Halsted bike lane under the viaduct north of 26th St.",
         why="CDOT removed it in Dec 2021 for an Amazon truck turn lane and signed riders onto the sidewalk, north of this project's start.",
         claim_ids=["asks-viaduct-gap", "net-02"]),
    dict(id="chinatown-crossings", priority=3, who=["CDOT"],
         ask="Add pedestrian refuges and walk-first signals at Chinatown crossings near the 26th St segment (Wentworth-Federal).",
         why="22.5% of Armour Square residents are 65 or older, and Guo Ning Li, 78, was killed in the 24th and Wentworth crosswalk in 2023.",
         claim_ids=["census-65-armoursquare", "victims-07"]),
    dict(id="game-day", priority=3, who=["CDOT", "Ward"],
         ask="Write a Sox game-day plan with the team: bike valet and traffic management on Halsted and 35th.",
         why="Rate Field offers no bike valet, and 2026 home games drew 20 Divvy arrivals near the park before first pitch versus 5 on ordinary days.",
         claim_ids=["sox-valet", "sox-2026-pre"]),
]

# ---------------------------------------------------------------------------
# 4. Talking points (~30 seconds = ~60-85 words)
# ---------------------------------------------------------------------------
TALKING = [
    dict(id="tp-gap", title="Finish the gap where Riley O'Neil died",
         text=("Halsted already has protected bike lanes south of Pershing and, southbound, north of 26th. The 1.5 miles through Bridgeport are paint only. "
               "That is where CDOT planner Riley O'Neil was killed on June 5, 2026, when a parked driver opened a door into the painted lane and he was struck by another vehicle. "
               "On Halsted this is not a new route; it adds a curb to a bike lane that already exists."),
         claim_ids=["net-01", "net-02", "asks-viaduct-gap", "victims-05", "basemap-crash-on-corridor"]),
    dict(id="tp-numbers", title="The local numbers are real",
         text=("In 2021 to 2025 the 11th Ward had 8,918 crashes, 160 people killed or seriously injured, and 14 deaths. Bridgeport alone had 3,747 crashes and 5 deaths. "
               "On Halsted between 26th and Pershing, bike crashes went from 2 to 7 a year in 2018-2022 to 10 to 14 a year since 2023, counting 2026 through Dec 3. "
               "All 6 serious or fatal bike crashes there since 2018 came in 2023 or later."),
         claim_ids=["crashes-03", "crashes-02", "crashes-04", "crashes-07", "crashes-01"]),
    dict(id="tp-year-round", title="People ride all year",
         text=("The lanes are not empty four months a year. Every winter since 2022-23, Bridgeport, Armour Square and Chinatown averaged 100 to 145 Divvy trips a day. "
               "Area trips more than doubled from 2019 to 2024. They fell 17% in 2025, a dip nobody has explained, then rose 11% in January to October 2026. "
               "Riding drops in winter, but it doesn't stop."),
         claim_ids=["divvy-winter-per-day", "divvy-growth-2019-2024", "divvy-dip-2025", "divvy-ytd-latest"]),
    dict(id="tp-parking", title="Parking is the real tradeoff; fix it in the open",
         text=("Yes, Halsted and 35th lose a side of parking. CDOT hasn't published space counts. Our estimate is a net loss of roughly 79 to 339 spaces, even after Emerald's new angled parking, though CDOT found 35th's parking only 19% full on weekdays. "
               "So ask for block-by-block counts before the side is chosen, let Halsted businesses help choose, keep loading and ADA spaces on every block, and count Emerald's spaces in the total."),
         claim_ids=["curb-no-cdot-counts", "curb-net-full", "curb-emerald-gain", "proc-35-parking-occ", "proc-parking-side"]),
    dict(id="tp-evidence", title="The honest evidence",
         text=("Here's the honest version. Across 10 Chicago protected-lane corridors, total crashes tracked the citywide trend, and the federal highway agency dropped bike lanes from its proven-countermeasures list in 2026 without publishing new safety evidence. "
               "So don't promise Halsted a percentage. The case is Halsted's own record: about 1 in 5 of its bike crashes is a dooring, and paint did not keep Riley O'Neil out of the door zone."),
         claim_ids=["corr_pooled_crashes", "ext_fhwa_psc_removed_list_now", "crashes-05", "sections-door-zone"]),
    dict(id="tp-brighton", title="Brighton Park adjusted its lanes; it didn't tear them out",
         text=("You may hear that Brighton Park ripped out its concrete lanes. It didn't. Block Club and Streetsblog report that in April 2026 the city restored 17 parking spaces on Archer and removed one short barrier section near 38th Street, and the protected lanes stayed. "
               "Block Club corrected its headline. The lesson for Bridgeport is to settle the parking and loading details up front, not to skip the safety."),
         claim_ids=["asks-archer-edits"]),
    dict(id="tp-heritage", title="Biking is Bridgeport heritage",
         text=("Richard M. Daley grew up in Bridgeport. As mayor he created the Bicycle Advisory Council in 1991, and his Bike 2015 Plan set a goal of cutting bike injuries in half. "
               "He rode more than 150 miles on weekend and Monday dawn rides. Today one in five Bridgeport households has no car. "
               "Finishing Halsted fits the neighborhood's own history."),
         claim_ids=["asks-daley-bridgeport", "hist-1991", "hist-2006", "hist-daley-ride", "census-nocar-bridgeport"]),
    dict(id="tp-chinatown", title="Chinatown seniors and language access",
         text=("In Chinatown, 43.8% of households are limited-English and 21.7% of residents are 65 or older. Guo Ning Li, 78, was killed in the crosswalk at 24th and Wentworth in 2023. "
               "Safety here has to include people on foot, and the process has to reach people in Chinese. "
               "The Dec 10 meeting, 6 to 7:30 pm at McGuane Park, offers Chinese, Spanish and ASL interpretation. Bring a neighbor."),
         claim_ids=["census-lephh-chinatown", "census-65-chinatown", "victims-07", "proc-meeting"]),
]

# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------
BANNED = ["bytewire.news", "focalnews.org", "memesita.com", "crashdaily.com", "news-usa.today", "wisevoter.com"]
ABBR = ["Ald.", "St.", "Ave.", "vs.", "Rd.", "Dr.", "U.S."]


def words(s):
    return len(s.split())


def sentences(s):
    t = s
    for a in ABBR:
        t = t.replace(a, a.replace(".", ""))
    t = re.sub(r"\b([A-Z])\. (?=[A-Z][a-z])", r"\1 ", t)  # initials, e.g. Richard M. Daley
    return [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", t.strip()) if x]


def load_all_claims():
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "report/web/claims/*.json"))):
        try:
            for c in json.load(open(f)):
                out[c["id"]] = (c, os.path.basename(f))
        except Exception as e:  # another agent's file mid-write
            print("WARN cannot read", f, e)
    return out


def main():
    claims_path = os.path.join(ROOT, "report/web/claims/asks.json")
    with open(claims_path, "w") as fh:
        json.dump(CLAIMS, fh, indent=1, ensure_ascii=False)

    allc = load_all_claims()
    errs = []

    def check_ids(kind, item):
        for cid in item["claim_ids"]:
            if cid not in allc:
                errs.append(f"{kind} {item['id']}: missing claim {cid}")
            elif allc[cid][0].get("label") in ("CONTRADICTED", "UNVERIFIED"):
                errs.append(f"{kind} {item['id']}: cites {allc[cid][0]['label']} claim {cid}")

    if len(CONCERNS) != 13:
        errs.append(f"expected 13 concerns, got {len(CONCERNS)}")
    for c in CONCERNS:
        check_ids("concern", c)
        if words(c["concern_fair"]) > 20: errs.append(f"{c['id']} concern_fair {words(c['concern_fair'])}w")
        if words(c["answer_headline"]) > 10: errs.append(f"{c['id']} headline {words(c['answer_headline'])}w")
        if len(sentences(c["answer"])) > 3: errs.append(f"{c['id']} answer {len(sentences(c['answer']))} sentences")
        if len(sentences(c["where_valid"])) > 2: errs.append(f"{c['id']} where_valid {len(sentences(c['where_valid']))} sentences")
        if c["verdict_label"] not in VERDICTS: errs.append(f"{c['id']} bad verdict")
    if len(TALKING) != 8:
        errs.append(f"expected 8 talking points, got {len(TALKING)}")
    for t in TALKING:
        check_ids("tp", t)
        n = words(t["text"])
        t["words"] = n
        t["seconds"] = 30
        if not 55 <= n <= 90: errs.append(f"{t['id']} talking point {n}w (target 60-85)")
    for a in ASKS:
        check_ids("ask", a)

    blob = json.dumps([CONCERNS, ASKS, TALKING, CLAIMS])
    for b in BANNED:
        if b in blob: errs.append("banned domain " + b)
    for bad in ["73 killed", "73 KSI", "62%", "42%", "+240", "8,035", "49-356", "49 to 356", "158-324", "-155 to", "135 licensed", "60 of 96"]:
        if bad in blob: errs.append("forbidden figure " + bad)
    if re.search(r"O'Neil, \d\d|O'Neil \(\d\d|O'Neil, age", blob): errs.append("O'Neil age printed")
    # mandated counterevidence
    for must in ["8,918", "160 people killed or seriously injured", "14 deaths", "-3%", "CI -8% to +2%",
                 "Milwaukee Ave", "Pershing to 59th", "FHWA", "July 2026", "fell 17% in 2025", "11.4%"]:
        if must not in blob: errs.append("missing counterevidence text: " + must)

    meta_common = {"accessed": ACC, "built_by": "tools/web/asks.py",
                   "claims_files": sorted({v[1] for v in allc.values()})}
    out = {
        "concerns.json": {"meta": dict(meta_common,
            schema={"id": "slug", "concern_fair": "<=20 words, resident's fair wording",
                    "verdict_label": "one of meta.verdict_labels", "answer_headline": "<=10 words",
                    "answer": "<=3 sentences, each with a local fact", "where_valid": "<=2 sentences",
                    "mitigation": "design/policy fix", "claim_ids": "ids in report/web/claims/*.json",
                    "audience_tags": "resident|lee|advocate"},
            verdict_labels=VERDICTS,
            note="All parking counts are our own estimates (claims curb-*); CDOT has published none."),
            "items": CONCERNS},
        "asks.json": {"meta": dict(meta_common,
            schema={"id": "slug", "priority": "1 before Dec 10 / before parking side chosen; 2 final design; 3 follow-up",
                    "ask": "the request", "why": "one sourced fact", "who": "CDOT|Ward|Streets & San|CFD",
                    "claim_ids": "ids in report/web/claims/*.json"}),
            "items": sorted(ASKS, key=lambda a: a["priority"])},
        "talking_points.json": {"meta": dict(meta_common,
            schema={"id": "slug", "title": "short label", "text": "~30 s spoken (60-85 words)",
                    "words": "int", "seconds": 30, "claim_ids": "ids in report/web/claims/*.json"}),
            "items": TALKING},
    }
    for name, obj in out.items():
        with open(os.path.join(ROOT, "report/web/data", name), "w") as fh:
            json.dump(obj, fh, indent=1, ensure_ascii=False)

    # label summary of everything cited
    cited = sorted({cid for grp in (CONCERNS, ASKS, TALKING) for x in grp for cid in x["claim_ids"]})
    labels = {}
    for cid in cited:
        if cid in allc:
            labels.setdefault(allc[cid][0]["label"], []).append(cid)
    print("cited claims:", len(cited), {k: len(v) for k, v in labels.items()})
    if errs:
        print("ERRORS:")
        for e in errs: print(" -", e)
        sys.exit(1)
    print("OK: 13 concerns,", len(ASKS), "asks, 8 talking points,", len(CLAIMS), "new claims")


if __name__ == "__main__":
    main()
