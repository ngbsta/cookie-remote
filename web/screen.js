/* ---- painter: decodes and draws, on a thread of its own when the browser has one, so fingers never wait for pictures ---- */
function painter(say) {
  const C = {}, bytes = { n: 0 };
  let line = Promise.resolve();
  return m => {
    if (m.cv) { C[m.name] = { cv: m.cv, x: m.cv.getContext('2d', { alpha: false }) }; return; }
    const d = new DataView(m.buf), W = d.getUint16(8), H = d.getUint16(10), n = d.getUint16(20), id = d.getUint32(4), parts = [];
    let o = 24;
    for (let i = 0; i < n; i++) {
      const l = d.getUint32(o + 8);
      parts.push({ x: d.getUint16(o), y: d.getUint16(o + 2), p: createImageBitmap(new Blob([new Uint8Array(m.buf, o + 12, l)], { type: 'image/jpeg' })) });
      o += 12 + l;
    }
    bytes.n += m.buf.byteLength;
    line = line.then(async () => {
      const b = await Promise.all(parts.map(q => q.p)), c = C[m.name];
      if (c.cv.width !== W || c.cv.height !== H) { c.cv.width = W; c.cv.height = H; }
      b.forEach((x, i) => { c.x.drawImage(x, parts[i].x, parts[i].y); x.close(); });
      say({ id, name: m.name, view: m.view, r: [12, 14, 16, 18].map(k => d.getUint16(k)), w: W, h: H });
    }).catch(e => say({ id, fail: String(e) }));
  };
}

/* ---- live screen ---- */
const scr = $('scr'), vbox = $('vbox'), plane = $('plane'), curE = $('cur');
let worker = null, paint1 = null, own = false, threads = !!(window.Worker && window.OffscreenCanvas && HTMLCanvasElement.prototype.transferControlToOffscreen);
const Z = { z: 1, x: 0, y: 0 };                 // zoom and where the picture's corner is
let bw = 1, bh = 1, pw = 1, ph = 1, lean = 0;    // the box, the picture at zoom 1, and how far it stands from the middle
let viewId = 0, views = {}, drawn = 0, fpsN = 0, asked = 0, streaming = false, back = 0, front = '';
const mon = () => (info.mons || [])[S.mon] || (info.mons || [])[0] || { w: 16, h: 9 };

function canvases() {
  plane.innerHTML = '<canvas id="c-all"></canvas>'; $('near').innerHTML = '<canvas id="c-a" hidden></canvas><canvas id="c-b" hidden></canvas>'; front = '';
  if (worker) { worker.terminate(); worker = null; }
  const done = m => {
    if (m.fail) { if (own) { send('f' + m.id); return; } threads = false; canvases(); restart(); return; }
    drawn++; fpsN++; send('f' + m.id);
    const v = views[m.view];
    if (v && !v.shown) { v.shown = true; if (m.view === viewId) showView(m); }
    if (!$('smsg').hidden) $('smsg').hidden = true;
  };
  own = !threads;
  if (threads) {
    worker = new Worker(URL.createObjectURL(new Blob([`const go=(${painter})(m=>postMessage(m));onmessage=e=>go(e.data)`], { type: 'text/javascript' })));
    worker.onmessage = e => done(e.data); worker.onerror = () => { threads = false; canvases(); restart(); };
    ['all', 'a', 'b'].forEach(n => { const o = $('c-' + n).transferControlToOffscreen(); worker.postMessage({ name: n, cv: o }, [o]); });
  } else { paint1 = painter(done); ['all', 'a', 'b'].forEach(n => paint1({ name: n, cv: $('c-' + n) })); }
}
/* A zoomed view gets a canvas of its own on top of the whole picture. It appears once it is complete, the old one stays until then. */
function showView(m) {
  near = m; front = m.name; placeNear();
  ['a', 'b'].forEach(n => { $('c-' + n).hidden = n !== m.name; });
}
/* Placed by the pixels the PC really used, and at rest exactly one picture pixel per screen pixel: that is what keeps small text sharp. */
let near = null;
function placeNear() {
  if (!near || near.name === 'all') return;
  const e = $('c-' + near.name).style, m = mon(), dpr = devicePixelRatio || 1, u = pw * Z.z / m.w, w = near.w / dpr, h = near.h / dpr, even = v => Math.round(v * dpr) / dpr;
  let sx = near.r[2] * u / w, sy = near.r[3] * ph * Z.z / m.h / h; if (Math.abs(sx - 1) < .004 && Math.abs(sy - 1) < .004) sx = sy = 1;
  e.width = w + 'px'; e.height = h + 'px'; e.transform = `translate(${even(Z.x + near.r[0] * u)}px,${even(Z.y + near.r[1] * ph * Z.z / m.h)}px) scale(${sx},${sy})`;
}
on.frame = buf => {
  if (S.view !== 'scr') return;
  const d = new DataView(buf), v = views[d.getUint32(0)];
  if (!v) { send('f' + d.getUint32(4)); return; }
  if (worker) worker.postMessage({ buf, name: v.name, view: v.id }, [buf]); else paint1({ buf, name: v.name, view: v.id });
};
function restart() { if (S.view === 'scr' && live) sendView(true); }

