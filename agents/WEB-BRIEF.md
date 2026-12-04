# Brief: interactive web report (team of 20, Dec 2026)

Today is 2026-12-04. Repo root: /home/virtualkid/Desktop/bike-lane-research
Goal: one scrollytelling web page (a claude.ai artifact) that argues FOR CDOT's "Connecting Bridgeport" protected-bike-lane
proposal and shows the real tradeoffs (parking especially) with mitigations. Deadline: shown to Ald. Nicole Lee (11th Ward)
on Mon Dec 7. Main scroll is for undecided residents of Bridgeport, Armour Square and Chinatown, then layered deep-dives
for Ald. Lee (design asks, data tables, method). English only. No personal byline.

Read first: CONTINUE.md, report/claims-verdicts.md, research/process-media/proposal.md, and the findings.md of your area.

## Your output (the coordinator writes the page; you do NOT write HTML)
1. Page-ready data: `report/web/data/<your-slug>.json` (or .geojson). Keep each file small: under ~400 KB, coordinates
   rounded to 5 decimals, short keys, no unused properties. Put the schema at the top of your report.
2. Claims: `report/web/claims/<your-slug>.json`: an array of
   `{"id","claim","value","definition","geography","window","source","url","accessed","label","note"}`
   where label is VERIFIED / PARTIAL / UNVERIFIED / CONTRADICTED. One row per number or fact the page might print.
   Write each claim as a short assertion (e.g. "Halsted bike crashes rose from ~2/yr (2021-22) to 8-12/yr (2023-26)").
3. Scripts that produced data: `tools/web/<your-slug>.py` (run with `.venv/bin/python`; pip install into .venv if needed).
4. Your final message: a short report (what you made, file paths, top 5 headline-able findings with labels, gaps).
   If you cannot write files for any reason, put the JSON in your final message instead.

## Data access
- Chicago Data Portal works from this machine. Use `.venv/bin/python tools/chicago-data-mcp/soda.py query <id> "<soql>"`,
  or import it (`sys.path.insert(0,'tools/chicago-data-mcp'); import soda; soda.query(...)`), or the chicago-data MCP tools.
  It reads credentials from .env automatically; never print, copy or quote .env.
- Use server-side aggregation and $limit/$offset paging. Keep raw downloads in /tmp/claude-1000/s/539581188030/scratchpad.
- Census API (api.census.gov) and Divvy S3 should work. chicago.gov blocks scripts: note it and move on.
- Web search: at most ~20 searches per agent (shared budget). Never cite these AI-rewrite sites: bytewire.news, focalnews.org,
  memesita.com, crashdaily.com, news-usa.today, wisevoter.com.

## Geography
- Study area bbox: lat 41.805-41.870, lon -87.700 to -87.615. Core: 11th Ward (2023 ward map), community areas
  Bridgeport (60), Armour Square (34), McKinley Park (59), Near South Side (33, Chinatown edge).
- Proposal: Halsted 26th St -> Pershing Rd (39th) curb-protected (~1.5 mi); 35th St Ashland -> Halsted protected (~1 mi);
  26th St curb segments (Canal->Stewart; Wentworth->Federal); Union Ave contraflow greenway; Emerald Ave 2->1 lanes with
  back-in diagonal parking. Parking removed one side of Halsted and 35th (side TBD).

## Evidence rules (strict)
- Every number: exact definition, geography, time window, source URL, access date, label. 2026 is a partial year: say through which date.
- Use our own crash pull (Bridgeport 2021-25: 3,747 crashes, 68 KSI, 5 deaths), not the 73/7 social-media claim.
- Riley O'Neil: name him; do NOT state his age (sources conflict: 31 vs 35).
- Crash victims may be named only when named in the official Vision Zero list or mainstream news (Sun-Times, Tribune,
  Block Club, Streetsblog, WTTW, ABC7, NBC5, WBEZ). Never research private individuals or social-media commenters.
- Do not reuse template numbers like "42%", "+240 miles", "40%"; every figure must come from data or a cited source.
- No filler prose. Assertion-style one-line claims. Note counterevidence honestly.
- Do not git commit or push.
