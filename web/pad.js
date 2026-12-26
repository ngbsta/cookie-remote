function buzz() { if (S.buzz) queueMicrotask(host.tick); }      // right after what the tap does, so it never holds up the key itself
/* Fires on touch, not on release: a remote should feel instant. Works with a mouse too. */
function press(e, down, up) {
  let id = null, last = 0, due = 0, x0 = 0;
  // In a row that is wider than the page the finger may only want to see the rest of it: there a key waits until the finger lifts, or stays.
  const row = e.closest('#strip'), slips = () => row && row.scrollWidth > row.clientWidth + 2, early = v => { clearTimeout(due); due = 0; down(v); };
  e.addEventListener('touchstart', v => {
    const slow = slips(); if (!slow) v.preventDefault(); last = now(); if (id !== null) return; const c = v.changedTouches[0]; id = c.identifier; e.classList.add('dn');
    if (slow) { x0 = c.clientX; due = setTimeout(early, 180, v); } else down(v);
  }, { passive: false });
  if (row) e.addEventListener('touchmove', v => { if (id === null) return; if (!due) v.preventDefault(); else if (Math.abs(v.touches[0].clientX - x0) > 8) { clearTimeout(due); due = 0; id = null; e.classList.remove('dn'); } }, { passive: false });
  const end = v => { if (id === null || ![...v.changedTouches].some(x => x.identifier === id)) return; if (v.cancelable) v.preventDefault(); last = now(); id = null; e.classList.remove('dn'); if (due && v.type === 'touchcancel') { clearTimeout(due); due = 0; return; } if (due) early(v); if (up) up(v); };
  e.addEventListener('touchend', end, { passive: false }); e.addEventListener('touchcancel', end, { passive: false });
  e.addEventListener('mousedown', v => { if (now() - last < 800 || v.button) return; v.preventDefault(); e.classList.add('dn'); down(v); const o = () => { removeEventListener('mouseup', o); e.classList.remove('dn'); if (up) up(v); }; addEventListener('mouseup', o); });
  e.addEventListener('keydown', v => { if (v.key === 'Enter' || v.key === ' ') { v.preventDefault(); down(v); if (up) up(v); } });
  stops.push(() => { if (id !== null) { id = null; e.classList.remove('dn'); if (due) { clearTimeout(due); due = 0; } else if (up) up(); } });
}
const stops = [];            // called when the phone looks away or the connection drops: nothing may stay pressed
/* For what is slid: one finger from the moment it comes down until it lifts, whatever others do meanwhile. Works with a mouse too. down(at) may return false
   if it is not meant. up(lifted) is false when the finger was taken away: by a call, or because the phone looks away. */
function slide(e, down, move, up) {
  let id = null;
  const mine = v => [...v.changedTouches].find(c => c.identifier === id), end = lifted => v => { if (v.cancelable) v.preventDefault(); if (id === null || !mine(v)) return; id = null; up(lifted); };
  e.addEventListener('touchstart', v => { v.preventDefault(); if (id === null && down(v.changedTouches[0]) !== false) id = v.changedTouches[0].identifier; }, { passive: false });
  e.addEventListener('touchmove', v => { v.preventDefault(); const c = mine(v); if (c) move(c); }, { passive: false });
  e.addEventListener('touchend', end(true), { passive: false }); e.addEventListener('touchcancel', end(false), { passive: false });
  e.addEventListener('mousedown', v => { if (v.button || down(v) === false) return; v.preventDefault(); const o = () => { removeEventListener('mousemove', move); removeEventListener('mouseup', o); up(true); }; addEventListener('mousemove', move); addEventListener('mouseup', o); });
  // What stood in a sheet is gone with it.
  for (let i = stops.length; i--;) if (stops[i].of && !stops[i].of.isConnected) stops.splice(i, 1);
  stops.push(Object.assign(() => { if (id !== null) { id = null; up(false); } }, { of: e }));
}
/* Between two points: the middle, and how far apart they are. */
const between = (a, b) => ({ c: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], d: Math.hypot(a[0] - b[0], a[1] - b[1]) });
function repeat(e, fn, gap = 60) {
  let a = 0, b = 0;
  press(e, () => { buzz(); fn(); a = setTimeout(() => { b = setInterval(fn, gap); }, 380); }, () => { clearTimeout(a); clearInterval(b); });
}

