(() => {
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = d3.format(','), pct = v => (v > 0 ? '+' : '') + v + '%';
const C = {orange:'#FF5F1F', cyan:'#00D7F0', red:'#ff3b4e', green:'#35d07f', gold:'#f5b700', street:'#2a3038', street2:'#46505c', paint:'#7d8fa3', buff:'#5fa8c9', grn:'#4fd1a5'};
const TYPE = {protected:{c:C.cyan,w:3.2,l:'Protected'}, buffered:{c:C.buff,w:2.2,l:'Buffered'}, painted:{c:C.paint,w:1.8,l:'Painted'}, shared:{c:'#6b7684',w:1.4,l:'Shared',d:'3 3'}, greenway:{c:C.grn,w:1.8,l:'Greenway',d:'1 3'}};
const tip = $('#tip');
const showTip = (e, h) => { tip.innerHTML = h; tip.style.opacity = 1; const x = Math.min(e.clientX + 14, innerWidth - 310), y = Math.min(e.clientY + 14, innerHeight - 120); tip.style.left = x + 'px'; tip.style.top = y + 'px'; };
const hideTip = () => tip.style.opacity = 0;
addEventListener('scroll', hideTip, {passive: true});
const D = {};
const FILES = {base:'basemap.json', prop:'proposal.geojson', net:'network_current.geojson', growth:'network_growth.geojson', ntl:'network_timeline.json', crash:'crash_points.json', cby:'crash_by_year.json', divvy:'divvy.json', sox:'sox.json', census:'census.json', tracts:'tracts.geojson', corr:'corridors.json', cmeta:'corridors_meta.json', ext:'evidence_external.json', victims:'victims.json', parking:'parking.json', biz:'businesses.json', timeline:'timeline.json', claims:'claims_all.json', concerns:'concerns.json', asks:'asks.json', process:'process.json', sections:'sections.json', econ:'economics.json'};
const exports = {};

async function load() {
  const keys = Object.keys(FILES); let done = 0, bytes = 0;
  await Promise.all(keys.map(async k => {
    try { const r = await fetch('data/' + FILES[k]); if (r.ok) { const t = await r.text(); bytes += t.length; D[k] = JSON.parse(t); } else console.warn('missing', k, r.status); } catch (e) { console.warn('missing', k); }
    done++; $('#loading').textContent = `Loading data… ${done}/${keys.length} files · ${(bytes / 1e6).toFixed(1)} MB`;
  }));
  $('#loading').remove();
}

/* ---------- citations ---------- */
const CL = {}; let citeN = 0; const citeOrder = [];
function cites() {
  (D.claims || []).forEach(c => CL[c.id] = c);
  const num = {};
  $$('sup.c').forEach(s => {
    const ids = (s.dataset.c || '').split(/\s+/).filter(Boolean);
    s.innerHTML = ids.map(id => {
      const c = CL[id];
      if (!c) { console.warn('no claim', id); return ''; }
      if (!num[id]) { num[id] = ++citeN; citeOrder.push(id); }
      return `<a href="#src-${esc(id)}" data-id="${esc(id)}" aria-label="Source ${num[id]}">[${num[id]}]</a>`;
    }).join('');
  });
  $$('sup.c a').forEach(a => a.addEventListener('click', () => { $('#srcdet').open = true; }));
  $$('sup.c a').forEach(a => {
    a.addEventListener('mouseenter', e => { const c = CL[a.dataset.id]; showTip(e, `<b>${esc(c.claim)}</b><br>${esc(c.source || '')}<br><span class="mono">${esc(c.label || '')}</span>`); });
    a.addEventListener('mouseleave', hideTip);
  });
  $('#srclist').innerHTML = citeOrder.map(id => { const c = CL[id]; return `<li id="src-${esc(id)}">${esc(c.claim)}${lbl(c.label)} <span class="mute">${esc(c.window || '')}${c.window ? ' · ' : ''}${esc(c.source || '')}${c.accessed ? ', accessed ' + esc(c.accessed) : ''}.</span> ${link(c.url)}</li>`; }).join('');
}
const lbl = l => { if (!l) return ''; const k = {VERIFIED: 'V', PARTIAL: 'P', UNVERIFIED: 'U', CONTRADICTED: 'C'}[l] || 'N'; return `<span class="lbl ${k}">${esc(l)}</span>`; };
const link = u => { const s = String(u || '').split(/[\s;]+/).filter(x => /^https?:\/\//.test(x))[0]; return s ? `<a href="${esc(s)}">${esc(s.replace(/^https?:\/\/(www\.)?/, '').slice(0, 60))}</a>` : ''; };


/* ---------- hero map ---------- */
function heroMap() {
  const el = $('#heromap'), w = el.clientWidth || 400, h = el.clientHeight || 520; const svgH = d3.select(el).attr('viewBox', `0 0 ${w} ${h}`);
  const box = {type: 'MultiPoint', coordinates: [[-87.6585, 41.8085], [-87.6345, 41.8545]]};
  const pr = d3.geoMercator().fitExtent([[10, 18], [w - 10, h - 10]], box), gp = d3.geoPath(pr);
  svgH.append('g').selectAll('path').data(D.base.streets.features.filter(f => f.properties.class !== 'local')).join('path').attr('d', gp).attr('fill', 'none').attr('stroke', '#2f3640').attr('stroke-width', d => d.properties.class === 'highway' ? 3 : 1.1);
  svgH.append('g').selectAll('path').data(D.base.water.features).join('path').attr('d', gp).attr('fill', d => d.properties.kind === 'area' ? '#13263a' : 'none').attr('stroke', d => d.properties.kind === 'line' ? '#1d3a57' : 'none');
  const hal = D.net.features.filter(f => /HALSTED/.test(f.properties.st));
  svgH.append('g').selectAll('path').data(hal).join('path').attr('d', gp).attr('fill', 'none').attr('stroke-linecap', 'round').attr('stroke', d => TYPE[d.properties.t]?.c).attr('stroke-width', d => d.properties.t === 'protected' ? 6 : 3);
  const hp = D.prop.features.filter(f => f.properties.id === 'halsted');
  svgH.append('g').selectAll('path').data(hp).join('path').attr('d', gp).attr('fill', 'none').attr('stroke', C.orange).attr('stroke-width', 22).attr('opacity', .2).attr('stroke-linecap', 'round');
  svgH.append('g').selectAll('path').data(hp).join('path').attr('d', gp).attr('fill', 'none').attr('stroke', C.orange).attr('stroke-width', 3).attr('stroke-dasharray', '2 5').attr('stroke-linecap', 'round');
  const lab = (lon, lat, t, c, anchor = 'start', dx = 12) => { const [x, y] = pr([lon, lat]); svgH.append('text').attr('x', x + dx).attr('y', y).attr('fill', c).attr('font-size', 14).attr('font-weight', 800).attr('text-anchor', anchor).attr('font-family', 'Inter').text(t); };
  lab(-87.6463, 41.8505, 'Protected', C.cyan); lab(-87.6463, 41.8418, '1.5 mi of paint', C.orange); { const [x, y] = pr([-87.6463, 41.8418]); svgH.append('text').attr('x', x + 12).attr('y', y + 17).attr('fill', C.orange).attr('font-size', 12).attr('font-family', 'Inter').text('CDOT proposes a curb'); } lab(-87.6463, 41.8150, 'Protected', C.cyan);
  const xs = [['26th St', 41.8445], ['31st St', 41.8381], ['35th St', 41.8306], ['Pershing', 41.8233]];
  xs.forEach(([t, lat]) => { const [x, y] = pr([-87.6463, lat]); svgH.append('text').attr('x', x - 12).attr('y', y + 4).attr('text-anchor', 'end').attr('fill', '#8b95a2').attr('font-size', 12).attr('font-family', 'Roboto Mono').text(t); });
  const [ox, oy] = pr([-87.64627, 41.8354]); svgH.append('path').attr('d', 'M0,-7L7,0L0,7L-7,0Z').attr('transform', `translate(${ox},${oy})`).attr('fill', '#fff');
  svgH.append('text').attr('x', ox + 12).attr('y', oy + 4).attr('fill', '#e8ebef').attr('font-size', 12).attr('font-family', 'Inter').text(w < 420 ? 'June 5, 2026' : '3234 S Halsted, June 5, 2026');
}

/* ---------- map ---------- */
const svg = d3.select('#map'), gAll = svg.append('g');
const L = {}; ['tracts','water','streets','ward','net','parking','prop','crash','vict','stations','arcs','marks','pick'].forEach(k => L[k] = gAll.append('g').attr('class', 'L-' + k));
let proj, path, W = 0, H = 0, zoom, curK = 1;
const state = {layers: new Set(['net','prop']), year: null, hoverYear: null, mode: null};
const LAYERS = [['prop','Proposal',C.orange],['net','Bike lanes',C.cyan],['crash','Crashes',C.red],['vict','Deaths','#fff'],['stations','Divvy',C.green],['tracts','No-car homes','#b48cff']];

function mapInit() {
  const box = $('#map').getBoundingClientRect(); W = box.width; H = box.height; svg.attr('viewBox', [0, 0, W, H]).attr('preserveAspectRatio', 'xMidYMid meet');
  proj = d3.geoMercator().fitExtent([[24, 60], [W - 24, H - 30]], D.base.ward11);
  path = d3.geoPath(proj);
  zoom = d3.zoom().filter(e => e.type === 'wheel' ? (e.ctrlKey || e.metaKey) : e.type.startsWith('touch') ? (e.touches && e.touches.length > 1) : !e.button).scaleExtent([0.6, 14]).on('zoom', e => { gAll.attr('transform', e.transform); curK = e.transform.k; L.crash.selectAll('circle').attr('r', d => rad(d) / Math.sqrt(curK)); L.vict.selectAll('path').attr('transform', d => `translate(${proj([d.lon, d.lat])}) scale(${1 / Math.sqrt(curK)})`); L.marks.selectAll('text').attr('font-size', 12 / Math.sqrt(curK)); });
  svg.call(zoom);
  // tracts
  if (D.tracts) {
    const col = d3.scaleSequential([0, 50], d3.interpolatePuBu);
    L.tracts.selectAll('path').data(D.tracts.features).join('path').attr('d', path).attr('fill', d => d.properties.zero_car_pct == null ? 'none' : d3.color(col(d.properties.zero_car_pct)).copy({opacity: .55})).attr('stroke', '#101317').attr('stroke-width', .5)
      .on('mousemove', (e, d) => showTip(e, `<b>Tract ${esc(d.properties.geoid.slice(-6))}</b><br>${d.properties.zero_car_pct}% of households have no car (±${d.properties.zero_car_moe})`)).on('mouseleave', hideTip);
  }
  L.water.selectAll('path').data(D.base.water.features).join('path').attr('d', path).attr('fill', d => d.properties.kind === 'area' ? '#13263a' : 'none').attr('stroke', d => d.properties.kind === 'line' ? '#1d3a57' : 'none').attr('stroke-width', 2);
  L.streets.selectAll('path').data(D.base.streets.features).join('path').attr('d', path).attr('fill', 'none')
    .attr('stroke', d => d.properties.class === 'local' ? C.street : C.street2).attr('stroke-width', d => ({highway: 3, arterial: 1.6, collector: 1.1, local: .5})[d.properties.class] || .5);
  L.ward.append('path').datum(D.base.ward11).attr('d', path).attr('fill', 'none').attr('stroke', '#c9d1db').attr('stroke-width', 1.2).attr('stroke-dasharray', '5 4').attr('opacity', .7);
  drawNet(D.net.features.map(f => ({...f, t: f.properties.t})));
  L.prop.selectAll('path.glow').data(D.prop.features).join('path').attr('class', 'glow').attr('d', path).attr('fill', 'none').attr('stroke', C.orange).attr('stroke-width', 11).attr('opacity', .22).attr('stroke-linecap', 'round');
  L.prop.selectAll('path.ln').data(D.prop.features).join('path').attr('class', 'ln').attr('d', path).attr('fill', 'none').attr('stroke', C.orange).attr('stroke-linecap', 'round')
    .attr('stroke-width', d => /protected|curb/.test(d.properties.type) ? 4 : 2.6).attr('stroke-dasharray', d => /greenway|calming/.test(d.properties.type) ? '6 4' : null)
    .on('mousemove', (e, d) => showTip(e, `<b>${esc(d.properties.name)}</b><br>${esc(d.properties.type)} · ${d.properties.length_official_mi ?? d.properties.length_official_group_mi ?? d.properties.length_mi} mi<br><span class="mono">${esc(d.properties.status_note.split(';')[0])}</span>`)).on('mouseleave', hideTip);
  // crashes
  const cols = D.crash.meta.cols; const ix = k => cols.indexOf(k);
  D.pts = D.crash.rows.map(r => ({lat: r[ix('lat')], lon: r[ix('lon')], year: r[ix('year')], month: r[ix('month')], mode: r[ix('mode')], sev: r[ix('sev')], street: r[ix('street')], door: r[ix('door')]}));
  D.pts.forEach((p, i) => { [p.x, p.y] = proj([p.lon, p.lat]); p.id = i; });
  drawCrash();
  // victims
  L.vict.selectAll('path').data(D.victims.victims).join('path').attr('d', 'M0,-6L6,0L0,6L-6,0Z').attr('fill', '#fff').attr('stroke', '#101317').attr('stroke-width', 1.5)
    .attr('transform', d => `translate(${proj([d.lon, d.lat])})`)
    .on('mousemove', (e, d) => showTip(e, `<b>${esc(d.name || 'Name not reported')}</b><br>${esc(d.date)} · ${esc(d.mode)}<br>${esc(d.location)}`)).on('mouseleave', hideTip);
  // divvy stations
  const r = d3.scaleSqrt([0, d3.max(D.divvy.stations, s => s.t12)], [1.5, 13]);
  L.stations.selectAll('circle').data(D.divvy.stations).join('circle').attr('cx', d => proj([d.lon, d.lat])[0]).attr('cy', d => proj([d.lon, d.lat])[1]).attr('r', d => r(d.t12)).attr('fill', C.green).attr('fill-opacity', .35).attr('stroke', C.green).attr('stroke-width', 1)
    .on('mousemove', (e, d) => showTip(e, `<b>${esc(d.n)}</b><br>${fmt(d.t12)} trips, Nov 2025–Oct 2026`)).on('mouseleave', hideTip);
  // sox arcs
  const o = D.sox.approach.origins, park = proj([o.park.lon, o.park.lat]);
  L.arcs.selectAll('path').data(o.zones).join('path').attr('fill', 'none').attr('stroke', C.gold).attr('stroke-opacity', .7).attr('stroke-linecap', 'round')
    .attr('stroke-width', d => 1 + d.share * 30).attr('d', d => { const a = proj([d.lon, d.lat]); const mx = (a[0] + park[0]) / 2 - (park[1] - a[1]) * .2, my = (a[1] + park[1]) / 2 + (park[0] - a[0]) * .2; return `M${a}Q${mx},${my} ${park}`; })
    .on('mousemove', (e, d) => showTip(e, `<b>${esc(d.zone)}</b><br>${Math.round(d.share * 100)}% of extra pre-game Divvy riders, 2019–25`)).on('mouseleave', hideTip);
  // parking faces
  if (D.parking) L.parking.selectAll('line').data(D.parking.blocks).join('line').each(function (d) { const a = proj(d.a), b = proj(d.b); const off = {W: -4, E: 4, N: -4, S: 4}[d.side] || 0; const v = /Halsted|Emerald/.test(d.street); d3.select(this).attr('x1', a[0] + (v ? off : 0)).attr('y1', a[1] + (v ? 0 : off)).attr('x2', b[0] + (v ? off : 0)).attr('y2', b[1] + (v ? 0 : off)); })
    .attr('stroke', d => d.street === 'Emerald' ? C.green : C.gold).attr('stroke-width', 3).attr('stroke-linecap', 'round')
    .on('mousemove', (e, d) => showTip(e, `<b>${esc(d.street)} ${esc(d.side)} side, ${esc(d.from)}–${esc(d.to)}</b><br>${d.est_spaces_low}–${d.est_spaces_high} parallel spaces (our estimate)`)).on('mouseleave', hideTip);
  // landmarks
  const lm = D.base.landmarks.filter(d => !/crash/i.test(d.id + d.name));
  L.marks.selectAll('g').data(lm).join('g').attr('transform', d => `translate(${proj([d.lon, d.lat])})`).each(function (d) { const g = d3.select(this); g.append('circle').attr('r', 3).attr('fill', '#fff'); g.append('text').attr('x', 6).attr('y', 4).attr('fill', '#c9d1db').attr('font-size', 12).attr('font-weight', 600).text(d.name.replace(/ \(.*\)/, '')); });
  // layer chips
  $('#layers').innerHTML = LAYERS.map(([k, l, c]) => `<label class="chip" style="color:${c}"><input type="checkbox" data-k="${k}"> <span style="color:#dfe4ea">${l}</span></label>`).join('') +
    Object.entries(TYPE).map(([k, t]) => `<label class="chip ntype" style="color:${t.c}"><input type="checkbox" data-t="${k}" checked> <span style="color:#dfe4ea">${t.l}</span></label>`).join('');
  $$('#layers input[data-k]').forEach(i => i.addEventListener('change', () => { i.checked ? state.layers.add(i.dataset.k) : state.layers.delete(i.dataset.k); applyLayers(); }));
  $$('#layers input[data-t]').forEach(i => i.addEventListener('change', () => L.net.selectAll('path').filter(d => d.t === i.dataset.t).attr('pointer-events', i.checked ? null : 'none').transition().duration(200).attr('opacity', i.checked ? 1 : 0)));
  $('#z-in').onclick = () => svg.transition().duration(200).call(zoom.scaleBy, 1.6);
  $('#z-out').onclick = () => svg.transition().duration(200).call(zoom.scaleBy, 1 / 1.6);
  $('#z-home').onclick = () => focus('ward');
  $('#legend').innerHTML = `<span><i style="background:${C.orange}"></i>Proposed</span>` + Object.values(TYPE).slice(0, 3).map(t => `<span><i style="background:${t.c}"></i>${t.l}</span>`).join('') + `<span><i style="background:${C.red};width:8px;height:8px;border-radius:50%"></i>Crash</span><span><i style="background:#fff;width:8px;height:8px;transform:rotate(45deg)"></i>Death</span>`;
}
function drawNet(feats) {
  L.net.selectAll('path').data(feats).join('path').attr('d', path).attr('fill', 'none').attr('stroke', d => TYPE[d.t]?.c || '#555').attr('stroke-width', d => TYPE[d.t]?.w || 1).attr('stroke-dasharray', d => TYPE[d.t]?.d || null).attr('stroke-linecap', 'round')
    .on('mousemove', (e, d) => { const p = d.properties; showTip(e, `<b>${esc(p.st)}</b> ${p.f ? esc(p.f) + ' – ' + esc(p.to) : ''}<br>${esc(p.raw || d.t)}`); }).on('mouseleave', hideTip);
}
const rad = d => d.sev === 'K' ? 5 : d.sev === 'A' ? 3.4 : 2;
const onHal = d => (d.street === 'Halsted' || Math.abs(d.lon + 87.646266) < 0.0006) && d.lat >= 41.823658 && d.lat <= 41.84639;
function crashFilter(d) {
  if (state.mode === 'bike' && d.mode !== 'bike') return false;
  if ((state.mode === 'door' || state.mode === 'halsted') && !(d.mode === 'bike' && onHal(d))) return false;
  if (state.year && d.year !== state.year) return false;
  if (state.minYear && d.year < state.minYear) return false;
  return true;
}
function drawCrash() {
  const data = D.pts.filter(crashFilter).sort((a, b) => (state.mode === 'door' ? a.door - b.door : 0) || rad(a) - rad(b));
  L.crash.selectAll('circle').data(data, d => d.id).join('circle').attr('cx', d => d.x).attr('cy', d => d.y).attr('r', d => rad(d) / Math.sqrt(curK))
    .attr('fill', d => state.mode === 'door' && d.door ? C.gold : C.red).attr('fill-opacity', d => d.sev === 'other' ? .45 : .9).attr('stroke', d => d.sev === 'K' ? '#fff' : 'none').attr('stroke-width', .8)
    .attr('opacity', d => state.hoverYear && d.year !== state.hoverYear ? .08 : 1)
    .on('mousemove', (e, d) => showTip(e, `<b>${d.year}-${String(d.month || '').padStart(2, '0')} · ${esc(d.mode === 'veh' ? 'vehicle' : d.mode)}</b><br>${d.sev === 'K' ? 'Fatal' : d.sev === 'A' ? 'Serious injury' : 'Injury or damage'}${d.door ? ' · dooring' : ''}<br>${esc(d.street || '')}`)).on('mouseleave', hideTip);
}
function applyLayers() {
  for (const [k] of LAYERS) { L[k].attr('pointer-events', state.layers.has(k) ? null : 'none').transition().duration(200).attr('opacity', state.layers.has(k) ? 1 : 0); }
  for (const k of ['arcs', 'parking']) L[k].attr('pointer-events', state.layers.has(k) ? null : 'none').transition().duration(200).attr('opacity', state.layers.has(k) ? 1 : 0);
  $$('#layers input[data-k]').forEach(i => i.checked = state.layers.has(i.dataset.k));
}
function boundsOf(feats) { const b = path.bounds({type: 'FeatureCollection', features: feats}); return b; }
function focus(f) {
  let b;
  if (f === 'ward') b = path.bounds(D.base.ward11);
  else if (typeof f === 'string') { const ft = D.prop.features.filter(x => x.properties.id === f); b = boundsOf(ft); }
  else { const p = proj([f[0], f[1]]), r = f[2] || 300; const m = proj([f[0] + r / 82000, f[1] + r / 111000]); const dx = Math.abs(m[0] - p[0]), dy = Math.abs(m[1] - p[1]); b = [[p[0] - dx, p[1] - dy], [p[0] + dx, p[1] + dy]]; }
  const [[x0, y0], [x1, y1]] = b; const pad = 50;
  const k = Math.min(12, 0.9 / Math.max((x1 - x0 + pad) / W, (y1 - y0 + pad) / H));
  const t = d3.zoomIdentity.translate(W / 2, H / 2 + 20).scale(k).translate(-(x0 + x1) / 2, -(y0 + y1) / 2);
  svg.transition().duration(matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 750).call(zoom.transform, t);
}
const STEPS = {
  gap: {layers: ['net', 'prop'], focus: [-87.6463, 41.8385, 2700], note: 'Orange: the proposal. Cyan: protected lanes already on Halsted south of Pershing and just north of 26th.'},
  oneil: {layers: ['net', 'prop', 'vict'], focus: [-87.64627, 41.8354, 380], note: "White diamond: 3234 S Halsted, where Riley O'Neil was killed on June 5, 2026."},
  doors: {layers: ['prop', 'crash', 'vict'], mode: 'door', focus: [-87.6463, 41.8375, 1500], note: 'Bike crashes 2018–2026. Gold: police coded the crash as a dooring.'},
  rise: {layers: ['prop', 'crash'], mode: 'halsted', focus: [-87.6463, 41.8375, 1500], note: 'Bike crashes on Halsted. Pick a year in the chart to filter.'},
  ward: {layers: ['crash', 'vict', 'prop'], mode: null, focus: 'ward', note: 'Bike, pedestrian and serious-injury crashes in and around the ward, 2018–2026. White diamonds: traffic deaths.'},
  ride: {layers: ['stations', 'net', 'prop'], focus: 'ward', note: 'Green circles: Divvy stations sized by trips, Nov 2025–Oct 2026.'},
  neighbors: {layers: ['tracts', 'prop'], focus: 'ward', note: 'Census tracts shaded by share of households with no car (ACS 2020–24). Darker = more car-free.'},
  sox: {layers: ['arcs', 'stations', 'prop'], focus: [-87.645, 41.845, 4200], note: 'Gold arcs: where extra game-day Divvy riders start, 2019–25. Width = share.'},
};
function setStep(id) {
  const s = STEPS[id]; if (!s) return;
  if (state.pin != null) { if (Math.abs(scrollY - state.pin) < 700) return; state.pin = null; L.pick.selectAll('*').remove(); }
  state.minYear = null;
  state.layers = new Set(s.layers); state.mode = s.mode ?? null; if (id !== 'rise') state.year = null;
  drawCrash(); applyLayers(); focus(s.focus); $('#mapnote').textContent = s.note || '';
}

/* ---------- charts helpers ---------- */
function fig(el, draw) { const ro = new ResizeObserver(() => draw(el.clientWidth, el.clientHeight)); ro.observe(el); return () => draw(el.clientWidth, el.clientHeight); }
function sparkline(el, vals, color) { const w = 84, h = 20, x = d3.scaleLinear([0, vals.length - 1], [1, w - 3]), y = d3.scaleLinear(d3.extent(vals), [h - 2, 2]); el.setAttribute('viewBox', `0 0 ${w} ${h}`); el.innerHTML = `<path d="${d3.line((d, i) => x(i), d => y(d))(vals)}" fill="none" stroke="${color}" stroke-width="1.6"/><circle cx="${x(vals.length - 1)}" cy="${y(vals.at(-1))}" r="2.4" fill="${color}"/>`; }
function toCSV(rows) { const h = Object.keys(rows[0]); return [h.join(','), ...rows.map(r => h.map(k => { const v = r[k] ?? ''; return /[",\n]/.test(v) ? '"' + String(v).replace(/"/g, '""') + '"' : v; }).join(','))].join('\n'); }
document.addEventListener('click', async e => {
  const b = e.target.closest('[data-copy]'); if (!b) return;
  const rows = exports[b.dataset.copy]?.(); if (!rows) return;
  const txt = typeof rows === 'string' ? rows : toCSV(rows);
  try { await navigator.clipboard.writeText(txt); b.textContent = 'Copied'; } catch { b.textContent = 'See box below'; const f = $('#copyfb'); f.hidden = false; $('#copyta').value = txt; $('#copyta').select(); $('#copyclose').onclick = () => f.hidden = true; }
  setTimeout(() => b.textContent = b.dataset.copy === 'asks' ? 'Copy asks as text' : 'Copy CSV', 1600);
});
function seg(id, fn) { $$(`#${id} button`).forEach(b => { b.setAttribute('aria-pressed', b.classList.contains('on')); b.addEventListener('click', () => { $$(`#${id} button`).forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', x === b); }); fn(b.dataset.v); }); }); }

/* ---------- crash widget (cross-filters map) ---------- */
function crashWidget() {
  const el = $('#cw'), cols = D.cby.meta.cols;
  const get = () => D.cby.by_year[$('#cw-geo').value].map(r => ({year: r[0], v: r[cols.indexOf($('#cw-metric').value)], door: r[cols.indexOf('door_bike')]}));
  const draw = (w, h) => {
    const data = get(), m = {t: 14, r: 8, b: 24, l: 34};
    const x = d3.scaleBand(data.map(d => d.year), [m.l, w - m.r]).padding(.18), y = d3.scaleLinear([0, d3.max(data, d => d.v) * 1.15 || 1], [h - m.b, m.t]).nice();
    const s = d3.select(el).selectAll('svg').data([0]).join('svg');
    s.selectAll('g.ax').data([0]).join('g').attr('class', 'axis ax').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).tickValues(w < 420 ? data.map(d => d.year).filter((d, i) => i % 2 === 0) : null).tickFormat(d => d === 2026 ? "'26*" : d)).call(g => g.select('.domain').remove());
    s.selectAll('g.ay').data([0]).join('g').attr('class', 'axis ay').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(4).tickSize(-(w - m.l - m.r))).call(g => g.select('.domain').remove()).call(g => g.selectAll('line').attr('class', 'gl'));
    s.selectAll('rect.b').data(data, d => d.year).join('rect').attr('class', 'b').attr('x', d => x(d.year)).attr('width', x.bandwidth()).attr('rx', 2)
      .attr('fill', d => d.year === state.year ? C.orange : d.year >= 2023 ? C.red : '#8a94a1').attr('opacity', d => d.year === 2026 ? .75 : 1).style('cursor', 'pointer').attr('tabindex', 0).attr('role', 'button').attr('aria-label', d => `${d.year}: ${d.v}`)
      .transition().duration(200).attr('y', d => y(d.v)).attr('height', d => y(0) - y(d.v));
    s.selectAll('text.v').data(data, d => d.year).join('text').attr('class', 'v').attr('x', d => x(d.year) + x.bandwidth() / 2).attr('text-anchor', 'middle').attr('font-size', 12).attr('font-family', 'Roboto Mono').attr('fill', 'currentColor').attr('y', d => y(d.v) - 4).text(d => w < 380 ? '' : fmt(d.v));
    s.selectAll('rect.b').on('mouseenter', (e, d) => { state.hoverYear = d.year; drawCrash(); showTip(e, `<b>${d.year}${d.year === 2026 ? ' (through Dec 3)' : ''}</b><br>${fmt(d.v)} ${esc($('#cw-metric').selectedOptions[0].text.toLowerCase())}`); })
      .on('mouseleave', () => { state.hoverYear = null; drawCrash(); hideTip(); })
      .on('keydown', (e, d) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); e.target.dispatchEvent(new MouseEvent('click')); } })
      .on('click', (e, d) => { state.year = state.year === d.year ? null : d.year; drawCrash(); redraw(); $('#cw-read').innerHTML = state.year ? `Map filtered to <b>${d.year}</b>: <b>${fmt(d.v)}</b> ${esc($('#cw-metric').selectedOptions[0].text.toLowerCase())} in ${esc($('#cw-geo').selectedOptions[0].text)}${d.year === 2026 ? ' (through Dec 3, 2026)' : ''}.` : 'Showing all years.'; });
  };
  const redraw = fig(el, draw);
  ['#cw-geo', '#cw-metric'].forEach(s => $(s).addEventListener('change', redraw));
  $('#cw-all').onclick = () => { state.year = null; drawCrash(); redraw(); $('#cw-read').textContent = 'Showing all years.'; };
  exports.crashes = () => Object.entries(D.cby.by_year).flatMap(([g, rows]) => rows.map(r => Object.fromEntries([['geography', g], ...cols.map((c, i) => [c, r[i]])])));
  sparkline($('#spk-halsted'), D.cby.by_year.halsted_26th_pershing.map(r => r[cols.indexOf('bike')]), C.red);
}

/* ---------- divvy ---------- */
function divvyCharts() {
  const el = $('#dv'); let mode = 'stack';
  const data = D.divvy.monthly.map(d => ({...d, date: d3.timeParse('%Y-%m')(d.ym)}));
  const draw = (w, h) => {
    const m = {t: 10, r: 10, b: 24, l: 46};
    const x = d3.scaleTime(d3.extent(data, d => d.date), [m.l, w - m.r]), y = d3.scaleLinear([0, d3.max(data, d => d.trips) * 1.05], [h - m.b, m.t]).nice();
    const s = d3.select(el).selectAll('svg').data([0]).join('svg');
    s.selectAll('g.ax').data([0]).join('g').attr('class', 'axis ax').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).ticks(w < 420 ? 4 : 8).tickFormat(d3.timeFormat('%Y'))).call(g => g.select('.domain').remove());
    s.selectAll('g.ay').data([0]).join('g').attr('class', 'axis ay').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(4).tickFormat(d3.format('~s')).tickSize(-(w - m.l - m.r))).call(g => g.select('.domain').remove()).call(g => g.selectAll('line').attr('class', 'gl'));
    const aC = d3.area().x(d => x(d.date)).y0(y(0)).y1(d => y(mode === 'stack' ? d.classic : d.trips)).curve(d3.curveMonotoneX);
    const aE = d3.area().x(d => x(d.date)).y0(d => y(d.classic)).y1(d => y(d.trips)).curve(d3.curveMonotoneX);
    s.selectAll('path.c').data([data]).join('path').attr('class', 'c').attr('fill', C.cyan).attr('fill-opacity', .55).transition().duration(200).attr('d', aC);
    s.selectAll('path.e').data([data]).join('path').attr('class', 'e').attr('fill', C.green).attr('fill-opacity', .55).transition().duration(200).attr('d', aE).attr('opacity', mode === 'stack' ? 1 : 0);
    const hl = s.selectAll('line.hl').data([0]).join('line').attr('class', 'hl').attr('y1', m.t).attr('y2', h - m.b).attr('stroke', 'currentColor').attr('opacity', 0);
    s.selectAll('rect.ov').data([0]).join('rect').attr('class', 'ov').attr('x', m.l).attr('y', m.t).attr('width', w - m.l - m.r).attr('height', h - m.t - m.b).attr('fill', 'transparent')
      .on('mousemove', e => { const d = data[d3.bisector(d => d.date).center(data, x.invert(d3.pointer(e)[0]))]; hl.attr('x1', x(d.date)).attr('x2', x(d.date)).attr('opacity', .4); $('#dv-read').innerHTML = `<b>${d3.timeFormat('%b %Y')(d.date)}</b>: ${fmt(d.trips)} trips · classic ${fmt(d.classic)} · e-bike ${fmt(d.electric)}`; })
      .on('mouseleave', () => hl.attr('opacity', 0));
  };
  const redraw = fig(el, draw); seg('dv-mode', v => { mode = v; redraw(); });
  exports.divvy = () => D.divvy.monthly;
  sparkline($('#spk-divvy'), D.divvy.yearly.filter(d => !d.partial).map(d => d.trips), C.green);
  // seasonality
  const sel = $('#ssn'), bm = D.divvy.season.by_month, MN = 'JFMAMJJASOND';
  fig(sel, (w, h) => {
    const m = {t: 16, r: 6, b: 22, l: 30}, x = d3.scaleBand(bm.map(d => d.m), [m.l, w - m.r]).padding(.15), y = d3.scaleLinear([0, d3.max(bm, d => d.share_pooled) * 1.15], [h - m.b, m.t]);
    const s = d3.select(sel).selectAll('svg').data([0]).join('svg');
    s.selectAll('g.ax').data([0]).join('g').attr('class', 'axis ax').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).tickFormat(d => MN[d - 1])).call(g => g.select('.domain').remove());
    s.selectAll('rect.b').data(bm).join('rect').attr('class', 'b').attr('x', d => x(d.m)).attr('width', x.bandwidth()).attr('y', d => y(d.share_pooled)).attr('height', d => y(0) - y(d.share_pooled)).attr('rx', 2).attr('fill', d => d.m >= 6 && d.m <= 9 ? C.gold : C.cyan)
      .on('mousemove', (e, d) => { showTip(e, `<b>${d3.timeFormat('%B')(new Date(2020, d.m - 1))}</b><br>${d.share_pooled}% of the year's trips · ${fmt(Math.round(d.per_day))} a day`); }).on('mouseleave', hideTip);
    s.selectAll('text.v').data(bm).join('text').attr('class', 'v').attr('x', d => x(d.m) + x.bandwidth() / 2).attr('y', d => y(d.share_pooled) - 4).attr('text-anchor', 'middle').attr('font-size', 11).attr('font-family', 'Roboto Mono').attr('fill', 'currentColor').text(d => w < 420 ? '' : Math.round(d.share_pooled));
  });
  const ss = D.divvy.season; $('#ssn-read').innerHTML = `Gold: June–September, <b>${Math.round(ss.jun_sep_share)}%</b> of trips. The other eight months: <b>${Math.round(100 - ss.jun_sep_share)}%</b>. Winter day ≈ <b>${Math.round(ss.winter_summer_ratio * 100)}%</b> of a summer day.`;
  exports.season = () => bm;
}

/* ---------- census ---------- */
function censusChart() {
  const order = [['Chinatown', 'Chinatown'], ['ArmourSquare', 'Armour Square'], ['Ward11', '11th Ward'], ['Bridgeport', 'Bridgeport'], ['McKinleyPark', 'McKinley Park'], ['Chicago', 'Chicago']];
  const data = order.map(([k, l]) => ({k, l, ...D.census.geos[k].no_car_hh}));
  const el = $('#cz');
  fig(el, (w, h) => {
    const m = {t: 4, r: 54, b: 4, l: 110}, y = d3.scaleBand(data.map(d => d.l), [m.t, h - m.b]).padding(.28), x = d3.scaleLinear([0, 50], [m.l, w - m.r]);
    const s = d3.select(el).selectAll('svg').data([0]).join('svg');
    s.selectAll('text.l').data(data).join('text').attr('class', 'l').attr('x', m.l - 8).attr('y', d => y(d.l) + y.bandwidth() / 2 + 4).attr('text-anchor', 'end').attr('font-size', 14).attr('fill', 'currentColor').text(d => d.l);
    s.selectAll('rect').data(data).join('rect').attr('x', m.l).attr('y', d => y(d.l)).attr('height', y.bandwidth()).attr('width', d => x(d.pct) - m.l).attr('rx', 2).attr('fill', d => d.k === 'Chicago' ? '#8a94a1' : '#9a7bff');
    s.selectAll('line.moe').data(data).join('line').attr('class', 'moe').attr('x1', d => x(d.pct - d.moe)).attr('x2', d => x(d.pct + d.moe)).attr('y1', d => y(d.l) + y.bandwidth() / 2).attr('y2', d => y(d.l) + y.bandwidth() / 2).attr('stroke', 'currentColor').attr('stroke-width', 1.5);
    s.selectAll('text.v').data(data).join('text').attr('class', 'v').attr('x', d => x(d.pct + d.moe) + 6).attr('y', d => y(d.l) + y.bandwidth() / 2 + 4).attr('font-size', 13).attr('font-family', 'Roboto Mono').attr('fill', 'currentColor').text(d => d.pct + '%');
  });
  exports.census = () => data.map(d => ({area: d.l, no_car_households: d.n, pct: d.pct, moe_90: d.moe, vintage: 'ACS 2020-2024 5-year'}));
}

/* ---------- sox ---------- */
function soxChart() {
  const el = $('#sx'); let k = 'night'; const bins = D.sox.halfhour.bins_h;
  const draw = (w, h) => {
    const d = D.sox.halfhour[k], m = {t: 10, r: 10, b: 26, l: 34};
    const x = d3.scaleLinear(d3.extent(bins), [m.l, w - m.r]), y = d3.scaleLinear([0, d3.max([...d.arr, ...d.dep]) * 1.1], [h - m.b, m.t]);
    const s = d3.select(el).selectAll('svg').data([0]).join('svg');
    s.selectAll('g.ax').data([0]).join('g').attr('class', 'axis ax').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).ticks(6).tickFormat(v => v === 0 ? 'first pitch' : (v > 0 ? '+' : '') + v + 'h')).call(g => g.select('.domain').remove());
    s.selectAll('g.ay').data([0]).join('g').attr('class', 'axis ay').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(4).tickSize(-(w - m.l - m.r))).call(g => g.select('.domain').remove()).call(g => g.selectAll('line').attr('class', 'gl'));
    const ln = a => d3.line((v, i) => x(bins[i]), v => y(v)).curve(d3.curveMonotoneX)(a);
    const series = [['arr', C.gold, 'Arrivals, game day'], ['arr_c', '#8a94a1', 'Arrivals, ordinary day'], ['dep', C.orange, 'Departures, game day']];
    s.selectAll('path.s').data(series).join('path').attr('class', 's').attr('fill', 'none').attr('stroke', s => s[1]).attr('stroke-width', s => s[0] === 'arr_c' ? 1.6 : 2.4).attr('stroke-dasharray', s => s[0] === 'arr_c' ? '4 3' : null).transition().duration(200).attr('d', s => ln(d[s[0]]));
    s.selectAll('text.k').data(series).join('text').attr('class', 'k').attr('x', m.l + 8).attr('y', (s, i) => m.t + 12 + i * 15).attr('font-size', 12).attr('fill', s => s[1]).text(s => s[2]);
  };
  const redraw = fig(el, draw); seg('sx-mode', v => { k = v; redraw(); });
  exports.sox = () => D.sox.by_year.map(r => ({season: r.y, home_games: r.games, pregame_arrivals_per_game: r.pre, control_day: r.pre_c, ratio: r.ratio, extra_per_10k_fans: r.x10k, note: r.note || ''}));
}

/* ---------- network growth ---------- */
function growth() {
  const tl = D.ntl, snaps = D.growth.snapshots, types = ['protected', 'buffered', 'painted', 'shared', 'greenway']; let geo = 'area', idx = snaps.length - 1;
  const el = $('#ng');
  const draw = (w, h) => {
    const m = {t: 8, r: 6, b: 24, l: 36}, data = tl.map(r => ({s: r.snapshot, ...r[geo]}));
    const x = d3.scaleBand(data.map(d => d.s), [m.l, w - m.r]).padding(.2), st = d3.stack().keys(types)(data), y = d3.scaleLinear([0, d3.max(st.at(-1), d => d[1]) * 1.05], [h - m.b, m.t]).nice();
    const s = d3.select(el).selectAll('svg').data([0]).join('svg').style('color', '#e8ebef');
    s.selectAll('g.ax').data([0]).join('g').attr('class', 'axis ax').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).tickFormat(d => w < 520 ? d.slice(2, 4) + '/' + d.slice(5) : d3.timeFormat('%b %Y')(d3.timeParse('%Y-%m')(d)))).call(g => g.select('.domain').remove());
    s.selectAll('g.ay').data([0]).join('g').attr('class', 'axis ay').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(4)).call(g => g.select('.domain').remove());
    s.selectAll('g.ly').data(st).join('g').attr('class', 'ly').attr('fill', d => TYPE[d.key].c).selectAll('rect').data(d => d).join('rect').attr('x', d => x(d.data.s)).attr('width', x.bandwidth())
      .attr('opacity', d => d.data.s === snaps[idx] ? 1 : .45).transition().duration(200).attr('y', d => y(d[1])).attr('height', d => y(d[0]) - y(d[1]));
  };
  const redraw = fig(el, draw);
  // mini map
  const gs = d3.select('#gmap'), box = $('#gmap').getBoundingClientRect(), size = box.width || 500;
  gs.attr('viewBox', `0 0 ${size} ${size}`);
  const pr = d3.geoMercator().fitExtent([[10, 10], [size - 10, size - 10]], D.base.ward11), gp = d3.geoPath(pr);
  gs.append('g').selectAll('path').data(D.base.streets.features.filter(f => f.properties.class !== 'local')).join('path').attr('d', gp).attr('fill', 'none').attr('stroke', C.street2).attr('stroke-width', .8);
  gs.append('path').datum(D.base.ward11).attr('d', gp).attr('fill', 'none').attr('stroke', '#c9d1db').attr('stroke-dasharray', '4 3').attr('opacity', .6);
  const codeT = {P: 'protected', B: 'buffered', L: 'painted', S: 'shared', G: 'greenway'};
  const gl = gs.append('g').selectAll('path').data(D.growth.features).join('path').attr('d', gp).attr('fill', 'none').attr('stroke-linecap', 'round');
  const gpro = gs.append('g').selectAll('path').data(D.prop.features.filter(f => f.properties.id === 'halsted')).join('path').attr('d', gp).attr('fill', 'none').attr('stroke', C.orange).attr('stroke-width', 9).attr('opacity', .18);
  const upd = () => {
    gl.transition().duration(200).attr('stroke', d => TYPE[codeT[d.properties.h[idx]]]?.c || 'transparent').attr('stroke-width', d => TYPE[codeT[d.properties.h[idx]]]?.w || 0);
    $('#ng-snap').textContent = snaps[idx]; const r = tl[idx];
    $('#ng-read').innerHTML = `<b>${esc(r.snapshot)}</b> (data as of ${esc(r.as_of_date)}): study area <b>${r.area.protected.toFixed(1)}</b> protected mi of ${r.area_onstreet.toFixed(1)}; citywide <b>${r.citywide.protected.toFixed(1)}</b> of ${r.citywide_onstreet.toFixed(0)}.`;
    redraw();
  };
  $('#ng-slider').max = snaps.length - 1; $('#ng-slider').value = idx;
  $('#ng-slider').addEventListener('input', e => { idx = +e.target.value; upd(); });
  seg('ng-geo', v => { geo = v; redraw(); }); upd();
  exports.network = () => tl.map(r => ({snapshot: r.snapshot, as_of: r.as_of_date, source: r.source_id, ...Object.fromEntries(types.map(t => ['area_' + t, r.area[t]])), ...Object.fromEntries(types.map(t => ['city_' + t, r.citywide[t]]))}));
}

