# Code QA: report/web (agent 19, codeqa)

Reviewed the 18:11 versions of app.js (519 lines) and index.html; line numbers refer to those versions. Both files were being edited during the review. After 17:57 I re-checked only the parts that changed, and I note below which findings are already fixed.

Runtime check: I loaded the page in the built-in browser pane through the `web-report` launch config (python http.server on port 8765, D3 7.9.0 from cdnjs). I tested widths of 360, 720, 800, 1280 and 1400 px, and `data-theme` set to light, dark and unset. I did not use jsdom, because it has no layout engine, ResizeObserver or IntersectionObserver.

What I ran:
- I opened every `<details>` and clicked every seg button.
- I scanned the DOM text and SVG attributes for `undefined`, `NaN`, `null` and `[object Object]`.
- I fired one tooltip per map layer and per chart.

Results:
- **Console:** no errors on the current load.
- **Citations:** all `data-c` ids resolve against the 466 claims.
- **Data files:** all 30 JSON and GeoJSON files parse.

**Already fixed in the live code (verified):**
- The mobile map is now first in the DOM, so it is visible at 360 px.
- The seasonality text join now uses `text.v` and `rect.b`.
- The crash `month` field is mapped.
- Find-my-block is protected by `state.pin`: at 1280 px the result held (step "rise", crash layer on, k 3.9).
- Horizontal overflow at 360 px is gone.
- The parking-bar labels fit.

## P0: broken behaviour

1. **app.js:117, 425, 429, parking field renamed.** `parking.json` now uses `from`, not `frm`. The page renders "undefined–28th" and so on in `#pkb`, and the map tooltip says "Halsted W side, –27th".
   Fix: replace `d.frm` with `d.from` in all three places.

2. **app.js:152–153, `pointer-events="all"` on layer groups.** The value is inherited by `fill="none"` paths, so the whole interior of every arc, bike lane, proposal line and parking line catches the mouse.
   - Confirmed: 8 of 8 points sampled inside the Sox arcs hit the arc path, which blocks the Divvy stations underneath.
   - The null-value tract gets a tooltip.

   Fix:
   ```js
   .attr('pointer-events', state.layers.has(k) ? null : 'none')
   ```
   In app.js:125 (network-type chips), also chain `.attr('pointer-events', i.checked ? null : 'none')` so hidden lane types stop showing tooltips.

3. **app.js:138–139 + 145, the 'door' and 'halsted' filters don't match the narrative.**
   - `door` is the same filter as `bike`: it shows all 1,789 bike crashes in the bbox and only colours doorings gold. Doorings are not sorted on top, so red dots can cover them.
   - `halsted` takes the whole of Halsted in the bbox, 188 bike crashes, while the text says "13 of the 70" for 26th–Pershing.
   - The fix below reproduces exactly 70 bike crashes and 13 doorings, matching `crash_by_year.corridor_stats.union`.

   Fix:
   ```js
   const onHal = d => (d.street === 'Halsted' || Math.abs(d.lon + 87.646266) < 0.0006) && d.lat >= 41.823658 && d.lat <= 41.84639;
   if (state.mode === 'door' && !(d.mode === 'bike' && onHal(d))) return false;
   if (state.mode === 'halsted' && !(d.mode === 'bike' && onHal(d))) return false;
   // line 145:
   .sort((a, b) => (state.mode === 'door' ? a.door - b.door : 0) || rad(a) - rad(b))
   ```
   Also, `.legend` is `display:none` below 960 px. Make sure the dooring note shows in `#mapnote` on mobile (it now displays there).

## P1: functional and layout

4. **app.js:519 + 76–78, the map never refits.** The empty resize handler and the SVG's missing viewBox leave W and H stale. At 800 px after loading at 1400, the ward was drawn 640 px tall inside a 413 px map.
   Fix: after setting W and H in `mapInit`, add `svg.attr('viewBox', [0, 0, W, H])`. d3.zoom reads the viewBox for its extent.

