/* ---- the touchpad: a quiet night over the town. The finger leaves sparks, a tap drops crumbs, and the mouse at the bottom loves crumbs ---- */
function Yard(box, unit, scene) {
  const cv = document.createElement('canvas'), x = cv.getContext('2d'), me = this; cv.id = 'px-pad'; box.appendChild(cv);
  let w = 1, h = 1, U = 2, fingers = [], sparks = [], crumbs = [], hold = null, last = 0, beat = 0; const P_ = pulse(tick);
  const M = { x: 20, dir: 1, mode: 'sit', since: 0, want: null, step: 0 };
  const HEAT = ['#fff4dc', '#ffe08a', '#ffc35f', '#ff8f66', '#e2566f', '#94387f', '#4a3390'];
  me.size = () => { U = unit(); const r = box.getBoundingClientRect(); w = Math.ceil(r.width / U); h = Math.ceil(r.height / U); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } cv.style.width = w * U + 'px'; cv.style.height = h * U + 'px'; const f = roomy() ? h - 3 : scene().road - Math.round(r.top / U) + 3; if (f !== me.floor) { me.floor = f; crumbs.forEach(c => { c.on = 0; c.vy = 0; if (c.y > f) c.y = f - 2; }); } go(); };      // what has fallen falls on when the floor is lower than before
  me.fingers = l => {
    const n = l.map(q => [q[0] / U, q[1] / U]); n.forEach((q, i) => { const o = fingers[i], d = o ? Math.hypot(q[0] - o[0], q[1] - o[1]) : 0; if (o && d >= 1.5) for (let k = 0; k < Math.min(14, d / 2.5); k++) { const u = k / (d / 2.5); sparks.push({ x: o[0] + (q[0] - o[0]) * u + Math.random() * 2 - 1, y: o[1] + (q[1] - o[1]) * u + Math.random() * 2 - 1, t: 0, l: .45 + Math.random() * .5, z: Math.random() < .5 ? 2 : 3 }); } });
    if (n.length) M.want = n[0][0]; fingers = n; if (sparks.length > 160) sparks.splice(0, sparks.length - 160); go();
  };
  me.tapped = q => { for (let i = 0; i < 6; i++) crumbs.push({ x: q[0] / U + Math.random() * 6 - 3, y: q[1] / U, vx: Math.random() * 46 - 23, vy: -30 - Math.random() * 40, z: Math.random() < .4 ? 2 : 1, c: Math.random() < .3 ? '#7d4038' : Math.random() < .5 ? '#e8a652' : '#ffcf7d' }); if (crumbs.length > 40) crumbs.splice(0, crumbs.length - 40); go(); };
  me.held = (c, q) => { hold = c ? { at: q ? [q[0] / U, q[1] / U] : hold && hold.at, t: c === 'held' ? 1 : 0, full: c === 'held' } : null; go(); };
  me.off = () => { P_.stop(); cv.remove(); };
  const go = () => { if (P_.rests() && !document.hidden && shows('pad')) { last = now(); P_.now(); } };
  function tick(n) {
    const dt = clamp((n - last) / 1000, 0, .05); last = n; beat += dt; x.clearRect(0, 0, w, h);
    // where the finger rests the night is a little lighter
    for (const [a, b] of fingers) { x.fillStyle = '#6a4fc0'; const R = 27; for (let j = -R; j <= R; j += 1) for (let i = -R; i <= R; i += 1) { const d = Math.hypot(i, j), X = Math.round(a) + i, Y = Math.round(b) + j; if (d < R && grain(X & 3, Y & 3) < (1 - d / R) * .42) x.fillRect(X, Y, 1, 1); } }
    sparks = sparks.filter(s => (s.t += dt) < s.l); for (const s of sparks) { const u = s.t / s.l, z = u < .35 ? s.z : u < .7 ? Math.max(1, s.z - 1) : 1; x.fillStyle = HEAT[Math.min(6, Math.floor(u * 7))]; x.fillRect(Math.round(s.x - z / 2), Math.round(s.y - z / 2 + u * u * 5), z, z); }
    if (hold && hold.at) { hold.t = Math.min(1, hold.t + dt / .47); const N = 28, on = hold.full ? N : Math.floor(clamp((hold.t - .24) / .76, 0, 1) * N), c = fingers[0] || hold.at; for (let i = 0; i < N; i++) { const a = i / N * 6.283 - 1.571, X = Math.round(c[0] + Math.cos(a) * 21), Y = Math.round(c[1] + Math.sin(a) * 21); if (i < on) { x.fillStyle = hold.full ? (Math.floor(beat * 9) + i) % 4 ? '#ffc35f' : '#fff4dc' : '#ffc35f'; x.fillRect(X - 1, Y - 1, 3, 3); } else if (hold.t > .24) { x.fillStyle = '#4a3390'; x.fillRect(X, Y, 1, 1); } } }
    for (const c of crumbs) { if (c.on) continue; c.vy += 260 * dt; c.x += c.vx * dt; c.y += c.vy * dt; if (c.y >= me.floor - c.z) { c.y = me.floor - c.z; if (Math.abs(c.vy) > 60) { c.vy *= -.28; c.vx *= .5; } else { c.on = 1; c.x = clamp(c.x, 4, w - 5); } } }
    mouse_(dt); crumbs.forEach(c => { x.fillStyle = c.c; x.fillRect(Math.round(c.x), Math.round(c.y), c.z, c.z); });
    const busy = fingers.length || sparks.length || crumbs.length || hold || M.mode === 'run' || M.mode === 'eat'; if (!shows('pad') || document.hidden) return; if (busy) P_.now(); else if (!calmly()) P_.later(240);
  }
  function mouse_(dt) {
    const food = crumbs.filter(c => c.on).sort((a, b) => Math.abs(a.x - M.x) - Math.abs(b.x - M.x))[0], bed = w - 80 - 58, to = food ? food.x : fingers.length && M.want !== null ? M.want : M.x > bed && M.mode !== 'eat' ? bed - 1 : null, d = to === null ? 0 : to - M.x;      // with nothing to do it does not stand in front of the one who sleeps
    M.since += dt;
    if (M.mode === 'eat') { if (M.since > .55) { M.mode = 'sit'; M.since = 0; } } else if (food && Math.abs(d) < 4) { crumbs.splice(crumbs.indexOf(food), 1); for (const c of crumbs.filter(c => c.on && Math.abs(c.x - M.x) < 7)) crumbs.splice(crumbs.indexOf(c), 1); M.mode = 'eat'; M.since = 0; }
    else if (Math.abs(d) > (food || to === bed - 1 ? 1 : 16)) { M.mode = 'run'; M.dir = Math.sign(d); M.x += M.dir * Math.min(Math.abs(d), (food ? 92 : 70) * dt); M.step += dt * 13; M.since = 0; } else if (M.mode === 'run') { M.mode = 'sit'; M.since = 0; }
    M.x = clamp(M.x, 16, w - 16); const sleep = M.mode === 'sit' && M.since > 14, s = M.mode === 'run' ? cast('free' + (Math.floor(M.step) & 3), () => plainMouse(Math.floor(M.step) & 3)) : M.mode === 'eat' ? cast('eat' + (Math.floor(M.since * 12) & 1), () => plainMouse(0, 'open', Math.floor(M.since * 12) & 1 ? 1 : 2)) : sleep ? cast('nap', () => plainMouse(0, 'shut', 1)) : (Math.floor(beat * 4) % 15 === 0 ? cast('wink', () => plainMouse(0, 'shut', 1)) : cast('sit', () => plainMouse(0, 'open', 1)));
    const c = shown(s), X = Math.round(M.x - 17), Y = me.floor - 22; x.save(); if (M.dir < 0) { x.translate(X * 2 + 34, 0); x.scale(-1, 1); } x.drawImage(c, X, Y); x.restore();
    if (sleep) { const u = beat * .35 % 1; x.fillStyle = '#cfc2f2'; const X2 = Math.round(M.x + M.dir * 12 + u * 6 * M.dir), Y2 = Math.round(Y - 2 - u * 12); x.globalAlpha = u > .8 ? .4 : .9; x.fillRect(X2, Y2, 4, 1); x.fillRect(X2 + 2, Y2 + 1, 1, 1); x.fillRect(X2 + 1, Y2 + 2, 1, 1); x.fillRect(X2, Y2 + 3, 4, 1); x.globalAlpha = 1; }
  }
}
/* the mouse without its harness. dip: the head goes down to the crumb */
const plainMouse = (i, face, still) => { const s = mouse(i, face === 'open' ? 'run' : face || 'run', still, 1); return still === 2 ? new Pic(s.w, s.h).b(s, 0, 1) : s; };