/* ---------- corridor evidence ---------- */
function evidence() {
  const rows = D.corr.filter(d => d.net_pct != null).sort((a, b) => a.net_pct - b.net_pct); let mode = 'dot';
  const el = $('#ev');
  const draw = (w, h) => {
    const s = d3.select(el).selectAll('svg').data([0]).join('svg'); s.selectAll('*').remove();
    const short = d => d.corridor.replace(/\s*\(.*\)/, '').replace(' Ave', '').replace(' St', '');
    if (mode === 'dot') {
      const m = {t: 8, r: 16, b: 26, l: w < 520 ? 108 : Math.min(260, w * .42)};
      const y = d3.scaleBand(rows.map(d => d.id), [m.t, h - m.b]).padding(.3), x = d3.scaleLinear([Math.min(-50, d3.min(rows, d => d.net_ci95[0])), Math.max(50, d3.max(rows, d => d.net_ci95[1]))], [m.l, w - m.r]);
      s.append('g').attr('class', 'axis').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).ticks(5).tickFormat(v => v + '%')).call(g => g.select('.domain').remove());
      s.append('line').attr('x1', x(0)).attr('x2', x(0)).attr('y1', m.t).attr('y2', h - m.b).attr('stroke', 'currentColor').attr('opacity', .5);
      const g = s.selectAll('g.r').data(rows).join('g').attr('class', 'r').attr('transform', d => `translate(0,${y(d.id) + y.bandwidth() / 2})`).style('cursor', 'default');
      g.append('text').attr('x', m.l - 8).attr('y', 4).attr('text-anchor', 'end').attr('font-size', w < 520 ? 11 : 13).attr('fill', 'currentColor').text(d => (w < 520 ? short(d).slice(0, 16) : d.corridor.replace(/\s*\(.*\)/, '').slice(0, 30)) + ` '${String(d.install_year).slice(2)}`);
      g.append('line').attr('x1', d => x(d.net_ci95[0])).attr('x2', d => x(d.net_ci95[1])).attr('stroke', d => d.net_ci95[1] < 0 ? C.green : d.net_ci95[0] > 0 ? C.red : '#8a94a1').attr('stroke-width', 3).attr('stroke-linecap', 'round').attr('opacity', .6);
      g.append('circle').attr('cx', d => x(d.net_pct)).attr('r', 6).attr('fill', d => d.net_ci95[1] < 0 ? C.green : d.net_ci95[0] > 0 ? C.red : '#8a94a1').attr('stroke', 'var(--bg)').attr('stroke-width', 2);
      g.on('mouseenter', (e, d) => { $('#ev-read').innerHTML = `<b>${esc(d.corridor)}</b> (${d.install_year}): crashes ${d.crashes_before_avg}/yr → ${d.crashes_after_avg}/yr (${pct(d.pct)}) vs city ${pct(d.city_pct)}; net <b>${pct(d.net_pct)}</b> [${d.net_ci95[0]}%, ${d.net_ci95[1]}%]. Flags: ${esc((d.n_flag || []).join(', ') || 'none')}.`; });
    } else {
      const m = {t: 12, r: 16, b: 40, l: 46}, x = d3.scaleLinear([0, d3.max(rows, d => d.crashes_before_per_km) * 1.1], [m.l, w - m.r]), y = d3.scaleLinear([Math.min(-50, d3.min(rows, d => d.net_pct) - 5), Math.max(40, d3.max(rows, d => d.net_pct) + 5)], [h - m.b, m.t]);
      s.append('g').attr('class', 'axis').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).ticks(5)).call(g => g.select('.domain').remove());
      s.append('g').attr('class', 'axis').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(v => v + '%')).call(g => g.select('.domain').remove());
      s.append('text').attr('x', w - m.r).attr('y', h - 6).attr('text-anchor', 'end').attr('font-size', 12).attr('fill', 'currentColor').text('crashes per km per year before the lane');
      s.append('line').attr('x1', m.l).attr('x2', w - m.r).attr('y1', y(0)).attr('y2', y(0)).attr('stroke', 'currentColor').attr('opacity', .4);
      s.selectAll('circle').data(rows).join('circle').attr('cx', d => x(d.crashes_before_per_km)).attr('cy', d => y(d.net_pct)).attr('r', 7).attr('fill', d => d.net_pct < 0 ? C.green : C.red).attr('fill-opacity', .8)
        .on('mousemove', (e, d) => showTip(e, `<b>${esc(d.corridor)}</b><br>${d.crashes_before_per_km} crashes/km/yr before · net ${pct(d.net_pct)}`)).on('mouseleave', hideTip);
    }
  };
  const redraw = fig(el, draw); seg('ev-mode', v => { mode = v; redraw(); });
  exports.corridors = () => D.corr.map(d => ({corridor: d.corridor, install_year: d.install_year, before: d.before_window, after: d.after_window, crashes_before_avg: d.crashes_before_avg, crashes_after_avg: d.crashes_after_avg, pct: d.pct, city_pct: d.city_pct, net_pct: d.net_pct, ci_lo: d.net_ci95?.[0], ci_hi: d.net_ci95?.[1], flags: (d.n_flag || []).join(' ')}));
  const ext = (D.ext?.items || []).slice(0, 4);
  $('#ext').innerHTML = ext.map(i => `<div class="widget"><h3>${esc(i.source)}</h3><ul class="tight small">${(i.figures || []).slice(0, 3).map(f => `<li>${esc(typeof f === 'string' ? f : f.text || f.figure || JSON.stringify(f))}</li>`).join('')}</ul><p class="tiny mute">${esc(/^do not|^don't/i.test(i.caveat || '') ? '' : (i.caveat || ''))} ${lbl(i.label)} ${link(i.url)}</p></div>`).join('');
  const cm = D.cmeta || {method: '', caveats: []}; $('#ev-method').innerHTML = `<p>${esc(cm.method).replace(/\n/g, '<br>')}</p><p><b>Caveats</b></p><ul class="tight">${cm.caveats.map(c => `<li>${esc(c)}</li>`).join('')}</ul><p>FHWA listed bike lanes and road diets as Proven Safety Countermeasures from 2021; by July 2026 it had removed them from the list.<sup class="c" data-c="ext_fhwa_psc_removed_list_now"></sup></p>`;
}


