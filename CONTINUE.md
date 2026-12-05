# Continue from phone / new session

Status as of 2026-12-04. Repo: benmoroney/bike-lane-research.

## UPDATE 2026-12-04 (night): interactive web report published
- Artifact "Close the Halsted Gap": https://claude.ai/artifact/ByrZxks21FU7N2XyFxmcGp (private until shared from claude.ai).
- GitHub Pages: .github/workflows/pages.yml deploys report/web on each push to main -> https://benmoroney.github.io/bike-lane-research/
- Source: report/web/index.html + app.js + data/ + sections/. To rebuild citations: `.venv/bin/python tools/web/build_claims.py`. To preview locally: `python3 -m http.server 8765 --directory report/web`.
- All 20 agents ran. Reviews are in report/web/review/ (factcheck, lint, codeqa, redteam); their fixes are applied.
- Corrections found: Ward 11 2021-25 = 8,918 crashes / 160 KSI / 14 deaths / 19 aged 65+ (the flyers and Lee brief were fixed). Divvy growth 2019-24 = +126%. The Chamber of Commerce opposes the plan. No survey deadline is published. 35th may lose rush-hour lanes (2017 IRIS data shows 4 peak lanes).
- Open: the Lee brief uses address-only crash definitions (Halsted bike 12/8/8/12; 35th KSI 6) while the page uses address OR 25 m buffer (13/12/10/14; 13). Align them before Dec 7 if both are shown.