/* ---- which part, and in how many pixels: never more than this phone can show ---- */
const MAXW = [1280, 1760, 4096];
let lastView = '', viewT = 0;
function sendView(force) {
  clearTimeout(viewT);
  if (S.view !== 'scr' || !live || document.hidden) return;
  const zoomed = Z.z > 1.02, dpr = Math.min(devicePixelRatio || 1, 3);
  let r = [0, 0, 1, 1];
  if (zoomed) {
    const iw = pw * Z.z, ih = ph * Z.z, a = [-Z.x / iw, -Z.y / ih, (bw - Z.x) / iw, (bh - Z.y) / ih], mx = (a[2] - a[0]) * .1, my = (a[3] - a[1]) * .1;
    r = [a[0] - mx, a[1] - my, a[2] + mx, a[3] + my].map(v => clamp(v, 0, 1));
  }
  const m = mon(), full = Math.round((r[2] - r[0]) * pw * Z.z * dpr), w = Math.max(320, Math.min(full, MAXW[S.quality] || 1760, 4096)), h = Math.round(w / ((r[2] - r[0]) * m.w) * ((r[3] - r[1]) * m.h));
  const s = [r.map(v => v.toFixed(4)), w, h, S.quality, S.mon].join();
  if (!force && s === lastView) return;
  lastView = s; viewId++;
  const name = zoomed ? (back ^= 1, back ? 'a' : 'b') : 'all';
  views[viewId] = { id: viewId, r, name, shown: false };
  for (const k in views) if (k < viewId - 3) delete views[k];
  asked = now();
  ask({ t: 'view', on: true, v: viewId, r, w, h, q: S.quality });
}
const viewSoon = () => { clearTimeout(viewT); viewT = setTimeout(sendView, 90); };

