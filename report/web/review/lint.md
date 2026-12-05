# Lint: report/web against the 25 design guidelines (agent 18)

Reviewed the live files as of 18:01 (they include `#heromap`, `#hoods` and parking 79–339). Tested in a browser at 1280, 720, 360 and 353 px, in light, dark and unset themes. Selectors are cited instead of line numbers.

## Fix first
1. **Mobile map comes after the story (≤960px).** `.mapwrap` is placed after `#steps` in the DOM. When `.scrolly` is `display:block`, the map renders below all 8 steps; I measured `mapwrap.top == steps.bottom`. Nothing stays pinned while you read, which breaks #6, #18 and #22 on phones and tablets.
2. **Find your block is overwritten on desktop.** `go()` calls `.mapwrap.scrollIntoView()`, which scrolls back into the scrolly. The IntersectionObserver then fires `setStep()`. Within 2 s `#mapnote` reads "Gold arcs: where extra game-day Divvy riders start…" and the zoom resets.
3. **Horizontal overflow at 360px.** `scrollWidth` is 535. The causes are unbroken URL text from `link()` (in `#econ-ext`, `#quotes`, `#tl`, `#ward-contact` and `#srclist`), `#ev` labels clipped to −49px, `#pk` labels clipped to −23px, and the heromap label "3234 S Halsted, June 5, 2026" (right edge 362px).
4. **Internal editorial note shown on the page.** The 4th `#ext` card's caveat prints "Do not describe bike lanes or road diets as a current FHWA 'proven safety countermeasure'; say …" (from `data/evidence_external.json`).
5. **Light theme inside dark surfaces.** In `#growth`, `.seg button.on` is #14171c on #161a20, so the active state is invisible. Axis text is #5b6470 on #161a20 (about 2.9:1), and `.btn` renders as white boxes. Verified fix: `.hero,.band.dark,.mapwrap,.act>div,.memorial{color-scheme:dark}`, which brings the axis to #9aa4b1.
6. **Bugs.** `#ssn` uses `s.selectAll('text').data(bm)`, which rebinds the axis tick texts, so the month letters disappear (every tick is blank at 353px). Fix: `selectAll('text.v')` plus `.attr('class','v')`. Also, `D.pts` drops `month`, so crash tooltips read "2024-00"; add `month: r[ix('month')]`.

## Copy
**1 Assertion headers: PARTIAL.** Story h2s and the ops, timeline and hoods h3s are assertions. Rewrites:
- `#fmb h2` "Find your block" → "Every intersection in the 11th Ward has its own crash count". After a lookup, set it from JS to `${it.name}: ${bike} bike crashes within 250 m since 2021`.
- `#evidence h2` "Results vary by street: Milwaukee Ave got safer, Clark St got worse" is wrong on both counts. Milwaukee's interval is [−23, 4] and Clark's are [−6, 21] and [−11, 28], all crossing zero and drawn grey. → "Results vary by street: Archer and Harrison beat the city trend, Dearborn trailed it"
- `#concerns h2` "Neighbors' concerns, answered with local numbers" → "Every neighbor concern has a local number, and parking is the one real cost"
- `#asks h2` "What to ask Ald. Nicole Lee and CDOT for" → "Ald. Lee says the plan can still change; these asks keep the curb and cut the parking loss"
- In JS `asks()`: "On the record" → "Ald. Lee says the plans as written won't be the final design". "Where local groups stand" → "Safe-streets groups back the plan; the Bridgeport chamber opposes it"
- `#sources h2` "Every number on this page, with its source" → "Every number on this page links to its source"
- `#hoods` h3 "Spanish outreach and speed on the bridge" → "47.9% of McKinley Park speaks Spanish at home, and 46% of 35th St drivers speed"
- Widget h3s:
  - `#cw-title` "Crashes by year" → "Halsted bike crashes: 2–7 a year, then 10–14"
  - "Area Divvy trips by month, 2019–Oct 2026" → "Area Divvy trips grew 126% from 2019 to 2024"
  - "Each month's share of the year's trips, 2021–25" → "June–September carries 53% of trips; the other eight months, 47%"
  - "No-car households, ACS 2020–24 (90% margin)" → "A third of Chinatown and Armour Square households have no car (90% margin)"
  - "Divvy near Rate Field: night game vs ordinary day" → "Game days bring a pre-pitch Divvy surge to Rate Field"
  - "Study-area miles by lane type" → "Study-area protected lanes grew from 4.1 to 11.7 miles"
  - "Change in crashes vs the citywide trend (95% interval)" → "Pooled, crashes moved −3% against the city trend: inside the noise"
  - "Spaces lost and gained (low–high estimate)" → "Whole plan: 79–339 curb spaces lost, net"
  - "Halsted, by block and side" → "One side of Halsted holds 216–313 spaces, block by block"
  - "CDOT corridors: sales tax change…" → "CDOT's six bike-lane streets split 3–3 on sales tax"