/* ---------- economics ---------- */
function econ() {
  const E = D.econ; if (!E) return;
  const rows = E.cdot_study.corridors.filter(r => r.metric === 'sales_tax');
  const el = $('#ec');
  fig(el, (w, h) => {
    const m = {t: 8, r: 20, b: 24, l: w < 480 ? 92 : 150}, y = d3.scaleBand(rows.map(r => r.name), [m.t, h - m.b]).padding(.35), x = d3.scaleLinear([Math.min(-40, d3.min(rows, r => Math.min(r.s, r.c)) - 5), d3.max(rows, r => Math.max(r.s, r.c)) + 10], [m.l, w - m.r]);
    const s = d3.select(el).selectAll('svg').data([0]).join('svg'); s.selectAll('*').remove();
    s.append('g').attr('class', 'axis').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).ticks(5).tickFormat(v => v + '%')).call(g => g.select('.domain').remove());
    s.append('line').attr('x1', x(0)).attr('x2', x(0)).attr('y1', m.t).attr('y2', h - m.b).attr('stroke', 'currentColor').attr('opacity', .4);
    const g = s.selectAll('g.r').data(rows).join('g').attr('class', 'r').attr('transform', r => `translate(0,${y(r.name) + y.bandwidth() / 2})`);
    g.append('text').attr('x', m.l - 8).attr('y', 4).attr('text-anchor', 'end').attr('font-size', 12).attr('fill', 'currentColor').text(r => r.name.split(' (')[0]);
    g.append('line').attr('x1', r => x(r.c)).attr('x2', r => x(r.s)).attr('stroke', r => r.vs_control === 'better' ? C.green : r.vs_control === 'worse' ? C.red : '#8a94a1').attr('stroke-width', 3);
    g.append('circle').attr('cx', r => x(r.c)).attr('r', 5).attr('fill', '#8a94a1');
    g.append('circle').attr('cx', r => x(r.s)).attr('r', 6).attr('fill', r => r.vs_control === 'better' ? C.green : r.vs_control === 'worse' ? C.red : '#8a94a1');
    g.on('mouseenter', (e, r) => $('#ec-read').innerHTML = `<b>${esc(r.name)}</b> (${esc(r.facility)}; ${esc(r.parking)}): sales tax ${pct(r.s)} vs ${pct(r.c)} on ${esc(r.control)}. CDOT PDF p. ${esc(r.pdf_page)}.`);
  });
  $('#ec-read').innerHTML = 'Grey dot: control street. Coloured dot: bike-lane street (green = beat control, red = trailed).';
  exports.econ = () => E.cdot_study.corridors.map(r => ({corridor: r.name, facility: r.facility, parking: r.parking, metric: r.metric, study_pct: r.s, control_pct: r.c, control: r.control, vs_control: r.vs_control, pdf_page: r.pdf_page}));
  $('#econ-ext').innerHTML = `<ul class="tight">${E.external.map(x => `<li><b>${esc(x.study)}</b> (${esc(x.place)}): ${esc(x.finding)} <span class="mute">${esc(x.caveat || '')}</span>${lbl(x.label)} ${link(x.url)}</li>`).join('')}</ul><p><b>How many customers drive, owners' guess vs. counted</b></p><ul class="tight">${E.merchant_perception.map(x => `<li>${esc(x.study)}: guessed ${esc(x.merchants_est_drive_pct)}%, actual ${esc(x.actual_drive_pct)}%${lbl(x.label)} ${link(x.url)}</li>`).join('')}</ul>`;
}