/* ---- zoom and place ---- */
function measure() {
  const b = vbox.getBoundingClientRect(); if (!b.width) return;
  const c = [(b.width / 2 - Z.x) / (pw * Z.z), (b.height / 2 - Z.y) / (ph * Z.z)], first = bw === 1;
  bw = b.width; bh = b.height;
  const A = mon().w / mon().h; if (bw / bh > A) { ph = Math.floor(bh); pw = Math.round(ph * A); } else { pw = Math.floor(bw); ph = Math.round(pw / A); }   // whole pixels, or a seam shows when zoomed
  plane.style.width = pw + 'px'; plane.style.height = ph + 'px';
  // Sideways the notch sits in the middle of one of the free strips. The picture leans away from it, so that strip can hold the big buttons.
  const free = (innerWidth - pw) / 2, land = innerWidth > innerHeight, right = window.orientation === -90 || (screen.orientation || {}).angle === 270, inset = parseFloat(getComputedStyle(app).getPropertyValue('--sl')) || 0;
  const thin = free < 58; lean = land && !thin && inset && free < 96 ? Math.min(24, free - 46) * (right ? -1 : 1) : 0;
  app.style.setProperty('--sn', Math.min(free + Math.abs(lean), 116) + 'px'); app.style.setProperty('--so', Math.min(free - Math.abs(lean), 96) + 'px'); app.classList.toggle('thin', land && thin); app.classList.toggle('nr', right);
  if (!first && Z.z > 1.02) aim(c);
  peek(); place(); viewSoon();
}
const aim = c => { Z.x = bw / 2 - c[0] * pw * Z.z; Z.y = bh / 2 - c[1] * ph * Z.z; };
/* Sideways the keyboard leaves only a slit. The picture then fills its width around the place touched last, so what is typed can be read. */
let before = null, lastAt = null;
function peek() {
  const slit = typing() && innerWidth > innerHeight && bh < innerHeight * .5;
  if (slit && Z.z < 2) { before = Z.z; Z.z = clamp(bw / pw, 1, 6); aim(lastAt || (cur ? [cur.x, cur.y] : [.5, .5])); }
  else if (!slit && before) { Z.z = before; before = null; }
}
function place() {
  const iw = pw * Z.z, ih = ph * Z.z;
  Z.x = iw >= bw ? clamp(Z.x, bw - iw, 0) : (bw - iw) / 2 + clamp(lean, (iw - bw) / 2, (bw - iw) / 2); Z.y = ih >= bh ? clamp(Z.y, bh - ih, 0) : (bh - ih) / 2;
  plane.style.transform = `translate(${Z.x}px,${Z.y}px) scale(${Z.z})`;
  const on = Z.z > 1.02; app.classList.toggle('zoomed', on); $('zoomx').classList.toggle('on', on); if (on) $('zoomx').innerHTML = dec1(Z.z) + '×' + icon('x', 18);
  placeNear(); drawCursor();
}
function zoomAt(c, k) { const a = [(c[0] - Z.x) / Z.z, (c[1] - Z.y) / Z.z]; Z.z = clamp(Z.z * k, 1, 6); Z.x = c[0] - a[0] * Z.z; Z.y = c[1] - a[1] * Z.z; place(); }
function unzoom() { Z.z = 1; place(); sendView(); }
const norm = p => [(p[0] - Z.x) / (pw * Z.z), (p[1] - Z.y) / (ph * Z.z)].map(v => clamp(v, 0, .99999));
const five = v => v.toFixed(5);
const goTo = p => { const n = lastAt = norm(p); send('a' + five(n[0]) + ',' + five(n[1])); };
$('zoomx').addEventListener('click', () => { buzz(); unzoom(); });

/* ---- the PC's own pointer, with its own shape ---- */
const shapes = {};
let cur = null;
on.shape = v => {
  const c = document.createElement('canvas'); c.width = v.w; c.height = v.h; const x = c.getContext('2d'), i = x.createImageData(v.w, v.h), b = atob(v.d);
  for (let k = 0; k < b.length; k++) i.data[k] = b.charCodeAt(k);
  x.putImageData(i, 0, 0); shapes[v.id] = { u: c.toDataURL(), w: v.w, h: v.h, x: v.x, y: v.y }; drawCursor(true);
};
on.cursor = s => { const a = s.split(','); cur = a.length === 3 ? { x: a[0] / 1e4, y: a[1] / 1e4, s: a[2] } : null; follow(); drawCursor(); };
let curS = '';
function drawCursor(again) {
  const sh = cur && shapes[cur.s];
  if (!sh || !drawn) { curE.style.opacity = 0; return; }
  if (curS !== cur.s || again) { curS = cur.s; curE.innerHTML = `<img src="${sh.u}" width="${sh.w}" height="${sh.h}" alt="">`; }
  const k = Math.max(pw * Z.z / mon().w, 20 / Math.max(sh.h, 20)), x = Z.x + cur.x * pw * Z.z - sh.x * k, y = Z.y + cur.y * ph * Z.z - sh.y * k;
  curE.style.transform = `translate(${x}px,${y}px) scale(${k})`; curE.style.opacity = x < -30 || y < -30 || x > bw || y > bh ? 0 : 1;
}
function follow() {                             // zoomed in and moving the pointer: the picture comes along
  if (!cur || Z.z <= 1.02 || app.classList.contains('touch') || pinching) return;
  const x = Z.x + cur.x * pw * Z.z, y = Z.y + cur.y * ph * Z.z, mx = bw * .08, my = bh * .08, dx = x < mx ? mx - x : x > bw - mx ? bw - mx - x : 0, dy = y < my ? my - y : y > bh - my ? bh - my - y : 0;
  if (dx || dy) { Z.x += dx; Z.y += dy; place(); viewSoon(); }
}

