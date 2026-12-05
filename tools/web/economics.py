"""Business-impact evidence for the web report (slug: economics).

Usage:  .venv/bin/python tools/web/economics.py
Outputs: report/web/data/economics.json, report/web/claims/economics.json

All figures are transcribed by hand from primary documents (read 2026-12-04) and then checked by this script:
every `chk` string must occur in the text of the named PDF (pdftotext, whitespace-collapsed), or the script stops.
Source PDFs are downloaded into the scratchpad (untrusted data; only parsed with pdftotext).
  CDOT study: the official link (api.chicago.gov filenet) returns HTTP 400 to scripts; the identical CDOT document
  (29 pages, PDF ModDate 2026-05-08) is mirrored at denverbicyclelobby.com and is what was read.
Items whose source could not be opened as a primary document are labelled PARTIAL and carry no `chk`.
"""
import json, os, re, subprocess, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCR = '/tmp/claude-1000/s/539581188030/scratchpad/econ/src'
OUT = os.path.join(ROOT, 'report/web/data'); CLM = os.path.join(ROOT, 'report/web/claims')
ACC = '2026-12-04'
os.makedirs(SCR, exist_ok=True); os.makedirs(OUT, exist_ok=True); os.makedirs(CLM, exist_ok=True)

CDOT_URL = ('https://api.chicago.gov/filenet5/servlets/getDocumentContent?applicationId=CompleteStreets'
            '&documentId=%7B30AC179E-0000-CA1C-953A-DE0C6D3D2AA3%7D')
PDFS = {
    'cdot': 'https://denverbicyclelobby.com/research-files/chicagot-dot-economic-impact-bike-lanes.pdf',
    'nyc': 'https://web.archive.org/web/2020id_/http://www.nyc.gov/html/dot/downloads/pdf/dot-economic-benefits-of-sustainable-streets.pdf',
    'nitc': 'https://ppms.trec.pdx.edu/media/project_files/NITC-RR-1031-1161_Understanding_Economic_and_Business_Impacts_of_Street_Improvements_for_Bicycle_and_Pedestrian_Mobility_FKG7DD1.pdf',
    'bloor': 'https://ero.ontario.ca/public/public_uploads/2024-11/Bloor-Economic-Impact-Study-Full-Report-2019-09-03_4.pdf',
    'tor17': 'https://www.toronto.ca/legdocs/mmis/2017/pw/bgrd/backgroundfile-107582.pdf',
    'annex': 'https://www.tcat.ca/wp-content/uploads/2017/12/BikeLanes_ParkingandBusiness_Year1Report_Feb2009_Final_NewCover.pdf',
    'stantec': 'https://web.archive.org/web/2015id_/http://vancouver.ca/ctyclerk/cclerk/20110728/documents/penv3-BusinessImpactStudyReportDowntownSeparatedBicycleLanes-StantecReport.pdf',
    'sustrans': 'https://bristolcyclingcampaign.org.uk/wp-content/uploads/2014/01/shoppersandhowtheytravel.pdf',
}
STANTEC_URL = 'http://vancouver.ca/ctyclerk/cclerk/20110728/documents/penv3-BusinessImpactStudyReportDowntownSeparatedBicycleLanes-StantecReport.pdf'
NYC_URL = 'https://www.nyc.gov/html/dot/downloads/pdf/dot-economic-benefits-of-sustainable-streets.pdf'


def text(key):
    pdf = os.path.join(SCR, key + '.pdf')
    if not os.path.exists(pdf):
        req = urllib.request.Request(PDFS[key], headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=120) as r, open(pdf, 'wb') as f:
            f.write(r.read())
    out = []
    for args in (['-layout'], []):  # two extractions; side labels interleave differently in each
        t = subprocess.run(['pdftotext', '-q', *args, pdf, '-'], capture_output=True, text=True).stdout
        out.append(norm(t))
    return ' || '.join(out)


TXT = {}


def norm(t):
    t = re.sub(r'\s+', ' ', t)
    return re.sub(r'(Commercial )?Property (Vacancy|Values) |Private Sector Employment |Sales Tax Revenue |Crash Costs \$? ?|'
                  r'Divvy Trip Starts |\$ ', '', t)  # CDOT margin labels that split sentences; '$ ' column gaps


def check(key, *needles):
    if key not in TXT:
        TXT[key] = text(key)
    for n in needles:
        if norm(n) not in TXT[key]:
            raise SystemExit(f'CHECK FAILED [{key}]: {n!r}')