5. **app.js:80, wheel and touch hijack.** Over the sticky map, the wheel zooms instead of scrolling the story. On mobile, `#map{touch-action:none}` (index.html:62) stops the page from scrolling when a swipe starts on the map.
   Fix:
   ```js
   zoom.filter(e => e.type === 'wheel' ? (e.ctrlKey || e.metaKey) : (!e.touches || e.touches.length > 1) && !e.button)
   ```
   ```css
   #map{touch-action:pan-y}
   ```

6. **app.js:501, mobile step trigger hidden under the map.** The observer band (45–55% of the viewport, y 351–429 at 360×780) sits under the sticky map (y 53–412), so the active step's card is partly behind the map when it activates.
   Fix:
   ```js
   rootMargin: matchMedia('(max-width:960px)').matches ? '-62% 0px -28% 0px' : '-45% 0px -45% 0px'
   ```

7. **index.html:64/71, map chips overlap the zoom buttons** at every width. At 1400 px the chips end at x = 1373 and the buttons start at 1333; at 360 px they also overlap.
   Fix: `.layers{max-width:calc(100% - 76px)}`.

8. **app.js:336/341, evidence labels clipped.** They lose up to 47 px at 1400 px (230 px margin, 13 px text, `slice(0,40)`) and up to 14 px at 360 px.
   Fix: use `l: Math.min(260, w * .42)` and `.slice(0, w < 520 ? 16 : 30)`.

9. **app.js:429, parking hover drives an off-screen map.** It changes the map layers and focus while the map is scrolled away (the map is sticky only inside `.scrolly`), and the readout says "Highlighted on the map". Remove that side-effect and sentence, or draw an inline mini-map.

10. **app.js:494, claims table cut at 400.** It renders `slice(0,400)` while `#cl-n` says "466 of 466 claims". Drop the slice, or say "400 shown of N".

11. **app.js:146, duplicate join keys.** The key `lat,lon+year+sev` has 310 duplicates, so about 310 circles are deleted and re-created on every `drawCrash()`, which also runs on every bar hover.
    Fix: in the `D.pts` map use `(r, i) => ({id: i, ...})` and key the join on `d => d.id`.

12. **index.html:346, `#ride-method` is never filled.** The `<details>` opens to nothing. Fill it from `D.divvy.meta`, `D.census.notes` and `D.sox.meta.caveat`, or remove it.

13. **app.js:44, verdict labels from concerns.json have no CSS.** The labels are True / Partly / Unproven / False / Already / Not / Mostly / Historically. `.lbl.T/F/A/N/M/H` are unstyled, and "Partly true" and "Unproven" pick up the PARTIAL and UNVERIFIED styles by accident.
    Fix:
    ```js
    const LC = {VERIFIED:'V', PARTIAL:'P', UNVERIFIED:'U', CONTRADICTED:'C'};
    const lbl = l => l ? `<span class="lbl ${LC[l] || 'X'}">${esc(l)}</span>` : '';
    ```
    ```css
    .lbl.X{background:color-mix(in srgb,var(--mute) 18%,transparent);color:var(--ink)}
    ```

14. **Missing files.** `!r.ok` is silent (app.js:17); add `else console.warn('missing', k, r.status)`.
    - `mapInit` reads `D.sox` (arcs) and `D.victims` before the chips, landmarks and zoom-button wiring, so either file missing leaves the map with no controls. Guard both with `if`.
    - `setStep('gap')` (app.js:518) runs outside `run()`. If `mapInit` failed, every observer callback throws.
      Fix: `run('step', () => setStep('gap'))`, and add `if (!D.pts) return;` at the top of `drawCrash`.
    - `D.cmeta` (app.js:359) is unguarded.
    - The hero map and the map need base, prop and net; the map also needs crash and divvy. cby, growth, ntl, census and corr each kill one chart.