/* ---- fingers as a touchpad (pointer), or as clicks where Windows takes no touch ---- */
let pinching = false;
const direct = () => S.touch && !info.touch;
let lastTap = null;
surface($('vp'), {
  move: (x, y, dt, p, p0) => { if (direct()) { if (!lastMove) { lastMove = true; goTo(p0); } wheel(x, y); } else { lastAt = null; movePointer(x, y, dt); } },
  tap: (n, p, held) => {
    lastMove = false;
    if (direct()) { const l = lastTap; if (n === 1 && l && now() - l.t < 450 && Math.hypot(p[0] - l.p[0], p[1] - l.p[1]) < 30) p = l.p; goTo(p); lastTap = { t: now(), p }; }
    act(n === 1 ? 'cl' : n === 2 ? 'cr' : 'cm'); crumbs(vbox, p[0], p[1], 5);
  },
  hold: p => { if (direct()) goTo(p); },
  drag: (d, p) => { act('bl' + (d ? 1 : 0)); }, dragTo: (x, y, dt, p) => { if (direct()) goTo(p); else movePointer(x, y, dt); },
  scroll: (x, y, c) => { wheel(x, y); }, scrollEnd: startGlide,
  pinch: (c, k, d) => { pinching = true; Z.x += d[0]; Z.y += d[1]; zoomAt(c, k); }, pinchEnd: () => { pinching = false; lastMove = false; if (Z.z < 1.05) Z.z = 1; place(); sendView(); }, pan: () => direct() && Z.z > 1.02,
});
let lastMove = false;
$('vp').addEventListener('touchend', () => { lastMove = false; }, { passive: true });

/* ---- fingers as fingers: they touch the PC's screen itself ---- */
(() => {
  const e = $('vt'), f = new Map(); let g = null, box = null, touched = 0;
  const at = c => [c.clientX - box.left, c.clientY - box.top];
  const say = (k, v) => k + v.slot + ',' + five(v.n[0]) + ',' + five(v.n[1]);
  const put = l => { if (l.length) act('T' + l.join(';')); };
  const drop = k => { const l = []; f.forEach(v => l.push(say(k, v))); f.clear(); put(l); };
  const two = tt => { const a = at(tt[0]), b = at(tt[1]); return { c: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], d: Math.hypot(a[0] - b[0], a[1] - b[1]) }; };
  e.addEventListener('touchstart', v => {
    v.preventDefault(); box = e.getBoundingClientRect(); touched = now();
    const tt = v.targetTouches;
    if (!g) g = { t: now(), at: at(tt[0]), local: false, two: null, way: 0, moved: false };
    if (tt.length === 1 && !g.local) { const s = { slot: 0, n: lastAt = norm(at(tt[0])) }; f.set(tt[0].identifier, s); put([say('d', s)]); }
    else if (tt.length >= 2) { if (!g.local) { g.local = true; drop('c'); } g.two = two(tt); }
  }, { passive: false });
  e.addEventListener('touchmove', v => {
    v.preventDefault(); touched = now(); if (!g) return;
    const tt = v.targetTouches;
    if (!g.local) { const l = []; for (const c of v.changedTouches) { const s = f.get(c.identifier); if (s) { s.n = norm(at(c)); l.push(say('m', s)); } } put(l); return; }
    if (tt.length < 2) return;
    const s = two(tt), dx = s.c[0] - g.two.c[0], dy = s.c[1] - g.two.c[1]; g.way += Math.hypot(dx, dy) + Math.abs(s.d - g.two.d);
    if (g.way > 14) { if (!g.moved) { g.moved = true; pinching = true; } Z.x += dx; Z.y += dy; zoomAt(s.c, s.d / (g.two.d || s.d)); }
    g.two = s;
  }, { passive: false });
  const end = (v, k) => {
    v.preventDefault(); touched = now();
    const l = []; for (const c of v.changedTouches) { const s = f.get(c.identifier); if (s) { f.delete(c.identifier); l.push(say(k, s)); } } put(l);
    if (v.targetTouches.length === 1 && g && g.local) return;
    if (v.targetTouches.length) return;
    const q = g; g = null; pinching = false;
    if (q && q.local) { if (q.moved) { if (Z.z < 1.05) Z.z = 1; place(); sendView(); } else if (k === 'u' && now() - q.t < 420) { goTo(q.at); act('cr'); buzz(); } }
  };
  e.addEventListener('touchend', v => end(v, 'u'), { passive: false }); e.addEventListener('touchcancel', v => end(v, 'c'), { passive: false });
  // A still finger is repeated, so the PC knows it is still there. One the phone lost track of is taken back.
  setInterval(() => { if (!f.size) return; if (now() - touched > 2500) { drop('c'); g = null; return; } const l = []; f.forEach(s => l.push(say('m', s))); send('T' + l.join(';')); }, 400);
  document.addEventListener('touchstart', v => { if (!f.size) return; const alive = new Set([...v.touches].map(c => c.identifier)), l = []; f.forEach((s, i) => { if (!alive.has(i)) { f.delete(i); l.push(say('u', s)); } }); put(l); }, { passive: true, capture: true });
  stops.push(() => { drop('c'); g = null; });
})();

