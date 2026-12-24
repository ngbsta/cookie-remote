/* ---- a small pixel painter: pictures are numbers, one per pixel, and get their colours only when they are shown ---- */
const PXC = {};              // name of a colour -> its number
const PXH = ['#00000000'];   // number -> colour in neutral light
const PXG = [''];            // number -> group, for the light of the hour
function ink(group, list) { for (const k in list) { PXC[k] = PXH.length; PXH.push(list[k]); PXG.push(group); } }
function Pic(w, h, d) { this.w = w; this.h = h; this.d = d || new Uint8Array(w * h); }
Pic.prototype = {
  p(x, y, c) { x |= 0; y |= 0; if (x >= 0 && y >= 0 && x < this.w && y < this.h) this.d[y * this.w + x] = c; return this; },
  at(x, y) { return x >= 0 && y >= 0 && x < this.w && y < this.h ? this.d[y * this.w + x] : 0; },
  r(x, y, w, h, c) { for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) this.p(i, j, c); return this; },
  l(x0, y0, x1, y1, c) { x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1); const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1; let e = dx + dy; for (;;) { this.p(x0, y0, c); if (x0 === x1 && y0 === y1) return this; const f = 2 * e; if (f >= dy) { e += dy; x0 += sx; } if (f <= dx) { e += dx; y0 += sy; } } },
  /* every pixel whose middle fulfils f gets the colour f gives */
  f(x, y, w, h, f) { for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) { const c = f(i + .5, j + .5, i, j); if (c) this.p(i, j, c); } return this; },
  o(cx, cy, rx, ry, c) { return this.f(Math.floor(cx - rx), Math.floor(cy - ry), Math.ceil(rx * 2) + 2, Math.ceil(ry * 2) + 2, (x, y) => ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1 ? c : 0); },
  g(pts, c) { const ys = pts.map(q => q[1]), a = Math.floor(Math.min(...ys)), b = Math.ceil(Math.max(...ys)); for (let y = a; y < b; y++) { const xs = []; pts.forEach((q, i) => { const n = pts[(i + 1) % pts.length], Y = y + .5; if ((q[1] <= Y) !== (n[1] <= Y)) xs.push(q[0] + (Y - q[1]) / (n[1] - q[1]) * (n[0] - q[0])); }); xs.sort((m, n) => m - n); for (let i = 0; i + 1 < xs.length; i += 2) for (let x = Math.round(xs[i]); x < Math.round(xs[i + 1]); x++) this.p(x, y, c); } return this; },
  b(s, x, y, flip) { for (let j = 0; j < s.h; j++) for (let i = 0; i < s.w; i++) { const c = s.d[j * s.w + (flip ? s.w - 1 - i : i)]; if (c) this.p(x + i, y + j, c); } return this; },
  s(rows, map, x, y, flip) { rows.split('/').forEach((q, j) => { for (let i = 0; i < q.length; i++) { const c = map[q[i]]; if (c) this.p(x + (flip ? q.length - 1 - i : i), y + j, c); } }); return this; },
  /* a line round everything that is there */
  edge(c, only) { const o = this.d.slice(), w = this.w, h = this.h; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (!o[y * w + x] && ((x && o[y * w + x - 1]) || (x < w - 1 && o[y * w + x + 1]) || (y && o[(y - 1) * w + x]) || (y < h - 1 && o[(y + 1) * w + x]))) this.d[y * w + x] = c; return this; },
  copy() { return new Pic(this.w, this.h, this.d.slice()); },
  /* a quarter turn at a time keeps every pixel */
  turn(n) { let s = this; for (n &= 3; n; n--) { const t = new Pic(s.h, s.w); for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) t.d[x * t.w + (s.h - 1 - y)] = s.d[y * s.w + x]; s = t; } return s; },
};
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map(v => (v + .5) / 16);
const grain = (x, y) => BAYER[(y & 3) * 4 + (x & 3)];