/* ---------- before / after ---------- */
async function beforeAfter() {
  const box = $('#ba'), rng = $('#ba-range'); const S = {};
  const setX = v => box.style.setProperty('--x', v + '%');
  rng.addEventListener('input', () => setX(rng.value));
  const drag = e => { const r = box.getBoundingClientRect(); const v = Math.max(0, Math.min(100, (e.clientX - r.left) / r.width * 100)); rng.value = v; setX(v); };
  box.addEventListener('pointerdown', e => { box.setPointerCapture(e.pointerId); drag(e); box.onpointermove = drag; });
  box.addEventListener('pointerup', () => box.onpointermove = null); box.addEventListener('pointercancel', () => box.onpointermove = null);
  const load = async id => {
    for (const w of ['before', 'after']) { const k = id + '_' + w; if (!S[k]) { try { const r = await fetch(`sections/${k}.svg`); S[k] = r.ok ? await r.text() : ''; } catch { S[k] = ''; } } }
    const clean = t => t.replace(/<\?xml[^>]*>/, '').replace(/<script[\s\S]*?<\/script>/gi, '').replace(/\son\w+="[^"]*"/gi, '');
    $('#ba-b').innerHTML = clean(S[id + '_before']) || '<p style="padding:2rem;color:#9aa4b1">Drawing pending.</p>'; $('#ba-a').innerHTML = clean(S[id + '_after']);
    const meta = (D.sections || []).find(s => s.id === id || s.id?.startsWith(id));
    if (meta) { $('#ba-title').textContent = meta.title; $('#ba-cap').textContent = meta.caption + ' Illustrative, not to scale.'; }
  };
  seg('ba-pick', load); load('halsted');
}

