/* ---- Pixel: the page as an old game. The scene runs at twelve pictures a second and only while it can be seen.
   All files of this theme share one scope of their own; what is returned here is what the page knows of it. ---- */
let U = 2, cv = null, chase = null, pad = null, timer = 0, flat = false, lastP = -1, lastSpin = 0, wasAt = 0, coverOf = '', cover = null, road = 0;
function size() {
  if (!cv) return;
  U = unitNow(); page.style.setProperty('--u', U + 'px'); page.style.setProperty('--f', letterNow() + 'px');
  const w = innerWidth, h = innerHeight, is = c => app.classList.contains(c), full = is('out'), out = !live && (is('pair') || is('off') || is('slow')), awake = is('pair') || $('lost').dataset.why === 'asks', pl = shows('play') && !out, idle = pl && !P, top = $(full || is('typing') ? 'bar' : 'tabs').getBoundingClientRect().bottom;
  chase.w = Math.ceil(w / U); chase.top = Math.floor(top / U); chase.h = Math.ceil(h / U);
  const r = e => e.getBoundingClientRect();
  const mark = $('lostc').querySelector('use'); if (mark && mark.getAttribute('href') === '#ckm') mark.setAttribute('href', '#ckx');      // the large one that is bitten
  const wide = lying(), m = r($('pl')), side = broad() && !out; let y = pl && P ? wide ? (P.dur ? r($('seek')).top + 8 : r($('chips')).top - 6) : r($('meta')).top - 9 : 0;      // sideways the street runs just above the bar, and the title stands on the hoarding
  chase.stage = side ? Math.floor(r($('v-pad')).left / U) : wide && !full && S.view !== 'more' ? Math.floor(r($('deck')).left / U) : 0; chase.board = null;
  if (full && wide) y = h + 8; else if (out) y = r($('lost').querySelector('h1')).top - 13; else if (idle) y = r($('none').querySelector('h1')).top - 13; else if (shows('pad') && !pl && S.view !== 'more') y = wide ? h + (is('typing') ? 60 : 4) : r($(is('typing') ? 'type' : 'deck')).top; else if (S.view === 'more') y = h + 60;
  road = Math.round(y / U) - 15; const sky = road - chase.top, bare = out ? sky < 44 || full && wide : pl && !wide && sky < 26; app.classList.toggle('px-bare', out && bare); if (bare) road = Math.ceil(h / U) + 15;      // long advice, or too low a screen: only the sky, so that no milk stands behind the words
  const hint = $('hint'); hint.classList.remove('px-short'); hint.classList.toggle('px-short', shows('pad') && !pl && !out && r(hint).bottom > (road - 34) * U);      // no words across the roofs
  chase.road = road; const room = road - chase.top, tight = pl && !!P && (wide ? h < 340 : room < 62); chase.low = room < 56; chase.moon = full && wide ? Math.round(chase.w * .25) : 0;
  if (flat !== tight) { flat = tight; coverOf = ''; take(); } chase.free = S.view === 'pad' && !pl && !out; chase.sky = (S.view === 'more' || wide && is('typing')) && !out || bare; chase.window = out && awake; if (pl && P && (wide || flat)) {
    const X = Math.ceil((m.left + 16) / U), q = r($('meta')), c = cover ? cover.width : 60;      // where there is little room the screen stands in the town, without the airship and without the title
    chase.board = flat ? { x: wide ? X : Math.round((chase.w - c) / 2) - 3, y: wide ? Math.round(q.bottom / U) + 5 : chase.top + 5, w: c + 6, h: (cover ? cover.height : 24) + 2 } : { x: X, y: Math.round(q.top / U), w: Math.floor((m.right - 26) / U) - X, h: Math.round(q.height / U), near: true }; page.style.setProperty('--bc', c);
  } chase.dark = chase.asleep = out && !awake;
  cv.style.width = chase.w * U + 'px'; cv.style.height = chase.h * U + 'px';
  const box = r($('hint')), bar = [$('bpw'), $('bset')].map(r), a = r($('st')); chase.calm = [{ left: 18, top: 0, right: 96, bottom: 44 }, { left: w - 104, top: 0, right: w - 14, bottom: 44 }, ...bar, ...full ? ['losts', 'lostw', 'lostx'].map(i => r($(i))) : [], { left: a.left, top: a.top, right: a.right + 70, bottom: a.bottom }, S.view === 'pad' && !roomy() ? box : r($('tabs')), S.view === 'more' && !out ? { left: 0, top: top - 34, right: w, bottom: h } : r($('tabs'))].map(b => [b.left / U - 3, b.top / U - 3, b.right / U + 3, b.bottom / U + 3]);
  if (pad) pad.size(); if (vols.length) vol(); ring();
  wake2();
}
/* what the film is doing, told to the scene */
const OWN = /^[ -~\xa0-\u017f\u0218-\u021b\u1e9e\u2013\u2014\u2018-\u201e\u2022\u2026\u2039\u203a\u20ac\u2212]*$/;      // the letters our own type has. Others come from the phone and are a good deal larger at the same size
function film() {
  $('ttl').classList.toggle('px-far', !OWN.test($('ttl').textContent));
  chase.idle = !P; chase.live = !!P && !P.dur; chase.playing = !!P && P.play;
  if (P) { const n = (P.title || '') + '|' + (P.app || ''); let h = 7; for (const c of n) h = h * 31 + c.codePointAt(0) | 0; chase.seed = Math.abs(h) % 9973 + 1; }
  if (covOf !== coverOf || (covOf && !cover)) take();
  size();
}
/* the cover, made of the pixels the screen on the airship has */
function take() {
  coverOf = covOf; const i = $('cov');
  if (!covOf || !i.naturalWidth || covOn !== covOf) { cover = covOf ? cover : null; chase.cover = cover; if (covOf) i.addEventListener('load', () => { coverOf = ''; film(); }, { once: true }); return; }
  const A = i.naturalWidth / i.naturalHeight, h = Math.min(flat ? 24 : 36, Math.round((flat ? 43 : 64) / A)), w = Math.round(h * A), c = cover = document.createElement('canvas'); c.width = w; c.height = h;
  let s = i, sw = i.naturalWidth, sh = i.naturalHeight; while (sw > w * 2.2) { const q = document.createElement('canvas'); q.width = Math.ceil(sw / 2); q.height = Math.ceil(sh / 2); const x = q.getContext('2d'); x.drawImage(s, 0, 0, q.width, q.height); s = q; sw = q.width; sh = q.height; }      // halving keeps small things that one big step would lose
  c.getContext('2d').drawImage(s, 0, 0, w, h); chase.cover = c;
}
function step() {
  timer = 0; if (!seen()) return;
  const p = chase.live ? .5 : filmAt(), idle = !shows('play') || !P || !live, t = now();
  if (idle) { chase.p = .5; chase.spin = 0; chase.done = 0; lastP = -1; }
  else {
    const jump = lastP < 0 ? 0 : p - lastP, own = P.play && P.dur ? (t - wasAt) / P.dur * P.rate : 0;
    if (Math.abs(jump - own) > .002 || scrub !== null) lastSpin = Math.abs(jump) > .0006 ? Math.sign(jump) : 0; else lastSpin = 0;
    chase.spin = lastSpin; const left = P.dur ? (1 - p) * P.dur : 1e9;
    if (p >= .9995 && !P.play || left < 60) { if (!chase.done) chase.done = 2; } else if (P.play && left < 1300) { if (!chase.done) chase.done = .02; } else if (left > 2600 || scrub !== null) chase.done = 0;
    chase.p = p; lastP = p;
  }
  wasAt = t; chase.playing = !!P && P.play && !idle || false;
  if (calmly()) { chase.spin = 0; chase.tick = 8; if (chase.done) chase.done = 2; }      // a picture that shows where the film is, and otherwise stands still
  if (!less || !strain.under) strain.timed(() => chase.draw()); if (!calmly()) chase.next(); again2();
}
const seen = () => cv && !document.hidden && S.view !== 'scr';
const again2 = () => { clearTimeout(timer); if (!seen()) return; if (calmly()) { timer = setTimeout(step, scrub !== null ? 83 : 1000); return; } timer = setTimeout(step, (shows('play') ? 83 : 170) * (less ? 2 : 1)); };
const wake2 = () => { clearTimeout(timer); timer = 0; if (seen()) step(); };
/* ---- volume ---- */
const vols = [];
function vol() {
  [$('vol')].forEach((e, i) => {
    let c = vols[i]; if (!c) { c = vols[i] = document.createElement('canvas'); c.className = 'px-vol'; e.appendChild(c); }
    const gap = clamp(Math.floor((e.clientWidth / U - 17) / 4), 8, 13), w = gap * 4 + 11; if (c.width !== w) { c.width = w; c.height = 11; } c.style.width = w * U + 'px'; c.style.height = 11 * U + 'px';
    const x = c.getContext('2d'), n = V.v === null ? 0 : Math.round(V.v / 5); x.clearRect(0, 0, w, 11);
    for (let k = 0; k < 5; k++) { const q = clamp(n - k * 4, 0, 4); x.globalAlpha = V.m ? .35 : 1; x.drawImage(cast('bite' + q, () => plain(bites(q))), k * gap, 0); }
  });
}
function on_() {
  const sky = $('sky'); cv = document.createElement('canvas'); cv.id = 'px-sky'; sky.appendChild(cv); chase = new Chase(cv); coverOf = ''; cover = null;
  pad = new Yard($('pad'), () => U, () => chase); size(); film(); vol(); sheet_();
}
function off() { $('ttl').classList.remove('px-far'); app.classList.remove('px-bare'); clearTimeout(timer); timer = 0; if (cv) cv.remove(); cv = chase = null; if (pad) pad.off(); pad = null; vols.splice(0).forEach(c => c.remove()); if (dial) dial.disconnect(); dial = null; const q = document.getElementById('px-ring'); if (q) q.remove(); for (const k of ['--u', '--f']) page.style.removeProperty(k); }
/* ---- the timer: one stone for each minute, every fifth a little larger ---- */
let dial = null, ring = () => {};
function sheet_() {
  const e = $('pwring'); if (!e || e.querySelector('#px-ring')) return; const c = document.createElement('canvas'); c.id = 'px-ring'; e.insertBefore(c, e.firstChild); if (dial) dial.disconnect();
  const show = ring = () => {
    if (!e.isConnected) return; const d = e.clientWidth, n = Math.floor(d / U), x = (c.width = c.height = n, c.getContext('2d')), v = +e.getAttribute('aria-valuenow'), m = v % 60, more = v >= 60, R = n * .4205, z = (a, b, s, f) => { x.fillStyle = f; x.fillRect(Math.round(a - s / 2), Math.round(b - s / 2), s, s); }; c.style.width = c.style.height = n * U + 'px';
    for (let Y = 0; Y < n; Y++) for (let X = 0; X < n; X++) { const q = Math.hypot(X + .5 - n / 2, Y + .5 - n / 2); if (Math.abs(q - R) < 4.6) { x.fillStyle = Math.abs(q - R) > 3.6 ? '#4a3390' : '#120a28'; x.fillRect(X, Y, 1, 1); } }
    for (let i = 0; i < 60; i++) { const a = i / 60 * Math.PI * 2, on = i < m || i === 0 && m; z(n / 2 + Math.sin(a) * R, n / 2 - Math.cos(a) * R, n < 78 ? 2 : 3, on ? i % 5 ? '#ffb44a' : '#fff4dc' : more ? i % 5 ? '#7d60d4' : '#b9a6f2' : i % 5 ? '#4a3390' : '#7d60d4'); }
  };
  dial = new MutationObserver(show); dial.observe(e, { attributes: true, attributeFilter: ['aria-valuenow'] }); show();
}
let slid = false; const time = () => { if (calmly() && (scrub !== null) !== slid) { slid = !slid; wake2(); } };      // with "Reduce Motion" the scene looks once a second, but a finger on the bar does not wait
return { marks, sheet: sheet_, on: on_, off, size, film, vol, time, fingers: l => pad && pad.fingers(l), tapped: q => pad && pad.tapped(q), held: (c, q) => pad && pad.held(c, q) };