# ---------------------------------------------------------------- CDOT study (6 corridors x metrics)
# r = CDOT's own rating word ('' where the case study prints none); s/c = % change study/control after install.
C = [
    # name, facility (year), parking change, control, pages, survey n, [(metric, s, c, rating, chk, note)]
    ('Milwaukee Ave (Western-California), Logan Square', 'protected bike lane 2020 (upgraded from painted lane)',
     'parking consolidated to one side (alternates side block to block)', 'Armitage Ave (Western-California)', '2 (case study pp.1-5)',
     '502 public, 38 business, 6 real-estate', [
        ('sales_tax', 66, 111, 'Improved', 'sales tax revenue increased 66% along the Milwaukee Avenue corridor, while the control corridor (Armitage Avenue) saw an 111% increase',
         'Study corridor grew less than control; CDOT: Milwaukee recovered from COVID slower than Armitage.'),
        ('employment', 37, 9, 'Outperformed', 'Avenue corridor increased 37%, and increased 9% along the control', ''),
        ('vacancy', 17, 19, 'Outperformed', 'commercial vacancies along the Milwaukee Avenue corridor increased 17%, and increased 19%',
         'Vacancy rose on both; Logan Square community area overall +10.5%. CDOT: lanes unlikely alone responsible.'),
        ('property_value', 49, 43, 'Outperformed', 'Milwaukee Avenue corridor increased 49%, and increased 43%',
         'CDOT: not possible to determine a significant effect; consistent with citywide reassessment.'),
        ('crash_cost', -44, -59, 'Improved', 'decreased 44%, and decreased 59% along the control corridor', ''),
        ('divvy_starts', '28 to 66', 115, 'Improved', 'increased 28-66% and increased 115%', 'CDOT gives a range for the study corridor.'),
    ]),
    ('Clark St (Lawrence-Edgewater), Edgewater/Uptown', 'painted bike lane 2019 (replaced shared-lane markings)',
     'no parking removed', 'Broadway (Foster-Granville)', '7 (case study pp.6-9)', '2,015 public, 73 business, 5 real-estate', [
        ('sales_tax', 0, -10, 'Outperformed', 'sales tax revenue did not change along the Clark Street corridor, while the control corridor (Broadway) saw a 10% decrease',
         'Fell ~50% in COVID, since recovered to pre-pandemic level.'),
        ('employment', 14, 15, 'Improved', 'Clark Street corridor increased 14% and increased 15%', ''),
        ('vacancy', -18, -14, 'Outperformed', 'Clark Street corridor decreased 18% and decreased 14%', ''),
        ('property_value', 18, 13, 'Outperformed', 'increased 18% and increased 13% along the control corridor (Broadway)', ''),
        ('crash_cost', -26, 26, 'Outperformed', 'decreased 26% and increased 26% along the control corridor (Broadway)', ''),
        ('divvy_starts', 86, 72, 'Outperformed', 'increased 86% and 72% along the control corridor (Broadway)', ''),
    ]),
    ('Clybourn Ave (Division-Halsted), Lincoln Park/Near North', 'protected + buffered bike lanes 2015',
     'parking consolidated to one side', 'North Ave (Orchard-LaSalle)', '11 (case study pp.10-14)', '179 public, 21 business, 3 real-estate', [
        ('sales_tax', -28, -10, '', 'sales tax revenue decreased 28% along the Clybourn Avenue corridor, while the control corridor (North Avenue) saw a 10% decrease',
         'Negative case. CDOT: lane an unlikely cause; largest retailers (New City) have their own parking lots and control also fell.'),
        ('employment', -21, -16, '', 'Clybourn Avenue corridor decreased 21%, and decreased 16%',
         'CDOT: both follow the ZIP-code trend; no lane effect inferred.'),
        ('vacancy', 25, 26, '', 'Clybourn Avenue corridor increased 25%, and increased 26%', ''),
        ('property_value', 21, 38, 'Improved', 'Clybourn Avenue corridor increased 21% , and increased 38%', 'Grew less than control.'),
        ('crash_cost', -56, 98, 'Outperformed', 'corridor decreased 56% , and increased 98% along the control corridor (North Avenue)',
         'CDOT: fewer lanes, more ped infrastructure and lower speed limit too; lane "likely contributed".'),
        ('divvy_starts', 26, 4, 'Outperformed', 'Clybourn Avenue corridor increased 26% and increased 4%', ''),
    ]),
    ('North Ave (Central Park-California), Humboldt Park/West Town', 'buffered bike lane 2020',
     'no parking removed', 'Fullerton Ave (Central Park-California)', '16 (case study pp.15-19)', '387 public, 22 business (most questions 5-10 answers), 2 real-estate', [
        ('sales_tax', -3, -27, 'Outperformed', 'sales tax revenue decreased 3% along the North Avenue corridor, while the control corridor (Fullerton Avenue) saw a 27% decrease',
         'CDOT: trend shows neither a "bump" nor a decline from the lanes.'),
        ('employment', -2, -14, 'Outperformed', 'North Avenue corridor decreased 2%, and decreased 14% along the control', ''),
        ('vacancy', -20, 12, 'Outperformed', 'decreased 20%, and increased 12% along the control corridor (Fullerton Avenue)', ''),
        ('property_value', 9, 16, 'Improved', 'North Avenue corridor increased 9%, and increased 16%', 'Grew less than control.'),
        ('crash_cost', 6, -65, '', 'North Avenue corridor increased 6% and decreased 65% along the control corridor (Fullerton Avenue)',
         'Bike-involved crashes unchanged: 9 (2018-19) vs 9 (2021-22).'),
        ('divvy_starts', 69, 51, 'Outperformed', 'corridor increased 69% and increased 51% along the control corridor (Fullerton Avenue)', ''),
    ]),
    ('71st St (Jeffrey-Yates), South Shore', 'buffered bike lane 2021', 'no parking removed',
     '87th St (Cregier-Dante)', '21 (case study pp.20-24)', '53 public, 22 business, 2 real-estate', [
        ('sales_tax', 14, 5, 'Outperformed', 'sales tax revenue increased 14% along the 71st Street corridor, while the control corridor (87th Street) saw a 5% increase', ''),
        ('vacancy', None, None, '', 'While commercial property vacancy rates increased on 71st Street, the increase was small, and vacancies remain lower than in 2019',
         'No percentage given: small increase, still below 2019.'),
        ('property_value', -12, -5, '', '71st Street corridor decreased 12%, and decreased 5% along the control corridor (87th Street)',
         'Fell more than control; CDOT cites vacancies/appeals; anchor grocery on 71st only.'),
        ('divvy_starts', -32, 109, '', 'starts on the 71st Street corridor decreased 32% and increased 109%',
         'Decline began 2020, before the lane; 2022 starts 2,044 (71st) vs 146 (87th).'),
    ]),
    ('Ewing Ave (104th-108th), East Side', 'painted (104th-106th) + buffered (106th-108th) bike lane 2020',
     'no parking removed', 'Commercial Ave (86th-93rd)', '26 (case study pp.25-29)', '7 public, 12 business, 1 real-estate', [
        ('sales_tax', 11, 13, 'Neutral', 'sales tax revenue increased 11% along the Ewing Avenue corridor, while the control corridor (Commercial Avenue) saw a 13% increase',
         'CDOT: no effect either way; dipped 5% 2020-21, 2023 highest of 2016-2023.'),
        ('employment', -1, 13, '', 'Avenue corridor decreased 1%, and increased 13% along the control corridor (Commercial Avenue)',
         'Trailed control; flat since before the lane.'),
        ('vacancy', -4, 14, 'Outperformed', 'Ewing Avenue corridor decreased 4%, and increased 14% along the control', ''),
        ('property_value', 1, 15, 'Improved', 'Ewing Avenue corridor increased 1%, and increased 15% along the control corridor', 'Grew less than control.'),
        ('crash_cost', 63, 61, '', 'Ewing Avenue corridor increased 63%, and increased 61% along the control corridor (Commercial Avenue)',
         'Both rose alike; CDOT: no evidence the lane affected safety. 2021-22 crash cost $4M Ewing vs $30.6M Commercial.'),
        ('divvy_starts', 11, -15, 'Outperformed', 'Ewing Avenue corridor increased 11% and decreased 15%', ''),
    ]),
]