## UPDATE 2026-12-04 (late): interactive web report in progress
Goal: a scrollytelling claude.ai artifact for the Lee meeting (Mon Dec 7). The decisions are in agents/WEB-BRIEF.md.
- Team of 20 agents. Shared brief: agents/WEB-BRIEF.md.
- Outputs: report/web/data/*.json|geojson (page data), report/web/claims/*.json (sourced claims), tools/web/*.py (scripts).
- Wave 1-2 (agents 1-8): basemap, network timeline, crashes, victims, divvy, sox, corridors, census.
- Waves 3-4 (agents 9-20): traffic counts, parking/curb + businesses, economics, news/process verification + Kerr article, history/VZ-plan timeline, winter/emergency/cost, concerns -> design asks for Lee, copy drafts, SVG cross-sections, then fact-check, design-rule lint, render QA.
- Page: report/web/index.html, published with publish_files (data as sibling files). D3 vector map, no tiles: the artifact CSP blocks remote images, geolocation and downloads, so "find my block" is an intersection picker and exports are Copy CSV.
- Official extents (CDOT projects page, read 2026-12-04): 35th Ashland-Halsted 1.0 mi; 26th Canal-Federal 0.25 mi; Halsted 26th-Pershing 1.5 mi; Emerald Pershing-26th 1.5 mi; Union Pershing-26th 1.5 mi. Survey and RSVP are Microsoft Forms linked from chicago.gov/bridgeport2027.

## UPDATE 2026-12-04 (evening, local session on Ben's machine)
Deadlines: **flyer due Sat Dec 5**, **meeting with Ald. Lee Mon Dec 7**, hearing Thu Dec 10.
Done this session (running locally, where data.cityofchicago.org works; chicago.gov still blocks scripted access):
- Crash data pulled. `tools/safety-crashes/crash_queries.py` now uses 10k pages and KSI-only people; `summarize_ksi.py` and `corridor_trend.py` are new. Outputs are in `data/processed/safety-crashes/`.
  - Claim 10 is now MOSTLY SUPPORTED. Bridgeport 2021-25: 3,747 crashes, 68 KSI, 4 under 18, 6 aged 65+, 5 deaths. Ward 11: 8,918 crashes, 160 KSI, 14 deaths (corrected 2026-12-04: the earlier 8,035/150 pull used a box that clipped the ward).
- New area `research/vision-zero/`: plan targets, the missed goal, the official fatality list (gzaz-isa6), and city vs ward vs Bridgeport KSI index with charts in `data/processed/vision-zero/`.
  - The Riley O'Neil dooring is confirmed in the official Vision Zero list.
- New area `research/history-daley/`: R.M. Daley's bike record (1991 advisory council, Bike 2000, Bike 2015 aim to halve bike injuries) and Halsted lane history, including the 2021 Amazon viaduct removal.
- Synthesis: `report/claims-verdicts.md` (verdict table and talking points).
- Deliverables:
  - `report/flyer/flyer.html` + `flyer.pdf`: two-sided letter. Fill in the "Prepared by" line, and have the Chinese line checked by a native speaker.
  - `report/lee-meeting/brief.md/.html/.pdf`.
  - Both are published as private claude.ai artifacts.
  - Flyer translations: `report/flyer/flyer-cantonese.*` (Traditional, written Cantonese) and `flyer-mandarin.*` (Simplified). Edit `report/flyer/i18n/*.body.html`, then run `.venv/bin/python tools/report/build_i18n.py`. Need native-speaker review before printing. The Lee brief stays English-only by decision. All three flyers (EN/Cantonese/Mandarin) are now written as advocacy FOR the proposal, aimed at persuading the 11th Ward office, with no mention of the alderperson by name. The published claude.ai flyer artifact is the older neutral version.
- Python env: `python3 -m venv .venv && .venv/bin/pip install "mcp>=1" pandas pyarrow matplotlib weasyprint markdown`.

Still open before Dec 10: read the 2017 VZ plan PDF and the bridgeport2027 page in a normal browser (survey deadline, video); confirm O'Neil's age; Justin Kerr article; Halsted/35th traffic counts; Census ACS; whether Halsted is metered or an IDOT route.

## Where we were (before this update)
Phase 1 (research) is done: 10 specialist agents ran. Every area has `research/<slug>/findings.md` (some also `agent-report.md`).
Phase 2 (verification + data pulls) and Phase 3 (synthesis + deliverables) had not started.

The proposal: CDOT "Connecting Bridgeport - Transportation Safety Proposal" (released 2026-12-02).
Halsted 26th-Pershing curb-protected (~1.5 mi); 35th Ashland-Halsted protected (~1 mi); short curb segments on 26th;
Union contraflow greenway; Emerald 2->1 lanes with back-in diagonal parking; parking removed one side of Halsted and 35th (side TBD).
**Public hearing: Thu Dec 10, 6:00-7:30 pm, McGuane Park, 2901 S. Poplar.** Survey/video reportedly at chicago.gov/bridgeport2027 (unconfirmed).
Context: CDOT planner Riley O'Neil was killed 2026-06-05 by a dooring in the painted Halsted lane (3200 S); age reported as 31 and 35.

## Area status
| Area | Folder | Data basis | Status |
|---|---|---|---|
| Proposal, process, media, history | research/process-media | search snippets | proposal.md written; Justin Kerr article NOT found/fact-checked; history mostly unsourced |
| Safety & crashes | research/safety-crashes | snippets | fatalities found; claim 10 (Bike Grid Now numbers) unverified; crash data NOT pulled |
| Divvy ridership | research/divvy-ridership | **real data** (Divvy 2019-Oct 2026) | done; 4 charts; "4 months" claim false (Jun-Sep = 53%; winter day ~1/4 of summer) |
| White Sox game days | research/sox-gameday | **real data** + Retrosheet | done for Divvy; 2026 dates inferred; bike-to-Sox groups and stadium context NOT researched |
| Economics | research/economics | snippets | CDOT 2026 study + national studies summarized; Halsted business data NOT pulled |
| Parking & curb | research/parking-curb | snippets | no CDOT space counts exist publicly; own estimates in data/processed/parking-curb |
| Traffic & emergency | research/traffic-emergency | snippets | Brighton Park "removed" claim mostly false; traffic counts NOT pulled |
| Winter & cost | research/winter-cost | snippets | no cost published; funding = capital bonds; snow clearing exists but uneven |
| Comparable corridors | research/corridors | snippets | table in data/processed/corridors; crash before/after NOT run |
| Community & concerns | research/community | snippets | findings.md + **concern-matrix.md** (16 concerns -> fair statement -> evidence -> mitigation) |

## What worked
- Divvy S3 downloads + pandas (tools/divvy/, parquet cache in scratchpad - re-download in a new session).
- WebSearch (until the shared budget ran out).
- Launching agents 3-4 at a time (9 at once failed).
- Chicago Data Portal MCP server + CLI: tools/chicago-data-mcp/ (starts and lists tools; untested against live data).

## What failed
- Cloud session network blocks data.cityofchicago.org, chicago.gov, census, news sites, MLB, weather (403 / DNS). WebFetch also blocked.
- Creating/editing the cloud environment to allow hosts was rejected by the service; must be done manually in Settings.
- Shared WebSearch budget (~200/turn) exhausted by parallel agents -> gaps.
- Subagents could not write .md files; coordinator saved their reports.
- Some search hits were AI-rewrite sites (bytewire.news, focalnews.org, memesita.com, crashdaily.com, news-usa.today, wisevoter.com): do not cite.

## Next steps (in order)
1. **Fix network** (cloud) OR **run locally** (recommended - no restrictions):
   ```
   git clone https://github.com/benmoroney/bike-lane-research && cd bike-lane-research
   pip install "mcp>=2" pandas pyarrow matplotlib
   claude mcp add chicago-data -- python tools/chicago-data-mcp/server.py
   ```
   Cloud alternative: environment settings -> Network access -> allow data.cityofchicago.org, api.us.socrata.com, www.chicago.gov, api.chicago.gov, api.census.gov, statsapi.mlb.com, chicago.suntimes.com, blockclubchicago.org, chi.streetsblog.org, dailyherald.com, cmap.illinois.gov.
2. **Run queued data queries**: `python tools/chicago-data-mcp/soda.py pending research/` plus the queries in each findings "Pending queries" section and data/processed/corridors/pending_soda_queries.txt; tools/safety-crashes/crash_queries.py (check boundary dataset IDs first).
3. **Verify against full text**: CDOT bridgeport2027 page and survey link/deadline; Sun-Times, Tribune, Streetsblog Dec 2 articles; CDOT Economic Impacts study PDF; Riley O'Neil age; Bike Grid Now claim 10 source; CDOT "47% KSI drop" method.
4. **Fill gaps**: Justin Kerr article fact-check; bike-to-Sox groups and growth; Sox stadium context; Census ACS for 11th Ward tracts; organizations' positions (Bridgeport Enviros, 11th Ward IPO, Mobility For Who, Chamber); Daley-era history sources; 2026 Sox schedule.
5. **Synthesis (manager pass)**: reconcile conflicts across areas, build claim-by-claim verdict table (context/claims.md), drop unverified items.
6. **Deliverables** for alder/CDOT and advocates: interactive web page with maps, shareable doc (PDF/Word), one-page flyer, slide deck. Priority: a flyer + talking points ready **before Dec 10 hearing**.

## Open questions for Ben
- What was meant by the "2023-24 Wicker Park pilot"? (Agents found only the 2017 Milwaukee Ave pilot and 2025 car-free Sundays.)
- Is the Dec 10 hearing the target for a first deliverable?

## Rules carried forward
- Address concerns fairly; never research private commenters (claims only, anonymized).
- Every fact gets a source + VERIFIED/PARTIAL/UNVERIFIED label.
- Commit and push after each step.

---

## Prompt to paste (phone or new session)
```
Continue the Bridgeport bike lane report in repo benmoroney/bike-lane-research.
Read CONTINUE.md, agents/BRIEF.md, context/claims.md, and research/community/concern-matrix.md first.
Then do the next unfinished step in CONTINUE.md "Next steps". If data.cityofchicago.org is unreachable, say so
and work on steps that don't need it (e.g. drafting the Dec 10 hearing flyer from verified findings only).
Launch at most 3 agents at a time, keep a shared search budget in mind, and save agent reports into research/.
Update CONTINUE.md and commit + push after each step.
```
