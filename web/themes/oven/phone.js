/* ---- Oven: what bakes while the film runs. A film is a tray of cookies: balls of dough at the beginning, done at the end ---- */
const STAGES = [0, 14, 26, 36, 45, 54, 64, 76, 88, 100], BOX = [.0298, .16026, .93942, .58077], ASPECT = 4 / 3;      // where the tray lies in the whole picture
let ov = null, door, pic, trays = [], done, card, photo, hob = null, fire = null, coverOf = '', timer = 0, ended = false;
const el = (c, p, t = 'div') => { const e = document.createElement(t); if (c[0] === '#') e.id = c.slice(1); else if (c) e.className = c; p.appendChild(e); return e; };
function on_() {
  ov = el('#ov', $('sky')); door = el('ov-door', ov); const box = el('ov-in', door); pic = el('ov-pic', box);
  const img = (n, c) => { const i = el(c, pic, 'img'); i.alt = ''; i.src = picture(n); return i; };
  img('oven', 'ov-base'); trays = STAGES.map(s => img('bake-' + String(s).padStart(3, '0'), 'ov-tray')); done = img('bake-done', 'ov-tray'); img('cold', 'ov-cold');
  [...trays, done].forEach(i => { i.style.cssText = `left:${BOX[0] * 100}%;top:${BOX[1] * 100}%;width:${BOX[2] * 100}%;height:${BOX[3] * 100}%;opacity:0`; });
  el('ov-heat', box); const st = el('ov-steam', box); [[17, 0], [40, -2.6], [63, -5], [82, -1.3]].forEach(([x, d]) => { const i = el('', st, 'i'); i.style.left = x + '%'; i.style.animationDelay = d + 's'; });
  el('ov-dim', box); el('ov-barshade', box); el('ov-glass', box); el('ov-frame', door); el('ov-bar', door);
  card = el('#ov-card', $('pl')); photo = el('', card, 'img'); photo.alt = ''; el('', card, 'span');
  fire = new Burner($('vol')); hob = new Hob($('pad')); coverOf = ''; film(); vol(); size(); sheet_();
}
function off() { clearInterval(timer); timer = 0; if (ov) ov.remove(); if (card) card.remove(); if (fire) fire.off(); if (hob) hob.off(); ov = card = fire = hob = null; trays = []; $('ttl').classList.remove('lng'); document.querySelectorAll('.ov-num').forEach(e => e.remove()); app.classList.remove('ov-bare'); }
/* the door takes the room between the tabs and the title */
function size() {
  if (!ov) return;
  const r = e => e.getBoundingClientRect(), full = app.classList.contains('out'), lost = !live && /\b(off|pair|slow)\b/.test(app.className), play = shows('play') && live, idle = !P || lost, top = (!full && r($('tabs')).bottom || r($('bar')).bottom) + 3, pl = r($('pl'));      // without a PC the oven is off
  const wide = innerWidth > innerHeight, side = (wide && !roomy() || roomy() && !wide) && play && P && r($('art'));      // sideways the door stands beside the title
  const pane = roomy() && play ? r($('v-play')) : { left: 0, right: innerWidth };      // on a tablet the player has only a part of the page
  let end = side ? side.bottom + 2 : lost ? r($('lost').querySelector('h1')).top - 14 : play && P ? r($('meta')).top - 12 : play ? r($('none').querySelector('h1')).top - 14 : 0; const h = end - top, show = (play || lost) && h > 76;
  door.style.display = show ? '' : 'none'; app.classList.toggle('ov-bare', lost && !show); card.classList.toggle('alone', !show); hob.show(shows('pad') && live);
  if (show) {
    const mid = wide && !side ? r($(lost ? 'lost' : 'none').querySelector('h1')) : 0, dw = side ? side.width + 10 : wide && !(roomy() && play) ? Math.min(h * 2.1, (full ? innerWidth * .46 : r($('deck')).left) - 12) : pane.right - pane.left - 12;
    door.style.left = (side ? side.left - 6 : wide && !(roomy() && play) ? mid.left + mid.width / 2 - dw / 2 : pane.left + 6) + 'px'; door.style.width = dw + 'px'; door.style.top = top + 'px'; door.style.height = h + 'px'; const w = dw - 18, ih = h - 18, pw = Math.max(w, ih * ASPECT), ph = pw / ASPECT;
    pic.style.width = pw + 'px'; pic.style.height = ph + 'px'; pic.style.top = -clamp((ph - ih) * .34, 0, ph - ih) + 'px';      // the lamp above, the glowing element below
    door.className = 'ov-door' + (lost && app.classList.contains('slow') ? ' ov-cool ov-try' : idle ? ' ov-cool' : !P.play && !ended ? ' ov-rest' : '');
    if (side && roomy()) { card.style.top = Math.max(0, r($('meta')).top - pl.top - 12) + 'px'; card.style.left = 'auto'; card.style.right = '0'; }      // the recipe hangs beside the title
    else { card.style.top = side ? top - pl.top + (innerHeight < 340 ? 8 : photo.hidden ? 12 : 13) + 'px' : top + h - pl.top - (photo.hidden ? 38 : 37) + 'px'; card.style.left = side ? side.right - pl.left + (innerWidth > 640 ? 20 : 13) + 'px' : ''; card.style.right = side ? 'auto' : ''; }
  }
  else if (play && P) { card.style.left = ''; card.style.right = ''; card.style.top = Math.min(r($('meta')).top, r($(P.dur ? 'seek' : 'chips')).top - card.offsetHeight + 8) - pl.top + 'px'; }      // no room for the door: the recipe hangs on the enamel
  tick(); vol(); clearInterval(timer); if (show && !idle) timer = setInterval(tick, 500);
}
function film() { if (!ov) return; take(); const h = $('ttl'); h.classList.remove('lng'); if (h.scrollHeight > h.clientHeight + 18) h.classList.add('lng'); size(); }      // a long title gets smaller letters and a third line
function take() {
  photo.hidden = !covOf; card.classList.toggle('slip', !covOf); if (!covOf || covOf === coverOf) { if (!covOf) coverOf = ''; return; }
  const i = $('cov'); if (covOn !== covOf || !i.naturalWidth) { i.addEventListener('load', film, { once: true }); return; }
  coverOf = covOf; const A = i.naturalWidth / i.naturalHeight, w = Math.min(112, Math.round(72 * A)), h = Math.round(w / A); photo.src = i.src; photo.style.setProperty('--w', w); photo.style.setProperty('--h', h);
}
/* the trays lie on top of each other: all up to the one of this moment are there, the rest is not. The next one fades in when its time has come */
function tick() {
  if (!ov || !P) return; door.classList.toggle('ov-seek', scrub !== null);
  const p = P.dur ? filmAt() : .62, left = P.dur ? (1 - p) * P.dur : 1e9; ended = !!P.dur && (p > .9995 || left < 400);
  const at = p * 100; let i = 0; while (i < STAGES.length - 1 && at >= (STAGES[i] + STAGES[i + 1]) / 2) i++;
  trays.forEach((t, k) => { t.style.opacity = k <= i ? 1 : 0; }); done.style.opacity = ended ? 1 : 0;
  door.querySelector('.ov-steam').style.opacity = p < .3 ? 0 : clamp((p - .3) * 2, 0, 1); card.lastChild.textContent = !P.dur ? '' : ended ? say('bakedAll') : say('baked', pct(Math.floor(p * 100))); card.style.display = !P.dur && !covOf ? 'none' : '';
}
const vol = () => { if (fire) fire.set(V.v === null || !live ? 0 : V.v / 100, V.m); };      // without the PC there is no gas
/* the kitchen timer gets the face of one: sixty strokes and the numbers in fives */
function sheet_() {
  const e = $('pwring'); if (!e || e.querySelector('.ov-num')) return; let t = '', n = '';
  for (let i = 0; i < 60; i++) { const a = i * 6, l = i % 5 ? 3.2 : 5.5; t += `<path d="M88 ${23.5}v${l}" transform="rotate(${a} 88 88)"/>`; if (i % 5 === 0) { const q = i * Math.PI / 30, r = 50; n += `<text x="${(88 + Math.sin(q) * r).toFixed(1)}" y="${(88 - Math.cos(q) * r + 3.9).toFixed(1)}">${i || 60}</text>`; } }
  e.querySelector('svg').insertAdjacentHTML('afterend', `<svg class="ov-num" viewBox="0 0 176 176" aria-hidden="true"><g stroke="#4a2a16" stroke-width="1.1" stroke-linecap="round">${t}</g><g text-anchor="middle" fill="#4a2a16">${n}</g></svg>`);
}
return { sheet: sheet_, on: on_, off, size, film, vol, time: tick, fingers: l => hob && hob.fingers(l), tapped: q => hob && hob.tapped(q) };