corridors = []
for name, fac, park, ctrl, pages, n, rows in C:
    for metric, s, c, r, chk, note in rows:
        check('cdot', chk)
        if s is None:
            res = 'small increase; still below 2019 (no %)'
        else:
            res = f'{s:+d}%' if isinstance(s, int) else f'+{s}%'
        cres = '' if c is None else f'{c:+d}%'
        if isinstance(s, int) and isinstance(c, int):
            better = (s < c) if metric in ('vacancy', 'crash_cost') else (s > c)
            vs = 'better' if better else ('same' if s == c else 'worse')
        else:
            vs = 'n/a'
        corridors.append({'name': name, 'facility': fac, 'parking': park, 'metric': metric,
                          'result': res, 'control': f'{ctrl}: {cres}' if cres else ctrl,
                          's': s, 'c': c, 'vs_control': vs, 'cdot_rating': r, 'pdf_page': pages, 'survey_n': n,
                          'note': note})
check('cdot', 'it is difficult to distinguish causation and correlation between bike lanes and economic activity',
      'not have bike lanes during the analysis period (2018-2023)', '97% of public survey respondents would support safer bike lane designs',
      '47% of business owners who responded to the business owner survey support bike lanes, though this support decreases to 37% if parking were to be reduced',
      '67% say parking in front of their business is not important or significant',
      'Potential retail tenants want parking. Without parking, rents need to be slightly lower to compensate.')

sales = [r for r in corridors if r['metric'] == 'sales_tax']
summary = {
    'sales_tax_better_than_control': [r['name'].split(' (')[0] for r in sales if r['vs_control'] == 'better'],
    'sales_tax_worse_than_control': [r['name'].split(' (')[0] for r in sales if r['vs_control'] == 'worse'],
    'halsted_like': 'Only Milwaukee and Clybourn got protected lanes with parking consolidated to one side (the Halsted/35th '
                    'design). On sales tax both trailed their controls (+66% vs +111%; -28% vs -10%); on employment '
                    'Milwaukee beat its control (+37% vs +9%) and Clybourn trailed (-21% vs -16%); vacancy moved with the control on both.',
}

