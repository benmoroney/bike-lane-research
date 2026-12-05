"""Process / press / Kerr fact-check data for the web report (agent 11, slug: process).

Most content is hand-curated from full-text reads on 2026-12-04 (sources in each row).
The only computed part is a ward / community-area spot check along W. 35th St, used to
fact-check Justin Kerr's McKinley Park claims (Chicago Data Portal, live query).

Run: .venv/bin/python tools/web/process.py
Writes: report/web/data/process.json, report/web/claims/process.json
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/chicago-data-mcp"))
import soda  # noqa: E402

ACC = "2026-12-04"
U = {
    "st": "https://chicago.suntimes.com/transportation/2026/12/02/bridgeport-bike-lane-greenway-cdot",
    "trib": "https://www.dailyherald.com/2026/12/02/bike-lanes-halsted-bridgeport/",
    "sb": "https://chi.streetsblog.org/2026/12/02/six-months-after-cdot-planner-riley-oneils-halsted-bike-crash-his-colleagues-hope-to-install-protected-lanes-there",
    "sb617": "https://chi.streetsblog.org/2026/06/17/complete-streets-planner-riley-oneil-died-in-a-paint-only-bike-lane-protesters-demand-we-value-people-over-parking",
    "cw": "https://chicagocitywire.com/cdot-to-hold-dec-10-hearing-on-bridgeport-safety-proposal",
    "abc7": "https://abc7chicago.com/post/riley-oneil-cdot-chicago-employee-known-bike-safety-work-killed-semi-crash-cycling-halsted-street-bridgeport/19248650/",
    "cdot": "https://www.chicago.gov/bridgeport2027",
    "cdotproj": "https://www.chicago.gov/content/city/en/sites/complete-streets-chicago/home/featured-projects-and-innovations/projects0/ConnectingBridgeport/ConnectingBirdgeportProjects.html",
    "cdot35": "https://www.chicago.gov/content/city/en/sites/complete-streets-chicago/home/featured-projects-and-innovations/projects0/35thStAshlandtoHalsted.html",
    "flyer": "https://api.chicago.gov/filenet5/servlets/getDocumentContent?applicationId=CompleteStreets&documentId=%7B10832DA2-0000-C91C-8794-449EA06D19C6%7D",
    "survey": "https://forms.cloud.microsoft/Pages/ResponsePage.aspx?id=qc02cC0GUUGBRJfdxW5wJ-iZDikALy9FmI9hJIfwnD5UOVhNT08wOVc0U1lOUFhBRlBZNVRCU1cwOC4u",
    "rsvp": "https://forms.cloud.microsoft/Pages/ResponsePage.aspx?id=qc02cC0GUUGBRJfdxW5wJ-iZDikALy9FmI9hJIfwnD5UQ0FEUzdWNzJMMDVKRkhLSzBQNjNLNTNORC4u",
    "ward": "https://www.chicago.gov/city/en/about/wards/11.html",
    "nl0607": "https://chicago-newsletter-aggregator.pages.dev/newsletter/311106d2-92aa-4966-9e1b-312d756b87f5",
    "nl1201": "https://chicago-newsletter-aggregator.pages.dev/newsletter/f4cb3c4a-28ed-4454-8450-e7c57afc065d",
    "k_forum": "https://mckinleypark.news/neighborhood/forums/neighborhood-news/616-meeting-for-bike-lanes-and-parking-removal-on-35th-street",
    "k0727": "https://mckinleypark.news/news/8527-no-plans-to-remove-parking-for-bike-lanes-says-alderwoman",
    "k0709": "https://mckinleypark.news/news/8479-planning-points-to-west-35th-street-for-protected-bike-lanes",
    "kpoll": "https://mckinleypark.news/news/polls/8492-bike-lanes-on-west-35th-street",
    "swchamber": "https://mckinleypark.news/about/announcements/8557-southwest-chamber-talks-bike-lanes-and-businesses",
    "bgn": "https://bikegridnow.org",
    "wards": "https://data.cityofchicago.org/d/p293-wvbd",
    "cas": "https://data.cityofchicago.org/d/igwz-8jzy",
}


# ---------- computed: ward / community area along W. 35th St ----------
def where(lon, lat):
    pt = f"'POINT ({lon} {lat})'"
    w = soda.query("p293-wvbd", f"SELECT ward WHERE intersects(the_geom, {pt})")
    c = soda.query("igwz-8jzy", f"SELECT community WHERE intersects(the_geom, {pt})")
    return (w[0]["ward"] if w else None, c[0]["community"].title() if c else None)


def ward_check():
    # 35th St centerline ~41.8307; sample 70 m north / south of centerline.
    lons = [-87.6466, -87.6520, -87.6560, -87.6620, -87.6655,  # Halsted -> Ashland (proposal)
            -87.6700, -87.6760, -87.6800, -87.6850]            # Ashland -> Western (not in proposal)
    rows = []
    for lon in lons:
        n = where(lon, 41.8313)
        s = where(lon, 41.8301)
        rows.append({"lon": lon, "n_ward": n[0], "s_ward": s[0], "n_ca": n[1], "s_ca": s[1]})
    return rows


def main():
    wc = ward_check()
    prop = [r for r in wc if r["lon"] >= -87.6655]
    west = [r for r in wc if r["lon"] < -87.6655]
    prop_wards = sorted({r["n_ward"] for r in prop} | {r["s_ward"] for r in prop})
    split_west = sum(1 for r in west if r["n_ward"] != r["s_ward"])
    print("35th St ward check:")
    for r in wc:
        print(" ", r)

    timeline = [
        {"date": "2023-11-01", "date_label": "Nov 2023", "event": "CDOT's Southwest Side Neighborhood Bike Network task force names 35th St a priority corridor; its notes call for protected lanes with parking tradeoffs", "source": "CDOT 35th St project page; McKinley Park News (task-force notes)", "url": U["cdot35"], "label": "PARTIAL"},
        {"date": "2026-06-04", "date_label": "Before June 5, 2026", "event": "11th Ward Safe Streets Union members ask Ald. Lee for protected Halsted lanes in meetings (per the group's organizer)", "source": "Chicago Tribune via Daily Herald", "url": U["trib"], "label": "PARTIAL"},
        {"date": "2026-06-05", "event": "CDOT Complete Streets planner Riley O'Neil killed on Halsted near 32nd St: doored in the painted lane, then struck by a semi", "source": "ABC7; Streetsblog; Sun-Times; CDOT Vision Zero list", "url": U["abc7"], "label": "VERIFIED"},
        {"date": "2026-06-07", "event": "11th Ward newsletter: 35th St (Halsted-Ashland) lane plan 'still in planning'; Lee has commissioned a CDOT traffic study, Pershing to 29th", "source": "11th Ward newsletter (via newsletter tracker)", "url": U["nl0607"], "label": "PARTIAL"},
        {"date": "2026-06-08", "event": "Memorial ride for O'Neil; Lee: 'It's going to take all of us working together to get physical infrastructure that protects people better.'", "source": "Streetsblog Chicago", "url": U["sb617"], "label": "VERIFIED"},
        {"date": "2026-06-15", "event": "Chicago, Bike Grid Now! protest ride on Halsted to the ward's Democratic Party office; demand: improve safety on Halsted", "source": "Streetsblog Chicago", "url": U["sb617"], "label": "PARTIAL"},
        {"date": "2026-06-20", "date_label": "June-Nov 2026", "event": "Per the Safe Streets Union organizer: advocates had pushed for a decade, but talks became serious only after June 5; Lee then met monthly with advocates, CDOT and, later, the Greater Bridgeport and South Loop Chamber", "source": "Sun-Times", "url": U["st"], "label": "PARTIAL"},
        {"date": "2026-07-23", "event": "12th Ward Ald. Ramirez: 'no plans to remove parking' on her stretch of 35th (Ashland-Western), outside this proposal", "source": "McKinley Park News (quoting her Facebook comment)", "url": U["k0727"], "label": "PARTIAL"},
        {"date": "2026-12-01", "event": "CDOT posts 'Connecting Bridgeport' proposal, video, survey online (Tue); ward newsletter dated Dec 1 promotes it; CDOT flyers to 35th/Halsted businesses and Emerald/Union residents", "source": "Sun-Times ('released online Tuesday'); 11th Ward newsletter (via tracker)", "url": U["st"], "label": "PARTIAL"},
        {"date": "2026-12-02", "event": "Sun-Times, Tribune and Streetsblog report the proposal (Wed)", "source": "Sun-Times; Tribune; Streetsblog", "url": U["st"], "label": "VERIFIED"},
        {"date": "2026-12-03", "date_label": "Dec 3, 2026 (inferred from 'Thursday')", "event": "Greater Bridgeport and South Loop Chamber issues statement opposing 'external proposals' (Sun-Times: 'Thursday')", "source": "Sun-Times (updated article)", "url": U["st"], "label": "VERIFIED"},
        {"date": "2026-12-10", "event": "CDOT Community Open House, 6:00-7:30 pm, McGuane Park Fieldhouse, 2901 S. Poplar Ave.; ASL, Spanish and Chinese interpretation", "source": "CDOT project page and meeting flyer", "url": U["cdot"], "label": "VERIFIED"},
    ]

    for t in timeline:
        t.setdefault("date_label", t["date"])

    quotes = [
        {"who": "Ald. Nicole Lee (11th)", "role": "Alderperson", "quote": "As they are currently, I'm interested in seeing what the community response to it is and making adjustments.", "url": U["trib"], "date": "2026-12-02"},
        {"who": "Ald. Nicole Lee (11th)", "role": "Alderperson", "quote": "I don't believe that the way that they're written today is going to end up being … what we end up with at the end.", "url": U["trib"], "date": "2026-12-02"},
        {"who": "Ald. Nicole Lee (11th)", "role": "Alderperson", "quote": "Business, and the ability of the police to sort of get to where they need to go is something that weighs heavy on my mind", "url": U["trib"], "date": "2026-12-02"},
        {"who": "Ald. Nicole Lee (11th)", "role": "Alderperson", "quote": "The question is, what and how.", "url": U["trib"], "date": "2026-12-02"},
        {"who": "Ald. Nicole Lee (11th)", "role": "Alderperson", "quote": "We're all trying to learn from some of those challenges and ensure that, you know, we're doing this in the most thoughtful way possible", "url": U["trib"], "date": "2026-12-02"},
        {"who": "Ald. Nicole Lee (11th)", "role": "Alderperson", "quote": "It's going to take all of us working together to get physical infrastructure that protects people better.", "url": U["sb617"], "date": "2026-06-08"},
        {"who": "Ald. Nicole Lee (11th)", "role": "Alderperson (on O'Neil, social media post quoted by ABC7)", "quote": "by all accounts a great public servant who was passionate about bike accessibility", "url": U["abc7"], "date": "2026-06-07"},
        {"who": "Amanda Woodall", "role": "CDOT senior planner (project video)", "quote": "Which side of the street is not predetermined.", "url": U["trib"], "date": "2026-12-02"},
        {"who": "Amanda Woodall", "role": "CDOT senior planner (project video)", "quote": "proven features for reducing crash severity by encouraging safer vehicle speeds", "url": U["trib"], "date": "2026-12-02"},
        {"who": "Erica Schroeder", "role": "CDOT spokesperson", "quote": "Input gathered during this phase will directly inform final project designs and implementation timelines.", "url": U["trib"], "date": "2026-12-02"},
        {"who": "Erica Schroeder", "role": "CDOT spokesperson", "quote": "early community engagement phase", "url": U["trib"], "date": "2026-12-02"},
        {"who": "CDOT spokesperson", "role": "CDOT (on O'Neil)", "quote": "We are deeply saddened by the loss of our beloved colleague, Riley.", "url": U["abc7"], "date": "2026-06-07"},
        {"who": "David Powe", "role": "CDOT Assistant Commissioner, Complete Streets (Reddit post, quoted by Streetsblog)", "quote": "Our hearts are broken, but we want to make sure Riley's legacy lives on.", "url": U["sb"], "date": "2026-06"},
        {"who": "Mayor Brandon Johnson", "role": "Mayor (on O'Neil)", "quote": "a valued colleague and dedicated advocate whose work touched communities across Chicago", "url": U["abc7"], "date": "2026-06-07"},
        {"who": "Greater Bridgeport and South Loop Chamber of Commerce", "role": "Business association (statement)", "quote": "external proposals that entirely ignore the negative effects on our livelihoods and families, especially when those proposals are advanced without community input", "url": U["st"], "date": "2026-12-03 (inferred from 'Thursday')"},
        {"who": "11th Ward Safe Streets Union (organizer, by email)", "role": "Resident safety group", "quote": "Too many people have been injured or killed in Bridgeport because of fast, unsafe driving on our neighborhood streets", "url": U["trib"], "date": "2026-12-02"},
    ]

    survey = {
        "url": U["survey"], "page": U["cdot"], "rsvp": U["rsvp"],
        "platform": "Microsoft Forms",
        "languages": ["English", "Spanish", "Traditional Chinese"],
        "anonymous": "Form says it does not collect name/email unless you provide it",
        "deadline": None,
        "deadline_note": "No closing date stated in: CDOT project page, survey form header, CDOT meeting flyer, Sun-Times, Tribune, Streetsblog, City Wire, 11th Ward newsletter (Dec 1). Do not imply it closes Dec 10.",
        "source": "CDOT project page + survey form, read 2026-12-04",
    }

    ward_office = {
        "name": "Ald. Nicole T. Lee, 11th Ward",
        "office": "3659 S. Halsted St., Chicago, IL 60609",
        "phone": "773-254-6677",
        "email": "ward11@cityofchicago.org",
        "city_hall": "121 N. LaSalle St., Room 300, Chicago, IL 60602",
        "url": U["ward"],
        "note": "No separate official ward website found; votenicolelee.com is a campaign site. The ward office sits on Halsted inside the proposed 26th-Pershing segment.",
        "cdot_contact": "cdotoutreach@cityofchicago.org (accommodation requests, per CDOT flyer)",
    }

    kerr = {
        "found": True,
        "url": U["k_forum"],
        "found_note": "Candidates only: the specific article residents attributed to Kerr is unconfirmed.",
        "note": "No opinion piece by Justin Kerr arguing against the plan was found. Three McKinley Park News items by him are the likely candidates residents shared; which one they meant is unconfirmed. Site footer says unauthorized AI/LLM use is prohibited: we extracted facts only, no text reuse.",
        "items": [
            {"title": "Meeting for Bike Lanes and Parking Removal on 35th Street (forum post)", "date": "~2026-12-03 (page showed '1 day 10 hours ago' on 2026-12-04)", "url": U["k_forum"]},
            {"title": "No Plans to Remove Parking for Bike Lanes, Says Alderwoman", "date": "2026-07-27", "url": U["k0727"]},
            {"title": "Planning Points to West 35th Street for Protected Bike Lanes", "date": "2026-07-09", "url": U["k0709"]},
        ],
        "claims": [
            {"claim": "CDOT proposes protected lanes on 35th from Ashland to Bubbly Creek in McKinley Park (Dec post)", "verdict": "VERIFIED",
             "evidence": f"CDOT: 35th St Ashland-Halsted, 1.0 mi protected lane. Ashland-creek stretch is McKinley Park community area but 11th Ward on both sides (portal spot check: wards {prop_wards})."},
            {"claim": "The plan removes street parking on 35th and Halsted (Dec post headline and text)", "verdict": "PARTIAL",
             "evidence": "Parking goes from one side only; CDOT: 'Parking is proposed to remain on one side of each block', no residential parking or permit zones changed. CDOT counted 19% weekday / 29% weekend average occupancy on 35th. Post omits both."},
            {"claim": "Emerald and Union become 'neighborhood bikeways' (Dec post)", "verdict": "PARTIAL",
             "evidence": "Union: neighborhood greenway with contraflow lane. Emerald: traffic calming, back-in angle parking, bump-outs; CDOT does not call it a bikeway."},
            {"claim": "Emerald parking becomes back-in diagonal (Dec post)", "verdict": "VERIFIED",
             "evidence": "CDOT page; Sun-Times and Tribune add that this increases spaces on Emerald to offset Halsted. Post omits the added spaces."},
            {"claim": "Protected lanes with parking removal will not continue on 35th through McKinley Park (Dec post)", "verdict": "PARTIAL",
             "evidence": "True for the 12th Ward stretch west of the ward line (Ramirez, 2026-07-23, Ashland-Western). But the proposal itself runs through McKinley Park from Ashland to Bubbly Creek."},
            {"claim": "Ramirez cancelled the plans 'following reporting' on parking removal (Dec post)", "verdict": "UNVERIFIED",
             "evidence": "Cause is the author's characterization; Ramirez's quoted Facebook comment gives no reason."},
            {"claim": "Dec 10, 6-7:30 pm, McGuane Park, 2901 S. Poplar (Dec post)", "verdict": "VERIFIED", "evidence": "CDOT flyer and project page."},
            {"claim": "News poll: 57.5% against protected lanes with parking removal on 35th (Jul 27)", "verdict": "PARTIAL",
             "evidence": "Self-selected online reader poll, not a sample; the poll page later showed 61.3% no of 137 votes. Not evidence of neighborhood opinion."},
            {"claim": "Nov 2023 task force called for removing 35th St parking for protected lanes (Jul 9)", "verdict": "PARTIAL",
             "evidence": "CDOT's 35th page confirms the 2023 task force named 35th a priority corridor; the parking detail rests on task-force notes quoted by the author."},
            {"claim": "35th through McKinley Park is split 11th Ward north side / 12th Ward south side (Jul 9)", "verdict": "PARTIAL",
             "evidence": f"Portal spot check (2023 ward map), {len(west)} points west of Ashland: {split_west} showed a north/south split. Does not affect the proposal segment, which is all 11th Ward."},
        ],
    }

    orgs = [
        {"name": "11th Ward Safe Streets Union", "position": "Supports; members asked Lee for protected Halsted lanes before June 2026; called the proposal 'heartening'", "url": U["trib"], "label": "PARTIAL"},
        {"name": "Chicago, Bike Grid Now!", "position": "Supports protected lanes; June 15, 2026 protest ride demanding Halsted safety; citywide 'bike grid' goal", "url": U["sb617"], "label": "VERIFIED"},
        {"name": "Greater Bridgeport and South Loop Chamber of Commerce", "position": "Opposes: statement against 'external proposals … advanced without community input'; had been in monthly talks with Lee and CDOT", "url": U["st"], "label": "VERIFIED"},
        {"name": "Southwest Chamber of Commerce", "position": "Hosted 'Bike Lanes and Businesses' talk (2026-07-21); no formal position on this proposal found", "url": U["swchamber"], "label": "PARTIAL"},
        {"name": "McKinley Park Development Council", "position": "Sat on the 2023 CDOT task force that backed protected lanes on 35th (per task-force notes)", "url": U["k0709"], "label": "PARTIAL"},
        {"name": "11th Ward IPO", "position": "No public statement found", "url": None, "label": "UNVERIFIED"},
        {"name": "Active Transportation Alliance", "position": "No Bridgeport-specific statement found", "url": None, "label": "UNVERIFIED"},
    ]

    oneil = {
        "name": "Riley O'Neil",
        "role": "CDOT Complete Streets planner; previously led Chicago's Bike Parking Program",
        "date": "2026-06-05 (Fri), about 3 pm",
        "place": "Halsted St near 32nd St (VZ list: 3234 S. Halsted), Bridgeport",
        "how": "Doored in the painted bike lane, then struck by a semi",
        "memorial": "CDOT renamed some bike racks 'Riley Racks' (ABC7)",
        "citation": "Driver of the parked car cited for unsafe door opening and parking in a prohibited area (also suspended license, no insurance) - ABC7",
        "age": "Do not print (sources conflict)",
        "note": "Direction of travel and of the semi differ by outlet; print only 'doored, then struck by a semi'.",
        "url": U["abc7"],
    }

    proposal_facts = {
        "release": "Posted online Tue 2026-12-01 (Sun-Times); press Wed 2026-12-02",
        "status": "Community Engagement - Fall 2026 (CDOT)",
        "segments": [
            {"street": "35th St", "from_to": "Ashland-Halsted", "mi": 1.0, "type": "Protected bike lane; also rush-hour parking restrictions removed, lower speed limit, bus-stop consolidation (#35)"},
            {"street": "26th St", "from_to": "Canal-Stewart; Wentworth-Federal", "mi": 0.25, "type": "Concrete curb added to existing lane"},
            {"street": "Halsted St", "from_to": "26th-Pershing", "mi": 1.5, "type": "Painted lane -> curb-protected"},
            {"street": "Emerald Ave", "from_to": "Pershing-26th", "mi": 1.5, "type": "2 -> 1 travel lanes; back-in angle parking one side; bump-outs"},
            {"street": "Union Ave", "from_to": "Pershing-26th", "mi": 1.5, "type": "Greenway: 1 northbound lane + painted bike lanes both ways (contraflow)"},
        ],
        "parking": "One side of Halsted and 35th loses parking; side 'not predetermined'; CDOT asking businesses, weighing parking/loading demand. Emerald gains spaces. No counts published. Lee 'concerned' about removing all parking on one side of Halsted and suggested an alternative could be possible (not described).",
        "cost": "Not published; depends on final 'scope and design' (CDOT spokesperson)",
        "funding": "City capital bond funds for traffic safety + 'other local funding sources' (CDOT spokesperson via Tribune)",
        "construction": "No date announced",
        "cdot_35th_data": "2021-25: 9 fatal/life-altering crashes; 46% of vehicles over limit; top 66 mph; parking occupancy 19% weekday / 29% weekend",
        "cdot_page_errors": "CDOT glossary definitions are mismatched (e.g., 'protected bike lane' text describes a shared lane; 'back-in angle parking' text describes bike parking). 35th top speed is 70 mph on one CDOT page, 66 mph on another. Do not copy CDOT glossary text.",
        "police": "CPD 9th District station is on Halsted near 31st St (Tribune) - Lee cites police access as a concern",
    }

    data = {"timeline": timeline, "quotes": quotes, "survey": survey, "ward_office": ward_office,
            "kerr": kerr, "orgs": orgs, "oneil": oneil, "proposal": proposal_facts,
            "ward_check_35th": wc, "accessed": ACC}
    out = ROOT / "report/web/data/process.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print("wrote", out, out.stat().st_size, "bytes")

    def c(id_, claim, value, definition, geography, window, source, url, label, note=""):
        return {"id": id_, "claim": claim, "value": value, "definition": definition, "geography": geography,
                "window": window, "source": source, "url": url, "accessed": ACC, "label": label, "note": note}

    claims = [
        c("proc-release", "CDOT posted the Connecting Bridgeport proposal online Tue Dec 1, 2026; press coverage followed Wed Dec 2.", "2026-12-01", "Date proposal, video and survey went online", "Bridgeport", "2026-12", "Sun-Times ('released online Tuesday')", U["st"], "PARTIAL", "proposal.md said Tue Dec 2; Dec 2, 2026 is a Wednesday."),
        c("proc-meeting", "CDOT open house: Thu Dec 10, 2026, 6:00-7:30 pm, McGuane Park Fieldhouse, 2901 S. Poplar; ASL, Spanish and Chinese interpretation.", "2026-12-10 18:00-19:30", "Public community meeting", "McGuane Park", "2026-12-10", "CDOT project page and meeting flyer", U["cdot"], "VERIFIED"),
        c("proc-survey", "The survey is a Microsoft Form in English, Spanish and Traditional Chinese; no closing date is published.", "deadline: none stated", "Online survey linked from chicago.gov/bridgeport2027", "Bridgeport", "as of 2026-12-04", "CDOT project page + survey form + flyer", U["survey"], "VERIFIED", "Checked 8 sources; none states a deadline."),
        c("proc-status", "CDOT lists the project at 'Community Engagement - Fall 2026'; no construction date has been announced.", "Community Engagement - Fall 2026", "CDOT project status field", "Bridgeport", "as of 2026-12-04", "CDOT project page; Sun-Times", U["cdot"], "VERIFIED"),
        c("proc-cost", "No cost estimate is published; CDOT says cost depends on final 'scope and design'.", "not published", "Project cost", "Bridgeport", "as of 2026-12-04", "Tribune (CDOT spokesperson Erica Schroeder)", U["trib"], "VERIFIED"),
        c("proc-funding", "CDOT says funding would be city capital bond funds for traffic safety plus 'other local funding sources'.", "capital bonds + other local", "Funding source", "Bridgeport", "2026-12", "Tribune (CDOT spokesperson)", U["trib"], "VERIFIED", "Attributed CDOT statement read in full text; replaces the earlier aggregator-only lead."),
        c("proc-parking-side", "Halsted and 35th each lose parking on one side; CDOT says which side 'is not predetermined'.", "one side each", "On-street parking change", "Halsted 26th-Pershing; 35th Ashland-Halsted", "proposal, 2026-12", "Sun-Times; Tribune (Woodall, CDOT video)", U["trib"], "VERIFIED", "No space counts published."),
        c("proc-parking-emerald", "Back-in angle parking on one side of Emerald adds spaces to offset Halsted losses.", "net count not published", "Emerald parking change", "Emerald Pershing-26th", "proposal, 2026-12", "Sun-Times; Tribune; CDOT", U["st"], "VERIFIED"),
        c("proc-35-parking-occ", "CDOT counted average parking occupancy on 35th St at 19% on weekdays and 29% on weekends.", "19% weekday; 29% weekend", "Average curbside occupancy through the day, CDOT parking studies", "35th St Ashland-Halsted", "study dates not given", "CDOT 35th St project page", U["cdot35"], "PARTIAL", "CDOT-published; not independently checked; study dates and method not given."),
        c("proc-35-noresidential", "CDOT says no residential parking or permit zones would be removed on 35th; parking stays on one side of each block.", "0 residential spaces", "CDOT statement", "35th St Ashland-Halsted", "proposal", "CDOT 35th St project page", U["cdot35"], "VERIFIED"),
        c("proc-35-ksi", "CDOT counts 9 fatal or life-altering crashes on 35th (Ashland-Halsted) in 2021-2025.", "9", "Crashes that 'resulted in a fatality or life altering injuries' (CDOT wording)", "35th St Ashland-Halsted", "2021-2025", "CDOT 35th St project page", U["cdot35"], "PARTIAL", "CDOT figure; crash-data agent should check against own pull."),
        c("proc-35-speed", "CDOT reports 46% of vehicles on 35th exceed the speed limit; top recorded speed 66 mph.", "46%; 66 mph", "CDOT speed study", "35th St Ashland-Halsted", "not given", "CDOT 35th St project page", U["cdot35"], "PARTIAL", "Another CDOT page says up to 70 mph; Woodall says 50-70 mph on some Bridgeport streets. Use 'up to 66-70 mph'."),
        c("proc-47pct", "CDOT says deaths and serious injuries fell 47% on streets that got protected lanes vs 27% citywide, 2022-2024.", "-47% vs -27%", "Change in KSI, 2022 to 2024 (CDOT definition not published)", "Chicago, PBL streets vs citywide", "2022-2024", "Sun-Times (Woodall); CDOT 35th St page", U["st"], "PARTIAL", "Method/baseline unpublished; not in the Tribune piece."),
        c("proc-lee-notfinal", "Ald. Lee says the proposals are not final and she expects adjustments from community response.", "quote", "Direct quote", "11th Ward", "2026-12-02", "Tribune via Daily Herald", U["trib"], "VERIFIED"),
        c("proc-lee-parking", "Lee is concerned about removing all parking on one side of Halsted and suggested an alternative could be possible.", "paraphrase", "Reported view; alternative not described", "Halsted", "2026-12-02", "Tribune via Daily Herald", U["trib"], "VERIFIED", "Tribune paraphrase, no detail on the alternative."),
        c("proc-lee-review", "Lee says she commissioned CDOT's traffic safety review after speeding complaints 'and in particular' after O'Neil's death.", "statement", "Lee statement", "Bridgeport", "2026", "Sun-Times", U["st"], "VERIFIED", "June 7 newsletter already mentions a CDOT traffic study (Pershing-29th); whether it predates the death is unclear."),
        c("proc-prior-request", "Neighborhood group members asked Lee for protected Halsted lanes before O'Neil's June 2026 death.", "before 2026-06-05", "Account of the group's organizer", "Halsted", "pre-June 2026", "Tribune via Daily Herald", U["trib"], "PARTIAL", "Single-source, from the group itself. Counterevidence: the same organizer told the Sun-Times talks only became serious after June 5. Corroborating: 35th lanes already 'in planning' on Jun 7 and the 2023 task force."),
        c("proc-chamber", "The Greater Bridgeport and South Loop Chamber of Commerce issued a statement opposing the proposals as lacking community input.", "opposed", "Organization statement", "Bridgeport", "2026-12-03", "Sun-Times", U["st"], "VERIFIED", "Statement as reported by one outlet. Sun-Times also reports the chamber had been part of monthly talks with Lee and CDOT. Replaces 'did not comment' in proposal.md."),
        c("proc-bgn", "Chicago, Bike Grid Now! held a protest ride on Halsted on June 15, 2026, demanding Halsted safety improvements.", "2026-06-15", "Organized event", "Halsted, Bridgeport", "2026-06", "Streetsblog Chicago", U["sb617"], "PARTIAL", "Single outlet (advocacy news site)."),
        c("proc-oneil", "Riley O'Neil, a CDOT Complete Streets planner, was killed June 5, 2026 on Halsted near 32nd St after being doored and struck by a semi.", "2026-06-05", "Fatal bike crash", "Halsted near 32nd St", "2026-06-05", "ABC7; Streetsblog; Sun-Times", U["abc7"], "VERIFIED", "Do not print age. Formerly led CDOT's Bike Parking Program (ABC7)."),
        c("proc-oneil-cited", "The driver who opened the door was cited for unsafe door opening and illegal parking.", "cited", "CPD citation as reported", "Halsted near 32nd St", "2026-06", "ABC7", U["abc7"], "PARTIAL", "ABC7 also reports suspended license and no insurance."),
        c("proc-ward-office", "Ald. Lee's ward office is at 3659 S. Halsted, inside the proposed Halsted segment; 773-254-6677, ward11@cityofchicago.org.", "3659 S. Halsted", "Official ward office", "11th Ward", "2026-12-04", "chicago.gov Ward 11 page", U["ward"], "VERIFIED"),
        c("proc-35-ward", "The whole 35th St segment in the proposal (Ashland-Halsted) lies in the 11th Ward, including the McKinley Park stretch west of Bubbly Creek.", ", ".join(prop_wards), "Ward at points 70 m north/south of centerline", "35th St Ashland-Halsted", "2023 ward map", "Chicago Data Portal ward + community area boundaries", U["wards"], "VERIFIED", "tools/web/process.py spot check."),
        c("proc-kerr", "Justin Kerr's McKinley Park News coverage (Jul-Dec 2026) frames the plan as parking removal; it omits that parking stays on one side and that Emerald gains spaces.", "see kerr.claims", "Fact-check of 3 items", "35th St / Bridgeport", "2026-07 to 2026-12", "McKinley Park News; CDOT", U["k_forum"], "PARTIAL", "No op-ed against the plan found; which item residents shared is unconfirmed."),
        c("proc-kerr-poll", "The McKinley Park News 'news poll' on 35th St lanes is a self-selected online poll (137 votes, 61% no), not a survey of residents.", "137 votes", "Online reader poll", "McKinley Park News readers", "2026-07", "McKinley Park News poll page (search snippet)", U["kpoll"], "PARTIAL", "Kerr's Jul 27 article gave 57.5% against at an earlier count."),
    ]
    cout = ROOT / "report/web/claims/process.json"
    cout.write_text(json.dumps(claims, ensure_ascii=False, indent=1))
    print("wrote", cout, len(claims), "claims")


if __name__ == "__main__":
    main()