/* ---------- parking ---------- */
function parking() {
  const P = D.parking; if (!P) return;
  const sc = P.net_scenarios, t = P.totals;
  const NL = {halsted_vs_emerald_45: 'Net: Halsted + Emerald 45°', halsted_vs_emerald_60: 'Net: Halsted + Emerald 60°', full_plan_45: 'Net: whole plan, 45°', full_plan_60: 'Net: whole plan, 60°', th35_only: 'Net: 35th alone'};
  const bars = [{l: 'Halsted, one side removed', lo: -t.halsted_one_side[1], hi: -t.halsted_one_side[0]}, {l: '35th, one side removed', lo: -t.th35_one_side[1], hi: -t.th35_one_side[0]}, {l: 'Emerald, 45° angle added', lo: t.emerald_gain_45deg[0], hi: t.emerald_gain_45deg[1]}, {l: 'Emerald, 60° angle added', lo: t.emerald_gain_60deg[0], hi: t.emerald_gain_60deg[1]}, ...sc.map(s => ({l: NL[s.id] || s.label, lo: s.net[0], hi: s.net[1], net: 1}))];
  const el = $('#pk');
  fig(el, (w, h) => {
    const m = {t: 6, r: 12, b: 22, l: w < 480 ? 150 : 200}, y = d3.scaleBand(bars.map(d => d.l), [m.t, h - m.b]).padding(.3), x = d3.scaleLinear([d3.min(bars, d => d.lo) * 1.1, d3.max(bars, d => d.hi) * 1.1], [m.l, w - m.r]);
    const s = d3.select(el).selectAll('svg').data([0]).join('svg'); s.selectAll('*').remove();
    s.append('g').attr('class', 'axis').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).ticks(5)).call(g => g.select('.domain').remove());
    s.append('line').attr('x1', x(0)).attr('x2', x(0)).attr('y1', m.t).attr('y2', h - m.b).attr('stroke', 'currentColor').attr('opacity', .5);
    s.selectAll('text.l').data(bars).join('text').attr('x', m.l - 8).attr('y', d => y(d.l) + y.bandwidth() / 2 + 4).attr('text-anchor', 'end').attr('font-size', w < 480 ? 10.5 : 12).attr('font-weight', d => d.net ? 700 : 400).attr('fill', 'currentColor').text(d => d.l);
    s.selectAll('rect').data(bars).join('rect').attr('x', d => x(d.lo)).attr('width', d => Math.max(2, x(d.hi) - x(d.lo))).attr('y', d => y(d.l)).attr('height', y.bandwidth()).attr('rx', 2).attr('fill', d => d.hi <= 0 ? C.red : d.lo >= 0 ? C.green : C.gold).attr('opacity', d => d.net ? 1 : .7)
      .on('mousemove', (e, d) => showTip(e, `<b>${esc(d.l)}</b><br>${d.lo} to ${d.hi} spaces`)).on('mouseleave', hideTip);
  });
  let side = 'W'; const eb = $('#pkb');
  const draw = (w, h) => {
    const rows = P.blocks.filter(b => b.street === 'Halsted' && b.side === side), m = {t: 4, r: 40, b: 4, l: 90};
    const y = d3.scaleBand(rows.map((d, i) => i), [m.t, h - m.b]).padding(.15), x = d3.scaleLinear([0, d3.max(P.blocks.filter(b => b.street === 'Halsted'), d => d.est_spaces_high)], [m.l, w - m.r]);
    const s = d3.select(eb).selectAll('svg').data([0]).join('svg'); s.selectAll('*').remove();
    const g = s.selectAll('g').data(rows).join('g').attr('transform', (d, i) => `translate(0,${y(i)})`);
    g.append('text').attr('x', m.l - 6).attr('y', y.bandwidth() / 2 + 4).attr('text-anchor', 'end').attr('font-size', 11).attr('font-family', 'Roboto Mono').attr('fill', 'currentColor').text(d => `${d.from}–${d.to}`);
    g.append('rect').attr('x', m.l).attr('height', y.bandwidth()).attr('width', d => x(d.est_spaces_high) - m.l).attr('fill', C.gold).attr('opacity', .3);
    g.append('rect').attr('x', m.l).attr('height', y.bandwidth()).attr('width', d => x(d.est_spaces_low) - m.l).attr('fill', C.gold);
    g.append('text').attr('x', d => x(d.est_spaces_high) + 4).attr('y', y.bandwidth() / 2 + 4).attr('font-size', 11).attr('font-family', 'Roboto Mono').attr('fill', 'currentColor').text(d => `${d.est_spaces_low}–${d.est_spaces_high}`);
    g.on('mouseenter', (e, d) => { L.parking.selectAll('line').attr('stroke-width', b => b === d ? 9 : 3).attr('opacity', b => b === d ? 1 : .35); $('#pk-read').innerHTML = `<b>Halsted ${esc(d.from)}–${esc(d.to)}, ${d.side === 'W' ? 'west' : 'east'} side</b>: ${d.length_ft} ft of curb, about ${d.est_spaces_low}–${d.est_spaces_high} spaces${d.bus_stops ? `, ${d.bus_stops} CTA stop` : ''}. Highlighted on the map above.`;  })
      .on('mouseleave', () => L.parking.selectAll('line').attr('stroke-width', 3).attr('opacity', 1));
  };
  const redraw = fig(eb, draw); seg('pk-side', v => { side = v; redraw(); });
  $('#pk-method').innerHTML = `<p>${esc(P.method)}</p><ul class="tight">${P.assumptions.map(a => `<li>${esc(a)}</li>`).join('')}</ul><p class="mute">${P.sources.map(s => /^https?:\/\//.test(s.url) ? `<a href="${esc(s.url)}">${esc(s.name)}</a>` : esc(s.name)).join(' · ')}</p>`;
  exports.parking = () => P.blocks.map(({a, b, ...r}) => r);
}