cdot = {
    'title': 'CDOT Economic Impacts of Bike Lanes Study (six case studies)',
    'url': CDOT_URL,
    'mirror': PDFS['cdot'],
    'date': 'Case studies dated January 2026; released May 2026 (Streetsblog Chicago 2026-05-19; Block Club 2026-06-23 "last month")',
    'author': 'CDOT; no consultant named in the PDF',
    'method': ('Each bike-lane corridor compared with ONE nearby control corridor without bike lanes, before vs after '
               'installation (e.g. Milwaukee analysis period 2018-2023; Ewing 2016-2023). Metrics: sales tax revenue, '
               'private-sector employment, commercial vacancy, assessed commercial property value, crash costs, Divvy trip '
               'starts; plus a self-selected public survey, business-owner survey/focus groups and real-estate interviews. '
               'No statistical tests reported. Ratings: Outperformed = beat control; Improved = improved but less than '
               'control; Neutral = about the same; several rows carry no rating. CDOT: "difficult to distinguish causation '
               'and correlation". Window spans COVID-19. 4 of 6 corridors got painted/buffered lanes with no parking removed.'),
    'summary': summary,
    'corridors': corridors,
}

# ---------------------------------------------------------------- external evidence
external = [
    dict(study='NYC DOT, The Economic Benefits of Sustainable Streets (Dec 2013)', place='Ninth Ave (W 23rd-31st St), Manhattan',
         design='Before/after retail sales-tax filings; vs 3 nearby comparison streets and Manhattan; 3 years after 2008 parking-protected lane',
         finding='Retail sales on the corridor rose more than on nearby comparison streets and Manhattan overall.',
         figure='+49% yr 3 vs +26% comparison-street avg and +3% Manhattan', caveat='DOT self-evaluation; DOT says method "does not ultimately prove causality"; '
         'curb parking was KEPT (a travel lane was removed), unlike Halsted.', url=NYC_URL, pages='PDF p.39 (report p.38); p.17',
         label='VERIFIED', chk=('nyc', '9th (23-31) $ 3,284,342 17% 47% 49%', 'Manhattan $ 5,215,280,268 5% -7% 3%', 'Average $ 4,748,430 25% 27% 26%')),
    dict(study='NYC DOT, The Economic Benefits of Sustainable Streets (Dec 2013)', place='Columbus Ave (W 77th-96th St), Manhattan',
         design='Same method; 2010 parking-protected lane, all parking and travel lanes kept',
         finding='Beat nearby comparison streets but trailed Manhattan as a whole.',
         figure='+20% yr 2 vs +11% comparison avg, +27% Manhattan', caveat='DOT self-evaluation; no parking removed.',
         url=NYC_URL, pages='PDF p.33', label='VERIFIED',
         chk=('nyc', 'Columbus Ave (77-96) $ 17,476,299 +14% +20%', 'Manhattan $ 4,054,385,966 +14% +27%')),
    dict(study='Volker & Handy (2021), Transport Reviews 41(4):401-431, doi:10.1080/01441647.2021.1912849', place='Review, mostly US/Canada',
         design='Literature review: 23 studies (8 compare spending by mode; 15 measure business impact after a facility)',
         finding='Active-travel facilities generally have positive or non-significant effects on nearby retail and food service; '
                 'bicycle facilities "might have negative economic effects on auto-centric businesses". Results similar whether parking or travel lanes were removed.',
         figure='10 of 15 impact studies used before/after + comparison sites; 6 used statistical tests',
         caveat='Abstract read (RePEc); full text paywalled.', url='https://ideas.repec.org/a/taf/transr/v41y2021i4p401-431.html',
         pages='abstract', label='VERIFIED', chk=None),
    dict(study='Liu & Shi (2020), NITC-RR-1031-1161, Portland State Univ.', place='7 corridors in Portland, San Francisco, Minneapolis, Memphis',
         design='Difference-in-differences and interrupted time series on LEHD, QCEW, sales-tax and NETS data, with control corridors',
         finding='"Generally" positive or non-significant impacts, with some mixed results.',
         figure='Negatives: Polk St (SF) retail employment -66 jobs and sales -$6.5M at installation (construction), then faster growth; '
                'Central Ave (Minneapolis) retail sales -$2.22M vs control (NETS)',
         caveat='Funded by NITC (USDOT UTC program) and the Summit Foundation; PeopleForBikes listed as a partner. NETS sales are estimates.',
         url=PDFS['nitc'], pages='PDF p.8 (summary), p.90 (Polk), p.145 (Central)', label='VERIFIED',
         chk=('nitc', 'retail employment drop of 66 and retail sales decrease of $6,503,975', '$2,219,250 less in retail sales compared to the control corridor',
              'partners at PeopleForBikes')),
    dict(study='TCAT / Univ. of Toronto, Bloor St economic impact study (2019; Arancibia et al., JAPA 2019)', place='Bloor St (Annex, Koreatown), Toronto',
         design='Before (2015) / after (2016, 2017) visitor (3,005) and merchant (525) surveys + vacancy scan; Danforth Ave as control; parking removed one side',
         finding='"Positive, or at least neutral"; spending rose on Bloor and Danforth at a similar rate; Bloor visitors came 3 more days/month; '
                 'vacancy steady at 6% (Danforth 5.2% to 3.4%). Parking difficulty for drivers rose from 8% to 33%.',
         figure='Cycling share of customers 7% to 20%; driving 10%',
         caveat='Similar growth on control street, so gains "may be attributable to other factors". Funders include the City, Metcalf Foundation and two local BIAs.',
         url=PDFS['bloor'], pages='PDF p.4-5', label='VERIFIED',
         chk=('bloor', 'Vacancy rates held steady at 6%', 'nearly tripled (from 7% to 20%)', 'from 8% to 33%')),
    dict(study='City of Toronto, Bloor St bike lane pilot evaluation (2017), Moneris point-of-sale data', place='Bloor St pilot area, Toronto',
         design='Card-transaction value, year before vs pilot year, vs 3 controls',
         finding='Customer spending grew more than on Danforth and nearby areas, slightly less than citywide. 51% of 140 local-business survey responses disagreed with the pilot.',
         figure='+4.45% pilot vs +2.21% Danforth, +3.73% surrounding area, +4.96% citywide',
         caveat='One year; business opinion stayed negative even as spending held up.', url=PDFS['tor17'], pages='PDF p.15-16', label='VERIFIED',
         chk=('tor17', '4.45% growth in the pilot area', '2.21% growth on Danforth Avenue', '51% disagree')),
    dict(study='Stantec for City of Vancouver (2011), downtown separated bike lanes business impact', place='Hornby and Dunsmuir St, Vancouver',
         design='Self-administered business survey (32% response) vs comparator streets; customer surveys',
         finding='Negative case: net sales change attributed to the lanes -10% (Hornby) and -4% (Dunsmuir); est. $2.4M/yr sales loss. '
                 'Convenience retail and services that rely on nearby parking reported the largest drops; food service the least.',
         figure='-10% Hornby, -4% Dunsmuir (self-reported, "high end of the range")',
         caveat='Stantec flags response bias; the little hard sales data received "indicated that the estimated loss in sales was not as high as reported".',
         url=STANTEC_URL, pages='PDF p.4-5, 37', label='VERIFIED',
         chk=('stantec', 'Hornby St.: -10%', 'Dunsmuir St.: -4%', 'not as high as reported', 'estimated at $2.4 million')),
    dict(study='Salt Lake City 300 South (Broadway) in-house study (2015)', place='300 South, Salt Lake City',
         design='Sales tax, H1 2013 vs H1 2015, vs citywide; ~30% of parking removed, plus streetscape work',
         finding='Corridor sales grew slightly faster than the city.', figure='+8.8% vs +7% citywide',
         caveat='City report not read (via Streetsblog/PeopleForBikes write-up); streetscape changes confound.',
         url='https://usa.streetsblog.org/2015/10/06/salt-lake-city-cuts-car-parking-adds-bike-lanes-sees-retail-boost',
         pages='', label='PARTIAL', chk=None),
    dict(study='Osterhage et al. (2024), Injury Prevention, doi:10.1136/ip-2023-044934', place='7 Vision Zero projects, Seattle',
         design='Taxable sales of adjacent businesses vs comparison areas, 3 years after construction',
         finding='No significant difference in year-over-year revenue change between project and comparison sites.',
         figure='0 of 7 projects showed significant harm', caveat='Read via UW release; projects include crosswalks/speed changes, not only bike lanes.',
         url='https://deohs.washington.edu/news/improving-road-safety-seattle-doesnt-come-cost-businesses', pages='', label='PARTIAL', chk=None),
    dict(study='Rowe (2013), Seattle "Bikenomics" analysis', place='Greenwood Ave N; NE 65th St, Seattle',
         design='Indexed taxable retail sales vs a nearby district and NW Seattle', finding='Greenwood: no discernible impact. NE 65th (12 parking spaces removed): sales rose.',
         figure='', caveat='Student/blog analysis; aggregate data only; read via secondary write-up.',
         url='https://www.resilience.org/stories/2013-08-19/local-businesses-need-not-fear-new-bike-lanes-seattle-study-suggests/', pages='', label='PARTIAL', chk=None),
    dict(study='SF Controller sales-tax data via Mission Local (Dec 2023)', place='Valencia St center-running bike lane, San Francisco',
         design='Year-over-year sales tax, Q2 2023 (construction began Apr 24) vs ZIP 94110',
         finding='Merchants claimed 30-40% losses; data showed a decline matching the surrounding ZIP code.',
         figure='-6.6% Valencia vs -6.9% ZIP 94110', caveat='One quarter, mostly construction period; unusual center-running design drew strong opposition.',
         url='https://missionlocal.org/2023/12/data-fails-to-back-claims-of-valencia-bike-lane-kneecapping-business/', pages='', label='PARTIAL', chk=None),
]
for e in external:
    if e['chk']:
        check(e['chk'][0], *e['chk'][1:])
    del e['chk']

