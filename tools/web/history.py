"""Build the sourced timeline (1991-2026) and the 2017 Vision Zero plan fact file.

Outputs:
  report/web/data/timeline.json
  report/web/data/vz_plan.json
  report/web/claims/history.json

All content is hand-curated from (a) the local PDF research/17_0612 VZ Action Plan_FOR WEB.pdf
(page numbers = PDF page index = printed page number; checked with pdftotext on all 88 pages) and
(b) web sources fetched or searched on 2026-12-04. Run: .venv/bin/python tools/web/history.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ACC = "2026-12-04"
PDF = "research/17_0612 VZ Action Plan_FOR WEB.pdf"
VZURL = "https://www.chicago.gov/content/dam/city/depts/cdot/VisionZero/17_0612%20VZ%20Action%20Plan_FOR%20WEB.pdf"
VZLIST = "https://data.cityofchicago.org/d/gzaz-isa6"

U = {
    "dailyline": "https://www.thedailyline.com/chicagos-bike-lane-efforts-have-fallen-short-for-decades-can-lightfoot-help-the-city-catch-up",
    "csm": "https://www.csmonitor.com/2002/0730/p02s02-usgn.html",
    "pbc": "https://pbcchicago.com/press_releases/daley-opens-new-millennium-park-bicycle-station/",
    "gov06": "https://nyc.streetsblog.org/2006/12/08/chicago-a-city-whose-mayor-cares-about-bicycling",
    "sb15": "https://chi.streetsblog.org/2015/10/09/cdot-didnt-hit-100-mile-pbl-goal-but-they-did-transform-the-bike-network",
    "sb11": "https://nyc.streetsblog.org/2011/06/08/look-out-portland-new-york-minneapolis-here-comes-chicago",
    "kinzie": "https://nyc.streetsblog.org/2011/12/01/kinzie-street-the-first-of-many-protected-bike-lanes-for-chicago",
    "sfc": "https://www.chicago.gov/content/dam/city/depts/cdot/bike/general/ChicagoStreetsforCycling2020.pdf",
    "divvy": "https://www.dnainfo.com/chicago/20130628/downtown/divvy-bike-share-program-debuts-chicago",
    "dna13": "https://www.dnainfo.com/chicago/20130905/bridgeport/halsted-street-gets-bike-lanes-between-bridgeport-loop",
    "sb21": "https://chi.streetsblog.org/2021/09/22/cdot-announces-major-bikeway-push-still-no-plans-for-a-cohesive-protected-network/",
    "sb22viad": "https://chi.streetsblog.org/2022/02/16/cdot-replaced-halsted-bike-lane-with-sidewalk-route-many-advocates-arent-lovin-it",
    "abc22": "https://abc7chicago.com/post/chicago-bike-lanes-street-safety-concrete-protected/12003940/",
    "sb23": "https://chi.streetsblog.org/2023/04/11/chicago-cycling-strategy-lays-out-a-vision-for-a-connected-protected-bikeway-network",
    "cs24": "https://chicago.gov/city/en/sites/complete-streets-chicago/home/featured-projects-and-innovations/CompleteStreets2024Highlights.html",
    "sb25halsted": "https://chi.streetsblog.org/2025/01/03/all-is-quiet-on-new-years-day-5th-and-final-part-of-sbcs-bike-lane-fest-2024-south-side",
    "jo25": "https://pubt.io/view/14FFDC89E8003F952EC0197C246024143FB9F5AE",
    "bc0607": "https://blockclubchicago.org/2026/06/07/city-worker-who-improved-bike-infrastructure-killed-while-biking-in-bridgeport/",
    "bc0609": "https://blockclubchicago.org/2026/06/09/hundreds-ride-through-bridgeport-to-honor-cyclist-riley-oneil-and-demand-safer-streets-people-are-dying/",
    "sb0925": "https://chi.streetsblog.org/2026/09/25/at-bike-lane-uprising-party-la-spata-giannoulias-and-cdots-powe-urged-activists-to-keep-pushing-for-safe-streets",
    "st1202": "https://chicago.suntimes.com/transportation/2026/12/02/bridgeport-bike-lane-greenway-cdot",
    "sb1202": "https://chi.streetsblog.org/2026/12/02/six-months-after-cdot-planner-riley-oneils-halsted-bike-crash-his-colleagues-hope-to-install-protected-lanes-there",
}

# ---------------------------------------------------------------- timeline
# Entries that also appear in report/web/data/network_milestones.json keep the same date, prec and label.
T = [
    ("1991", "year", "city", "Mayor Richard M. Daley creates the Mayor's Bicycle Advisory Council",
     "Daley was mayor from 1989 to 2011. The council released the Bike 2000 Plan the next year.",
     "The Daily Line, 2021-04-27", U["dailyline"], "VERIFIED"),
    ("1992", "year", "city", "Bike 2000 Plan calls for at least 300 miles of bikeways",
     "Its stated aim was to make Chicago bicycle-friendly by the year 2000.",
     "The Daily Line, 2021-04-27 (quoting the Streets for Cycling 2020 plan)", U["dailyline"], "VERIFIED"),
    ("2002-07-30", "day", "city", "Mayor Daley, an avid cyclist, turns his passion into bike policy",
     "The Monitor reported he regularly rode more than 150 miles on weekend and Monday dawn rides. By then the city had about 70 miles of bike lanes and its 8,000th bike rack.",
     "Christian Science Monitor, 2002-07-30", U["csm"], "VERIFIED"),
    ("2004", "year", "city", "Daley opens the Millennium Park Bicycle Station downtown",
     "The station opened in Millennium Park for downtown bike commuters. It was later renamed the McDonald's Cycle Center.",
     "Public Building Commission of Chicago press release", U["pbc"], "VERIFIED"),
    ("2006", "year", "city", "Bike 2015 Plan aims to halve bike injuries citywide",
     "Goals included 5% of trips under 5 miles made by bike and a bikeway within half a mile of every resident. Governing called Daley 'a biker himself'.",
     "Governing, via Streetsblog NYC, 2006-12-08", U["gov06"], "VERIFIED"),
    ("2011", "year", "city", "Mayor Emanuel pledges 100 miles of protected bike lanes in four years",
     "The pledge was in his 2011 transition plan, which defined protected lanes as separated from moving cars. He restated it as 100 miles of separated lanes in his first term.",
     "Streetsblog Chicago 2015-10-09; Streetsblog NYC 2011-06-08", U["sb15"], "VERIFIED"),
    ("2011-06", "month", "city", "Kinzie Street gets Chicago's first protected bike lane",
     "About half a mile, Milwaukee Ave to Wells St, installed in Emanuel's first weeks. The official opening date is less certain than the year.",
     "Streetsblog NYC 2011-12-01", U["kinzie"], "VERIFIED"),
    ("2012-12", "month", "city", "Streets for Cycling Plan 2020 proposes a 645-mile bike network",
     "The plan set out neighborhood greenways, crosstown routes and spoke routes. By April 2021 about 359 miles of lanes existed, about 26.7 of them protected.",
     "CDOT plan PDF (search summaries; chicago.gov blocks scripts); The Daily Line 2021-04-27", U["sfc"], "PARTIAL"),
    ("2013-06", "month", "city", "Divvy bike share opens with 70 stations",
     "Seventy stations opened with five more that weekend, toward a planned 4,000 bikes. DNAinfo dated its launch story June 28, 2013.",
     "DNAinfo Chicago, 2013-06-28", U["divvy"], "VERIFIED"),
    ("2013-09", "month", "bridgeport", "CDOT adds barrier, buffered and painted lanes on Halsted",
     "The Halsted project ran from 26th St north to Van Buren, with buffered lanes also from Garfield Blvd to Pershing. In Bridgeport itself Halsted kept paint only: buffered from 26th to 31st, plain lanes south to Pershing.",
     "DNAinfo Chicago, 2013-09-05; Chicago Data Portal bike routes hvv9-38ut (Dec 2025) for the Bridgeport lane types", U["dna13"], "VERIFIED"),
    ("2015-10-09", "day", "city", "City claims 103 'protected' miles; only 19.5 have physical barriers",
     "The other 83.5 miles were buffered paint lanes, which CDOT relabeled 'buffer-protected' and counted toward the goal. The whole bike network was 292 miles.",
     "Streetsblog Chicago, 2015-10-09", U["sb15"], "VERIFIED"),
    ("2017-06", "month", "city", "Vision Zero plan sets goal of zero traffic deaths by 2026",
     "Interim 2020 targets were 20% fewer deaths and 35% fewer serious injuries than 2010-14. No Bridgeport street was named a High Crash Corridor.",
     "Vision Zero Chicago Action Plan 2017-2019, pp. 1, 7, 29", VZURL, "VERIFIED"),
    ("2020", "year", "city", "Traffic deaths rise to 153, missing the 2020 Vision Zero target",
     "CDOT's own fatality list counts 120 deaths in 2019 and 153 in 2020. The plan's 2020 goal was about 89 a year (different source, IDOT).",
     "CDOT Vision Zero fatality list (gzaz-isa6), pulled 2026-12-04; plan p. 83", VZLIST, "VERIFIED"),
    ("2021", "year", "city", "Chicago traffic deaths peak at 186",
     "This is the highest year on CDOT's fatality list, which starts in 2019. Deaths then fell every year through 2025.",
     "CDOT Vision Zero fatality list (gzaz-isa6), pulled 2026-12-04", VZLIST, "VERIFIED"),
    ("2021-09-22", "day", "city", "CDOT announces 100 miles of new and upgraded bikeways",
     "The $17 million from Lightfoot's Chicago Works plan covered 2021-2022. Only 12 of the 100 miles were protected lanes.",
     "Streetsblog Chicago, 2021-09-22", U["sb21"], "VERIFIED"),
    ("2021-12", "month", "bridgeport", "CDOT removes Halsted's northbound lane under the viaduct for trucks",
     "The lane north of 26th St became a truck turn lane for a new Amazon facility, and cyclists were signed onto the sidewalk. 11th Ward groups protested on Dec 29.",
     "Streetsblog Chicago, 2022-02-16", U["sb22viad"], "VERIFIED"),
    ("2022-06-29", "day", "city", "City pledges concrete curbs on all protected bike lanes by 2023",
     "CDOT said it would upgrade 15 miles and add 10 new miles of protected lanes in 2022. Whether every lane got curbs by end of 2023 is not checked here.",
     "ABC7 Chicago, 2022-06-30", U["abc22"], "VERIFIED"),
    ("2023-03-29", "day", "city", "Chicago Cycling Strategy plans 150 more miles, mostly low-stress",
     "About 80% of the next 150 miles would be protected lanes, greenways or trails. CDOT expected to finish in three years or less if funding continued.",
     "Streetsblog Chicago 2023-04-11; CBS Chicago / Sun-Times 2023-03-29", U["sb23"], "VERIFIED"),
    ("2024", "year", "city", "CDOT installs over 15 miles of protected lanes in 2024",
     "CDOT also reported nearly 16 miles of neighborhood greenways that year. The CDOT page was read only through search summaries.",
     "CDOT Complete Streets 2024 Highlights (search summary)", U["cs24"], "PARTIAL"),
    ("2024", "year", "bridgeport", "Protected lanes reach Halsted just south of Bridgeport, Pershing to 59th",
     "This left Bridgeport's 1.5 miles of Halsted as the unprotected gap between protected stretches to the north and south. Some sections lacked physical barriers in January 2025.",
     "CDOT 2024 Highlights (search summary); Streetsblog Chicago 2025-01-03", U["sb25halsted"], "PARTIAL"),
    ("2025", "year", "city", "Chicago traffic deaths fall to 100, down 46% from 2021",
     "CDOT's fatality list counts 100 deaths in 2025 against 186 in 2021. That is still far from the plan's goal of zero by 2026.",
     "CDOT Vision Zero fatality list (gzaz-isa6), pulled 2026-12-04", VZLIST, "VERIFIED"),
    ("2025-09-23", "day", "city", "Johnson administration reports 100+ miles of new bikeways",
     "The city said 2025 was on track for a record 15 miles of protected lanes and 22 miles of greenways, with 82% of new projects low-stress. The 'record' is a mid-year projection.",
     "City of Chicago press release, 2025-09-23 (via PUBT mirror)", U["jo25"], "PARTIAL"),
    ("2026-06-05", "day", "bridgeport", "Riley O'Neil killed after dooring in Halsted's painted bike lane",
     "The city's Vision Zero record at 3234 S Halsted says a driver opened a door into the bike lane and he was struck by another vehicle. O'Neil was a CDOT Complete Streets planner.",
     "CDOT Vision Zero fatality list (gzaz-isa6); Block Club Chicago 2026-06-07", U["bc0607"], "VERIFIED"),
    ("2026-06", "month", "bridgeport", "Hundreds ride through Bridgeport to honor O'Neil, demand safer streets",
     "The ride included a vigil at Palmisano Park and a die-in at 32nd and Halsted. A separate protest on June 15 demanded protected lanes.",
     "Block Club Chicago 2026-06-09; Streetsblog Chicago 2026-06-17 (June 15 protest)", U["bc0609"], "VERIFIED"),
    ("2026-09-25", "day", "city", "CDOT counts about 500 bikeway miles, 70 of them protected",
     "The 'bikeways' total includes off-street trails. It is not directly comparable to on-street mileage in the city data portal.",
     "Streetsblog Chicago 2026-09-25 (CDOT statistics)", U["sb0925"], "VERIFIED"),
    ("2026-10", "month", "city", "Vision Zero's 2026 deadline arrives with 92 deaths through October",
     "CDOT's list counts 92 traffic deaths from Jan 1 to Oct 28, 2026. The 2017 plan's goal was zero by 2026.",
     "CDOT Vision Zero fatality list (gzaz-isa6), pulled 2026-12-04, latest record 2026-10-28", VZLIST, "VERIFIED"),
    ("2026-12-02", "day", "bridgeport", "CDOT proposes 'Connecting Bridgeport' protected lanes on Halsted and 35th",
     "The plan proposes curb-protected lanes on Halsted from 26th to Pershing and protected lanes on 35th from Ashland to Halsted, with parking removed from one side of each. Back-in diagonal parking on Emerald Ave would add spaces.",
     "Streetsblog Chicago and Sun-Times, 2026-12-02", U["sb1202"], "VERIFIED"),
    ("2026-12-10", "day", "bridgeport", "Public meeting scheduled at McGuane Park on the Bridgeport proposal",
     "The meeting is Thursday, Dec 10, 6:00-7:30 pm, at the McGuane Park Fieldhouse, 2901 S Poplar Ave. CDOT also posted a video and an online survey.",
     "Streetsblog Chicago, 2026-12-02", U["sb1202"], "VERIFIED"),
]
timeline = [dict(zip(["date", "prec", "scope", "title", "detail", "source", "url", "label"], t)) for t in T]
timeline = [{k: e[k] for k in ["date", "prec", "title", "detail", "scope", "source", "url", "label"]} for e in timeline]

# ---------------------------------------------------------------- VZ plan facts
P = lambda *p: list(p)
vz = {
    "meta": {
        "title": "Vision Zero Chicago Action Plan 2017-2019",
        "published": "June 2017 (cover; PDF created 2017-06-12)",
        "mayor": "Rahm Emanuel",
        "file": PDF,
        "url": VZURL,
        "pages": 88,
        "page_note": "Page numbers are PDF page = printed page number (identical in this file). Text read with pdftotext on all 88 pages; charts and maps on pp. 17, 19, 28, 30, 31, 54 and 64 checked visually (rendered images).",
        "accessed": ACC,
        "correction": "research/vision-zero/findings.md cites the targets at 'p. 6, 22'. pp. 6 and 22 are section title pages; the targets are on pp. 7, 20, 27, 41, 55, 65 and the table on p. 83.",
    },
    "goal": {"text": "Eliminate traffic fatalities and serious injuries by 2026", "pages": P(1, 3, 7, 20)},
    "benchmarks_2020": [
        # k: short key, t: target text, base: 2010-14 annual avg, goal: 2020 value, p: pages
        {"k": "deaths", "t": "Reduce deaths from traffic crashes 20% citywide by 2020", "base": 111, "goal": 89, "p": P(7, 20, 83)},
        {"k": "serious_inj", "t": "Reduce serious injuries from traffic crashes 35% by 2020", "base": 1896, "goal": 1232, "p": P(7, 20, 83)},
        {"k": "hca", "t": "Reduce severe crashes in High Crash Areas by 40%", "base": 591, "goal": 355, "p": P(27, 83)},
        {"k": "hcc", "t": "Reduce severe crashes on High Crash Corridors by 40%", "base": 306, "goal": 183, "p": P(27, 83)},
        {"k": "hardship_deaths", "t": "Reduce traffic deaths for people in high economic hardship communities by 25%", "base": 42, "goal": 32, "p": P(27, 83)},
        {"k": "speed_ksi", "t": "Decrease speed-related fatal and serious injury crashes by 25%", "base": 300, "goal": 225, "p": P(41, 83)},
        {"k": "awareness", "t": "Increase awareness of dangerous driving behaviors by 33% (survey)", "base": None, "goal": None, "p": P(41, 83)},
        {"k": "pledge", "t": "Have 100,000 Chicago residents sign the Vision Zero Pledge", "base": None, "goal": 100000, "p": P(41, 83)},
        {"k": "mode_share", "t": "Increase share of adults who walk, bike or take transit to work by 10% (long-term: 50% non-auto commuters by 2030)", "base": "35%", "goal": "39%", "p": P(55, 83)},
        {"k": "ped_intersections", "t": "Proven pedestrian safety countermeasures at 300 intersections", "base": None, "goal": 300, "p": P(55, 83)},
        {"k": "fleet", "t": "Eliminate severe crashes involving City fleets, transit vehicles and public chauffeurs", "base": None, "goal": 0, "p": P(65, 83)},
    ],
    "goals": [
        {"n": 1, "t": "Invest equitably in communities most affected by severe traffic crashes", "p": P(7, 23, 27)},
        {"n": 2, "t": "Change behaviors and perceptions to build a culture of safety", "p": P(7, 23, 41)},
        {"n": 3, "t": "Make streets safer for all users", "p": P(7, 23, 55)},
        {"n": 4, "t": "Policies, training and technology for safer vehicles and professional drivers", "p": P(7, 23, 65)},
    ],
    "baseline_2010_14": {
        "source": "IDOT 2010-2014, excluding interstate expressways",
        "killed": {"2010": 120, "2011": 101, "2012": 122, "2013": 113, "2014": 98, "total": 554, "avg": 111},
        "serious_inj": {"2010": 1844, "2011": 1800, "2012": 1826, "2013": 1982, "2014": 2028, "total": 9480, "avg": 1896},
        "ksi_change": "+8% from 2010 to 2014",
        "serious_injury_def": "IDOT 'incapacitating' injury: transported from the scene by ambulance (e.g. head injuries, deep lacerations, broken bones, internal bleeding)",
        "headline": "Five people seriously injured every day; someone killed every three days",
        "p": P(14, 15, 83, 85),
    },
    "definitions": {
        "hcc": {
            "text": "Candidate corridors came from the spatial pattern of 2010-2014 non-expressway fatal and serious-injury crashes. Each was ranked by injury crashes per mile, with extra weight for fatal and serious-injury crashes. The list totals 70 miles: the 50 miles with the highest weighted index, downtown limited to 10 miles, plus corridors that ranked high for one mode (pedestrian, bicyclist or motorist).",
            "count": "31 neighborhood + 12 downtown corridors listed (p. 29); 70 miles (pp. 29, 34, 56)",
            "p": P(29),
        },
        "hca": {
            "text": "The top 14 community areas (top 20th percentile) on a composite score: fatal and serious-injury crashes in total, per 100,000 residents and per square mile, plus economic hardship and the share of crashes that were fatal or serious. They are grouped into 8 named areas.",
            "share": "The 8 areas are 20% of the city's land and 25% of its population, but 36% of fatal crashes (p. 30) or 36% of severe crashes (p. 31; the plan is inconsistent)",
            "p": P(29, 30, 31),
        },
    },
    "hca_list": [
        # n: name, ksi: serious injuries and fatalities per 100,000 residents (2010-2014; plan states no annual vs 5-yr basis), hard: % census tracts high economic hardship
        {"n": "Belmont-Cragin", "ksi": 269, "hard": 76},
        {"n": "Austin", "ksi": 357, "hard": 59},
        {"n": "Near Northwest Side", "ksi": 367, "hard": 41},
        {"n": "West Side", "ksi": 607, "hard": 84},
        {"n": "Near West Side", "ksi": 736, "hard": 56},
        {"n": "Downtown", "ksi": 605, "hard": 12},
        {"n": "Englewood", "ksi": 481, "hard": 89},
        {"n": "Washington Park", "ksi": 404, "hard": 46},
    ],
    "hca_citywide": {"ksi": 302, "hard": 33},
    "hca_community_areas": ["Belmont Cragin", "Austin", "Humboldt Park", "West Town", "West Garfield Park", "East Garfield Park", "North Lawndale", "Near West Side", "Near North Side", "Loop", "West Englewood", "Englewood", "Grand Boulevard", "Washington Park"],
    "hca_list_p": P(30, 31),
    "hca_note": "The citywide 302 per 100,000 has no stated period. 2010-14 KSI totalled 10,034, about 370 per 100,000 over five years, so do not compare local rates against 302.",
    "hcc_list_p": P(29),
    "hcc_list": ["1 Devon: California-Clark", "2 Broadway: Foster-Grace", "3 Western: Lawrence-Irving Park", "4 Belmont: Pulaski-Kedzie",
                 "5 Clark: Irving Park-LaSalle", "6 Fullerton: Meade-California", "7 Western: George-Chicago", "8 Milwaukee: Kedzie-Ogden",
                 "9 Damen: Fullerton-Superior", "10 Ashland: Fullerton-Van Buren", "11 North: Austin-Laramie", "12 Chicago: Central-Cicero",
                 "13 Chicago: Pulaski-Kedzie", "14 Chicago: Paulina-State", "15 Lake: Lockwood-Hamlin", "16 Cicero: Chicago-Arthington",
                 "17 Pulaski: Division-Roosevelt", "18 Roosevelt: Halsted-Michigan", "19 Lake Shore Dr: Division-Roosevelt",
                 "20 Western Ave/Blvd: 35th-Garfield", "21 Pulaski: Archer-71st", "22 Garfield: Halsted-King", "23 Ashland: 59th-69th",
                 "24 Western: 63rd-74th", "25 Stony Island: 63rd-79th", "26 Halsted: Marquette-79th", "27 Cottage Grove: 75th-87th",
                 "28 Ashland: 78th-87th", "29 79th: State-Drexel", "30 87th: Damen-Halsted", "31 Stony Island: 87th-95th"],
    "hcc_downtown": ["Michigan: Oak-Roosevelt", "Orleans: Chicago-Ohio", "Ontario: Orleans-Fairbanks", "Ohio: Orleans-Fairbanks",
                     "LaSalle: Ontario-Wacker", "State: Chicago-Harrison", "Fairbanks: Huron-North Water", "Wacker: Jackson-Columbus",
                     "Washington: Wacker-Michigan", "Randolph: Clark-Michigan", "Dearborn: Lake-Monroe", "Congress: Wells-Michigan"],
    "local_check": {
        "verdict": "Nothing in Bridgeport, Armour Square or the 11th Ward is a High Crash Corridor or High Crash Area in the 2017 plan",
        "halsted": "Listed only from Marquette Rd (6700 S) to 79th St (#26), about 3.5 miles south of Bridgeport's south edge at Pershing (3900 S)",
        "35th": "Only as an endpoint of #20 'Western Ave/Blvd from 35th to Garfield' (on Western, not 35th St)",
        "archer": "Only as an endpoint of #21 'Pulaski from Archer to 71st'",
        "31st": "Not mentioned",
        "nearest": "#18 Roosevelt from Halsted to Michigan and the north end of #20 (Western at 35th) fall inside the study box but outside the 2023 11th Ward (ward lon -87.675 to -87.630, lat 41.812 to 41.860; Western is about -87.685, Roosevelt about 41.867)",
        "hca": "The 8 areas are made up of 14 community areas (pp. 30-31). None is Bridgeport (60), Armour Square (34), McKinley Park (59) or Near South Side (33). The nearest are Near West Side and Downtown.",
        "caveat": "Selection used 2010-2014 crashes and weighted economic hardship. Bridgeport's bike-crash rise (2023-26) and O'Neil's death came later, and the plan's Goal 3 tools (protected lanes, right-sizing) apply citywide (p. 56).",
        "p": P(28, 29, 30, 31),
    },
    "tools": [
        {"t": "Protected bike lanes are named as a Complete Streets design element", "p": P(56)},
        {"t": "Right-sizing streets: a road diet or narrower lanes, with reclaimed space for refuge islands, bump-outs, sidewalk, turn lanes, bus lanes or bike lanes", "p": P(56)},
        {"t": "Others named: pedestrian refuge islands, bump-outs, countdown timers and leading pedestrian intervals, hybrid beacons and RRFBs, accessible signals, in-road stop-for-pedestrian signs, speed feedback signs", "p": P(56)},
        {"t": "High Crash Corridor redesigns may change signage, markings, signals and 'curbside use (adding or removing parking)'", "p": P(34, 79)},
        {"t": "Design streets to target speeds at or below the limit: fewer or narrower lanes, street trees and parking that 'emphasize the limits of the roadway'", "p": P(46)},
        {"t": "A person hit at 30 mph is 74% more likely to be killed than at 25 mph (AAA Foundation via Wired)", "p": P(46)},
        {"t": "Multi-department review of every traffic death, with funds prioritized for rapid-response fixes at fatal crash sites", "p": P(50, 80)},
        {"t": "Automated speed enforcement: speeding halves within 90 days of camera operation; 18% fewer injury crashes in Child Safety Zones in year one", "p": P(49)},
        {"t": "Truck side guards and convex/crossover mirrors on City fleet; required for City-funded trucks", "p": P(66, 67, 70)},
        {"t": "Promote and expand Divvy (over 10 million trips; covers 100+ sq mi and over 70% of households)", "p": P(59)},
        {"t": "Construct improvements on 10 High Crash Corridors in 2017; plan by end of 2017 for 'the remaining 25' (inconsistent with the 43 listed on p. 29)", "p": P(79)},
    ],
    "bike_stats": [
        {"t": "People bicycling are five times more likely than people in vehicles to be killed or seriously injured in a crash", "w": "2010-2014, IDOT", "p": P(19)},
        {"t": "Fatal crashes by mode: cyclist deaths are a small slice of each year's total; the chart has no data labels, so no count is given", "w": "2010-2014, IDOT", "p": P(19)},
        {"t": "Bike commuters rose 28% and the cyclist KSI rate per 10,000 bike commuters fell 22% (walking: +16%, -20%)", "w": "2010-2014, ACS 5-yr and IDOT", "p": P(54)},
        {"t": "Large vehicles: 8% of miles driven but 12% of fatal bicyclist and pedestrian crashes", "w": "2010-2014 IDOT; CMAP model 2016", "p": P(64)},
        {"t": "21% of fatal bicycle crashes involved a large vehicle in 2010-2014, 67% in 2016", "w": "2016 figure is interim CPD data, no counts given (p. 85)", "p": P(64, 85)},
        {"t": "UK side-guard mandate: cyclist deaths in side-impact truck crashes fell 61%, pedestrian deaths 20% (Volpe)", "w": "UK, cited", "p": P(66)},
        {"t": "Streets with walking and biking safety upgrades saw fewer crashes for all users (no numbers given)", "w": "not stated", "p": P(54)},
        {"t": "Citywide: almost 250 miles of on-street bikeways installed since the Complete Streets policy", "w": "as of 2017", "p": P(21)},
    ],
    "dooring": {
        "found": False,
        "text": "The plan has no dooring statistic or mention. A text search of all 88 pages for 'door' found none; text inside images was not searched. The plan has no bike-specific death count, only a chart (p. 19).",
    },
    "equity": [
        {"t": "Black Chicagoans' fatality rate is 5.6 per 100,000, against 3.5 for Latino and 2.5 for white residents (citywide 3.7); 49% of fatal crash victims were Black", "p": P(17)},
        {"t": "Fatality rate by economic hardship of the community: high 4.8, medium 3.2, low 1.6 per 100,000; 47% of people killed lived in high-hardship communities", "p": P(17)},
        {"t": "Asian / Pacific Islander mortality rate not reported because of small numbers", "p": P(85)},
        {"t": "Commit to equitable investment; key outreach materials in English, Spanish, Polish and Mandarin", "p": P(21)},
        {"t": "Police traffic laws fairly; increased citations not a success metric; education over fines", "p": P(7, 21, 44)},
        {"t": "Mission: safe streets for everyone 'regardless of who we are or where we live'; resources distributed equitably", "p": P(9, 24)},
        {"t": "Community-led High Crash Area plans; projects should prioritize high-hardship communities", "p": P(32, 33, 75)},
    ],
    "other": [
        {"t": "72% of fatal crashes involve one or more of: speeding, failure to yield, phone use, DUI, disobeying signs and signals", "p": P(40)},
        {"t": "Vision Zero Pledge includes 'Obey Chicago's 30 MPH speed limit'", "p": P(43)},
        {"t": "Data period 2010-2014; analysis buffer 75 ft from corridor centerline; 2015-16 interim figures are CPD data", "p": P(85)},
    ],
}

# ---------------------------------------------------------------- claims
def C(i, claim, value, definition, geography, window, source, url, label, note=""):
    return {"id": i, "claim": claim, "value": value, "definition": definition, "geography": geography,
            "window": window, "source": source, "url": url, "accessed": ACC, "label": label, "note": note}

VZS = "Vision Zero Chicago Action Plan 2017-2019 (local PDF: %s)" % PDF
claims = [
    C("hist-vz-goal", "Chicago's 2017 Vision Zero plan set a goal of eliminating traffic deaths and serious injuries by 2026",
      "2026", "Plan goal statement", "City of Chicago", "Plan published June 2017", VZS + ", pp. 1, 7, 20", VZURL, "VERIFIED"),
    C("hist-vz-2020", "The plan's 2020 targets: 20% fewer deaths (111 to 89 a year) and 35% fewer serious injuries (1,896 to 1,232)",
      "-20% / -35%", "Against the 2010-2014 annual average, IDOT non-expressway crashes", "City of Chicago", "Baseline 2010-14; target 2020",
      VZS + ", pp. 7, 20, 83", VZURL, "VERIFIED", "findings.md cites p. 6, 22; correct pages are 7, 20, 83"),
    C("hist-vz-base", "In 2010-2014, 554 people were killed and 9,480 seriously injured in Chicago traffic crashes",
      "554 / 9,480", "IDOT data, excludes interstate expressways; serious = incapacitating", "City of Chicago", "2010-2014",
      VZS + ", p. 15", VZURL, "VERIFIED", "KSI rose 8% over the period (p. 15)"),
    C("hist-vz-hcc-local", "No street in Bridgeport, Armour Square or the 11th Ward was a High Crash Corridor in the 2017 plan",
      "0 of 43", "Plan's 31 neighborhood + 12 downtown corridors (70 mi), ranked on 2010-14 injury crashes per mile",
      "11th Ward (2023 map), Bridgeport (60), Armour Square (34)", "2010-2014 crash data", VZS + ", pp. 28-29", VZURL, "VERIFIED",
      "Halsted listed only Marquette-79th (#26). Roosevelt Halsted-Michigan (#18) and Western from 35th (#20) are inside the study box but outside the ward. Counterevidence for 'top priority' framing: Bridgeport's case rests on 2023-26 bike crashes, not the 2017 list."),
    C("hist-vz-hca-local", "Bridgeport, Armour Square, McKinley Park and Near South Side were not High Crash Areas in the 2017 plan",
      "0 of 14 community areas", "Top 14 community areas on composite KSI and economic-hardship score", "Community areas 60, 34, 59, 33",
      "2010-2014", VZS + ", pp. 29-31", VZURL, "VERIFIED", "Economic hardship was part of the score."),
    C("hist-vz-hca-share", "The 8 High Crash Areas hold 25% of Chicagoans and 20% of the land but 36% of fatal crashes",
      "36%", "Share of fatal (p. 30) or severe (p. 31) crashes; plan inconsistent", "8 High Crash Areas", "2010-2014",
      VZS + ", pp. 30-31", VZURL, "PARTIAL", "p. 30 says fatal crashes, p. 31 says severe crashes"),
    C("hist-vz-pbl", "The Vision Zero plan names protected bike lanes and road diets as street-safety tools",
      "listed", "Complete Streets design elements and 'right-sized streets'", "Citywide", "2017-2019 plan",
      VZS + ", p. 56", VZURL, "VERIFIED"),
    C("hist-vz-parking", "The plan names adding or removing parking as a redesign tool for High Crash Corridors",
      "'curbside use (adding or removing parking)'", "Action under Goal 1", "High Crash Corridors", "2017-2019 plan",
      VZS + ", pp. 34, 79", VZURL, "VERIFIED", "Counterpoint on p. 46: parking listed among elements that can help reduce speeds."),
    C("hist-vz-bike5x", "People on bikes were five times more likely than people in cars to be killed or seriously injured in a crash",
      "5x", "Share of crashes resulting in KSI, by mode", "City of Chicago", "2010-2014", VZS + ", p. 19", VZURL, "VERIFIED"),
    C("hist-vz-bikerate", "From 2010 to 2014 bike commuters rose 28% while the cyclist death and serious-injury rate fell 22%",
      "+28% / -22%", "KSI per 10,000 bike commuters; ACS 5-yr and IDOT", "City of Chicago", "2010-2014", VZS + ", p. 54", VZURL, "VERIFIED",
      "Safety-in-numbers framing; walking +16% / -20%"),
    C("hist-vz-trucks", "Large vehicles were in 21% of fatal bike crashes in 2010-14 and 67% in 2016",
      "21% / 67%", "Share of fatal bicycle crashes involving a vehicle larger than a passenger van", "City of Chicago",
      "2010-2014 (IDOT); 2016 (CPD interim)", VZS + ", pp. 64, 85", VZURL, "PARTIAL", "2016 figure is interim CPD data with no counts; small numbers"),
    C("hist-vz-dooring", "The 2017 Vision Zero plan contains no dooring statistic",
      "none", "Text search of all 88 pages for 'door'", "n/a", "n/a", VZS, VZURL, "VERIFIED", "Text inside images not searched"),
    C("hist-vz-rapid", "The plan commits to reviewing every traffic death and funding rapid fixes at fatal crash sites",
      "commitment", "Goal 2 action", "Citywide", "2017-2019 plan", VZS + ", pp. 50, 80", VZURL, "VERIFIED",
      "Relevant to the 3234 S Halsted death site; whether CDOT did a review there is not known"),
    C("hist-vz-equity", "Black Chicagoans were more than twice as likely as white Chicagoans to die in a traffic crash",
      "5.6 vs 2.5 per 100,000", "Traffic crash fatality rate by race", "City of Chicago", "2010-2014", VZS + ", p. 17", VZURL, "VERIFIED"),
    C("hist-vz-lang", "The plan commits to outreach materials in English, Spanish, Polish and Mandarin",
      "4 languages", "Citywide policy", "Citywide", "2017-2019 plan", VZS + ", p. 21", VZURL, "VERIFIED", "Relevant to Chinatown outreach"),
    C("hist-vz-2020-missed", "Chicago missed the 2020 target: deaths rose from 120 (2019) to 153 (2020)",
      "120 -> 153", "CDOT Vision Zero fatality list deaths per year", "City of Chicago", "2019-2020", "CDOT Vision Zero fatality list gzaz-isa6",
      VZLIST, "VERIFIED", "Plan's 89 target uses IDOT definitions; sources differ"),
    C("hist-vz-2021", "Chicago traffic deaths peaked at 186 in 2021", "186", "CDOT Vision Zero fatality list", "City of Chicago", "2021",
      "CDOT Vision Zero fatality list gzaz-isa6", VZLIST, "VERIFIED"),
    C("hist-vz-2025", "Chicago traffic deaths fell to 100 in 2025, 46% below the 2021 peak", "100", "CDOT Vision Zero fatality list",
      "City of Chicago", "2025", "CDOT Vision Zero fatality list gzaz-isa6", VZLIST, "VERIFIED"),
    C("hist-vz-2026", "In the plan's target year, 92 people died in Chicago traffic through Oct 28, 2026", "92",
      "CDOT Vision Zero fatality list", "City of Chicago", "2026-01-01 to 2026-10-28 (latest record)", "CDOT Vision Zero fatality list gzaz-isa6",
      VZLIST, "VERIFIED", "Partial year"),
    C("hist-1991", "Mayor Richard M. Daley created the Mayor's Bicycle Advisory Council in 1991", "1991", "", "Chicago", "1991",
      "The Daily Line 2021-04-27", U["dailyline"], "VERIFIED"),
    C("hist-1992", "The 1992 Bike 2000 Plan called for at least 300 miles of bikeways", "300 mi", "", "Chicago", "1992",
      "The Daily Line 2021-04-27", U["dailyline"], "VERIFIED"),
    C("hist-daley-ride", "Mayor Daley regularly rode more than 150 miles on weekend and Monday dawn rides", ">150 mi", "", "Chicago", "as of 2002",
      "Christian Science Monitor 2002-07-30", U["csm"], "VERIFIED", "No source found for Daley riding in Bridgeport specifically"),
    C("hist-2006", "Daley's Bike 2015 Plan aimed to cut bike injuries in half and get 5% of trips under 5 miles by bike",
      "-50% injuries; 5% trips", "Plan goals", "Chicago", "2006 plan, target 2015", "Governing via Streetsblog NYC 2006-12-08", U["gov06"], "VERIFIED"),
    C("hist-2011", "Emanuel's 2011 transition plan pledged 100 miles of protected bike lanes in four years", "100 mi", "Protected = separated from moving cars",
      "Chicago", "2011-2015", "Streetsblog Chicago 2015-10-09; Streetsblog NYC 2011-06-08", U["sb15"], "VERIFIED"),
    C("hist-2015", "By Oct 2015 the city claimed 103 'protected' miles, but only 19.5 had physical barriers; 83.5 were buffered paint",
      "19.5 of 103", "Barrier-protected vs buffered", "Chicago", "May 2011 to Oct 2015", "Streetsblog Chicago 2015-10-09", U["sb15"], "VERIFIED"),
    C("hist-2012", "The 2012 Streets for Cycling Plan proposed a 645-mile bike network", "645 mi", "", "Chicago", "Dec 2012 (month from search summaries)",
      "The Daily Line 2021-04-27; CDOT plan PDF", U["dailyline"], "PARTIAL", "Year and 645 mi VERIFIED; December release month from search summaries only"),
    C("hist-2021-miles", "By April 2021 Chicago had about 359 miles of bike lanes, about 26.7 of them protected", "359 / 26.7 mi", "",
      "Chicago", "as of April 2021", "The Daily Line 2021-04-27", U["dailyline"], "VERIFIED"),
    C("hist-divvy", "Divvy bike share opened in late June 2013 with 70 stations", "70 stations", "", "Chicago", "June 2013",
      "DNAinfo 2013-06-28", U["divvy"], "VERIFIED", "Station counts vary by source (65-75); five more opened that weekend"),
    C("hist-2021-lightfoot", "In Sept 2021 CDOT announced 100 miles of new and upgraded bikeways, only 12 of them protected",
      "100 / 12 mi", "", "Chicago", "2021-2022", "Streetsblog Chicago 2021-09-22", U["sb21"], "VERIFIED", "$17M Chicago Works"),
    C("hist-2022-curbs", "In June 2022 the city pledged concrete curbs on all protected bike lanes by end of 2023", "end of 2023", "", "Chicago",
      "2022-2023", "ABC7 Chicago 2022-06-30", U["abc22"], "VERIFIED", "Completion not checked"),
    C("hist-2025-johnson", "Johnson's administration reported 100+ miles of new bikeways and a projected record 15 protected miles in 2025",
      "100+ mi; 15 mi", "Mid-year projection", "Chicago", "2023-2025", "City of Chicago press release 2025-09-23 (PUBT mirror)", U["jo25"], "PARTIAL",
      "'Record 15' conflicts with CDOT's 'over 15 miles' in 2024 (network_milestones m2024record)"),
    C("hist-oneil", "Riley O'Neil, a CDOT Complete Streets planner, was killed on 2026-06-05 after a driver opened a door into the Halsted bike lane",
      "2026-06-05", "Official Vision Zero record: 3234 S Halsted, cyclist", "Halsted St, Bridgeport", "2026-06-05",
      "CDOT Vision Zero fatality list gzaz-isa6; Block Club 2026-06-07", U["bc0607"], "VERIFIED", "Do not state age (sources conflict)"),
    C("hist-proposal", "CDOT released 'Connecting Bridgeport' on 2026-12-02: protected lanes on Halsted (26th-Pershing) and 35th (Ashland-Halsted)",
      "2026-12-02", "", "Bridgeport", "2026-12-02", "Streetsblog Chicago and Sun-Times 2026-12-02", U["sb1202"], "VERIFIED",
      "2026-12-02 is a Wednesday (proposal.md says Tue)"),
    C("hist-hearing", "A public meeting on the proposal is scheduled for Thu Dec 10, 2026, 6:00-7:30 pm, McGuane Park Fieldhouse, 2901 S. Poplar",
      "2026-12-10", "", "Bridgeport", "2026-12-10", "Streetsblog Chicago 2026-12-02 (fetched)", U["sb1202"], "VERIFIED"),
]


claims += [
    C("hist-2002-lanes", "By 2002 Chicago had about 70 miles of bike lanes and had installed its 8,000th bike rack", "70 mi; 8,000 racks", "",
      "Chicago", "as of mid-2002", "Christian Science Monitor 2002-07-30", U["csm"], "VERIFIED", "CSM also said the rack count was the most of any US city"),
    C("hist-2004", "Mayor Daley opened the Millennium Park Bicycle Station in 2004", "2004", "", "Downtown Chicago", "2004",
      "Public Building Commission of Chicago press release", U["pbc"], "VERIFIED", "Later renamed McDonald's Cycle Center"),
    C("hist-kinzie", "Kinzie Street got Chicago's first protected bike lane in June 2011", "2011-06", "About 0.5 mi, Milwaukee to Wells",
      "Kinzie St", "2011", "Streetsblog NYC 2011-12-01", U["kinzie"], "VERIFIED", "Same as network_milestones m2011; opening day PARTIAL"),
    C("hist-halsted2013", "In 2013 CDOT added barrier, buffered or standard lanes on Halsted from 26th St to Van Buren", "2013-09", "",
      "Halsted St, 26th St to Van Buren", "2013", "DNAinfo 2013-09-05", U["dna13"], "VERIFIED", "Same as network_milestones m2013halsted"),
    C("hist-viaduct", "In Dec 2021 CDOT removed Halsted's northbound bike lane under the Orange Line/Metra viaduct for a truck turn lane", "2021-12", "",
      "Halsted St north of 26th St", "2021-12", "Streetsblog Chicago 2022-02-16", U["sb22viad"], "VERIFIED", "Same as network_milestones m2021viaduct"),
    C("hist-strategy2023", "The 2023 Chicago Cycling Strategy planned 150 more miles of bikeways, about 80% low-stress", "150 mi; ~80%", "",
      "Chicago", "2023-03-29", "Streetsblog Chicago 2023-04-11", U["sb23"], "VERIFIED", "Same as network_milestones m2023strategy"),
    C("hist-2024-record", "CDOT installed over 15 miles of protected bike lanes and nearly 16 miles of greenways in 2024", "15+ mi; ~16 mi", "",
      "Chicago", "2024", "CDOT Complete Streets 2024 Highlights (search summary)", U["cs24"], "PARTIAL", "chicago.gov not fetched; same as m2024record"),
    C("hist-2024-halsted", "Protected lanes were installed on Halsted from Pershing Rd to 59th St, just south of Bridgeport", "~2.5 mi", "",
      "Halsted St, Pershing to 59th", "2024", "CDOT 2024 Highlights (search summary); Streetsblog Chicago 2025-01-03", U["sb25halsted"], "PARTIAL",
      "Same as m2024halsted (scope 'near' there, 'bridgeport' in timeline); some sections lacked barriers in Jan 2025"),
    C("hist-memorial", "Hundreds rode through Bridgeport in June 2026 to honor Riley O'Neil and demand safer streets", "hundreds", "",
      "Bridgeport", "2026-06", "Block Club Chicago 2026-06-09", U["bc0609"], "VERIFIED", "Vigil at Palmisano Park, die-in at 32nd and Halsted"),
    C("hist-2026-cdot", "CDOT says Chicago has about 500 miles of bikeways, about 70 of them protected", "~500 / ~70 mi", "Bikeways include trails",
      "Chicago", "as of 2026-09-25", "Streetsblog Chicago 2026-09-25", U["sb0925"], "VERIFIED", "Same as m2026cdot"),
]

# timeline date -> claim id, for label consistency
TL2C = {"1991": "hist-1991", "1992": "hist-1992", "2002-07-30": "hist-daley-ride", "2004": "hist-2004", "2006": "hist-2006",
        "2011": "hist-2011", "2011-06": "hist-kinzie", "2012-12": "hist-2012", "2013-06": "hist-divvy", "2013-09": "hist-halsted2013",
        "2015-10-09": "hist-2015", "2017-06": "hist-vz-goal", "2020": "hist-vz-2020-missed", "2021": "hist-vz-2021",
        "2021-09-22": "hist-2021-lightfoot", "2021-12": "hist-viaduct", "2022-06-29": "hist-2022-curbs", "2023-03-29": "hist-strategy2023",
        "2025": "hist-vz-2025", "2025-09-23": "hist-2025-johnson", "2026-06-05": "hist-oneil", "2026-06": "hist-memorial",
        "2026-09-25": "hist-2026-cdot", "2026-10": "hist-vz-2026", "2026-12-02": "hist-proposal", "2026-12-10": "hist-hearing"}


def check():
    seen = set()
    for e in timeline:
        assert e["prec"] in ("year", "month", "day"), e
        assert e["scope"] in ("city", "bridgeport"), e
        pat = {"year": r"^\d{4}$", "month": r"^\d{4}-\d{2}$", "day": r"^\d{4}-\d{2}-\d{2}$"}[e["prec"]]
        assert re.match(pat, e["date"]), e
        assert len(e["title"].split()) <= 12, ("title", e["title"])
        assert len(re.findall(r"[.!?](\s|$)", e["detail"])) <= 2, ("detail", e["detail"])
        assert e["label"] in ("VERIFIED", "PARTIAL", "UNVERIFIED", "CONTRADICTED")
        assert not re.search(r"\b3[15]\b", e["title"] + e["detail"]) or "O'Neil" not in e["title"] + e["detail"]
    for c in claims:
        assert c["id"] not in seen; seen.add(c["id"])
        assert c["label"] in ("VERIFIED", "PARTIAL", "UNVERIFIED", "CONTRADICTED")
    # timeline vs claims labels
    cl = {c["id"]: c["label"] for c in claims}
    for e in timeline:
        cid = TL2C.get(e["date"]) or ("hist-2024-halsted" if e["scope"] == "bridgeport" else "hist-2024-record")
        assert cl[cid] == e["label"], (e["date"], e["label"], cid, cl[cid])
    # milestones overlap: same date/prec/label
    ms = json.load(open(ROOT / "report/web/data/network_milestones.json"))["milestones"]
    for m in ms:
        for e in timeline:
            if e["url"] == m["url"] and e["date"][:4] == m["date"][:4]:
                assert (e["date"], e["label"]) == (m["date"], m["label"]), (e["title"], m["id"])


if __name__ == "__main__":
    timeline.sort(key=lambda e: e["date"] + {"year": "-00", "month": "-31", "day": ""}[e["prec"]])
    check()
    out = ROOT / "report/web/data"
    (out / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, separators=(",", ":")))
    (out / "vz_plan.json").write_text(json.dumps(vz, ensure_ascii=False, separators=(",", ":")))
    (ROOT / "report/web/claims/history.json").write_text(json.dumps(claims, ensure_ascii=False, indent=1))
    print(len(timeline), "timeline entries;", len(claims), "claims")
    for f in ["data/timeline.json", "data/vz_plan.json", "claims/history.json"]:
        print(f, (ROOT / "report/web" / f).stat().st_size, "bytes")