/* ---------- memorial ---------- */
function memorial() {
  const v = D.victims.victims.filter(d => d.in_ward11).sort((a, b) => b.date.localeCompare(a.date));
  const named = v.filter(d => d.name), other = v.filter(d => !d.name);
  $('#memorial').innerHTML = named.map(d => `<div><div class="nm">${esc(d.name)}${d.age ? ', ' + esc(d.age) : ''}</div><div class="dt">${esc(d.date)} · ${esc(/Role uncertain/.test(d.circumstance) ? 'in a vehicle' : d.mode)} · ${esc(d.community_area || '')}</div><div class="cx">${esc(d.circumstance)}</div>${d.name_source_url ? `<div class="tiny" style="margin-top:6px">${link(d.name_source_url)}</div>` : ''}</div>`).join('');
  $('#memorial').insertAdjacentHTML('afterend', `<h3 style="margin-top:2rem">${other.length} more deaths in the ward, names not found in the coverage we searched</h3><div class="scroll"><table class="stack"><thead><tr><th>Date</th><th>Travelling as</th><th>Location</th><th>What the record says</th></tr></thead><tbody>${other.map(d => `<tr><td class="mono">${esc(d.date)}</td><td>${esc(/Role uncertain/.test(d.circumstance) ? 'in a vehicle' : d.mode)}</td><td>${esc(d.location)}</td><td class="small">${esc(d.circumstance)}</td></tr>`).join('')}</tbody></table></div>`);
  $('#mem-method').innerHTML = '<ul class="tight"><li>Deaths from 2019 on: CDOT Vision Zero fatality list (gzaz-isa6), checked against CPD crash records.</li><li>2018 deaths: CPD crash records only (the list starts Jan 3, 2019).</li><li>Names come only from mainstream news; the city list has none.</li><li>Ages shown only when sources agree.</li></ul>';
  exports.victims = () => v.map(d => ({date: d.date, mode: d.mode, location: d.location, community_area: d.community_area, name: d.name || '', source: d.name_source_url || '', circumstance: d.circumstance}));
}