# ---------------------------------------------------------------- merchants' estimate vs customers' actual car share
merchant = [
    dict(study='Sustrans (2006), Gloucester Rd and Church Rd, Bristol UK (126 retailers, 840 customers)', merchants_est_drive_pct=41, actual_drive_pct=22,
         url=PDFS['sustrans'], pages='p.2', label='VERIFIED', note='Retailers also thought 12% of customers lived within 1/2 mile; actual 42%.',
         chk=('sustrans', 'estimated that 41% of their customers', 'whereas only 22% had done')),
    dict(study='Graz, Austria (reported in Sustrans 2003 "Traffic Restraint and Retail Vitality")', merchants_est_drive_pct=58, actual_drive_pct=32,
         url=PDFS['sustrans'], pages='p.1 chart', label='PARTIAL', note='Graz primary not read; figures from the Sustrans chart.',
         chk=('sustrans', '32% (58%)')),
    dict(study='von Schneidemesser & Betzien (2021), Transport Findings; Kottbusser Damm and Hermannstrasse, Berlin (145 retailers, ~2,000 shoppers)',
         merchants_est_drive_pct=22, actual_drive_pct=7, url='https://www.rifs-potsdam.de/en/news/shoppers-mobility-habits-retailers-overestimate-car-use',
         pages='', label='VERIFIED', note='From the authors\' institute release (paper doi:10.32866/001c.24497 not opened). Shoppers arriving by car = 9% of sales.', chk=None),
    dict(study='Stantec (2011), downtown Vancouver at-grade businesses vs customer surveys', merchants_est_drive_pct=40, actual_drive_pct=20,
         url=STANTEC_URL, pages='PDF p.37', label='VERIFIED', note='Same study estimated sales losses (see external).',
         chk=('stantec', 'While 20% of customers reported that they drove downtown', 'businesses estimated the percentage at 40%')),
    dict(study='TCAT / U of Toronto (2019), Bloor St, Toronto', merchants_est_drive_pct='>=25 (over half of merchants)', actual_drive_pct='<10',
         url=PDFS['bloor'], pages='PDF p.32', label='VERIFIED', note='Merchants answered in ranges; actual = visitors whose trip involved spending.',
         chk=('bloor', 'Over half of merchants believe that 25% or more of their customers drive to Bloor Street')),
    dict(study='Clean Air Partnership (2009), Bloor St Annex, Toronto (61 merchants, 538 patrons)', merchants_est_drive_pct='>25 (29% of merchants); <=25 (71%)',
         actual_drive_pct=10, url=PDFS['annex'], pages='PDF p.6, 20 (Table 3)', label='VERIFIED',
         note='Counter-example: most merchants here guessed low car shares, so the overestimate was modest.',
         chk=('annex', 'Only 10% of patrons drive', '0-10% 17 30%', '26-50% 14 25%', '51-75% 2 4%')),
]
for m in merchant:
    if m['chk']:
        check(m['chk'][0], *m['chk'][1:])
    del m['chk']