15. **app.js:391–392, before/after drag.** Add `box.addEventListener('pointercancel', () => box.onpointermove = null)`.
    `load()` has a race when the buttons are clicked quickly; add a token: `const tok = ++seq; ...; if (tok !== seq) return;`.

16. **app.js:507, TOC scroll.** `a.scrollIntoView({inline:'center'})` inside the scroll handler can interrupt momentum and smooth scrolling on iOS.
    Fix:
    ```js
    const sc = a.parentNode;
    sc.scrollTo({left: a.offsetLeft - sc.clientWidth / 2 + a.offsetWidth / 2});
    ```

17. **app.js:1, block-level functions leak to `window`** (sloppy mode, Annex B). Confirmed: `window.focus` is now the map's `focus()`, and `window.parking` is a function. Wrap the file in `(() => { ... })();`. A `'use strict'` inside the `{}` block is not a directive and would not help.

18. **app.js:479, distance to vertices only.** The proposal has vertices every 31–109 m, so the "m to proposal" error is up to about 55 m on 35th. Acceptable; round to 10 m.

## Security

19. **app.js:433, `href` without a scheme check:** `href="${esc(s.url)}"`.
    Fix:
    ```js
    const safe = u => /^https?:\/\//.test(u) ? u : '#';
    // then:
    href="${esc(safe(s.url))}"
    ```

20. **Unescaped data values in innerHTML/tooltips:**
    - app.js:85 (`zero_car_pct`, `zero_car_moe`)
    - app.js:117 (`est_spaces_*`)
    - app.js:344 (`#ev-read` numbers)
    - app.js:429 (`length_ft`, `bus_stops`)
    - app.js:480 (`#fmb-out` counts)

    They are all numbers today, but the artifact rules treat every loaded value as text. Wrap them in `esc()`.

21. **app.js:395, SVG injection.** `clean()` strips only `<script>`. I checked all six section SVGs: no `on*=`, `href`, `<foreignObject>`, `<image>`, `<style>` or external `url()`. Ids are prefixed per file (hb-/ha-/tb-/ta-/eb-/ea-), so there are no collisions between the two panes. Safe as shipped.
    Optional hardening: `.replace(/\son\w+="[^"]*"/gi, '').replace(/<foreignObject[\s\S]*?<\/foreignObject>/gi, '')`.

22. **Other checks, all OK:**
    - Clipboard is written only inside the click handler.
    - There are no `window.open`, `alert` or download calls.
    - Plain `<a href>` links match the sandbox rules.
    - The ward email is shown as text, not a `mailto:` link.

## Sizes

- **Data fetched by the page:** 26 files, about 1.29 MB (1,294,463 bytes at 17:57). The SVGs add 58 KB, app.js is 60 KB and index.html is 51 KB.
- **Over 400 KB:** no file. The largest are `claims_all.json` (357 KB; 65 KB gzipped) and `crash_points.json` (302 KB; 52 KB gzipped).
- **Fetched but never used, about 86 KB wasted:**
  - `businesses.json` (`biz`)
  - `operations.json` (`ops`)
  - `traffic.json` (`traffic`)

  Remove them from `FILES` (app.js:11).
- **In data/ but not referenced:** `network_milestones.json`, `sox_bike_groups.json`, `talking_points.json`, `vz_plan.json`. Leave them out of the publish.
- **Unused claim fields:** dropping `value`, `definition`, `note` and `area` (never read) shrinks the claims file by 35.2%.

## Accessibility and contrast (measured)

