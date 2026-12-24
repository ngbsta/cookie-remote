/* ---- the cast ---- */
ink('cast', { ol: '#351a2e', c1: '#8e4a2f', c2: '#c17a3f', c3: '#e8a652', c4: '#ffcf7d', c5: '#ffe9b4', h1: '#4c2130', h2: '#7d4038', h3: '#c08067', wh: '#fff7e8', sr: '#f0485f', sd: '#a9264d', lg: '#6b3a35',
  gl: '#d8f1ff', ge: '#8fc4ea', gm: '#fffaf1', gn: '#ded5ee', go: '#b7acd9', st: '#ff5f6b', m1: '#5f5789', m2: '#9b91c0', m3: '#c9c1e2', mp: '#ff9db4', ey: '#1b1030', tn: '#ffcf5a', td: '#c98a35', te: '#8a5230', w1: '#57d6a6', w2: '#2b8f7d', rp: '#e6dcff', zz: '#cfe0ff' });
const K = PXC;
/* The cookie itself, 26 pixels across: the logo's cookie, bite at the upper right. look: open, blink, shut, glad, wide */
function dough(look = 'open') {
  const s = new Pic(28, 28), cx = 14, cy = 14, R = 12.6, bite = [[22.6, 4.6, 4.3], [17.4, .6, 3.1], [27.2, 9.8, 3.2]];
  const inB = (x, y, m = 0) => bite.some(([a, b, r]) => Math.hypot(x - a, y - b) < r + m);
  s.f(0, 0, 28, 28, (x, y) => {
    const d = Math.hypot(x - cx, y - cy); if (d > R || inB(x, y)) return 0;
    if (inB(x, y, 1.25)) return K.c5;
    const l = (-(x - cx) * .55 - (y - cy) * .84) / R, e = d / R;
    if (e > .90) return l > .35 ? K.c4 : l > -.25 ? K.c2 : K.c1;
    if (e > .78) return l > .5 ? K.c5 : l > .05 ? K.c4 : l > -.45 ? K.c3 : K.c2;
    return l > .34 && e > .52 ? K.c4 : l < -.5 && e > .6 ? K.c2 + 0 || K.c2 : K.c3;
  });
  // dimples and chunks of chocolate, where the logo has them
  for (const [x, y, c] of [[9, 7, K.c4], [10, 7, K.c4], [15, 22, K.c4], [21, 20, K.c2], [6, 17, K.c4], [12, 18, K.c2], [13, 18, K.c2], [11, 12, K.c4], [12, 12, K.c4], [8, 14, K.c2], [14, 6, K.c2], [17, 20, K.c4], [18, 20, K.c4], [10, 24, K.c1], [5, 13, K.c5]]) s.p(x, y, c);
  const chunk = (x, y, q) => s.s(q, { a: K.h1, b: K.h2, c: K.h3 }, x, y);
  chunk(9, 3, 'bba./caaa/baaa/.aa.'); chunk(4, 9, '.ba/caaa/baaa/.aa'); chunk(7, 20, 'bcb./baaa/.aaa'); chunk(16, 22, '.ba/baaa/.aa'); chunk(4, 16, 'ca/aa'); chunk(13, 8, 'ca/aa'); chunk(22, 18, 'ba/aa/a.');
  // the face: two more drops of chocolate, looking where it runs
  const eye = x => look === 'open' || look === 'wide' ? s.s(look === 'wide' ? 'aa/ga/aa/aa' : 'ga/aa/aa', { a: K.ey, g: K.wh }, x, look === 'wide' ? 11 : 12) : look === 'glad' ? s.s('.a./a.a', { a: K.ey }, x - 1, 13) : s.r(x - (look === 'shut' ? 1 : 0), 14, look === 'shut' ? 3 : 2, 1, K.ey);
  eye(15); eye(20);
  if (look === 'wide') s.s('aa/aa', { a: K.ey }, 18, 17); else if (look === 'shut') s.p(18, 17, K.ey); else s.s('a..a/.aa.', { a: K.ey }, 17, 16);
  return s.edge(K.ol);
}
/* legs: hip, then a foot somewhere on its round. a: 0..1, the foot is on the ground during the first half */
function leg(s, hx, hy, ground, a, far, reach = 7, lift = 6) {
  a = (a % 1 + 1) % 1; const on = a < .5, u = on ? a / .5 : (a - .5) / .5, fx = Math.round(hx + (on ? reach - 2 * reach * u : -reach + 2 * reach * (.5 - .5 * Math.cos(Math.PI * u)))), up = on ? 0 : Math.round(Math.sin(Math.PI * u) * lift), fy = ground - up;
  const kx = Math.round((hx + fx) / 2 + (on ? .6 : 2.2)), ky = Math.round((hy + fy - 2) / 2 + (on ? 0 : -1)), c = far ? K.ol : K.lg;
  for (const d of [0, 1]) { s.l(hx + d, hy, kx + d, ky, c); s.l(kx + d, ky, fx + d, fy - 2, c); }
  const tip = !on && u < .55, m = far ? { a: K.sd, b: K.ol, w: K.go } : { a: K.sr, b: K.sd, w: K.wh };
  if (tip) s.s('.a../aab./aaab/.ww.', m, fx - 2, fy - 4); else s.s('.aa../aaaa./aaaab/wwwww', m, fx - 1, fy - 3);
}
const RUN = 8;
/* leaning into it: the upper part goes ahead */
function lean(b, n = 1) { const t = new Pic(b.w + 2 * n, b.h); for (let y = 0; y < b.h; y++) for (let x = 0; x < b.w; x++) t.d[y * t.w + x + n + Math.round((.5 - y / (b.h - 1)) * 2 * n)] = b.d[y * b.w + x]; return t; }
function runner(i, look = 'open') {
  const s = new Pic(34, 40), a = i / RUN, bob = [0, 1, 1, 0, 0, 1, 1, 0][i], g = 39;
  leg(s, 14, 27 + bob, g, a + .5, true); s.b(lean(dough(look)), 3, bob + 1); leg(s, 17, 27 + bob, g, a, false); return s;
}
/* standing and getting its breath back */
function stander(i, look = 'open') { const s = new Pic(34, 40), b = [2, 2, 3, 3][i], g = 39; for (const [x, far] of [[13, 1], [19, 0]]) { const c = far ? K.ol : K.lg; s.r(x, 27, 2, 9, c); s.s('.aa../aaaa./aaaab/wwwww', far ? { a: K.sd, b: K.ol, w: K.go } : { a: K.sr, b: K.sd, w: K.wh }, x - 1, g - 3); } s.b(dough(look), 3, b); return s; }
/* a wheel of its own: legs in, eyes shut, a quarter at a time */
function wheel4(i) { const s = new Pic(34, 40), b = new Pic(32, 32).b(dough('blink'), 2, 2); return s.b(i & 1 ? tilt(b).turn(i >> 1) : b.turn(i >> 1), 1, 9); }
/* an eighth of a turn, from a picture four times as fine */
function tilt(b, ang = Math.PI / 4) { const t = new Pic(b.w, b.h), c = b.w / 2, co = Math.cos(ang), si = Math.sin(ang); t.f(0, 0, b.w, b.h, (x, y) => { const dx = x - c, dy = y - c; return b.at(Math.floor(c + dx * co + dy * si), Math.floor(c - dx * si + dy * co)); }); return t; }
/* the mouse pulls: bent forward, 4 steps. face: run, back (looks behind), shut */
function mouse(i, face = 'run', still, free) {
  const s = new Pic(34, 22), bob = still ? 0 : i & 1, y = 1 + bob;
  const legs = still ? [[9, 12], [19, 22]] : [[[6, 13], [18, 24]], [[9, 10], [19, 22]], [[13, 6], [23, 17]], [[10, 9], [22, 19]]][i];
  legs[0].forEach((x, k) => { s.l(10, 15 + y, x, 19, k ? K.m2 : K.m1).r(x, 20, 2, 1, K.mp); }); legs[1].forEach((x, k) => { s.l(20, 15 + y, x, 19, k ? K.m2 : K.m1).r(x, 20, 2, 1, K.mp); });
  // tail: a wave behind it
  [[5, 14], [3, 14], [2, 13], [1, 11], [1, 9], [2, 7], [3, 6]].forEach(([x, q], k) => s.p(x + (k > 3 ? [0, 1, 0, -1][i] : 0), q + y, K.mp).p(x + (k > 3 ? [0, 1, 0, -1][i] : 0), q + y - 1, K.mp));
  s.o(21.8, 5 + y, 3.1, 3.4, K.m1).o(21.9, 5.4 + y, 1.7, 2, K.sd);                      // far ear
  s.o(12.5, 12.6 + y, 8.2, 5.4, K.m2).o(21.8, 11.4 + y, 6, 5.1, K.m2).g([[25, 8.6 + y], [30.5, 12 + y], [30, 14 + y], [24, 16 + y]], K.m2);
  s.f(3, 0, 28, 22, (a, b, m, n) => { const c = s.at(m, n); if (c !== K.m2) return 0; const u = b - y; return u > 14.6 + (a > 20 ? .6 : 0) && a < 27 ? K.m3 : u < 8.4 && a < 17 ? K.m3 : u > 13.6 && a < 7 ? K.m1 : 0; });
  s.o(17, 5.2 + y, 4.1, 4.2, K.m2).o(17.2, 5.7 + y, 2.6, 2.8, K.mp).p(15, 3 + y, K.m3).p(16, 2 + y, K.m3);      // near ear
  if (face === 'back') s.r(18, 10 + y, 2, 3, K.ey).p(18, 10 + y, K.wh); else if (face === 'shut') s.r(23, 11 + y, 3, 1, K.ey); else s.r(24, 10 + y, 2, 3, K.ey).p(24, 10 + y, K.wh);
  s.r(30, 11 + y, 2, 2, K.mp).p(27, 14 + y, K.m1).p(28, 14 + y, K.m1);
  s.edge(K.ol); if (!free) s.r(14, 8 + y, 1, 9, K.st); return s;                                       // the harness
}
/* the glass on its cart: a sardine tin on four buttons. slosh: -1..1, guest: the cookie has made it */
function cart(slosh, spin, guest) {
  const s = new Pic(46, 52), top = 17, x0 = 7, w = 31, H = 26, L = b => x0 + 1.5 * (b - top) / H, R = b => x0 + w - 1.5 * (b - top) / H, lv = a => top + (guest ? 1.5 : 3.5) + slosh * ((a - x0) / w - .5) * 5;
  if (guest) s.b(guest, 8, 0);
  s.f(x0, top, w, H, (a, b, i, j) => { const l = L(b), r = R(b); if (a < l || a > r) return 0; if (a < l + 1.4 || a > r - 1.4) return K.ge; if (b > top + H - 2) return K.gl; if (b < lv(a)) return guest && s.at(i, j) ? 0 : a < l + 3.2 ? K.gl : 0; return b < lv(a) + 1.2 ? K.wh : a > r - 5 ? K.gn : a < l + 3 ? K.wh : K.gm; });
  if (!guest) s.r(x0, top - 1, w, 1, K.ge).r(x0 + 1, top - 2, w - 2, 1, K.gl); else s.r(x0, top - 1, 2, 1, K.ge).r(x0 + w - 2, top - 1, 2, 1, K.ge);
  s.r(x0 + 4, top + 8, 1, 9, K.gl).r(x0 + 4, top + 19, 1, 2, K.gl);
  const sx = guest ? 37 : 28; for (let i = 2; i < (guest ? 17 : 18); i++) s.r(sx + Math.round((16 - i) * .28), i, 2, 1, (i >> 1) % 2 ? K.wh : K.st); s.r(sx + 4, 1, 5, 2, K.st).r(sx + 6, 1, 2, 2, K.wh);
  s.r(1, 42, 44, 1, K.tn).r(0, 43, 46, 2, K.tn).r(1, 45, 44, 2, K.td).r(2, 47, 42, 1, K.te).r(4, 44, 9, 1, K.wh).r(16, 45, 13, 1, K.te).r(40, 43, 4, 1, K.wh);
  for (const x of [5, 33]) { s.o(x + 4, 48, 4, 4, K.w1); s.f(x, 44, 8, 8, (a, b) => { const d = Math.hypot(a - x - 4, b - 48); return d > 3 && d <= 4.1 && a + b > x + 52 ? K.w2 : 0; }); for (const [a, b] of spin & 1 ? [[2, 2], [5, 5], [2, 5], [5, 2]] : [[3, 2], [3, 5], [2, 3], [5, 3]]) s.p(x + a, 44 + b, K.ol); }
  return s.edge(K.ol);
}
/* asleep on the counter, one shoe off */
function sleeper(i) { const s = new Pic(40, 32); s.r(27, 26, 7, 2, K.lg).r(26, 28, 8, 2, K.ol).s('.aa../aaaa./aaaab/wwwww', { a: K.sr, b: K.sd, w: K.wh }, 33, 26).s('.aa../aaaa./aaaab/wwwww', { a: K.sd, b: K.ol, w: K.go }, 31, 28); s.b(tilt(new Pic(32, 32).b(dough('shut'), 2, 2), -.32), 1, i ? 1 : 0); return s; }
/* ---- the cookie in other sizes: beside the title, on the knobs, on the volume, and large ---- */
/* q across, any size. broken: a big piece is gone */
function disc(q, broken) {
  const s = new Pic(q + 2, q + 2), c = (q + 2) / 2, R = q / 2, big = q > 40, B = broken ? [[.6, -.68, .5], [.97, -.02, .44], [.1, -1.02, .32]] : [[.66, -.72, .345], [.26, -1.03, .25], [1.02, -.32, .255]];
  const inB = (x, y, m = 0) => B.some(([a, b, r]) => Math.hypot(x - c - a * R, y - c - b * R) < r * R + m), edge = big ? 1.6 : 1.1;
  s.f(0, 0, q + 2, q + 2, (x, y, i, j) => {
    const dx = (x - c) / R, dy = (y - c) / R, d = Math.hypot(dx, dy); if (d > 1 || inB(x, y)) return 0;
    if (inB(x, y, edge)) return K.c5;
    const l = -dx * .55 - dy * .84, g = big ? (grain(i, j) - .5) * .16 : 0;
    if (d > .93) return l > .35 ? K.c4 : l > -.25 ? K.c2 : K.c1; if (d > .82) return l + g > .5 ? K.c5 : l + g > .05 ? K.c4 : l + g > -.45 ? K.c3 : K.c2;
    return l + g > .34 && d + g > .55 ? K.c4 : l + g < -.42 && d > .5 ? K.c2 : K.c3;
  });
  if (big) {
    const chunk = (u, v, z) => { const a = c + u * R, b = c + v * R, w = z * R; if (inB(a, b, w * .7)) return; s.f(a - w - 1, b - w - 1, w * 2 + 3, w * 2 + 3, (x, y) => { const X = (x - a) / w, Y = (y - b) / w, m = Math.abs(X) + Math.abs(Y) * .8; if (Math.abs(X) > .95 || Math.abs(Y) > .82 || m > 1.35) return 0; return Y < -.42 && X < .3 ? K.h3 : X < -.3 || Y < -.1 && X < .5 ? K.h2 : K.h1; }); };
    for (const [u, v, z] of [[-.3, -.66, .15], [-.68, -.2, .13], [.02, -.16, .16], [.5, .3, .15], [-.42, .32, .14], [.08, .62, .14], [-.74, .22, .07], [.3, .06, .07], [-.12, .3, .06], [.62, .62, .07], [-.05, -.42, .06], [-.45, .68, .07], [.36, -.28, .06]]) chunk(u, v, z);
    for (const [u, v] of [[-.5, -.42], [.22, .34], [-.2, .05], [.72, .1], [-.28, .52], [.34, .8]]) { const a = Math.round(c + u * R), b = Math.round(c + v * R); if (!inB(a, b, 2)) s.r(a, b, 3, 1, K.c2).r(a, b + 1, 3, 1, K.c4); }
    if (broken) for (const [u, v, w] of [[.74, -.62, 4], [.93, -.12, 3], [.5, -.86, 2], [.8, .2, 2]]) { const a = Math.round(c + u * R), b = Math.round(c + v * R); s.r(a, b, w, w, K.c3).r(a, b, w, 1, K.c5).r(a, b + w - 1, w, 1, K.c2); }
  } else for (const [u, v, w, h] of q > 20 ? [[-.32, -.62, 4, 3], [-.7, -.14, 3, 3], [.02, -.1, 4, 3], [.44, .36, 3, 3], [-.4, .36, 4, 3], [.1, .66, 3, 2]] : [[-.42, -.55, 2, 2], [-.02, -.02, 2, 2], [-.62, .16, 2, 2], [.42, .42, 2, 2], [-.1, .58, 2, 2]]) { const a = Math.round(c + u * R - w / 2 + .5), b = Math.round(c + v * R - h / 2 + .5); s.r(a, b, w, h, K.h1).p(a, b, K.h2); }
  return s.edge(K.ol);
}
const tiny = q => disc(q - 2);
/* the one that is held until it is gone */
function eaten(q, n) {
  const s = disc(q - 2), c = q / 2, R = q / 2; if (!n) return s;
  if (n === 4) { const t = new Pic(q, q); for (const [x, y, w] of [[.4, .72, 2], [.55, .6, 1], [.3, .55, 1], [.62, .76, 2], [.5, .82, 1], [.7, .6, 1]]) t.r(Math.round(x * q), Math.round(y * q), w, w, K.c3); return t.edge(K.ol); }
  const B = [[], [[1.02, -.1, .42], [.62, .5, .3]], [[.8, -.2, .56], [.35, .55, .46], [.2, -.8, .34]], [[.5, -.4, .8], [.35, .6, .62], [-.3, -.95, .3]]][n], t = s.copy();
  t.f(0, 0, q, q, (x, y) => B.some(([a, b, r]) => Math.hypot(x - c - a * R, y - c - b * R) < r * R) ? 255 : 0); for (let i = 0; i < t.d.length; i++) if (t.d[i] === 255 || t.d[i] === K.ol) t.d[i] = 0;
  for (let y = 0; y < q; y++) for (let x = 0; x < q; x++) if (t.at(x, y) && B.some(([a, b, r]) => Math.hypot(x + .5 - c - a * R, y + .5 - c - b * R) < r * R + 1.1)) t.p(x, y, K.c5); return t.edge(K.ol);
}
/* a quarter more with every bite less. 0: only the empty place */
function bites(n) {
  const s = new Pic(11, 11), full = disc(9); if (!n) { s.f(0, 0, 11, 11, (x, y) => { const d = Math.hypot(x - 5.5, y - 5.5); return d < 5 && d > 3.9 ? K.m1 : 0; }); return s; }
  s.b(full, 0, 0); if (n < 4) { const B = { 3: [[9.8, 2.6, 3.5]], 2: [[9.4, 2, 4], [10.2, 7.8, 4]], 1: [[8.4, 1.6, 4.9], [8.8, 8.4, 4.6], [8, 5, 3.4]] }[n]; const cut = (x, y, m) => B.some(([a, b, r]) => Math.hypot(x - a, y - b) < r + m); for (let y = 0; y < 11; y++) for (let x = 0; x < 11; x++) { if (cut(x + .5, y + .5, 0)) s.p(x, y, 0); else if (s.at(x, y) && s.at(x, y) !== K.ol && cut(x + .5, y + .5, 1)) s.p(x, y, K.c5); } }
  return s;
}
/* what waits at the end of the bar */
function glassMark() { const s = new Pic(13, 17); s.g([[1, 5], [12, 5], [11, 16], [2, 16]], K.ge).g([[2, 6], [11, 6], [10, 15], [3, 15]], K.gm).r(8, 7, 2, 8, K.gn).r(1, 4, 11, 1, K.gl).r(7, 0, 1, 5, K.st).r(7, 2, 1, 1, K.wh).r(8, 0, 2, 1, K.st); return s.edge(K.ol); }
