/* ---- the city on the kitchen counter ---- */
ink('mid', { cA: '#f6e6cc', cB: '#dcc3a0', cC: '#a88a74', rA: '#e0584f', rB: '#a13744', tA: '#48a89c', tB: '#2a7074', sA: '#dfe6f0', sB: '#a4aec4', sC: '#6c7694', wA: '#c08850', wB: '#855539', yA: '#f0bf55', yB: '#bd8237', gA: '#9accd8', gB: '#5f94ac', nA: '#6fa05a', nB: '#46713f', dk: '#3d3454' });
ink('far', { fA: '#8d88b4', fB: '#a6a0c8' });
ink('back', { bA: '#8d88b4' });
ink('ground', { eA: '#ffdca2', eB: '#d9935a', eC: '#a86245', eD: '#6d3a3c', eE: '#43233a', eF: '#1f1136' });
ink('near', { nW: '#eef2fa', nS: '#a9b3cc', nD: '#5c6484', nB2: '#fff3c4', nY: '#ffd977', sg: '#fbf4ee', sh: '#cfc3dc' });
ink('blimp', { zA: '#f7cf86', zB: '#e0a052', zC: '#b06f39', zD: '#7a4630', zF: '#6dbb62', zG: '#3f8553', zR: '#f0554f', zK: '#1c1330', zL: '#3a2c5c', zW: '#fff2d0' });
ink('lamp', { L0: '#ffd684', L1: '#ffc062', L2: '#ffe6a6', L3: '#ff9f5a', LR: '#ff4f5e', LG: '#ffe9b0' });
const rnd = seed => { let s = seed >>> 0 || 1; const f = () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; f.i = (a, b) => a + Math.floor(f() * (b - a + 1)); f.of = l => l[Math.floor(f() * l.length)]; return f; };
const LAMPS = [K.L0, K.L1, K.L2, K.L3];
/* windows: every one belongs to one of four households that go to bed at their own time */
const panes = (s, R, x, y, cols, rows, dx, dy, w = 2, h = 2) => { for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) { if (R() < .16) { s.r(x + i * dx, y + j * dy, w, h, K.dk); continue; } s.r(x + i * dx, y + j * dy, w, h, R.of(LAMPS)); } };
const HOUSE = {
  carton(R) {               // milk carton
    const h = R.i(38, 54), s = new Pic(26, h + 11), red = R() < .5, A = red ? K.rA : K.tA, B = red ? K.rB : K.tB, y = 11;
    s.r(0, y, 18, h, K.cA).r(18, y, 8, h, K.cC).r(0, y, 1, h, K.cB);
    s.g([[0, y], [2, y - 7], [18, y - 7], [18, y]], K.cB).g([[18, y], [18, y - 7], [26, y]], K.cC).r(2, y - 11, 17, 4, K.cA).r(2, y - 8, 17, 1, K.cC).r(19, y - 11, 1, 4, K.cB);
    const b = y + Math.round(h * .52); s.f(0, b - 2, 26, 11, (a, q, i, j) => { const u = b + 1.5 * Math.sin(a / 18 * 6.28); return q > u && q < u + 7 ? (i < 18 ? A : B) : 0; });
    panes(s, R, 3, y + 4, 4, Math.floor((b - y - 5) / 5), 4, 5); panes(s, R, 3, b + 11, 4, Math.max(0, Math.floor((y + h - b - 12) / 5)), 4, 5); panes(s, R, 20, y + 5, 2, Math.floor((h - 8) / 7), 3, 7, 1, 2); return s;
  },
  grater(R) {               // the tallest tower in town
    const h = R.i(48, 60), s = new Pic(26, h + 9), y = 9, W = t => 8 + 4.5 * t;
    for (const [q, c] of [[0, K.sB], [1, K.sA]]) s.l(9 - q + 1, y, 9 + 1, 3, c); s.r(9, 1, 8, 2, K.dk).r(8, 2, 1, 7, K.dk).r(17, 2, 1, 7, K.dk).r(9, 1, 8, 1, K.sC);
    s.f(0, y, 26, h, (a, b) => { const t = (b - y) / h, w = W(t), d = (a - 13) / w; return Math.abs(d) > 1 ? 0 : d > .62 ? K.sC : d < -.86 ? K.sA : K.sB; });
    s.r(5, y, 16, 1, K.sA); for (let j = 0; j < Math.floor((h - 8) / 4); j++) { const t = (j * 4 + 5) / h, w = W(t) * .62 - 1, n = Math.floor(w * 2 / 4) + 1; for (let i = 0; i < n; i++) { const x = Math.round(12 - w + i * 4 + (j & 1 ? 2 : 0)); if (x < 13 + w * .75) s.r(x, y + 4 + j * 4, 2, 1, R() < .22 ? K.dk : R.of(LAMPS)).p(x, y + 5 + j * 4, K.sC); } } return s;
  },
  moka(R) {                 // the power station
    const s = new Pic(34, 46); s.g([[4, 45], [26, 45], [23, 27], [7, 27]], K.sB).g([[4, 45], [8, 45], [10, 27], [7, 27]], K.sA).g([[21, 45], [26, 45], [23, 27], [19, 27]], K.sC).r(6, 24, 18, 3, K.sC).r(6, 24, 18, 1, K.sA);
    s.g([[8, 24], [22, 24], [25, 9], [6, 9]], K.sB).g([[8, 24], [11, 24], [10, 9], [6, 9]], K.sA).g([[19, 24], [22, 24], [25, 9], [21, 9]], K.sC).g([[6, 9], [6, 15], [1, 9]], K.sA).g([[6, 9], [25, 9], [18, 4], [13, 4]], K.sC).r(13, 4, 5, 1, K.sB).r(14, 0, 3, 4, K.dk);
    s.r(25, 10, 5, 2, K.dk).r(29, 11, 3, 12, K.dk).r(28, 21, 3, 4, K.dk); panes(s, R, 12, 12, 3, 2, 3, 5, 1, 3); panes(s, R, 10, 31, 4, 2, 3, 6, 1, 3); s.steam = [2, 7]; return s;
  },
  books(R) {                // flats, one cookbook above the other
    const n = R.i(3, 5), l = [...Array(n)].map(() => [R.i(26, 36), R.i(6, 9), R.i(0, 4), R.of([['rA', 'rB'], ['tA', 'tB'], ['yA', 'yB'], ['nA', 'nB'], ['cB', 'cC']])]), h = l.reduce((a, b) => a + b[1], 0), s = new Pic(40, h); let y = h;
    for (const [w, t, x, [a, b]] of l) { y -= t; s.r(x, y, w, t, K[a]).r(x, y + t - 1, w, 1, K[b]).r(x + w - 5, y + 1, 5, t - 2, K.cB).r(x + w - 5, y + (t >> 1), 5, 1, K.cC).r(x + 2, y, 1, t, K[b]).r(x + w - 7, y, 1, t, K[b]); panes(s, R, x + 5, y + 2, Math.floor((w - 13) / 4), 1, 4, 4, 2, t > 7 ? 3 : 2); } return s;
  },
  jar(R) {                  // spaghetti, the long thin kind of house
    const h = R.i(38, 50), s = new Pic(20, h + 6), y = 6; s.r(3, 0, 14, 5, K.wA).r(3, 4, 14, 1, K.wB).r(13, 0, 4, 5, K.wB).r(4, 5, 12, 2, K.gA); s.f(0, y, 20, h, (a, b, i, j) => { const e = Math.max(0, 3 - (b - y)); return a < 1 + e || a > 19 - e ? 0 : i < 2 || i === 18 ? K.gB : j < y + 8 ? K.gA : i % 3 === 0 ? K.yB : K.yA; });
    s.r(3, y + 3, 1, h - 8, K.sA); panes(s, R, 6, y + 11, 3, Math.floor((h - 14) / 7), 4, 7, 2, 3); return s;
  },
  toaster(R) {
    const s = new Pic(40, 34), y = 10; for (const x of [9, 22]) s.f(x, 2, 11, 9, (a, b) => { const d = Math.abs(a - x - 5.5); return b < 5 && d > 5.2 - (5 - b) * .35 ? 0 : d > 4 || b < 3.4 ? K.wB : K.yA; });
    s.f(0, y, 40, 22, (a, b) => { const e = b - y < 6 ? 6 - Math.sqrt(Math.max(0, 36 - (6 - b + y) ** 2)) : 0; return a < 1 + e || a > 39 - e ? 0 : b < y + 1.2 ? K.sA : a < 5 ? K.rA : a > 34 ? K.rB : K.sB; }); s.r(8, y, 24, 1, K.dk).r(5, y + 3, 30, 1, K.sA).r(3, 32, 5, 2, K.dk).r(32, 32, 5, 2, K.dk).r(38, y + 7, 2, 4, K.dk); panes(s, R, 9, y + 7, 6, 2, 4, 6, 2, 3); return s;
  },
  kettle(R) {
    const s = new Pic(38, 36); s.f(4, 10, 28, 25, (a, b) => { const u = (b - 10) / 25, w = 8 + 5.5 * Math.sin(Math.min(1, u * 1.15) * 1.57), d = (a - 17) / w; return Math.abs(d) > 1 ? 0 : d < -.72 ? K.sA : d > .45 ? K.tB : K.tA; }).r(4, 34, 27, 1, K.dk).r(11, 8, 13, 2, K.tB).r(15, 5, 5, 3, K.dk);
    s.g([[28, 24], [30, 28], [38, 15], [35, 13]], K.tB).r(7, 1, 20, 2, K.dk).r(6, 2, 2, 9, K.dk).r(26, 2, 2, 9, K.dk); panes(s, R, 11, 16, 3, 2, 5, 7, 2, 3); s.steam = [36, 11]; return s;
  },
  shaker(R) { const h = R.i(20, 28), p = R() < .5, s = new Pic(14, h); s.f(0, 0, 14, 8, (a, b) => Math.hypot((a - 7) / 6, (b - 8) / 7.5) < 1 ? a > 9 ? K.sC : a < 4 ? K.sA : K.sB : 0); for (const x of [5, 7, 9]) s.p(x, 3, K.dk); s.g([[1, h], [13, h], [12, 8], [2, 8]], p ? K.wB : K.gA).r(2, 8, 10, 1, K.sC); s.g([[1, h], [13, h], [13, h * .5], [1, h * .5]], p ? K.dk : K.cA); panes(s, R, 4, 11, 2, Math.floor((h - 13) / 5), 4, 5); return s; },
  cereal(R) {
    const h = R.i(36, 48), s = new Pic(30, h), a = R() < .5; s.r(0, 0, 23, h, a ? K.yA : K.rA).r(23, 0, 7, h, a ? K.yB : K.rB).r(0, 0, 23, 1, K.cA); s.o(11.5, 13, 7.4, 7.4, a ? K.rA : K.yA).o(11.5, 14, 5.6, 5, K.cA).r(4, 13, 15, 2, a ? K.rA : K.yA).f(5, 15, 14, 6, (x, y) => Math.hypot((x - 11.5) / 6, (y - 15) / 5) < 1 ? K.tA : 0);
    panes(s, R, 3, 25, 5, Math.floor((h - 26) / 5), 4, 5); panes(s, R, 25, 5, 1, Math.floor((h - 8) / 8), 3, 8, 3, 3); return s;
  },
  cups(R) { const n = R.i(3, 4), s = new Pic(24, n * 10 + 1), C = [['cA', 'cC'], ['tA', 'tB'], ['rA', 'rB'], ['yA', 'yB']]; for (let i = 0; i < n; i++) { const y = s.h - 10 * (i + 1), [a, b] = C[(i + R.i(0, 3)) % 4]; s.g([[1, y + 10], [18, y + 10], [16, y], [3, y]], K[a]).g([[14, y + 10], [18, y + 10], [16, y], [13, y]], K[b]).r(1, y + 9, 17, 1, K[b]); s.r(17, y + 3, 5, 1, K[b]).r(21, y + 3, 1, 5, K[b]).r(18, y + 7, 4, 1, K[b]); panes(s, R, 5, y + 3, 3, 1, 3, 5, 2, 3); } return s; },
  whisk(R) {                // the radio tower
    const s = new Pic(18, 62); s.r(7, 34, 4, 28, K.sB).r(7, 34, 1, 28, K.sA).r(10, 34, 1, 28, K.sC).r(6, 32, 6, 3, K.sC).r(6, 60, 6, 2, K.dk);
    for (const k of [8, 4.6, 1.3]) for (let y = 4; y < 33; y++) { const t = (y - 4) / 29, w = k * Math.sin(Math.min(1, (1 - t) * 1.0 + .03) ** .72 * Math.PI * .92 + .12) ** .8 || 0; s.p(8.5 - w, y, K.sA); s.p(9.5 + w, y, K.sC); } s.r(7, 3, 4, 1, K.sA).r(8, 0, 2, 3, K.LR); for (const y of [40, 47, 54]) s.r(8, y, 2, 2, R.of(LAMPS)); return s;
  },
  blender(R) {
    const s = new Pic(28, 50); s.g([[2, 50], [22, 50], [19, 38], [5, 38]], K.rA).g([[17, 50], [22, 50], [19, 38], [15, 38]], K.rB).o(12, 45, 2.6, 2.6, K.cA).r(12, 43, 1, 2, K.dk).r(4, 36, 16, 2, K.dk); s.f(0, 5, 24, 31, (a, b) => { const w = 6.5 + (36 - b) / 31 * 3.6, d = a - 12; return Math.abs(d) > w ? 0 : d < -w + 1.4 ? K.sA : d > w - 1.6 ? K.gB : K.gA; });
    s.r(2, 3, 20, 2, K.dk).r(8, 0, 8, 3, K.dk).r(22, 9, 4, 2, K.gB).r(25, 10, 2, 15, K.gB).r(20, 24, 6, 2, K.gB); panes(s, R, 5, 8, 4, 5, 4, 5, 2, 3); return s;
  },
  bottle(R) { const h = R.i(44, 56), s = new Pic(16, h); s.r(6, 0, 4, 4, K.wA).r(9, 0, 1, 4, K.wB).r(5, 4, 6, 2, K.nB); s.f(0, 5, 16, h - 5, (a, b) => { const u = b - 5, w = u < 10 ? 2.6 : u < 17 ? 2.6 + (u - 10) / 7 * 4.6 : 7.2, d = a - 8; return Math.abs(d) > w ? 0 : d < -w + 1.4 ? K.gA : d > w * .5 ? K.nB : K.nA; }); s.r(1, h - 22, 14, 12, K.cA).r(11, h - 22, 4, 12, K.cC); panes(s, R, 3, h - 19, 3, 2, 4, 5, 2, 3); panes(s, R, 5, 24, 2, Math.max(0, Math.floor((h - 50) / 5)), 4, 5); return s; },
  bowl(R) { const s = new Pic(42, 20); s.f(0, 3, 42, 17, (a, b) => { const d = Math.hypot((a - 21) / 20.5, (b - 20) / 17); return d > 1 ? 0 : a < 8 ? K.cA : a > 31 ? K.cC : K.cB; }).r(15, 1, 12, 3, K.cC).r(15, 1, 12, 1, K.cA).f(0, 11, 42, 3, (a, b) => Math.hypot((a - 21) / 20.5, (b - 20) / 17) < 1 ? a > 31 ? K.tB : K.tA : 0); panes(s, R, 9, 15, 7, 1, 4, 5, 2, 3); return s; },
};
/* one round of streets. Every film has a town of its own, it grows from the title */
function town(seed, W) {
  const R = rnd(seed), H = 72, s = new Pic(W, H), names = Object.keys(HOUSE); let x = 0, last = '', deck = []; s.steam = []; s.beacon = [];
  while (x < W) {
    if (!deck.length) { deck = names.slice(); for (let i = deck.length - 1; i; i--) { const j = R.i(0, i); [deck[i], deck[j]] = [deck[j], deck[i]]; } }
    let n = deck.pop(); if (n === last) n = names[(names.indexOf(n) + 3) % names.length]; last = n;
    const b = HOUSE[n](R), gap = R.i(1, 7); if (x + b.w > W) { if (W - x < 12) break; const c = HOUSE[W - x < 18 ? 'shaker' : W - x < 26 ? 'jar' : 'cups'](R); if (x + c.w <= W) s.b(c, x, H - c.h); break; }
    const o = new Pic(b.w + 2, b.h + 1).b(b, 1, 1).edge(K.dk); s.b(o, x - 1, H - o.h); if (b.steam) s.steam.push([x + b.steam[0], H - b.h + b.steam[1]]); x += b.w + gap;
  }
  return s;
}
/* farther away there are only shapes */
function skyline(seed, W, H, c, rim, low, high) {
  const R = rnd(seed), s = new Pic(W, H); let x = -4;
  while (x < W) {
    const h = R.i(low, high), w = R.i(9, 22), y = H - h, k = R.i(0, 7), put = (f, a, b, d, e, q) => { for (const o of [0, -W, W]) s[f](a + o, b, d, e, q); };
    put('r', x, y, w, h, c);
    if (k === 0) { put('o', x + w / 2, y, w / 2, w / 3, c); put('r', x + (w >> 1), y - (w / 3 | 0) - 3, 1, 4, c); } else if (k === 1) { put('r', x + 2, y - 4, w - 4, 4, c); put('r', x + 1, y - 7, w - 2, 3, c); } else if (k === 2) { const m = x + (w >> 1); put('r', m - 1, y - 14, 3, 14, c); put('r', m - 3, y - 17, 7, 4, c); } else if (k === 3) { for (const q of [0, 3, 6]) put('r', x + (w >> 1) - 3 + q, y - 13, 1, 9, c); put('r', x + (w >> 1) - 3, y - 6, 7, 3, c); put('r', x + (w >> 1), y - 4, 1, 5, c); } else if (k === 4) { put('o', x + w / 2, y - 7, 4, 6, c); put('r', x + (w >> 1), y - 3, 1, 5, c); }
    if (rim) { put('r', x, y, 1, h, rim); if (R() < .55) { const q = R.i(1, 2), a = x + R.i(2, Math.max(3, w - 3 - q * 3)), b = y + R.i(3, 9); for (let i = 0; i < q; i++) for (let j = 0; j < R.i(1, 3); j++) put('r', a + i * 3, b + j * 4, 1, 2, R.of(LAMPS)); } }
    x += w + R.i(-2, 4);
  }
  return s;
}
/* the street itself, and what stands along it */
function street(W) {
  const s = new Pic(W, 15), R = rnd(7); s.r(0, 0, W, 1, K.eA).r(0, 1, W, 3, K.eB).r(0, 4, W, 1, K.eA).r(0, 5, W, 6, K.eC).r(0, 11, W, 1, K.eD).r(0, 12, W, 1, K.eE); s.f(0, 13, W, 2, (a, b, i, j) => grain(i, j) < (j === 13 ? .6 : .25) ? K.eE : K.eF);
  for (let x = 0; x < W; x += 47) s.r(x, 5, 1, 6, K.eD).p(x + 3, 7, K.eD).p(x + 44, 7, K.eD); for (let i = 0; i < W / 9; i++) { const x = R.i(0, W), y = R.i(6, 9), l = R.i(3, 9); s.r(x, y, l, 1, R() < .4 ? K.eB : K.eD); } for (let i = 0; i < W / 14; i++) s.p(R.i(0, W), R.i(1, 3), R() < .5 ? K.eA : K.eC); return s;
}
const PROP = {
  spoon() { const s = new Pic(22, 44); s.r(5, 8, 2, 35, K.nS).r(5, 8, 1, 35, K.nW).r(4, 41, 4, 3, K.nD).l(6, 8, 8, 4, K.nS).l(7, 8, 9, 4, K.nW).l(8, 3, 12, 2, K.nW); s.o(15, 5, 5, 3.6, K.nS).f(10, 1, 11, 4, (a, b) => Math.hypot((a - 15) / 5, (b - 5) / 3.6) < 1 && b < 3.4 ? K.nW : 0).r(12, 7, 6, 2, K.LG).r(13, 9, 4, 1, K.L2); s.light = [15, 9]; return s; },
  sugar(R) { const s = new Pic(26, 18), q = (x, y) => s.r(x, y, 9, 9, K.sg).r(x + 7, y, 2, 9, K.sh).r(x, y + 7, 9, 2, K.sh).r(x + 1, y + 1, 1, 1, K.wh); q(0, 9); q(11, 9); if (R() < .7) q(5, 0); return s; },
  fork() { const s = new Pic(46, 9); s.r(0, 5, 27, 2, K.nS).r(0, 5, 27, 1, K.nW).g([[26, 4], [32, 1], [32, 9], [26, 7]], K.nS); for (const y of [1, 3, 5, 7]) s.r(31, y, 14, 1, y < 4 ? K.nW : K.nS); return s; },
  berry(R) { const s = new Pic(12, 10); s.o(6, 5.6, 4.6, 4.4, K.zR).p(4, 4, K.wh).p(4, 5, K.sr).r(5, 0, 1, 3, K.zG).r(6, 1, 3, 1, K.zF); return s; },
};
/* ---- the airship: a baguette, and below it the screen with the cover ---- */
function baguette() {
  const s = new Pic(92, 22), cx = 44, cy = 10; s.f(0, 0, 92, 22, (a, b) => { const u = (a - cx) / 41; if (Math.abs(u) > 1) return 0; const w = 8.6 * Math.pow(1 - Math.abs(u) ** 3.2, .5), v = (b - cy) / w; return Math.abs(v) > 1 ? 0 : v < -.62 ? K.zA : v < .2 ? K.zB : v < .72 ? K.zC : K.zD; });
  for (let i = 0; i < 6; i++) { const x = 13 + i * 11; s.g([[x, 9], [x + 3, 10], [x + 9, 3], [x + 5, 2.4]], K.zA).l(x + 1, 10, x + 8, 4, K.zW).l(x + 4, 10, x + 9, 5, K.zD); }
  s.g([[4, 8], [-1, 1], [5, 0], [11, 5]], K.zF).g([[4, 12], [-1, 20], [5, 21], [11, 15]], K.zG).r(0, 9, 7, 2, K.zF).l(1, 2, 8, 7, K.zG).l(1, 19, 8, 13, K.zF); return s.edge(K.ol);
}
/* ---- in the sky: an orange goes down, a cheese comes up, and in the morning there is a fried egg ---- */
ink('sun', { oA: '#ffb340', oB: '#ff8a2e', oC: '#ffe0a0', oD: '#f0622d', qA: '#ffeaa8', qB: '#f4cf6d', qC: '#dba645', kA: '#fffdf3', kB: '#ffe9c9', kC: '#ffc233', kD: '#ff9d1f', kE: '#ffe58a' });
function orange() { const s = new Pic(38, 38), c = 19; return s.f(0, 0, 38, 38, (a, b) => { const x = a - c, y = b - c, d = Math.hypot(x, y); if (d > 18) return 0; if (d > 16) return K.oD; if (d > 14.4) return K.oC; const g = (Math.atan2(y, x) / Math.PI * 4 + 8.5) % 1; return d < 1.6 || Math.min(g, 1 - g) * d * .8 < .62 ? K.oC : (x * .6 + y < -4 && d > 6) ? K.oA : K.oB; }); }
function cheese() { const s = new Pic(30, 30), c = 15; s.f(0, 0, 30, 30, (a, b) => { const x = a - c, y = b - c, d = Math.hypot(x, y); return d > 14 ? 0 : d > 12.4 && x + y > 2 ? K.qC : x + y > 11 ? K.qB : K.qA; }); for (const [x, y, r] of [[10, 9, 2.7], [19, 12, 2], [13, 19, 3.2], [21, 20, 1.7], [7, 16, 1.4], [16, 5.5, 1.2]]) s.o(x, y, r, r, K.qB).f(x - r - 1, y - r - 1, r * 2 + 2, r * 2 + 2, (a, b) => { const d = Math.hypot(a - x, b - y); return d <= r && a - x + b - y < -r * .35 ? K.qC : 0; }); return s; }
function egg() { const s = new Pic(48, 40); s.f(0, 0, 48, 40, (a, b) => { const x = a - 24, y = b - 20, t = Math.atan2(y, x), d = Math.hypot(x, y * 1.18), r = 19 + 2.1 * Math.sin(t * 3 + .6) + 1.5 * Math.sin(t * 5 + 2); return d > r ? 0 : d > r - 1.6 && y > 2 ? K.kB : K.kA; }).o(24.5, 19.5, 9.4, 9, K.kC); s.f(12, 8, 26, 24, (a, b) => { const x = a - 24.5, y = b - 19.5, d = Math.hypot(x / 9.4, y / 9); return d < 1 && d > .78 && x + y > 3 ? K.kD : d < .62 && d > .3 && x + y < -5 ? K.kE : 0; }); return s; }
/* ---- the light of the hour. p: 0 sunset … 1 sunrise ---- */
const rgb = h => { const n = parseInt(h.slice(1, 7), 16); return [n >> 16, n >> 8 & 255, n & 255]; }, mixc = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const HOURS = [
  { p: 0, sky: ['#2a1854', '#43226a', '#672c7a', '#94387f', '#c44d7c', '#ea6b70', '#ff9465', '#ffc277'], amb: '#ffb08e', haze: '#d8617c', mid: .30, far: .62, back: .82, lit: .25, gnd: '#ffd2b0' },
  { p: .13, sky: ['#1c1447', '#2d1b5c', '#48246f', '#6a2f7d', '#913f82', '#b85582', '#d9707f', '#ee947f'], amb: '#c48bab', haze: '#8c4585', mid: .34, far: .64, back: .84, lit: .8, gnd: '#d3a0ac' },
  { p: .28, sky: ['#0f0c2c', '#16123d', '#1f1a50', '#2b2363', '#3a2d74', '#4c3a84', '#5f4a92', '#75609f'], amb: '#8a7fc4', haze: '#40347c', mid: .34, far: .60, back: .80, lit: 1, gnd: '#a094cc' },
  { p: .5, sky: ['#0a0a22', '#0f1132', '#151a43', '#1c2554', '#253265', '#304176', '#3d5287', '#4d6597'], amb: '#7384c4', haze: '#2b386e', mid: .36, far: .60, back: .80, lit: 1, gnd: '#8f9ccf' },
  { p: .76, sky: ['#0d1233', '#142045', '#1d3059', '#28426c', '#36567e', '#476c8f', '#5d859f', '#7aa0b0'], amb: '#83a0c8', haze: '#40628a', mid: .36, far: .62, back: .82, lit: .7, gnd: '#9cb4d2' },
  { p: .9, sky: ['#1a2354', '#28346c', '#3b4480', '#5c5c94', '#8a78a2', '#bd95a5', '#e6b3a0', '#ffd29c'], amb: '#c4b0c8', haze: '#a58ab0', mid: .32, far: .62, back: .82, lit: .3, gnd: '#dcc4cc' },
  { p: 1, sky: ['#22306c', '#304183', '#45579a', '#6b78b2', '#a59dbf', '#dcb9bd', '#f8d0ae', '#ffe6b6'], amb: '#fff0dc', haze: '#d8b8c4', mid: .22, far: .56, back: .78, lit: .05, gnd: '#fff4e4' },
];
function light(p, dark) {
  let i = 0; while (i < HOURS.length - 2 && p > HOURS[i + 1].p) i++; const a = HOURS[i], b = HOURS[i + 1], t = Math.min(1, Math.max(0, (p - a.p) / (b.p - a.p))), m = k => mixc(rgb(a[k]), rgb(b[k]), t), n = k => a[k] + (b[k] - a[k]) * t;
  return { sky: a.sky.map((c, j) => mixc(rgb(c), rgb(b.sky[j]), t)), amb: m('amb'), haze: m('haze'), gnd: m('gnd'), mid: n('mid'), far: n('far'), back: n('back'), lit: dark ? 0 : n('lit') };
}
/* the colours of all inks at that hour, ready for ImageData */
/* dim: under a thumb the night is darker still */
function hour(p, dark, dim = 1) {
  const L = light(p, dark), down = c => c.map(v => v * dim); if (dim < 1) { L.sky = L.sky.map(down); L.amb = down(L.amb); L.haze = down(L.haze); L.gnd = down(L.gnd); }
  const o = new Uint32Array(PXH.length), mul = (c, a, k = 1) => c.map((v, i) => Math.min(255, v * a[i] / 255 * k));
  PXH.forEach((h, i) => {
    if (!i) return; let c = rgb(h); const g = PXG[i];
    if (g === 'mid') c = mixc(mul(c, L.amb), L.haze, L.mid); else if (g === 'far') c = mixc(mixc(mul(c, L.amb), L.haze, L.far), L.sky[3], .34); else if (g === 'back') c = mixc(mixc(mul(c, L.amb), L.haze, L.back), L.sky[4], .42);
    else if (g === 'ground') c = mul(c, mixc(L.gnd, [255, 255, 255], .12)); else if (g === 'near') c = mul(c, mixc(L.gnd, [255, 255, 255], .3)); else if (g === 'blimp') c = mul(c, mixc(L.gnd, [255, 255, 255], .45)); else if (g === 'cast') c = mul(c, mixc(L.gnd, [255, 255, 255], .72));
    else if (g === 'lamp') { const k = LAMPS.indexOf(i), on = dark ? 0 : k < 0 ? L.lit > .15 ? 1 : 0 : L.lit > [.12, .4, .72, .9][k] ? 1 : 0; if (!on) c = mixc(mul([84, 76, 112], L.amb), L.haze, .28); }
    o[i] = (255 << 24 | Math.round(c[2]) << 16 | Math.round(c[1]) << 8 | Math.round(c[0])) >>> 0;
  });
  o.L = L; return o;
}