/* ---------- concerns, asks, timeline, process ---------- */
function concerns() {
  const cs = D.concerns?.items || D.concerns?.concerns || [];
  if (!cs.length) { $('#cards').innerHTML = '<p class="mute">Concern cards are being assembled.</p>'; return; }
  $('#cards').innerHTML = cs.map(c => `<article class="card"><div class="q">"${esc(c.concern_fair)}"</div><h3>${esc(c.answer_headline)}${lbl(c.verdict_label)}</h3><p class="small">${esc(c.answer)}<sup class="c" data-c="${esc((c.claim_ids || []).join(' '))}"></sup></p><details><summary>What it gets right · the fix</summary><div class="small"><p>${esc(c.where_valid)}</p><p><b>Fix:</b> ${esc(c.mitigation)}</p></div></details></article>`).join('');
}
function asks() {
  const a = D.asks?.items || D.asks?.asks || [];
  $('#asklist').innerHTML = a.map(x => `<li><b>${esc(x.ask)}</b><div class="small">${esc(x.why)}<sup class="c" data-c="${esc((x.claim_ids || []).join(' '))}"></sup></div><div class="who">${esc([].concat(x.who || []).join(' · '))}</div></li>`).join('');
  exports.asks = () => a.map((x, i) => `${i + 1}. ${x.ask} (${[].concat(x.who || []).join(', ')}). ${x.why}`).join('\n');
  const p = D.process; if (!p) return;
  const q = (p.quotes || []).slice(0, 4);
  if (q.length) $('#quotes').innerHTML = `<h3 style="margin-top:2rem">Ald. Lee says the plans as written won't be the final design</h3>` + q.map(x => `<blockquote style="margin:0 0 1rem;padding-left:16px;border-left:3px solid var(--orange)"><p style="margin:0">“${esc(x.quote)}”</p><p class="small mute" style="margin:0">${esc(x.who)}, ${esc(x.role || '')} · ${esc(x.date || '')} ${link(x.url)}</p></blockquote>`).join('');
  const orgs = (p.orgs || []).slice(0, 6); if (orgs.length) $('#quotes').insertAdjacentHTML('beforeend', `<h3 style="margin-top:2rem">Where local groups stand</h3><ul class="tight small">${orgs.map(o => `<li><b>${esc(o.name)}</b>: ${esc(o.position)}${lbl(o.label)} ${link(o.url)}</li>`).join('')}</ul>`);
  const wo = p.ward_office; if (wo) $('#ward-contact').innerHTML = [wo.office, wo.phone, wo.email, wo.url].filter(Boolean).map(v => /^https?:/.test(v) ? link(v) : esc(v)).join('<br>');
  $('#survey-deadline').textContent = p.survey?.deadline ? 'Deadline: ' + p.survey.deadline : 'CDOT has not published a survey deadline. Available in English, Spanish and Traditional Chinese.';
}
function timeline() {
  const t = (D.timeline || []).filter(e => e.scope === 'bridgeport' || /Daley|Bike 20|Vision Zero|Kinzie|Divvy|protected/i.test(e.title));
  $('#tl').innerHTML = t.map(e => `<div class="ev ${e.scope === 'bridgeport' ? 'bp' : ''}"><div class="d">${esc(e.date)}</div><h3>${esc(e.title)}${lbl(e.label)}</h3><p class="mute">${esc(e.detail)} ${link(e.url)}</p></div>`).join('');
}