- `#ext` card h3s are citations. Lead each with its finding and move the citation to `.tiny`:
  - "NYC: protected lanes cut cyclist injury risk 34%"
  - "Cities with the most protected lanes had 44% fewer road deaths"
  - "FHWA (2021): a bike lane could cut two-lane-road crashes up to 30%"
  - "FHWA dropped bike lanes from its proven list by July 2026"
- `#act h2` is a CTA and acceptable as is.

**2 No filler: PASS.** No hits for "in conclusion", "crucial", "delve", "tapestry", "moreover" or "furthermore". The only "ultimately" is inside a quotation in economics.json.

**3 Hyper-local: PARTIAL.**
- `#history p` names no street, ward or local metric. → "Richard M. Daley, who grew up in Bridgeport, created the Mayor's Bicycle Advisory Council in 1991, and his Bike 2015 plan set out to halve bike injuries. The 2017 Vision Zero plan promised zero traffic deaths by 2026; the city missed it, and the 11th Ward lost 14 people in 2021–2025."
- The `#ext` cards (NYC, national, FHWA) have no local tie. Move them into `#evidence details`.

**4 Max 3 sentences: PARTIAL.** All visible story paragraphs have 3 or fewer. Over the limit:
- `#growth details` "How the snapshots work" has 4 sentences → `<ul class="tight"><li>The portal keeps old versions of its Bike Routes layer.</li><li>A segment's first appearance is an "existed by" date, not a build date.</li><li>No snapshot exists between Nov 2021 and Dec 2025.</li><li>Miles are centerline miles: a two-way street counts once.</li></ul>`
- "About this page" has 6 sentences → turn it into a `<ul>` with one bullet per sentence.
- `#mem-method` dumps raw dev notes ("official: vz = CDOT Vision Zero list gzaz-isa6 … mode 'scooter' = VZ category SCOOTER"). → `<ul><li>Deaths from 2019 on: CDOT Vision Zero fatality list.</li><li>2018 deaths: CPD crash records only (the list starts Jan 3, 2019).</li><li>Names come only from mainstream news; the city list has none.</li><li>Ages shown only when news and CPD agree.</li></ul>`
- `#ev-method` prints `corridors_meta.method` as one `<p>` full of "- " lines. Render it as a list: `cm.method.split(/\n- /).map(x=>`<li>${esc(x.replace(/^- /,''))}</li>`)`.
- `#pk-method` (`parking.method`) has 5 sentences. Split on `'. '` into `<li>` items.
- In `#econ-ext`, the Bloor/TCAT finding has 4 sentences. Make it bullets.