/* ---- ten gas flames. Each stands for ten percent, the last one burns as high as what is left ---- */
function Burner(box) {
  const cv = el('ov-fire', box, 'canvas'), x = cv.getContext('2d'); let v = 0, m = false, now_ = 0, last = 0, t = 0, w = 1, h = 1, d = 1; const P_ = pulse(draw);
  this.set = (a, b) => { v = a; m = b; go(); }; this.off = () => { P_.stop(); cv.remove(); };
  const go = () => { if (P_.rests()) { last = now(); P_.now(); } };
  function flame(cx, y, H, k) {
    if (H < 1.2) return; const s = Math.sin(t * 9.1 + k * 2.1) * .055 + Math.sin(t * 15.7 + k * 4.4) * .035, q = H * (1 + s), b = 4.6 + H * .045, lean = Math.sin(t * 5.3 + k * 1.7) * H * .035;
    const cone = (hh, bb, fill) => { x.beginPath(); x.moveTo(cx - bb * .55, y); x.bezierCurveTo(cx - bb * 1.35, y - hh * .34, cx - bb * .55 + lean * .5, y - hh * .62, cx + lean, y - hh); x.bezierCurveTo(cx + bb * .55 + lean * .5, y - hh * .62, cx + bb * 1.35, y - hh * .34, cx + bb * .55, y); x.closePath(); x.fillStyle = fill; x.fill(); };
    const g = x.createLinearGradient(0, y, 0, y - q); g.addColorStop(0, 'rgba(38,92,255,.55)'); g.addColorStop(.45, 'rgba(52,140,255,.78)'); g.addColorStop(.82, 'rgba(120,196,255,.62)'); g.addColorStop(1, 'rgba(255,190,120,.10)'); cone(q, b, g);
    const c = x.createLinearGradient(0, y, 0, y - q * .52); c.addColorStop(0, 'rgba(190,240,255,.95)'); c.addColorStop(1, 'rgba(90,190,255,.15)'); cone(q * .5, b * .52, c);
  }
  function draw(n) {
    const dt = clamp((n - last) / 1000, 0, .1); last = n; if (!cv.isConnected) return; t += dt; now_ += ((m ? 0 : v) - now_) * Math.min(1, dt * 14);
    const r = box.getBoundingClientRect(); if (!r.width) { P_.later(600); return; }
    d = Math.min(3, devicePixelRatio || 1); const W = Math.round(r.width * d), Q = Math.round(r.height * d); if (cv.width !== W || cv.height !== Q) { cv.width = W; cv.height = Q; } w = r.width; h = r.height; x.setTransform(d, 0, 0, d, 0, 0); x.clearRect(0, 0, w, h);
    const y = h - 13, x0 = 17, gap = (w - 34) / 9, top = Math.min(26, h * .38);
    const lit = now_ * 10; x.globalCompositeOperation = 'source-over'; if (lit > .05) { const g = x.createRadialGradient(x0 + lit * gap * .5, y, 2, x0 + lit * gap * .5, y, 20 + lit * 7); g.addColorStop(0, 'rgba(60,130,255,.30)'); g.addColorStop(1, 'rgba(60,130,255,0)'); x.fillStyle = g; x.fillRect(5, 5, w - 10, h - 10); }
    const pipe = x.createLinearGradient(0, y, 0, y + 7); pipe.addColorStop(0, '#8d8172'); pipe.addColorStop(.35, '#4c433b'); pipe.addColorStop(1, '#17120f'); x.strokeStyle = pipe; x.lineWidth = 6.5; x.lineCap = 'round'; x.beginPath(); x.moveTo(12.25, y + 3.25); x.lineTo(w - 12.25, y + 3.25); x.stroke();
    for (let i = 0; i < 10; i++) { x.fillStyle = i < lit ? '#bfe6ff' : '#0b0706'; x.fillRect(x0 + i * gap - 2, y + 1.2, 4, 1.6); }
    x.globalCompositeOperation = 'lighter'; for (let i = 0; i < 10; i++) flame(x0 + i * gap, y + 1, top * clamp(lit - i, 0, 1), i);
    const moving = Math.abs((m ? 0 : v) - now_) > .002; if (document.hidden || !moving && (calmly() || S.view === 'scr')) return; if (moving) P_.now(); else if (lit > .05) P_.later(66);      // next to the live screen the flames stand still
  }
  document.addEventListener('visibilitychange', () => { if (!document.hidden && cv.isConnected) go(); });
}