/* ---- keep this phone awake while the screen is on ----
   A plain http page may not ask for that. iOS does stay awake while a film with a sound track plays, so a silent one does.
   "ambient" lets music on the phone play on. */
let film = null, wantFilm = false;
function awake(yes) {
  wantFilm = yes;
  if (!yes) { if (film) film.pause(); return; }
  if (!film) {
    film = document.createElement('video'); film.id = 'film'; film.setAttribute('playsinline', ''); film.setAttribute('disableremoteplayback', ''); film.tabIndex = -1;
    film.src = 'data:video/mp4;base64,%WAKE%';
    film.addEventListener('timeupdate', () => { if (film.currentTime > 34) film.currentTime = 1; });
    film.addEventListener('pause', () => { if (wantFilm && !document.hidden) setTimeout(() => { if (wantFilm) film.play().catch(() => {}); }, 300); });
    document.body.appendChild(film);
  }
  try { if (navigator.audioSession) navigator.audioSession.type = 'ambient'; } catch (e) {}
  film.play().catch(() => {});                  // refused without a touch: the next one tries again
}
document.addEventListener('touchend', () => { if (wantFilm && film && film.paused) film.play().catch(() => {}); }, { passive: true });
document.addEventListener('click', () => { if (wantFilm && film && film.paused) film.play().catch(() => {}); });

/* ---- coming and going ---- */
let from = 'pad', hintT = 0, restT = 0;
function hint(k, ms = 4600) { label($('shint').firstChild, k); $('shint').classList.add('on'); clearTimeout(hintT); hintT = setTimeout(() => $('shint').classList.remove('on'), ms); }
function rest() { app.classList.remove('rest'); clearTimeout(restT); restT = setTimeout(() => app.classList.add('rest'), 3500); }
scr.addEventListener('touchstart', rest, { passive: true });
function waiting(k) { const e = $('smsg'); fpsN = 0; $('fps').textContent = ''; e.className = k ? '' : 'wait'; $('smsgi').innerHTML = cookie(k ? 'ckx' : 'ckl', 104); label($('smsgt'), k ? 'sNo' : 'sWait'); label($('smsgb'), k && 'sNoB'); e.hidden = false; drawCursor(); }
function showMode() { app.classList.toggle('touch', S.touch && !!info.touch); $('xmode').innerHTML = icon(S.touch ? 'tap' : 'arrow', 24) + '<span>' + t(S.touch ? 'asTouch' : 'asPad') + '</span>'; $('xmode').setAttribute('aria-label', t('how') + ': ' + t(S.touch ? 'asTouch' : 'asPad')); }
on.noscreen = () => { if (S.view === 'scr') { drawn = 0; waiting(true); } };
on.view = (v, old) => {
  if (v === 'scr') {
    if (old !== 'scr') from = old;
    if (!plane.firstChild) canvases();
    awake(true); showMode(); drawn = 0; lastView = ''; Z.z = 1; waiting(); measure(); rest(); sendView(true); streaming = true;
    const n = store.get('hints', 0); if (n < 4) { store.set('hints', n + 1); setTimeout(() => { if (S.view === 'scr' && live) hint(n % 2 === 0 && innerHeight > innerWidth ? 'hTurn' : S.touch ? (info.touch ? 'hTouch' : 'noTouch') : 'hPad'); }, 900); }
    try { const d = document.documentElement; if (d.requestFullscreen && !standalone && !document.fullscreenElement) d.requestFullscreen().catch(() => {}); } catch (e) {}
  } else if (streaming) { streaming = false; ask({ t: 'view', on: false }); awake(false); cur = null; drawCursor(); try { if (document.fullscreenElement) document.exitFullscreen(); } catch (e) {} }
};
on.info = () => { if (S.mon) ask({ t: 'mon', i: S.mon }); showMode(); if (S.view === 'scr') { drawn = 0; waiting(); measure(); sendView(true); } };
/* A TV was plugged in or out, or a monitor changed its size, while this phone was connected. The choice stays: as long as that monitor
   is gone, phone and PC both take the main one instead. */
