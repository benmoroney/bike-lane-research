"""External multi-site evidence for the web report (slug: corridors). Imported by tools/web/corridors.py,
or run alone:  .venv/bin/python tools/web/corridors_evidence.py
Every figure below was copied from the fetched source text on 2026-12-04 (see 'read' for how it was read).
Writes report/web/data/evidence_external.json.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
A = "2026-12-04"

EVIDENCE = [
    {"id": "nyc_pbl_risk", "window": "projects installed 2009-2018; 3 yrs before/after", "source": "NYC DOT, Safe Streets for Cycling (Oct 2021)",
     "url": "https://www.nyc.gov/html/dot/downloads/pdf/safe-streets-for-cycling.pdf", "read": "primary PDF, full text",
     "scope": "100+ NYC bike-lane projects installed 2009-2018: 35 protected (31 mi), 50 conventional (46 mi), 16 shared (18 mi); "
              "3 yrs before vs after where possible; risk = cyclist injuries per estimated cyclist volume per mile",
     "figures": [
         {"k": "pbl_cyclist_risk_pct", "v": -34, "text": "Protected lanes: cyclist injury risk -34% across all study projects"},
         {"k": "pbl_high_risk_streets_pct", "v": -60, "text": "Protected lanes on the highest-risk streets: cyclist risk reduced by over 60%"},
         {"k": "conventional_risk_pct", "v": -32, "text": "Conventional lanes: -32% across all study projects"},
         {"k": "system_risk_pct", "v": -32, "text": "All bike-lane types combined: -32%"},
         {"k": "volume_pct", "v": 50, "text": "Both protected and conventional lanes raised bike volumes by over 50%"},
         {"k": "pbl_wide_oneway_pct", "v": -35, "text": "Protected lanes on one-way streets wider than 60 ft: -35%"}],
     "caveat": "NYC DOT evaluating its own projects; measures cyclist risk only (not pedestrians or drivers); "
               "DOT notes lane types were placed in different street contexts, so types are not directly comparable.",
     "label": "VERIFIED"},
    {"id": "marshall_ferenchak_2019", "window": "13 years of data (years not stated in summaries)", "source": "Marshall & Ferenchak (2019), 'Why cities with high bicycling rates are safer for all road users', Journal of Transport & Health, doi:10.1016/j.jth.2019.03.004",
     "url": "https://doi.org/10.1016/j.jth.2019.03.004", "read": "paper not read; figures from CU Denver release (ScienceDaily 2019-05-29) and co-author's university news page",
     "scope": "12 large US cities with high bike mode share, 13 years of data, over 17,000 fatalities and 77,000 severe injuries",
     "figures": [
         {"k": "top_tier_pbl_fewer_deaths_pct", "v": -44, "text": "Holding all else constant, cities in the top tier of protected bike lanes expected to have 44% fewer road deaths (all road users)",
          "url": "https://civil.unm.edu/news/2019/10/ferenchak-researches-cities-with-high-bicycling-rates.html"},
         {"k": "finding", "v": None, "text": "Protected/separated lanes, not the number of cyclists, were associated with fewer fatalities for all road users; higher intersection density also associated with safety",
          "url": "https://www.sciencedaily.com/releases/2019/05/190529113036.htm"}],
     "caveat": "Cross-sectional, city-level association, not a corridor before/after; read through press summaries only.",
     "label": "PARTIAL"},
    {"id": "fhwa_psc_bike_lanes", "window": "FHWA 2021 booklet; quoted 2026-07-16", "source": "FHWA Proven Safety Countermeasures (2021 expansion), as quoted by NPR 2026-07-16",
     "url": "https://www.npr.org/2026/07/16/nx-s1-5893672/dot-bike-lanes-speed-cameras-safety-measures", "read": "NPR article full text; FHWA page itself now returns 404",
     "scope": "FHWA's 2021 countermeasure booklet",
     "figures": [
         {"k": "bike_lane_2lane_crash_pct", "v": -30, "text": "Adding a bike lane could cut crashes on a two-lane road by as much as 30% (FHWA 2021, per NPR)"},
         {"k": "bike_lane_4lane_crash_pct", "v": -49, "text": "On a four-lane road, up to 49% (FHWA 2021, per NPR)"}],
     "caveat": "Secondary quotation of the FHWA booklet; primary page removed.",
     "label": "PARTIAL"},
    {"id": "fhwa_psc_removed", "window": "2021 list vs page read 2026-12-04", "source": "NPR, 2026-07-16; FHWA PSC index page read 2026-12-04",
     "url": "https://highways.dot.gov/safety/proven-safety-countermeasures", "read": "FHWA index page read in browser (23 items; no bike lanes, no road diets); NPR full text",
     "scope": "Federal guidance status",
     "figures": [
         {"k": "list_before", "v": 28, "text": "List had 28 countermeasures after the 2021 expansion"},
         {"k": "list_now", "v": 23, "text": "Now 23: bike lanes, road diets (roadway reconfiguration), speed safety cameras, variable speed limits and appropriate speed limits removed by July 2026"}],
     "caveat": "FHWA said the change reverses policies that 'decreased lane capacity'; it published no new safety evidence. "
               "Do not describe bike lanes or road diets as a current FHWA 'proven safety countermeasure'; say 'listed by FHWA from 2021 until July 2026'.",
     "label": "VERIFIED"},
    {"id": "road_diet_19_47", "window": "FHWA research summary (date not read)", "source": "FHWA Road Diet research summary, 19-47% total-crash reduction, as cited by NACTO (2026) after the FHWA removal",
     "url": "https://nacto.org/latest/the-evidence-hasnt-changed-proven-safety-tools-continue-to-be-effective-best-practice/",
     "read": "search-result text only (NACTO page behind bot check; FHWA page removed)",
     "scope": "4-lane undivided to 3-lane conversions (road diets)",
     "figures": [{"k": "road_diet_total_crash_pct", "v": [-19, -47], "text": "Road diets: 19% to 47% reduction in total crashes"}],
     "caveat": "Figure not read in a primary document today; widely cited FHWA range. Relevant to Archer (4-to-3) more than to Halsted.",
     "label": "PARTIAL"},
    {"id": "cdot_2025_highlights", "window": "2021 vs 2024 (crash figures); network as of end 2025", "source": "CDOT, Complete Streets 2025 Highlights",
     "url": "https://www.chicago.gov/city/en/sites/complete-streets-chicago/home/featured-projects-and-innovations/CompleteStreets2025Highlights.html",
     "read": "page text read in browser", "scope": "Chicago citywide",
     "figures": [
         {"k": "deaths_2024_vs_2021_pct", "v": -30, "text": "2024 traffic deaths 30% below the 2021 peak (US: -9%)"},
         {"k": "serious_inj_2024_vs_2021_pct", "v": -18, "text": "2024 serious injuries 18% below 2021; lowest since 2012"},
         {"k": "severe_share_2024", "v": 2, "text": "2% of 2024 crashes were severe"},
         {"k": "pbl_miles", "v": 70, "text": "Over 12 mi of protected lanes installed in 2025, nearly 70 mi citywide (over 15% of on-street network)"},
         {"k": "bikeway_miles", "v": 500, "text": "Over 500 mi of bikeways; 100 mi built in the past three years; 42% low-stress"},
         {"k": "long_ave_speeding_pct", "v": -97, "text": "Long Ave greenway one-way conversion at Addison: 97% drop in share of drivers above 20 mph"}],
     "caveat": "CDOT says its investment 'correlates' with the decline; citywide trends have many causes.",
     "label": "VERIFIED"},
    {"id": "cdot_grand", "window": "install summer 2024; crashes through 2025-11-11 (CDOT)", "source": "CDOT, Grand Avenue - Chicago to Ogden project page",
     "url": "https://www.chicago.gov/city/en/sites/complete-streets-chicago/home/featured-projects-and-innovations/projects0/GrandAveChicagotoOgden.html",
     "read": "page text read in browser", "scope": "Grand Ave, Chicago Ave to Damen; built summer 2024; crashes through 2025-11-11",
     "figures": [
         {"k": "severe_after", "v": 0, "label": "PARTIAL", "text": "Zero severe crashes since installation (through 2025-11-11), per CDOT"},
         {"k": "severe_before_per_yr", "v": 4, "label": "PARTIAL", "text": "vs 4 severe crashes per year before, per CDOT"},
         {"k": "injuries_pct", "v": -13, "text": "Injuries across all modes -13%"},
         {"k": "ridership_pct", "v": 52, "text": "Bike ridership +52% from summer of installation to 2025"},
         {"k": "vs_untreated_injuries_x", "v": 1.7, "text": "1.7x fewer injuries and 3.3x fewer pedestrian injuries than untreated Grand, Damen-Ogden"}],
     "caveat": "Our 50 m buffer check finds KSI crashes on Grand after installation, including mid-corridor ones after CDOT's "
               "2025-11-11 cutoff (see claim corr_grand_vs_cdot and corridors_meta.grand_ksi_after_install). "
               "CDOT's 'zero' holds only for its own extent and cutoff.",
     "label": "VERIFIED (as CDOT reports); our check does not reproduce 'zero'"},
]

def write():
    out = {"accessed": A, "items": EVIDENCE}
    (ROOT / "report/web/data/evidence_external.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print("wrote evidence_external.json", len(EVIDENCE))

write()