/* ---- keys ---- */
const mods = new Set();
function showMods() { $$('.mod').forEach(e => { e.classList.toggle('on', mods.has(e.dataset.m)); e.setAttribute('aria-pressed', mods.has(e.dataset.m)); }); }
function takeMods() { const m = [...mods].join(''); if (m) { mods.clear(); showMods(); } return m; }
/* Everything that can move the caret on the PC goes through here, so that a late correction never deletes the wrong text. */
function act(m) { if (on.moved) on.moved(); send(m); }
function key(k) { act('k' + takeMods() + ',' + k); }
function bindKeys(root) {
  $$('[data-k]', root).forEach(e => { const f = () => { if (e.dataset.m2) act('k' + e.dataset.m2 + ',' + e.dataset.k); else key(e.dataset.k); }; if (e.classList.contains('rep')) repeat(e, f); else press(e, () => { buzz(); f(); }); });
  $$('.mod', root).forEach(e => press(e, () => { buzz(); const m = e.dataset.m; if (!mods.delete(m)) mods.add(m); showMods(); }));
  $$('[data-b]', root).forEach(e => press(e, () => { buzz(); act('b' + e.dataset.b + '1'); }, () => { act('b' + e.dataset.b + '0'); }));
}

/* ---- pointer and wheel ---- */
let gx = 0, gy = 0, wx = 0, wy = 0, glide = 0;
const r1 = v => Math.round(v * 10) / 10;
function movePointer(dx, dy, dt) {
  const v = Math.hypot(dx, dy) / clamp(dt, 4, 40) * 16.7, f = S.speed * (1 + Math.min(v, 40) * .05);
  gx += dx * f; gy += dy * f;
  const x = r1(gx), y = r1(gy);
  if (x || y) { gx -= x; gy -= y; send('m' + x + ',' + y); }
}
function wheel(dx, dy) {
  if (Math.abs(dx) > Math.abs(dy) * 1.5) dy = 0; else dx = 0;
  const k = S.scroll * (S.natural ? 1 : -1);
  wy += dy * k; wx -= dx * k;
  const y = Math.trunc(wy), x = Math.trunc(wx);
  if (x || y) { wy -= y; wx -= x; send('w' + y + ',' + x); }
}
function stopGlide() { cancelAnimationFrame(glide); glide = 0; }
function startGlide(vx, vy) {
  if (!S.glide || Math.hypot(vx, vy) < .35) return;
  let t0 = now();
  const step = () => {
    const n = now(), dt = Math.min(n - t0, 40); t0 = n;
    const k = Math.pow(.9955, dt); vx *= k; vy *= k;
    if (!live || Math.hypot(vx, vy) < .04) { glide = 0; return; }
    wheel(vx * dt, vy * dt); glide = requestAnimationFrame(step);
  };
  glide = requestAnimationFrame(step);
}

/* ---- crumbs ---- */
const calm = matchMedia('(prefers-reduced-motion:reduce)');
function crumbs(box, x, y, n = 6, fingers = 1) {
  if (LAY) return LAY.tapped(box, x, y, fingers);
  if (calm.matches || !box.animate) return;
  for (let i = 0; i < n; i++) {
    const c = document.createElement('i'), a = Math.random() * 6.28, d = 16 + Math.random() * 26, s = .5 + Math.random() * .7;
    c.className = 'crumb'; box.appendChild(c);
    c.animate([{ transform: `translate(${x - 2}px,${y - 2}px) scale(${s})`, opacity: .85 }, { transform: `translate(${x - 2 + Math.cos(a) * d}px,${y - 2 + Math.sin(a) * d + 12}px) rotate(${a * 60}deg) scale(${s * .5})`, opacity: 0 }], { duration: 320 + Math.random() * 180, easing: 'cubic-bezier(.15,.7,.4,1)' }).onfinish = () => c.remove();
  }
}