23. **Dark surfaces in the light or unset theme.** `light-dark()` vars resolve to light values inside dark-painted containers.
    - `#growth .readout`, the `#ng` axis text and inactive `.seg` buttons: #5b6470 on #161a20, **2.91:1**. The active `.seg` is #14171c on #161a20, so it can't be told apart.
    - The memorial source link: #14171c on #101317, **1.04:1** (invisible).

    Fix (tested in the pane: readout and seg rise to 6.92:1, the memorial link to 15.6:1, and the active seg becomes #e8ebef):
    ```css
    .hero,.mapwrap,.band.dark,.memorial,.act>div,#tip,#loading{color-scheme:dark}
    .memorial>div{color:#e8ebef}
    ```

24. **Light-theme accent text on light backgrounds:**
    - Citations `sup.c a`: #FF5F1F at 11 px, **2.88:1**.
    - Sox legend `#sx text.k`: gold #f5b700 **1.8:1**, orange **3.04:1**, grey #8a94a1 **3.07:1** at 12 px on a white card.

    Fix: add `--orange-ink:light-dark(#c2410c,#FF5F1F)` and `--gold-ink:light-dark(#8a6500,#f5b700)`. Use them for `sup.c a` and for the `text.k` fill: `.attr('fill', s => s[1] === C.gold ? 'var(--gold-ink)' : s[1] === C.orange ? 'var(--orange-ink)' : 'var(--mute)')`.
    Chips on the map pass: checked labels are 12.8:1. Unchecked chips sit at `opacity:.55`, about 4.4:1; use `.7`.

25. **Text below 13 px:**
    - `.lbl` 10 px (index.html:111)
    - `sup.c` 11 px (index.html:109)
    - `.chip` 12 px on mobile (index.html:190)
    - axis text 12 px
    - parking block labels 11 px
    - The section SVGs use `font-size="13"` in an 800-wide viewBox, which renders at **5.3 px** at 360 px wide.

    Fix: `.lbl{font-size:11px}`, `sup.c{font-size:12px}`. For the SVGs, put the lane labels in HTML under `#ba` below 600 px, or ship a narrow variant.

26. **Missing semantics:**
    - Seg buttons have no `aria-pressed`. In `seg()` (app.js:196): `x.setAttribute('aria-pressed', x === b)`, and set the initial value in the HTML.
    - `#layers` needs `role="group" aria-label="Map layers"`.
    - The readouts and `#fmb-out` need `aria-live="polite"`.
    - Chart `.fig` divs need `role="img"` plus an `aria-label`.

27. **Hover only:**
    - Crash-year bars (app.js:214) can't be reached by keyboard. Add `tabindex="0"`, `role="button"` and an `aria-label`, plus a keydown handler for Enter/Space.
    - The evidence, econ and parking readouts (app.js:344, 378, 429) react only to `mouseenter`. Add `.attr('tabindex', 0).on('focus', same handler)`.
    - On touch, `#tip` stays open after a tap. Add `addEventListener('scroll', hideTip, {passive: true})`.

28. **Other minor items:**
    - Inactive steps sit at `opacity:.35` (index.html:58), about 2:1. 0.5 would be safer.
    - `#fmb` is missing from the TOC.

## Checked, no issue

- **`fig()` ResizeObserver (app.js:186):** no loop, because the SVG is absolutely positioned and doesn't feed back into the observed size.
- **Chart joins:** they use `data([0]).join` or `selectAll('*').remove()`, so redraws don't duplicate elements. Event rebinding replaces the previous handlers.
- **`focus()` math:**
  - It uses about 82,000 m per degree of longitude at 41.8°N.
  - The bounds fit and the `W/2, H/2+20` translate are correct.
  - The 'halsted' proposal id exists, so `boundsOf` is never empty.
- **Find-my-block matcher:**
  - Handles "Halsted & 31st", "31st & Halsted", "Halsted St & 31st St" and "halsted 31".
  - Fails on "halsted and 31st" and "Halsted/31st". Normalize with `q.replace(/\band\b|\/|@|,/g, ' ')`.
  - Partial input such as "halsted & 3" picks the first match (30th).
- **Tooltip spot-check:** every map and chart tooltip rendered clean except the parking one (finding 1).