# ---------------------------------------------------------------- Chicago-specific (outside CDOT's six)
chicago = [
    dict(place='Milwaukee Ave, Logan Square', item='Hardware store (open since 1948) announced closing; owner blamed loss of curb parking after 2020 bollards',
         kind='anecdote', url='https://www.chicagomag.com/chicago-magazine/april-2023/bikes-vs-business/', label='PARTIAL',
         note='Owner\'s attribution, Chicago Magazine Apr 2023; auto-oriented, bulky-goods business, matching the Volker & Handy caveat.'),
    dict(place='Clark St, Edgewater', item='Takeout pizzeria lost 12 front spaces to protected lanes; owner estimates business down 10-20%',
         kind='anecdote', url='https://www.chicagomag.com/chicago-magazine/april-2023/bikes-vs-business/', label='PARTIAL',
         note='Self-estimate; ward office helped rent two 15-min spaces around the corner.'),
    dict(place='Kinzie St (2011, first Chicago protected lane)', item='No published business-outcome study found; CDOT 2011 findings were rider surveys',
         kind='gap', url='https://www.chicago.gov/content/dam/city/depts/cdot/bicycling/publications/Kinzie_Initial_Findings.pdf', label='UNVERIFIED',
         note='chicago.gov blocked to scripts (HTTP 403); content known only from search snippet.'),
    dict(place='Dearborn St (2012 two-way protected lane, Loop)', item='No published business-outcome study found', kind='gap',
         url='https://nacto.org/latest/dearborn-street-chicago/', label='UNVERIFIED', note=''),
]

data = {'accessed': ACC, 'cdot_study': cdot, 'external': external, 'merchant_perception': merchant, 'chicago_other': chicago}
with open(os.path.join(OUT, 'economics.json'), 'w') as f:
    json.dump(data, f, ensure_ascii=False, separators=(',', ':'))

# ---------------------------------------------------------------- claims
def cl(i, claim, value, definition, geo, window, source, url, label, note=''):
    return dict(id=i, claim=claim, value=value, definition=definition, geography=geo, window=window, source=source,
                url=url, accessed=ACC, label=label, note=note)