**5 No false symmetry or hedging: PARTIAL.** The tone is direct. Accuracy and consistency problems:
- The evidence h2 overclaims (see #1).
- `#evidence p` says "Pooled across 10 corridors", but the chart shows 12 rows. Say that 2 rows are second segments of the same corridors.
- The 35th top speed is "66 mph" in `#ops` and process.json, "66–70 mph" in ask 10, and "up to 70 mph" in sections.json (35th caption). Use "66–70 mph" everywhere.
- The proposal date is Dec 1 in the hero kicker and asks, but timeline.json has `2026-12-02`. Set it to 2026-12-01.
- The `#ev` scatter view colours points by sign (`net_pct<0`), while the dot view colours by interval. Use the same CI rule in both.

## Layout
**6 Single column with sticky map: FAIL at ≤960px, PASS on desktop.** Fix: put `.mapwrap` first in the HTML, then:
```css
.scrolly>.mapwrap{grid-column:2;grid-row:1}.scrolly>.steps{grid-column:1;grid-row:1}
@media(max-width:960px){.mapnote{display:block;left:8px;right:8px;bottom:8px;max-width:none;font-size:13px}}
```
Today `.mapnote` and `.legend` are `display:none` at ≤960, so phone readers get no map captions.

**7 Asymmetric breaks and big stats: PARTIAL.** `#pk-mega` and the $4.5M figure work. Every other band uses a 50/50 `.grid2` or a centred `.wrap`. Add `.grid2.asym{grid-template-columns:minmax(0,5fr) minmax(0,3fr)}` for `#parking` and `#money`. Add one full-bleed break, e.g. `<div class="break mega">13 of 70</div>` after the doors step, with `.break{margin-inline:calc(50% - 50vw);padding:6rem max(8vw,16px)}`.

**8 Whitespace: PASS.** `.band` is 4rem by max(5vw,16px), and `.step` has 4rem.

**9 Method, tables and citations in `<details>`: PARTIAL.** `#srclist` (about 100 items) and the unnamed-deaths table sit outside `<details>`. Fix: `<details id="src-d"><summary>Sources</summary><ol id="srclist">…</ol></details>`, and in `cites()` add `a.onclick=()=>$('#src-d').open=true`. Wrap the deaths table in `<details open>` on desktop only.

**10 Floating progress nav: PARTIAL.** `#bar` and the sticky `nav.toc` are present.
- At `#remember` the TOC highlights "Sox", because the TOC order differs from the DOM order. Reorder the links: gap · crashes · ride · neighbors · sox · fmb ("Your block", currently missing) · remember · hoods · growth…
- `nav.toc a` are 36px tall; set `min-height:44px`.

## Type and colour
**11 Dark basemap: PASS.** Fixed charcoal map with muted streets. Landmark labels have no collision handling; there was 1 overlap at 1280px in the doors step.

**12 Orange and cyan for bike lanes: PARTIAL.** The map is correct. Cyan is reused for Divvy classic trips (`#dv`), season bars and the hero "1 in 3". Orange is reused for Sox departures and the hero "10–14". Use neutrals: classic `#8fb3ff`, departures `#c9d1db`.

**13 Green = positive, crimson = hazard: PARTIAL.**
- Hero `#h-bike` "10–14" bike crashes is a hazard shown in orange; change `.or` to `.red`.
- E-bike trips are green; use a neutral.
- Gold text on white cards fails contrast: the Sox legend "Arrivals, game day" is #f5b700 at about 1.9:1. Add `--gold-ink:light-dark(#8a6500,#f5b700)` for text fills.

**14 #F8F9FA background: PASS.** Dark theme is #0f1216. `light-dark()` has no fallback for browsers that lack it (Safari before 17.5); add `--bg:#F8F9FA;` before each `light-dark()` declaration.

**15 Type: PARTIAL.** Inter 800 headers and Roboto Mono for data are correct.
- `@media(max-width:600px){body{font-size:17px}}` breaks the 18px minimum. Delete it.
- `.small` (15px) carries the main copy in `#ops`, `#hoods` and the concern cards, plus `ol.asks .small` and the `#fmb` lede. `.tl p` is 16px. Fix: `.card p.small,ol.asks .small,.tl p,#fmb p{font-size:18px}`, and keep `.small` for captions only.

## Data viz
**16 Chart type fits the story: PASS, with fixes.** Area for Divvy, stacked bars for lane types, scatter with n=12, no pies.
- `#ng` uses a band scale over unequal gaps (2021-01, 2021-11, then 2025-12) and prints "2021" twice. Use `tickFormat(d=>d3.timeFormat("%b '%y")(d3.timeParse('%Y-%m')(d)))` and mark the 2021–25 gap.
- `#ssn` tick bug: see "Fix first" item 6.

**17 Timeline slider: PASS.** `#ng-slider` moves through 8 snapshots and updates the bars, `#gmap` and the readout. Add `aria-valuetext` set to the snapshot label.

**18 Synced hover: PARTIAL.**
- Sync runs chart to map only (crash bars dim by year; parking blocks highlight curb faces).
- Parking hover says "Highlighted on the map", but `#parking` is outside `.scrolly`, so the map is off-screen at every width. Give `#parking` its own mini-map (copy the `#gmap` pattern) or drop that sentence.
- Add map-to-chart sync in `drawCrash`: `.on('mouseenter',(e,d)=>d3.selectAll('#cw rect.b').attr('opacity',b=>b.year===d.year?1:.35))`.

**19 Inline sparklines: PASS.** `#spk-halsted` and `#spk-divvy`.

**20 200ms ease-in-out: PARTIAL.** CSS uses .2s ease-in-out, and d3 uses `duration(200)` with the default cubic in-out. Exceptions:
- `focus()` runs 750ms.
- `#tip` uses .12s.
- `#fmb` calls `scrollIntoView({behavior:'smooth'})` without checking reduced motion.
- `transition:all` on nav links, chips and buttons should list properties: `transition:background-color .2s ease-in-out,color .2s ease-in-out,opacity .2s ease-in-out`.

## Widgets
**21 Find my block (intersection picker): PARTIAL.** 209 intersections and correct counts (Halsted & 31st: 29 bike, 26 pedestrian, 7 killed or seriously injured). Problems:
- On desktop the result is overwritten (see "Fix first" item 2). Draw the result into a local mini-SVG inside `#fmb`, or set `state.pinned=true` and have `setStep` return early until the next user scroll.
- The ring is a fixed `r=18` px, but the note says 250 m. Compute `r=Math.abs(proj([it.lon+250/(111320*Math.cos(it.lat*Math.PI/180)),it.lat])[0]-proj([it.lon,it.lat])[0])`.
- The note's grammar is broken. → `${it.name}: ring shows 250 m; crashes 2021–2026.`
- The map shows crashes from 2018 while the counts start in 2021. Add `state.minYear=2021` to `crashFilter`.

**22 Cross-filtering: PARTIAL.** Clicking a bar filters the map by year and updates `#cw-read`. Problems:
- `#cw-geo` and `#cw-metric` don't change the map, which stays on Halsted bike crashes. Fix: `state.mode={bike:'bike',ped:'ped',ksi_people:'ksi',total:null}[metric]`, add the `ped` and `ksi` cases to `crashFilter`, and `focus(geo)`.
- The bars can't be used from a keyboard. Fix: `.attr('tabindex',0).attr('role','button').on('keydown',(e,d)=>(e.key==='Enter'||e.key===' ')&&click(e,d))`.

**23 Layer checkboxes by type: PASS, with fixes.** Five type chips.
- The chips are 36px tall (32px at ≤600).
- At 353px, 2 chips sit under `.maptools`; set `.layers{max-width:calc(100% - 64px)}`.
- At 360px the chips cover 146 of the map's 359px. Collapse them on mobile: `<details class="layers"><summary>Layers</summary>…</details>`.

**24 Before/after slider: PARTIAL.** Drawn SVGs, range plus pointer drag, three streets. Legibility fails: text is 13 units in an 800×300 viewBox, which renders at about 5px at 360 and about 10px at 720. Fix: `<div class="ba-scroll" style="overflow-x:auto"><div class="ba" style="min-width:600px">…</div></div>`, and raise the SVG font size from 13 to 18.

**25 Copy CSV: PARTIAL.** Present on 11 widgets.
- `#sx` (Sox) has no export; add `exports.sox=()=>D.sox.halfhour.bins_h.map((h,i)=>({hour:h,arr:D.sox.halfhour[k].arr[i],arr_c:D.sox.halfhour[k].arr_c[i],dep:D.sox.halfhour[k].dep[i]}))`.
- "Copy blocked" leaves the user with nothing. Fallback: `catch{const t=document.createElement('textarea');t.value=txt;t.readOnly=true;t.rows=6;t.style.width='100%';b.closest('.widget,.wrap').append(t);t.select();b.textContent='Select and copy below';}`

## Responsive and accessibility
- **Tap targets under 44px.** Fix: `nav.toc a,.btn.sm,.chip,.seg button,details>summary{min-height:44px}.maptools button{width:44px;height:44px}sup.c a{display:inline-block;min-width:24px;padding:6px 2px;margin:-6px 0}`. Current sizes:
  - `nav.toc a`, `.btn.sm` and `.chip`: 36px (`.chip` is 32px at ≤600)
  - `.seg button` and `.maptools button`: 40px
  - `details>summary`: 32px
  - `sup.c a`: about 14×16px
- **Overflow.** Fix with `a{overflow-wrap:anywhere}`. For `#ev` and `#pk` at widths under 520, put the label above the bar (`m.l=8`, label `y=-bandwidth/2-3`, larger band). For the heromap label, use `text-anchor:end` when `x>w*.6`.
- **Map scroll trap.** `#map{touch-action:none}` plus d3.zoom's wheel handler capture page scrolling. Fix: `zoom.filter(e=>e.type==='wheel'?e.ctrlKey||e.metaKey:!e.button)`, `#map{touch-action:pan-y}`, and a "Ctrl + scroll to zoom" hint.
- **Focus.** `:focus-visible` gives a 3px orange ring and passes. Chart rects and map features can't receive focus (see #22).
- **Themes.** Dark and unset themes pass. Light theme fails inside dark bands (see "Fix first" item 5).