/* ---- the hob. A small map of how hot the glass is: it spreads, it cools, and the coils show it ---- */
function Hob(box) {
  const e = el('#ov-hob', box); box.insertBefore(e, box.firstChild); const cv = el('', e, 'canvas'), x = cv.getContext('2d'), plate = el('plate', e), gl = el('', e, 'canvas'), gx = gl.getContext('2d'), print = el('print', e); el('shine', e); const hot = el('hot', e, 'span'); hot.textContent = 'H';
  let w = 1, h = 1, gw = 1, gh = 1, a = new Float32Array(1), b = a, img = null, haze = null, last = 0, tips = [], r0 = null, key = ''; const C = 7, P_ = pulse(step);
  this.show = v => { e.style.display = v ? '' : 'none'; if (v) lay(); }; this.off = () => { P_.stop(); e.remove(); };
  this.fingers = l => { r0 = r0 || [e.offsetLeft, e.offsetTop]; const n = l.map(q => [q[0] - r0[0], q[1] - r0[1]]); n.forEach((q, i) => { const o = tips[i] || q, s = Math.hypot(q[0] - o[0], q[1] - o[1]), k = Math.min(24, Math.ceil(s / 6)); for (let j = 1; j <= k; j++) warm(o[0] + (q[0] - o[0]) * j / k, o[1] + (q[1] - o[1]) * j / k, .30); }); tips = n; go(); };
  this.tapped = q => { warm(q[0] - (r0 ? r0[0] : 0), q[1] - (r0 ? r0[1] : 0), 1.1); go(); };
  const zones = () => (h < 130 ? [] : h < 250 && w > h * 1.3 ? [[.2, .5, .36], [.8, .5, .36]] : w < h * 1.15 ? [[.245, .190, .148], [.735, .194, .162], [.265, .806, .162], [.755, .81, .146]] : [[.135, .21, .145], [.862, .215, .155], [.14, .792, .150], [.865, .795, .142]]).map(([p, q, r]) => [w * p, h * q, Math.min(w * (h < 250 ? .175 : .215), h * r)]);
  /* the plate lets the heat through where a coil is drawn */
  function lay() {
    const R = e.getBoundingClientRect(), k = Math.round(R.width) + 'x' + Math.round(R.height); r0 = [e.offsetLeft, e.offsetTop]; if (k === key || !R.width) return; key = k; w = R.width; h = R.height; gw = Math.ceil(w / C) + 1; gh = Math.ceil(h / C) + 1; a = new Float32Array(gw * gh); b = new Float32Array(gw * gh); for (const c of [cv, gl]) { c.width = gw; c.height = gh; c.style.width = gw * C + 'px'; c.style.height = gh * C + 'px'; } img = x.createImageData(gw, gh); haze = gx.createImageData(gw, gh);
    let coils = '', marks = ''; for (const [cx, cy, r] of zones()) { let p = ''; const turns = Math.floor(r / 9.5); for (let i = 0; i <= turns * 40; i++) { const u = i / 40, ang = u * 6.283, q = 9 + (r - 13) * u / turns; p += (i ? 'L' : 'M') + (cx + Math.cos(ang) * q).toFixed(1) + ' ' + (cy + Math.sin(ang) * q).toFixed(1); } coils += `<path d="${p}"/>`; marks += `<circle cx="${cx}" cy="${cy}" r="${r}"/><circle cx="${cx}" cy="${cy}" r="${r + 3.4}" stroke-opacity=".28"/>` + [0, 90, 180, 270].map(d => `<path d="M${cx} ${cy - r - 7}v9" transform="rotate(${d} ${cx} ${cy})" stroke-opacity=".7"/>`).join(''); }
    const svg = (s, q) => `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${s}</svg>`, m = svg(`<defs><mask id="m"><rect width="100%" height="100%" fill="#fff" fill-opacity=".90"/><g fill="none" stroke="#000" stroke-width="4.6" stroke-linecap="round" stroke-linejoin="round">${coils}</g></mask></defs><rect width="100%" height="100%" mask="url(#m)"/>`);
    plate.style.webkitMaskImage = plate.style.maskImage = `url("data:image/svg+xml,${encodeURIComponent(m)}")`; print.innerHTML = svg(`<g fill="none" stroke="currentColor" stroke-width="1.3" stroke-opacity=".5">${marks}</g>`); paint();
  }
  const warm = (X, Y, q) => { const cx = X / C, cy = Y / C; for (let j = Math.max(0, Math.floor(cy - 6)); j <= Math.min(gh - 1, cy + 6); j++) for (let i = Math.max(0, Math.floor(cx - 6)); i <= Math.min(gw - 1, cx + 6); i++) { const d = ((i - cx) ** 2 + (j - cy) ** 2) / 9; a[j * gw + i] = Math.min(1.25, a[j * gw + i] + q * Math.exp(-d)); } };
  const go = () => { if (P_.rests() && !document.hidden) { last = now(); P_.now(); } };
  function step(n) {
    const dt = clamp((n - last) / 1000, 0, .05); last = n; for (const q of tips) warm(q[0], q[1], dt * 5.5);
    let most = 0; const k = Math.min(.2, dt * 2.4), cool = Math.exp(-dt * .95); for (let j = 0; j < gh; j++) for (let i = 0; i < gw; i++) { const c = j * gw + i, v = a[c], s = (i ? a[c - 1] : v) + (i < gw - 1 ? a[c + 1] : v) + (j ? a[c - gw] : v) + (j < gh - 1 ? a[c + gw] : v) - 4 * v, o = (v + s * k) * cool - dt * .012; b[c] = o > 0 ? o : 0; if (o > most) most = o; } [a, b] = [b, a];
    paint(); hot.style.opacity = most > .06 ? 1 : 0; if (tips.length || most > .004) P_.now();
  }
  /* black, deep red, orange, nearly white: what glowing metal looks like. Between the coils the glass itself takes on a red shine */
  function paint() {
    if (!img) return; const d = img.data, g = haze.data;
    for (let c = 0; c < a.length; c++) { const v = Math.min(1, a[c]), o = c * 4, s = 1 - Math.exp(-a[c] * 1.3); d[o] = Math.min(255, 20 + v * 620); d[o + 1] = Math.max(0, Math.min(235, (v - .20) * 330)); d[o + 2] = Math.max(0, Math.min(170, (v - .66) * 420)); d[o + 3] = Math.min(255, v * 900); g[o] = 255; g[o + 1] = 22 + s * s * 130; g[o + 2] = 6 + s * s * 34; g[o + 3] = 205 * Math.pow(s, 1.35); }
    x.putImageData(img, 0, 0); gx.putImageData(haze, 0, 0);
  }
}
