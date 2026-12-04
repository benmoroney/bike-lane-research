# Shared brief for all research agents

Project: evidence report on CDOT's proposed protected bike lane network in Bridgeport / 11th Ward, Chicago
(neighborhoods: Bridgeport, Armour Square, Chinatown, McKinley Park edge). Today: 2026-12-04.
Audience: Ald. Nicole Lee (11th Ward) / CDOT, and advocates. Tone: rigorous, sourced, fair; acknowledge real tradeoffs.
Read context/claims.md and context/user-notes.md first.

## Rules
- Write findings to research/<your-slug>/findings.md. Processed data/charts to data/processed/<your-slug>/. Reusable scripts to tools/<your-slug>/.
- Do NOT git commit or push (the coordinator does).
- Every factual statement gets a source (URL + date accessed). Mark each finding: VERIFIED / PARTIAL / UNVERIFIED / CONTRADICTED.
- Quote numbers with their exact definition, geography, and time window.
- Do NOT research private individuals (thread commenters). Public officials, journalists' published work, organizations, and crash victims as reported in news are fine. Refer to commenters only as "a resident said".
- Note data limitations and counterevidence honestly.

## Network
- Bash/curl can reach only: package registries and divvy-tripdata.s3.amazonaws.com.
- Everything else (data.cityofchicago.org, chicago.gov, census, news): use WebFetch / WebSearch.
- Chicago Data Portal SODA API works via WebFetch with server-side aggregation, e.g.
  https://data.cityofchicago.org/resource/85ca-t3if.json?$select=date_extract_y(crash_date) as yr,count(*)&$where=within_circle(location,41.8381,-87.6464,1500)&$group=yr
  Key datasets: Traffic Crashes - Crashes 85ca-t3if, People u6pd-qa9d, Vehicles 68nd-jvt3; Business Licenses r5kz-chrr; 311 v6vf-nfxy. Search the portal for Divvy stations, bike routes, ward boundaries (2023-).
- Use the scratchpad /tmp/claude-0/s/466528581480/scratchpad for large raw downloads; keep repo files small (<20 MB each).

## Findings file format
1. Summary (5-10 bullets, strongest first)
2. Claims addressed (claim # from context/claims.md -> verdict + evidence)
3. Detailed findings with sources
4. Data produced (files + how generated)
5. Gaps / open questions / items for the manager to cross-check