/* ---------- find my block ---------- */
function fmb() {
  const ints = D.base.intersections; $('#fmb-list').innerHTML = ints.map(i => `<option value="${esc(i.name)}">`).join('');
  const hav = (a, b, c, d) => { const R = 6371000, r = Math.PI / 180, x = (d - b) * r * Math.cos((a + c) / 2 * r), y = (c - a) * r; return Math.hypot(x, y) * R; };
  const go = () => {
    const q = $('#fmb-in').value.trim().toLowerCase().replace(/\band\b|\/|@|,/g, ' ').replace(/\s+/g, ' ').trim(); if (!q) return;
    const it = ints.find(i => i.name.toLowerCase() === q) || ints.find(i => i.name.toLowerCase().includes(q)) || ints.find(i => q.split(/[ &]+/).filter(Boolean).every(w => i.name.toLowerCase().includes(w)));
    if (!it) { $('#fmb-out').innerHTML = '<p class="mute">No match. Try a cross street like "Halsted & 31st".</p>'; return; }
    const near = D.pts.filter(p => p.year >= 2021 && hav(it.lat, it.lon, p.lat, p.lon) <= 250);
    const st = D.divvy.stations.map(s => ({...s, d: hav(it.lat, it.lon, s.lat, s.lon)})).sort((a, b) => a.d - b.d)[0];
    let pd = Infinity, pn = ''; D.prop.features.forEach(f => f.geometry.coordinates.forEach(c => { const d = hav(it.lat, it.lon, c[1], c[0]); if (d < pd) { pd = d; pn = f.properties.name.split(':')[0]; } }));
    $('#fmb-out').innerHTML = `<div><div class="n">${near.filter(p => p.mode === 'bike').length}</div><div class="l">bike crashes within 250 m, 2021–26</div></div><div><div class="n">${near.filter(p => p.mode === 'ped').length}</div><div class="l">pedestrian crashes</div></div><div><div class="n">${near.filter(p => p.sev === 'K' || p.sev === 'A').length}</div><div class="l">crashes that killed or seriously injured</div></div><div><div class="n">${Math.round(pd)} m</div><div class="l">to ${esc(pn)} (proposed)</div></div><div><div class="n">${fmt(st.t12)}</div><div class="l">trips Nov 2025–Oct 2026 at nearest Divvy, ${esc(st.n)} (${Math.round(st.d)} m)</div></div>`;
    L.pick.selectAll('*').remove(); const p = proj([it.lon, it.lat]), pe = proj([it.lon + 250 / (111320 * Math.cos(it.lat * Math.PI / 180)), it.lat]);
    L.pick.append('circle').attr('cx', p[0]).attr('cy', p[1]).attr('r', Math.abs(pe[0] - p[0])).attr('fill', 'none').attr('stroke', C.orange).attr('stroke-width', 2);
    state.layers = new Set(['prop', 'net', 'crash', 'vict']); state.mode = null; state.year = null; state.minYear = 2021; drawCrash(); applyLayers(); focus([it.lon, it.lat, 450]);
    $('#mapnote').textContent = `${it.name}: ring shows 250 m; crashes 2021–2026.`;
    $('#fmb-h').textContent = `${it.name}: ${near.filter(p => p.mode === 'bike').length} bike crashes within 250 m since 2021`;
    const mw = document.querySelector('.mapwrap'); mw.scrollIntoView({behavior: 'smooth', block: 'center'}); setTimeout(() => { state.pin = scrollY; }, 900); state.pin = scrollY;
  };
  $('#fmb-go').onclick = go; $('#fmb-in').addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
}

/* ---------- claims table ---------- */
function claimsTable() {
  const all = D.claims || [];
  const draw = () => { const q = $('#cl-q').value.toLowerCase(), l = $('#cl-l').value; const r = all.filter(c => (!l || c.label === l) && (!q || (c.claim + ' ' + c.source).toLowerCase().includes(q))); $('#cl-n').textContent = `${r.length} of ${all.length} claims`; $('#cl-body').innerHTML = r.map(c => `<tr><td>${esc(c.claim)}</td><td>${lbl(c.label)}</td><td>${esc(c.window || '')}</td><td class="small">${esc(c.source || '')} ${link(c.url)}</td></tr>`).join(''); };
  $('#cl-q').addEventListener('input', draw); $('#cl-l').addEventListener('change', draw); draw();
  exports.claims = () => all.map(c => ({id: c.id, claim: c.claim, label: c.label, window: c.window, geography: c.geography, source: c.source, url: c.url, accessed: c.accessed}));
}

/* ---------- scroll ---------- */
function scrolly() {
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { $$('.step').forEach(s => s.classList.toggle('on', s === e.target)); setStep(e.target.dataset.s); } }), {rootMargin: matchMedia('(max-width:960px)').matches ? '-62% 0px -28% 0px' : '-45% 0px -45% 0px'});
  $$('.step').forEach(s => io.observe(s));
  const secs = $$('#toc a').map(a => $(a.getAttribute('href'))).filter(Boolean);
  const onScroll = () => {
    const h = document.documentElement; $('#bar').style.width = (h.scrollTop / (h.scrollHeight - h.clientHeight) * 100) + '%';
    let cur = secs[0]; for (const s of secs) if (s.getBoundingClientRect().top < 140) cur = s;
    $$('#toc a').forEach(a => { const on = a.getAttribute('href') === '#' + cur.id; if (on && !a.classList.contains('on')) { const sc = $('#toc'); sc.scrollTo({left: a.offsetLeft - sc.clientWidth / 2 + a.clientWidth / 2}); } a.classList.toggle('on', on); });
  };
  addEventListener('scroll', onScroll, {passive: true}); onScroll();
}

(async () => {
  await load();
  const run = (n, f) => { try { f(); } catch (e) { console.error(n, e); } };
  run('hero', heroMap); run('map', mapInit); run('crash', crashWidget); run('divvy', divvyCharts); run('census', censusChart); run('sox', soxChart); run('growth', growth);
  run('evidence', evidence); run('parking', parking); run('econ', econ); run('memorial', memorial); run('concerns', concerns); run('asks', asks); run('timeline', timeline); run('fmb', fmb); run('claims', claimsTable);
  await beforeAfter().catch(e => console.error('ba', e));
  run('cites', cites); run('scrolly', scrolly); run('step', () => setStep('gap'));
  addEventListener('resize', () => { /* map keeps its projection; zoom handles fit */ });
})();
})();