CS = 'CDOT, Economic Impacts of Bike Lanes Study (case studies dated Jan 2026, released May 2026)'
CN = 'Read from the CDOT PDF mirrored at denverbicyclelobby.com (official api.chicago.gov link blocks scripts).'
claims = [
    cl('econ-cdot-design', 'CDOT compared 6 bike-lane corridors, each with one control street; it says causation cannot be separated from correlation.',
       '6 corridors, 1 control each', 'Before/after vs one control corridor; no statistical tests', 'Chicago: Milwaukee, Clark, Clybourn, North, 71st, Ewing',
       'Installs 2015-2021; data to 2023', CS, CDOT_URL, 'VERIFIED', CN),
    cl('econ-cdot-sales-split', 'Sales tax beat the control street on 3 of 6 CDOT corridors (Clark, North, 71st) and trailed on 3 (Milwaukee, Clybourn, Ewing).',
       '3 better / 3 worse', 'Percent change in sales tax revenue after install, study vs control', 'Six CDOT corridors', 'Install year to 2023', CS, CDOT_URL,
       'VERIFIED', 'Ewing trailed by 2 points (+11% vs +13%), which CDOT rates "Neutral".'),
    cl('econ-cdot-protected-only2', 'Only 2 of CDOT\'s 6 corridors (Milwaukee, Clybourn) got protected lanes with parking consolidated, the design proposed for Halsted.',
       '2 of 6', 'Facility type and parking change per case study', 'Six CDOT corridors', '2015-2020 installs', CS, CDOT_URL, 'VERIFIED',
       'Clark, North, 71st, Ewing: painted/buffered lanes, no parking removed.'),
    cl('econ-cdot-milwaukee-sales', 'Milwaukee Ave sales tax rose 66% after its 2020 protected lane, less than the 111% on control Armitage Ave.',
       '+66% vs +111%', 'Sales tax revenue change after install', 'Milwaukee (Western-California) vs Armitage (Western-California)', '2018-2023', CS, CDOT_URL,
       'VERIFIED', 'CDOT rating "Improved" (improved, but less than control).'),
    cl('econ-cdot-milwaukee-jobs', 'Milwaukee Ave private-sector jobs rose 37% after the protected lane vs 9% on Armitage.', '+37% vs +9%',
       'Private-sector employment change after install', 'Milwaukee vs Armitage (Western-California)', '2018-2023', CS, CDOT_URL, 'VERIFIED'),
    cl('econ-cdot-clybourn-sales', 'Clybourn Ave sales tax fell 28% after its 2015 protected lane vs 10% on control North Ave; CDOT calls the lane an unlikely cause.',
       '-28% vs -10%', 'Sales tax revenue change after install', 'Clybourn (Division-Halsted) vs North Ave (Orchard-LaSalle)', '2015 install to 2023', CS, CDOT_URL,
       'VERIFIED', 'CDOT: largest retailers (New City) have dedicated parking; control also declined. Employment -21% vs -16%.'),
    cl('econ-cdot-north-vacancy', 'North Ave commercial vacancy fell 20% after its buffered lane while control Fullerton rose 12%.', '-20% vs +12%',
       'Change in commercial vacancy after install', 'North (Central Park-California) vs Fullerton (same)', '2020 install to 2023', CS, CDOT_URL, 'VERIFIED',
       'No parking removed on North Ave.'),
    cl('econ-cdot-clark-sales', 'Clark St (Lawrence-Edgewater) sales tax was unchanged after its 2019 painted lane while control Broadway fell 10%.', '0% vs -10%',
       'Sales tax revenue change after install', 'Clark (Lawrence-Edgewater) vs Broadway (Foster-Granville)', '2019 install to 2023', CS, CDOT_URL, 'VERIFIED',
       'Not the 2025 protected Clark lane (Lawrence-Winnemac), which is outside the study.'),
    cl('econ-cdot-ewing', 'Ewing Ave sales tax rose 11% vs 13% on control; crash costs rose on both (+63% vs +61%).', '+11% vs +13%; +63% vs +61%',
       'Sales tax and crash-cost change after install', 'Ewing (104th-108th) vs Commercial (86th-93rd)', '2020 install to 2023', CS, CDOT_URL, 'VERIFIED',
       'Only 7 public survey responses. Earlier "Ewing crash costs +63%" without the control is misleading.'),
    cl('econ-cdot-clark-biz-support', '47% of Clark St business survey respondents support bike lanes; 37% if parking is reduced.', '47% / 37%',
       'Share of business-owner survey respondents', 'Clark St (Lawrence-Edgewater)', 'CDOT survey (date not stated)', CS, CDOT_URL, 'VERIFIED',
       '73 business responses; self-selected.'),
    cl('econ-cdot-tenants-parking', 'Brokers told CDOT potential retail tenants want parking and rents may need to be slightly lower without it.', 'qualitative',
       'Real-estate interviews', 'Milwaukee Ave', 'CDOT interviews', CS, CDOT_URL, 'VERIFIED'),
    cl('econ-nyc-9th', 'NYC 9th Ave retail sales rose 49% in 3 years after its protected lane vs 26% on nearby streets and 3% in Manhattan.',
       '+49% vs +26% vs +3%', 'Retail sales-tax filings, year 3 vs baseline', 'Ninth Ave W 23rd-31st St', '2008 install, 3 yrs', 'NYC DOT 2013', NYC_URL,
       'VERIFIED', 'Parking was kept; a travel lane was removed. DOT self-evaluation.'),
    cl('econ-volker-handy', 'A 2021 review of 23 studies found bike/ped projects generally have positive or non-significant effects on nearby shops; auto-centric businesses may lose.',
       '23 studies', 'Systematic literature review', 'Mostly US/Canada', 'Published 2021', 'Volker & Handy, Transport Reviews 41(4)',
       'https://ideas.repec.org/a/taf/transr/v41y2021i4p401-431.html', 'VERIFIED', 'Abstract only.'),
    cl('econ-nitc', 'A 7-corridor, 4-city econometric study found bike lane impacts "generally" positive or non-significant, with some negatives.',
       '7 corridors', 'DID and ITS on employment and sales', 'Portland, SF, Minneapolis, Memphis', 'Report Apr 2020', 'Liu & Shi, NITC-RR-1031-1161',
       PDFS['nitc'], 'VERIFIED', 'Polk St (SF) retail drop at construction; Central Ave (Minneapolis) -$2.22M retail sales vs control.'),
    cl('econ-bloor', 'After Toronto\'s Bloor St lane replaced parking, spending rose at a rate similar to the control street and vacancy held at 6%.',
       'vacancy 6% steady', 'Visitor/merchant surveys and vacancy scan, Danforth control', 'Bloor St, Toronto', '2015-2017', 'TCAT/U of Toronto 2019',
       PDFS['bloor'], 'VERIFIED', 'Parking difficulty for drivers rose 8% to 33%.'),
    cl('econ-toronto-moneris', 'Card spending on Bloor grew 4.45% in the pilot year vs 2.21% on control Danforth Ave.', '+4.45% vs +2.21%',
       'Moneris transaction value, year before vs pilot year', 'Bloor pilot area vs Danforth', '2016-2017', 'City of Toronto 2017', PDFS['tor17'],
       'VERIFIED', 'Citywide +4.96%; 51% of 140 business responses disagreed with the pilot.'),
    cl('econ-vancouver', 'Vancouver businesses on Hornby St reported a 10% net sales drop attributed to new separated lanes (Dunsmuir 4%).',
       '-10% / -4%', 'Self-reported annual sales change minus comparator street', 'Downtown Vancouver', '2010-2011', 'Stantec for City of Vancouver 2011',
       STANTEC_URL, 'VERIFIED', 'Self-reported, 32% response; limited hard data showed smaller losses.'),
    cl('econ-merchant-bristol', 'Bristol shopkeepers thought 41% of customers drove; 22% did.', '41% vs 22%', 'Retailer estimate vs customer survey',
       'Two Bristol shopping streets', '2006', 'Sustrans LN02', PDFS['sustrans'], 'VERIFIED'),
    cl('econ-merchant-graz', 'Graz shopkeepers thought 58% of customers drove; 32% did.', '58% vs 32%', 'Retailer estimate vs customer survey', 'Graz, Austria',
       '"over ten years" before 2006', 'Sustrans LN02 (citing Sustrans 2003)', PDFS['sustrans'], 'PARTIAL', 'Primary Graz study not read.'),
    cl('econ-merchant-berlin', 'Berlin retailers thought 22% of customers drove; 7% did.', '22% vs 7%', 'Retailer estimate vs customer survey',
       'Two Berlin shopping streets', '2021', 'von Schneidemesser & Betzien 2021 (IASS release)',
       'https://www.rifs-potsdam.de/en/news/shoppers-mobility-habits-retailers-overestimate-car-use', 'VERIFIED'),
    cl('econ-merchant-vancouver', 'Vancouver downtown businesses thought 40% of customers drove; 20% did.', '40% vs 20%', 'Business estimate vs customer survey',
       'Downtown Vancouver', '2011', 'Stantec 2011', STANTEC_URL, 'VERIFIED'),
    cl('econ-merchant-annex', 'In 2008 most Bloor Annex merchants (71%) guessed 25% or fewer customers drove; 10% did.', '71% guessed <=25%; actual 10%',
       'Merchant estimate ranges vs patron survey', 'Bloor St Annex, Toronto', 'July 2008', 'Clean Air Partnership 2009', PDFS['annex'], 'VERIFIED',
       'Counter-example: overestimate was modest here.'),
    cl('econ-chicago-anecdotes', 'Two Chicago owners (Milwaukee hardware store, Clark St pizzeria) blamed protected-lane parking loss for lost sales.',
       'store closing; -10 to 20% (self-estimate)', 'Owner statements', 'Logan Square; Edgewater', '2020-2023', 'Chicago Magazine, Apr 2023',
       'https://www.chicagomag.com/chicago-magazine/april-2023/bikes-vs-business/', 'PARTIAL', 'Anecdotes; not measured data.'),
    cl('econ-kinzie-dearborn-gap', 'No published business-outcome study was found for Kinzie (2011) or Dearborn (2012) protected lanes.', 'none found',
       'Search of CDOT, news, NACTO', 'Chicago', 'to 2026-12', 'Web search', 'https://nacto.org/latest/dearborn-street-chicago/', 'UNVERIFIED',
       'Absence of evidence after ~3 searches.'),
]
with open(os.path.join(CLM, 'economics.json'), 'w') as f:
    json.dump(claims, f, ensure_ascii=False, indent=1)

print('corridor rows', len(corridors), '| external', len(external), '| merchant', len(merchant), '| claims', len(claims))
print('sales better:', summary['sales_tax_better_than_control'], 'worse:', summary['sales_tax_worse_than_control'])
print('bytes', os.path.getsize(os.path.join(OUT, 'economics.json')))