on.mons = v => {
  const a = mon(); info.mons = v.l;
  const b = mon(); if (S.view !== 'scr' || (a.w === b.w && a.h === b.h && a.name === b.name)) return;
  Z.z = 1; cur = null; drawn = 0; waiting(); measure(); sendView(true);
};
on.setting = k => { if (k === 'touch') showMode(); if (k === 'quality') sendView(true); if (k === 'mon') { ask({ t: 'mon', i: S.mon }); Z.z = 1; cur = null; measure(); sendView(true); } };
on.fit = () => { if (S.view === 'scr') measure(); };
on.typed = () => { if (S.view === 'scr') requestAnimationFrame(measure); };
on.extraRows = () => rowSeg('quality', 'quality', [[0, t('q0')], [1, t('q1')], [2, t('q2')]]) + ((info.mons || []).length > 1 ? rowSeg('mon', 'monitor', info.mons.map((m, i) => [i, String(i + 1)]), info.mons.indexOf(mon())) : '') + `<div class="row"><span>${esc(t('how'))}<small>${esc(t('howB'))}</small></span></div>` + `<div class="seg wideseg" data-g="touch"><button data-n="true"${S.touch ? ' class="on"' : ''}>${esc(t('asTouch'))}</button><button data-n="false"${S.touch ? '' : ' class="on"'}>${esc(t('asPad'))}</button></div>`;
addEventListener('orientationchange', () => setTimeout(() => { if (S.view === 'scr') measure(); }, 250));
document.addEventListener('visibilitychange', () => { if (S.view !== 'scr') return; if (document.hidden) { if (live) ask({ t: 'view', on: false }); } else { awake(true); lastView = ''; if (live) sendView(true); } });
$('xout').addEventListener('click', () => { buzz(); go(from === 'scr' ? 'pad' : from); });
release($('xkb'), () => typing() ? closeType() : openType());
$('xmode').addEventListener('click', () => { buzz(); S.touch = !S.touch; save(); showMode(); hint(S.touch ? (info.touch ? 'hTouch' : 'noTouch') : 'hPad', 3200); });
$('xset').addEventListener('click', () => { buzz(); settings(); });
$('xmore').addEventListener('click', () => { buzz(); if (on.moreSheet) on.moreSheet(); });
press($('xesc'), () => { buzz(); key('esc'); }); $('xesc').removeAttribute('data-k');
press($('xplay'), () => { buzz(); act('Pplay'); on.toggled(); });
setInterval(() => {
  if (S.view !== 'scr') return;
  $('fps').textContent = live && fpsN ? fpsN + ' fps' : ''; fpsN = 0;      // a still picture sends nothing, and "0 fps" would look broken
  // Nothing at all came through although something was asked for: ask again, and if the thread is to blame, do without it.
  if (live && !drawn && asked && now() - asked > 4000 && !document.hidden) { if (threads && !own && tries2++ > 1) { threads = false; canvases(); } sendView(true); }
}, 1000);
let tries2 = 0;
const playIcon = () => { $('xplay').innerHTML = $('bplay').innerHTML; };
new MutationObserver(playIcon).observe($('bplay'), { childList: true, subtree: true });