/* ---- fingers on a surface: one engine for the touchpad and for the live screen ----
   h.move(dx,dy,dt,p)  h.tap(n,p)  h.hold(p)  h.drag(on,p)  h.dragTo(dx,dy,dt,p)  h.scroll(dx,dy,c)  h.scrollEnd(vx,vy)  h.pinch(c,ratio,dc)  h.pinchEnd() */
const SLOP = 8, TAP = 320, HOLD = 600;
function surface(el, h) {
  const p = new Map(), glows = [], ring = document.createElement('div');
  ring.className = 'ring'; ring.innerHTML = '<i></i>'; el.appendChild(ring);
  for (let i = 0; i < 3; i++) { const d = document.createElement('div'); d.className = 'fd'; el.appendChild(d); glows.push(d); }
  let g = null, box = null;
  const at = c => [c.clientX - box.left, c.clientY - box.top];
  const pair = tt => between(at(tt[0]), at(tt[1]));
  const showRing = (cls, q) => { ring.className = 'ring'; if (cls) { if (q) ring.style.transform = `translate(${q[0]}px,${q[1]}px)`; void ring.offsetWidth; ring.className = 'ring ' + cls; } if (h.ring) h.ring(cls, q); };
  function glow(tt) {
    glows.forEach((d, i) => { const on = i < tt.length && !(h.quiet && h.quiet()); if (on) { const q = at(tt[i]); d.style.transform = `translate(${q[0]}px,${q[1]}px)`; } d.style.opacity = on ? 1 : 0; });
    if (h.seen) h.seen([...tt].map(at));
  }
  function start(e) {
    e.preventDefault(); stopGlide();
    const tt = e.targetTouches;
    if (!g) {
      box = el.getBoundingClientRect();
      const q = at(tt[0]);
      const m = g = { t: now(), last: now(), n: 0, way: 0, at: q, mode: '', px: 0, py: 0, v: [0, 0], two: null, timer: 0 };
      m.timer = setTimeout(() => { if (g !== m || m.n !== 1 || m.mode) return; m.mode = 'held'; showRing('held'); buzz(); if (h.hold) h.hold(q); }, HOLD);
      showRing('wait', q);
    }
    for (const c of e.changedTouches) p.set(c.identifier, at(c));
    g.n = Math.max(g.n, tt.length);
    if (tt.length >= 2) {
      clearTimeout(g.timer);
      if (g.mode === 'drag') return;              // a second finger while dragging changes nothing
      showRing(''); const s = pair(tt); g.two = { ...s, c0: s.c, d0: s.d, way: g.two ? g.two.way : 0 }; if (g.mode === 'move' || g.mode === 'held') g.mode = '';
    }
    glow(tt);
  }
  function move(e) {
    e.preventDefault();
    if (!g) return;
    const tt = e.targetTouches, n = now(), dt = n - g.last; g.last = n;
    glow(tt);
    if ((tt.length === 1 && g.n === 1) || g.mode === 'drag') {
      const c = tt[0], a = p.get(c.identifier); if (!a) return;
      const q = at(c), dx = q[0] - a[0], dy = q[1] - a[1]; p.set(c.identifier, q);
      g.way += Math.hypot(dx, dy);
      if (!g.mode || g.mode === 'held') {
        g.px += dx; g.py += dy;
        if (g.way <= SLOP) return;
        clearTimeout(g.timer);
        if (g.mode === 'held') { g.mode = 'drag'; h.drag(true, g.at); h.dragTo(g.px, g.py, dt, q); }
        else { g.mode = 'move'; showRing(''); h.move(g.px, g.py, dt, q, g.at); }
      } else if (g.mode === 'drag') { h.dragTo(dx, dy, dt, q); ring.style.transform = `translate(${q[0]}px,${q[1]}px)`; }
      else h.move(dx, dy, dt, q, g.at);
    } else if (tt.length >= 2 && g.two) {
      const s = pair(tt), T = g.two, dx = s.c[0] - T.c[0], dy = s.c[1] - T.c[1];
      T.way += Math.hypot(dx, dy) + Math.abs(s.d - T.d);
      if (!g.mode) {
        const spread = Math.abs(s.d - T.d0), slid = Math.hypot(s.c[0] - T.c0[0], s.c[1] - T.c0[1]);
        if (h.pinch && spread > 18 && spread > slid * .6) g.mode = 'pinch';
        else if (slid > 10) g.mode = h.pan && h.pan() ? 'pinch' : 'scroll';
      }
      if (g.mode === 'pinch') h.pinch(s.c, s.d / (T.d || s.d), [dx, dy]);
      else if (g.mode === 'scroll') { const k = clamp(dt, 4, 60); g.v = [g.v[0] * .5 + dx / k * .5, g.v[1] * .5 + dy / k * .5]; h.scroll(dx, dy, s.c); }
      T.c = s.c; T.d = s.d;
    }
  }
  function end(e, broken) {
    if (e && e.cancelable) e.preventDefault();
    const tt = e ? e.targetTouches : [];
    if (e) for (const c of e.changedTouches) p.delete(c.identifier); else p.clear();
    if (!g) return;
    glow(tt);
    if (tt.length && !(g.mode === 'drag' && tt.length === 1)) { if (tt.length >= 2 && g.two) { const s = pair(tt); g.two.c = s.c; g.two.d = s.d; } return; }
    if (tt.length) return;
    clearTimeout(g.timer);
    const m = g, quick = now() - m.t < TAP; g = null; showRing('');
    if (m.mode === 'drag') { h.drag(false); return; }
    if (m.mode === 'pinch') { h.pinchEnd(); return; }
    if (broken) return;
    if (m.mode === 'scroll') { if (now() - m.last < 70) h.scrollEnd(m.v[0], m.v[1]); return; }
    if (m.mode === 'held') { h.tap(2, m.at, true); return; }
    if (!m.mode && quick && (m.n === 1 ? m.way <= SLOP * 1.5 : m.two && m.two.way < 18)) { buzz(); h.tap(m.n, m.at); }
  }
  let touched = -999;
  el.addEventListener('touchstart', e => { touched = now(); start(e); }, { passive: false }); el.addEventListener('touchmove', move, { passive: false });
  el.addEventListener('touchend', e => end(e, false), { passive: false }); el.addEventListener('touchcancel', e => end(e, true), { passive: false });
  /* A mouse or a trackpad on the tablet is one finger, its right button is a tap with two, its wheel is two that slide. */
  const mouse = () => { box = el.getBoundingClientRect(); return now() - touched > 800; }, one = (v, gone) => { const c = { identifier: 'mouse', clientX: v.clientX, clientY: v.clientY }; return { preventDefault() {}, targetTouches: gone ? [] : [c], changedTouches: [c] }; };
  el.addEventListener('mousedown', v => {
    if (!mouse() || v.button) return;
    v.preventDefault(); start(one(v)); const m = v => move(one(v)), u = v => { removeEventListener('mousemove', m); removeEventListener('mouseup', u); end(one(v, true), false); };
    addEventListener('mousemove', m); addEventListener('mouseup', u);
  });
  el.addEventListener('contextmenu', v => { v.preventDefault(); if (mouse()) h.tap(2, at(v)); });
  el.addEventListener('wheel', v => { v.preventDefault(); if (mouse()) h.scroll(-v.deltaX, -v.deltaY, at(v)); }, { passive: false });
  stops.push(() => end(null, true));
}

const pad = $('pad');
surface(pad, {
  move: (x, y, dt) => movePointer(x, y, dt),
  tap: (n, q) => { act(n === 1 ? 'cl' : n === 2 ? 'cr' : 'cm'); crumbs(pad, q[0], q[1], 6, n); if (on.tapped) on.tapped(q); },
  drag: d => act('bl' + (d ? 1 : 0)), dragTo: (x, y, dt) => movePointer(x, y, dt),
  scroll: (x, y) => wheel(x, y), scrollEnd: startGlide,
  seen: l => { if (on.fingers) on.fingers(l); }, ring: (c, q) => { if (on.held) on.held(c, q); },
});
pad.addEventListener('touchstart', () => pad.classList.add('used'), { passive: true });
on.gone = () => { stops.forEach(f => f()); stopGlide(); mods.clear(); showMods(); };
on.away = () => { stops.forEach(f => f()); stopGlide(); };
