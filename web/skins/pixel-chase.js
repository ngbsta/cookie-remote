/* ---- the chase: the mouse has the milk, the cookie wants it, and the film decides how long that takes ---- */
let LUTv = 0, LUTc = null;
const setLight = (p, dark, dim) => { LUTc = hour(p, dark, dim); LUTv++; };
/* a picture in today's light */
function shown(s) {
  if (s._v === LUTv) return s._c;
  const c = s._c || (s._c = document.createElement('canvas')); if (c.width !== s.w || c.height !== s.h) { c.width = s.w; c.height = s.h; }
  const x = c.getContext('2d'), i = s._i || (s._i = x.createImageData(s.w, s.h)), d = new Uint32Array(i.data.buffer), q = s.d;
  for (let k = 0; k < d.length; k++) d[k] = q[k] ? LUTc[q[k]] : 0;
  x.putImageData(i, 0, 0); s._v = LUTv; return c;
}
const CAST = {}; const cast = (k, f) => CAST[k] || (CAST[k] = f());
const css = c => `rgb(${c.map(Math.round).join()})`;
function Chase(cv) {
  const x = cv.getContext('2d'), sky = document.createElement('canvas'), me = this;
  Object.assign(me, { w: 188, stage: 0, board: null, moon: 0, low: false, h: 190, top: 73, road: 174, p: 0, playing: false, live: false, idle: false, asleep: false, dark: false, free: false, window: false, sky: false, friends: false, join: 99, cover: null, seed: 1, spin: 0, way: 0, tick: 0, done: 0, calm: [] });
  let step = -1, dust = [], drops = [], stars = [], far, back, mid, road, props = [], seedOf = null, sized = '', quiet = '';
  function build() {
    if (seedOf !== me.seed) { seedOf = me.seed; const W = Math.max(376, Math.ceil(me.w * 1.7)); mid = town(me.seed, W + 40); far = skyline(me.seed * 3 + 1, W, 66, K.fA, K.fB, 24, 44); back = skyline(me.seed * 7 + 2, W, 74, K.bA, 0, 34, 54); road = road || street(188 * 2); const R = rnd(me.seed + 5); props = []; let q = 20; for (let i = 0; i < 9; i++) { props.push([q, i % 2 ? R.of(['sugar', 'fork', 'berry', 'sugar']) : 'spoon', PROP[i % 2 ? 'sugar' : 'spoon'](R)]); if (i % 2) props[i][2] = PROP[props[i][1]](R); q += R.i(44, 74); } props.len = q; }
    const z = [me.w, me.h, me.top, me.road].join(); if (z !== sized) { sized = z; cv.width = me.w; cv.height = me.h; sky.width = me.w; sky.height = me.h; step = -1; }
    const c = z + me.calm.map(b => b.map(Math.round)).join(); if (c !== quiet) { quiet = c; const R = rnd(3); stars = [...Array(Math.round(me.w * me.h / 420))].map(() => [R.i(0, me.w), R.i(0, me.road - 40), R(), R.i(0, 40)]).filter(s => !me.calm.some(b => s[0] > b[0] && s[0] < b[2] && s[1] > b[1] && s[1] < b[3])); }      // no star behind a word, also when the words move
    const dim = me.free || me.sky ? .66 : 1, n = (me.dark ? 1000 : 0) + (dim < 1 ? 2000 : 0) + Math.round(me.p * 72); if (n !== step) { step = n; setLight(Math.round(me.p * 72) / 72, me.dark, dim); heaven(); }
  }
  function heaven() {
    const S = LUTc.L.sky, c = sky.getContext('2d'), i = c.createImageData(me.w, me.h), d = new Uint32Array(i.data.buffer), pack = S.map(v => (255 << 24 | Math.round(v[2]) << 16 | Math.round(v[1]) << 8 | Math.round(v[0])) >>> 0), H = Math.max(me.top + 24, me.road - 14), T0 = me.top;
    for (let y = 0; y < me.h; y++) { const f = y < T0 ? y / T0 * 2.3 : 2.3 + Math.min(1, (y - T0) / (H - T0)) * 5.69, k = Math.min(7, Math.floor(f)), r = f - k; for (let a = 0; a < me.w; a++) d[y * me.w + a] = pack[Math.min(7, k + (r > .62 && (r - .62) / .38 * 1.05 > grain(a, y) ? 1 : 0))]; }
    c.putImageData(i, 0, 0);
  }
  const put = (s, a, b) => x.drawImage(shown(s), Math.round(a), Math.round(b));
  const strip = (s, off, y) => { const w = s.w; let a = -(((Math.floor(off) % w) + w) % w); for (; a < me.w; a += w) put(s, a, y); };
  const arc = (p, a, b) => Math.min(1, Math.max(0, (p - a) / (b - a)));
  me.draw = () => {
    build(); const { w, p, tick, road: G } = me, S = me.stage || w, L = LUTc.L, night = arc(p, .1, .26) * (1 - arc(p, .74, .9)), T = tick;
    x.globalAlpha = 1; x.drawImage(sky, 0, 0);
    if (night > 0 || me.dark) for (const [a, b, q, f] of stars) { const on = Math.sin((T + f * 9) * .12 * (.5 + q)) > -.86; if (q < Math.max(night, me.dark ? 1 : 0) * .95 && on) { x.fillStyle = q > .3 ? css(mixc(L.sky[6], [255, 246, 220], .45)) : '#fff4d8'; x.fillRect(a, b, 1, 1); if (q < .05) { x.fillStyle = css(mixc(L.sky[4], [255, 246, 220], .4)); x.fillRect(a - 1, b, 3, 1); x.fillRect(a, b - 1, 1, 3); x.fillStyle = '#fff4d8'; x.fillRect(a, b, 1, 1); } } }
    if (me.sky) return;
    const H = G - me.top;                                    // room between the tabs and the street
    if (p < .16) put(cast('orange', orange), S * .13 - 6, me.top + H * .30 + arc(p, 0, .16) * H * .62);
    if (p > .15 && p < .93) { const u = arc(p, .15, .93); put(cast('cheese', cheese), me.moon ? me.moon - 15 : S - 24 - u * (S - 26), me.top + H * .03 + Math.pow(Math.abs(u - .5) * 2, 3.4) * H * .78); }
    if (p > .84) put(cast('egg', egg), S * .72, me.top + H * .80 - arc(p, .84, 1) * H * .62);
    const low = me.free ? 20 : me.window || me.board ? 28 : 0; strip(back, me.way * .035 + 60, G - back.h + 6 + low); strip(far, me.way * .085, G - far.h + 4 + (low >> 1)); const mo = me.way * .22; const sink = me.window || me.board ? 26 : me.free ? 15 : H < 84 ? 18 : 0; strip(mid, mo, G - mid.h + 1 + sink);
    // steam from the moka pot and the kettle
    x.fillStyle = css(mixc(L.sky[7], [255, 255, 255], .35));
    for (const [a, b] of mid.steam) for (let k = 0; k < 4; k++) { const u = ((T * .5 + k * 9 + a) % 36) / 36, sx = (((a - mo) % mid.w) + mid.w) % mid.w + Math.sin(u * 7 + a) * 2.2 - u * 4, z = u < .25 ? 2 : u < .7 ? 3 : 2; if (sx < w) { x.globalAlpha = u < .75 ? .5 : .25; x.fillRect(Math.round(sx), Math.round(G - mid.h + 1 + sink + b - u * 17), z, z); } } x.globalAlpha = 1;
    const near = me.board && me.board.near && !me.done;      // the straw goes behind a screen with words on it. The jump and the bath are the end of the story, they go in front
    if (me.board) { posts(); if (!near) screen_(T); } else if (!me.idle && !me.window && !me.free && !me.asleep) ship(H, T);      // over the touchpad the sky stays empty
    // along the street
    for (const [a, , s] of props) for (const o of [0, props.len]) { const q = Math.floor((((a - me.way) % props.len) + props.len) % props.len) - o + (o ? 0 : 0); if (q > -50 && q < w) { put(s, q, G + 2 - s.h); if (s.light && L.lit > .15) { x.fillStyle = 'rgba(255,226,150,.20)'; for (let y = 0; y < s.h - s.light[1] - 1; y++) { const hw = 3 + y * .42; for (let i = -Math.floor(hw); i <= hw; i++) { const X = q + s.light[0] + i, Y = G + 2 - s.h + s.light[1] + y; if (grain(X & 3, Y & 3) < .5) x.fillRect(X, Y, 1, 1); } } } } }
    x.fillStyle = PXH[K.eF]; x.fillRect(0, G + 14, w, me.h); strip(road, me.way, G); actors(G + 2, T); if (near) screen_(T);
  };
  /* a screen: dark frame, small bulbs running round it, and in it the cover or, without one, the sound */
  function frame(X, Y, w, h, T) {
    x.fillStyle = css(rgb('#1c1330')); x.fillRect(X - 4, Y - 3, w + 8, h + 6); x.fillRect(X - 3, Y - 4, w + 6, h + 8); x.fillStyle = '#3a2c5c'; x.fillRect(X - 3, Y - 3, w + 6, h + 6); x.fillStyle = '#0d0820'; x.fillRect(X - 1, Y - 1, w + 2, h + 2);
    const on = me.playing ? T >> 2 : 0, n = Math.floor((w + 6) / 5); for (let i = 0; i <= n; i++) for (const e of [0, 1]) { x.fillStyle = (i + on + e) % 3 === 0 ? '#fff2c4' : (i + on + e) % 3 === 1 ? '#ffb44a' : '#8a5038'; x.fillRect(Math.round(X - 3 + i * (w + 5) / n), e ? Y + h + 1 : Y - 3, 1, 1); }
  }
  function show(X, Y, cw, ch, T) {
    if (me.cover) x.drawImage(me.cover, X, Y); else { const B = 12; for (let i = 0; i < B; i++) { const a = me.playing ? Math.abs(Math.sin(T * (.21 + (i * 7 % 5) * .05) + i * 1.7)) : .12, h = 2 + Math.round(a * (ch - 10)); for (let j = 0; j < h; j += 2) { x.fillStyle = j > ch * .62 ? '#ff5f6b' : j > ch * .4 ? '#ffc45a' : '#57d6a6'; x.fillRect(X + 4 + i * 4.5 | 0, Y + ch - 4 - j, 3, 1); } } }
    x.fillStyle = 'rgba(255,255,255,.07)'; for (let j = 0; j < ch; j += 2) x.fillRect(X, Y + j, cw, 1);
  }
  const sized_ = low => me.cover ? [me.cover.width, me.cover.height] : [60, low < 30 ? 24 : low < 40 ? 28 : 34];
  /* the airship carries it over the town */
  function ship(H, T) {
    const bob = Math.round(Math.sin(T * .09) * 1.4), [cw, ch] = sized_(H < 100 ? 39 : 40), X = Math.round((me.stage || me.w) * .5 - 4), y = me.top + 1 + bob, sy = y + 24;
    put(cast('bag', baguette), X - 46, y); const pr = (T >> 1) & 1; x.fillStyle = css(LUTc.L.gnd); x.fillRect(X - 49, y + (pr ? 5 : 8), 1, pr ? 11 : 5);
    x.fillStyle = css(rgb('#1c1330')); for (const q of [-cw / 2 + 5, cw / 2 - 6]) x.fillRect(Math.round(X + q), y + 18, 1, 6);
    frame(Math.round(X - cw / 2), sy, cw, ch, T); show(Math.round(X - cw / 2), sy, cw, ch, T);
  }
  /* sideways there is not enough sky for the airship: there the screen stands on two posts and has the title next to it */
  function posts() {
    const { x: X, y: Y, w, h } = me.board; x.fillStyle = css(mixc(rgb('#1c1330'), L_(), .2)); for (const q of [X + 9, X + w - 12]) { x.fillRect(q, Y + h, 1, me.road - Y - h + 2); x.fillRect(q + 3, Y + h, 1, me.road - Y - h + 2); for (let j = Y + h + 3; j < me.road; j += 4) x.fillRect(q, j, 4, 1); }
  }
  function screen_(T) {
    const { x: X, y: Y, w, h } = me.board, [cw, ch] = sized_(h); frame(X, Y, w, h, T); show(X + 3, Y + Math.round((h - ch) / 2), cw, ch, T);
  }
  /* in the window on the PC. Without a phone the cookie waits below the code. When one comes, the mouse pushes the milk in and the cookie jumps */
  const splash = (a, b) => { drops = [...Array(26)].map((_, i) => { const t = -Math.PI * (.08 + .84 * i / 25), q = 1.6 + (i * 7 % 5) * .55; return [a, b, Math.cos(t) * q, Math.sin(t) * q * 1.5, i % 4 === 0, i % 3 === 0 ? 2 : 1]; }); };
  const wet = () => { for (const d of drops) { x.fillStyle = d[4] ? '#ded5ee' : '#fffaf1'; x.fillRect(Math.round(d[0]), Math.round(d[1]), d[5], d[5]); } };
  const left_ = (s, a, b) => { x.save(); x.translate(Math.round(a) * 2 + s.w, 0); x.scale(-1, 1); put(s, a, b); x.restore(); };
  function party(g, T) {
    const cx = me.w - 78, home = me.w * .55 - 20, b = T >> 2 & 3, blink = T % 37 < 2, J = me.join;
    if (me.friends) {
      const roll = J < 11, off = roll ? Math.round((1 - J / 11) ** 2 * 104) : 0, guest = J >= 21;
      put(cast('cartg' + (guest ? 1 : 0) + (roll ? T & 1 : 0), () => cart(roll && T & 1 ? .6 : 0, roll ? T & 1 : 0, guest ? dough('glad') : null)), cx + off, g - 52);
      left_(cast(roll ? 'pf' + (T & 3) : blink ? 'pz' : 'po', () => roll ? mouse(T & 3, 'run', 0, 1) : mouse(0, blink ? 'shut' : 'run', 1, 1)), cx + 40 + off, g - 22);
      if (J < 11) put(cast('s' + b + 'open', () => stander(b, 'open')), home, g - 40); else if (!guest) { const u = (J - 11) / 10; put(cast('wl' + (J & 7), () => wheel4(J & 7)), home + (cx + 5 - home) * u, g - 40 - Math.sin(u * Math.PI) * 40 - u * 20); }
      wet(); if (guest && !drops.length) hearts(cx, g, T); return;
    }
    if (!me.shy) put(cast('s' + b + (blink ? 'blink' : 'open'), () => stander(b, blink ? 'blink' : 'open')), home, g - 40);
  }
  const hearts = (cx, g, T) => { for (let i = 0; i < 3; i++) { const u = ((T * .35 + i * 13) % 39) / 39; if (u < .8) { x.fillStyle = u < .5 ? '#ff7a94' : '#c04a72'; const X = Math.round(cx + 24 + Math.sin(u * 8 + i * 2) * 5 + (i - 1) * 7), Y = Math.round(g - 52 - u * 26); x.fillRect(X, Y, 2, 1); x.fillRect(X + 3, Y, 2, 1); x.fillRect(X, Y + 1, 5, 2); x.fillRect(X + 1, Y + 3, 3, 1); x.fillRect(X + 2, Y + 4, 1, 1); } } };
  function actors(g, T) {
    if (me.window) return party(g, T);
    if (me.idle && me.low) { put(cast('sl' + (T >> 3 & 1), () => sleeper(T >> 3 & 1)), (me.stage || me.w) * .5 - 20, g - 31); zzz((me.stage || me.w) * .5 + 10, g - 34, T); return; }
    const run = me.playing, fast = Math.abs(me.spin) > .5, f = run ? T % RUN : 0, w = me.stage || me.w, cx = w - 46 - 34, slosh = run ? [0, .6, .9, .4, 0, -.5, -.9, -.4][f] : 0, end = me.done;
    // the mouse and its cart
    const mv = run && !end, bump = mv && (T % 9 === 0) ? 1 : 0;
    const guest = end > 1; put(cast('cart' + (guest ? 'g' : '') + slosh + (mv ? f >> 1 & 1 : 0), () => cart(slosh, mv ? f >> 1 & 1 : 0, guest ? dough('glad') : null)), cx, g - 52 - bump);
    if (me.free) { const s = cast('sl' + (T >> 3 & 1), () => sleeper(T >> 3 & 1)); put(s, cx - 38, g - 31); zzz(cx - 8, g - 34, T); return; }      // on the touchpad the mouse has the evening off
    const mx = w - 34, my = g - 22; x.fillStyle = css(mixc(rgb('#ff5f6b'), L_(), .0)); const x0 = cx + 45, x1 = mx + 14; for (let a = x0; a <= x1; a++) { const u = (a - x0) / (x1 - x0); x.fillRect(a, Math.round(g - 8 - u * 3 + Math.sin(u * Math.PI) * (mv ? .6 : 2.4)), 1, 1); }
    put(cast('m' + (mv ? f >> 1 : 's') + (mv ? '' : me.asleep || me.idle ? 'z' : 'b'), () => mv ? mouse(f >> 1) : mouse(0, me.asleep || me.idle ? 'shut' : 'back', 1)), mx, my);
    if (guest) { wet(); if (!drops.length && !me.board) hearts(cx, g, T); return; }
    // the cookie
    const x9 = cx - 31, hx = me.live ? w * .2 : 2 + (x9 - 2) * p_(); let s, dy = 0, ex = hx;
    if (end) { const u = end; ex = hx + (cx + 5 - hx) * u; dy = -Math.sin(u * Math.PI) * 40 - u * 20; s = cast('wl' + ((T >> 0) & 7), () => wheel4(T & 7)); }
    else if (me.asleep || me.idle) { s = cast('sl' + (T >> 3 & 1), () => sleeper(T >> 3 & 1)); put(s, me.idle ? w * .5 - 34 : hx, g - 31); zzz((me.idle ? w * .5 - 34 : hx) + 30, g - 34, T); return; }
    else if (fast) { const k = ((Math.floor(me.roll || 0) % 8) + 8) % 8; s = cast('wl' + k, () => wheel4(k)); }
    else if (run) { const bl = T % 40 < 2 ? 'blink' : 'open'; s = cast('r' + f + bl, () => runner(f, bl)); }
    else { const b = T >> 1 & 3, bl = T % 17 < 1 ? 'blink' : 'open'; s = cast('s' + b + bl, () => stander(b, bl)); }
    put(s, ex, g - 40 + dy);
    // dust from the shoes, crumbs from the bite
    if ((run || fast) && !end) { if (f === 0 || f === 4 || fast) dust.push([ex + (me.spin < -.5 ? 26 : 8), g - 2, 0]); if (T % 5 === 0) dust.push([ex + 26, g - 34 + (T % 3) * 3, 9]); } 
    dust = dust.filter(d => d[2] < (d[2] >= 9 ? 16 : 5)); for (const d of dust) { if (d[2] < 9) { x.fillStyle = css(mixc(L_(), [255, 240, 214], .55)); x.globalAlpha = .75 - d[2] * .13; const z = 1 + (d[2] >> 1); x.fillRect(Math.round(d[0]), Math.round(d[1] - z - d[2] * .4), z + 1, z); x.globalAlpha = 1; } else { x.fillStyle = d[2] % 2 ? '#e8a652' : '#ffcf7d'; const u = d[2] - 9; x.fillRect(Math.round(d[0] - u * 3), Math.round(d[1] - u * 1.5 + u * u * .55), 1, 1); } }
  }
  const p_ = () => Math.min(1, Math.max(0, me.p)), L_ = () => LUTc.L.gnd;
  function zzz(a, b, T) { for (let i = 0; i < 2; i++) { const u = ((T * .6 + i * 11) % 22) / 22; x.globalAlpha = u > .8 ? .4 : 1; x.fillStyle = '#e6dcff'; const X = Math.round(a + u * 9 + Math.sin(u * 6) * 1.5), Y = Math.round(b - u * 17), z = u < .4 ? 3 : 5; x.fillRect(X, Y, z, 1); x.fillRect(X, Y + z - 1, z, 1); for (let k = 1; k < z - 1; k++) x.fillRect(X + z - 1 - k, Y + k, 1, 1); } x.globalAlpha = 1; }
  /* one picture further: 12 times a second */
  me.next = () => {
    me.tick++; const v = me.done ? 0 : me.spin ? me.spin * 11 : me.playing ? 3.7 : 0; me.way += v; me.roll = (me.roll || 0) + (me.spin ? Math.sign(me.spin) * 1 : 0); dust.forEach(d => { d[2]++; d[0] -= v; });
    if (me.done > 0 && me.done < 1) { me.done = Math.min(1, me.done + .1); } else if (me.done === 1) { me.done = 2; splash((me.stage || me.w) - 80 + 23, me.road + 2 - 34); }
    if (me.friends && me.join < 99 && ++me.join === 21) splash(me.w - 78 + 23, me.road + 2 - 34);
    drops.forEach(d => { d[0] += d[2]; d[1] += d[3]; d[3] += .42; }); drops = drops.filter(d => d[1] < me.road + 3);
  };
}
