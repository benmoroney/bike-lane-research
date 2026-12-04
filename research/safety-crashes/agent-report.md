<!-- Agent hand-back report, saved by coordinator (agent file writes were blocked). Sources accessed 2026-12-04. -->

## Safety & crashes: what I found

I couldn't pull any crash numbers. The city data portal didn't resolve, and every news site I tried to open failed the same way: Streetsblog, Sun-Times, ABC7, Daily Herald, Chicago City Wire, Focal News. All findings therefore come from web search result text, not full articles. The shared search budget ran out before I finished checking 2023-2026 pedestrian deaths.

**Claims 8 and 9: VERIFIED. "Riley" and the city employee are the same person, Riley O'Neil.**
- **Crash:** He was a CDOT Complete Streets planner who earlier ran the bike parking program. On Fri 2026-06-05, about 4:40 p.m., he was riding north in the paint-only bike lane on the 3200 block of S. Halsted.
- **Cause:** The driver of a parked white sedan opened a door into his path. He hit the door, was thrown into traffic, and was struck by a semi or large truck.
- **Citations:** The sedan driver was cited (reports mention unsafe opening of a door, no insurance and a suspended license). No criminal charges were reported, and I found no citation for the truck driver.
- **Age:** June coverage says 35; some December coverage says 31. 35 is the better-supported figure.
- **Sun-Times headline:** Real, dated 2026-12-02. It covers CDOT's "Connecting Bridgeport" proposal:
  - curb-protected lanes on Halsted from 26th to Pershing (about 1.5 mi);
  - curb-protected lanes on 35th from Ashland to Halsted (about 1 mi);
  - a Union Ave greenway with two-way bike traffic;
  - parking removed from one side of Halsted and one side of 35th;
  - back-in diagonal parking added on Emerald;
  - CDOT says speeds on some Bridgeport streets reach 50-70 mph;
  - public hearing Dec 10 at McGuane Park.

**Claim 10 (Bike Grid Now: 3,000+ crashes, 73 KSI, 7 deaths): UNVERIFIED but plausible.**
- I could not find their post or the CDOT document it cites.
- Scaling citywide totals to Bridgeport's area gives about the same numbers. Crashes come out somewhat higher than claimed; serious injuries and deaths are close.
- The portal query that would settle it (Q3) is written in the findings file. It needs to confirm whether the figures count crashes or people, and whether expressway crashes are included.

**Other deaths in the area from the news (2018-2026, not a complete list):**
- **Eldon Weng, 59, pedestrian, Oct 2021:** hit-and-run by an SUV on the 3000 block of S. Archer, Bridgeport.
- **Fengan Yan, 55, bicyclist, 2022-08-27:** on the 400 block of W. 26th, Armour Square, an unlicensed, uninsured SUV driver ran a 4-way stop and hit him from behind.
- **Guo Ning Li, 78, pedestrian, Mar 2023:** at 24th and Wentworth in Chinatown, a left-turning van driver failed to yield in the crosswalk. Whether that spot is in Ward 11 or Ward 25 still needs checking.
- In each of these deaths and O'Neil's, police cited the driver, which bears on claim 17. Four cases are not a statistic.
- A secondhand report of a child on a bike hit at 35th and Halsted is unverified.
- **Ghost bikes:** I found no confirmed ghost bike locations. The likely sites are Halsted at 32nd (O'Neil) and 26th St (Yan).

**Vision Zero:** None of the 8 High Crash Areas in the 2017 plan appears to cover the 11th Ward. Whether any of the 43 High Crash Corridors runs through the ward is unverified and needs the 2018 corridor plan PDF.

**CDOT's own safety figures:**
- **Protected-lane streets:** CDOT says deaths and serious injuries fell 47% on streets that got protected lanes, versus 27% citywide.
- **Time window conflict:** The Sun-Times says 2022-2024; Streetsblog, quoting CDOT, says 2021-2025.
- **Rating:** PARTIAL. The method isn't published, and these streets may have been picked because they had unusually many crashes, which would overstate the drop.

**Research evidence:**
- **Marshall & Ferenchak 2019:** in 12 US cities, more protected or separated lanes went with fewer deaths for all road users, while the cycling rate itself didn't matter. Caveats: it shows an association only, "separated" includes off-street trails, and a published letter criticizes the model. The "44%" figure sometimes quoted could not be confirmed, so don't use it.
- **Teschke et al. 2012:** in Toronto and Vancouver, cycle tracks carried about one-ninth the injury risk of major streets with parked cars and no bike lane.
- **IIHS (Cicchino) 2020:** the main fair concern. Two-way protected lanes at street level had higher risk, mostly at intersections and driveways; one-way lanes were about the same as major roads. Injuries were rarely severe.
- **FHWA road diets:** converting four lanes to three cuts total crashes 19-47%, though results vary by site.
- **Design point:** Curb-side protected lanes put the parked cars between riders and traffic, which removes the kind of crash that killed O'Neil. That is my reasoning from the design, not a study finding.

**Open items for you:**
- Run the queries in the findings file once the portal is reachable.
- Find the Bike Grid Now post and its CDOT source; it is possibly in the Dec 10 hearing slides.
- Confirm O'Neil's age.
- Get the method behind CDOT's 47% figure and the speed data behind its 50-70 mph claim.
- Hosts that need allowing for full-text checks: data.cityofchicago.org, chi.streetsblog.org, chicago.suntimes.com, blockclubchicago.org, chicago.gov.

**Files:**
- /home/user/bike-lane-research/research/safety-crashes/findings.md — all findings with sources and verdicts, plus the portal queries (Q1-Q7) in its "Pending queries" section.
- /home/user/bike-lane-research/tools/safety-crashes/crash_queries.py — script that pulls the crash and people data and writes a summary by area, year, mode, age group and severity. Not run yet; the two boundary dataset IDs in it need checking first.
- /home/user/bike-lane-research/data/processed/safety-crashes/ — empty until the script runs.