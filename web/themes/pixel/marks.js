/* ---- the drawings that take the place of the page's own icons and cookies: same names, made of pixels ---- */
/* one pixel of the drawings, on this display: two points, on the smallest phones one and a half, brought to whole dots */
const dots = v => { const d = devicePixelRatio || 1; return Math.max(1, Math.round(v * d) / d); };
const unitNow = () => dots(Math.min(innerWidth, innerHeight) < 330 ? 1.5 : 2);
/* The letters are drawn on a grid that is twice as fine. Where a display has no whole dots for it they get a little larger or smaller */
const letterNow = () => { const d = devicePixelRatio || 1, n = Math.max(1, Math.round(d)) / d; return n > .85 && n < 1.21 ? n * 2 : dots(2); };
let marksHtml = '';
const PLAIN = PXH.map(h => h.slice(0, 7));
/* pictures for the style sheet, in plain light */
const plain = p => { const c = document.createElement('canvas'), x = c.getContext('2d'); c.width = p.w; c.height = p.h; for (let y = 0; y < p.h; y++) for (let i = 0; i < p.w; i++) { const v = p.at(i, y); if (v) { x.fillStyle = PLAIN[v]; x.fillRect(i, y, 1, 1); } } return c; };
const rects = p => { const by = {}; for (let y = 0; y < p.h; y++) for (let x = 0; x < p.w; x++) { const v = p.at(x, y); if (!v) continue; let n = 1; while (x + n < p.w && p.at(x + n, y) === v) n++; (by[v] = by[v] || []).push(`M${x} ${y}h${n}v1h-${n}z`); x += n - 1; } return Object.entries(by).map(([v, d]) => `<path fill="${PLAIN[v]}" d="${d.join('')}"/>`).join(''); };
const mark = (id, p) => `<symbol id="${id}" viewBox="0 0 ${p.w} ${p.h}"><g shape-rendering="crispEdges">${rects(p)}</g></symbol>`;
function marks() {
  if (marksHtml) return marksHtml;
  let s = '', rules = '';
  for (const k in PXI) { const q = pxSymbol(k, PXI[k]); s += q.svg; rules += `html.pixel svg:has(>use[href="#i-${k}"]){width:calc(var(--u)*${q.w});height:calc(var(--u)*${q.h})}`; }
  const small = tiny(16, 1), knob = tiny(14, 0), C = { ck: small, ckm: small, ckb: knob, ckl: disc(58), ckx: disc(58, 'broken') };
  for (let i = 0; i < 5; i++) C['ch' + i] = eaten(27, i);
  for (const k in C) { s += mark(k, C[k]); rules += `html.pixel .ck:has(>use[href="#${k}"]){width:calc(var(--u)*${C[k].w});height:calc(var(--u)*${C[k].h})}`; }
  for (let i = 0; i < 4; i++) rules += `html.pixel #pwc span:has(>.ck>use[href="#ch${i}"]){background:url(${plain(bites(4 - i)).toDataURL()}) 0 0/100% 100% no-repeat}`;      // the chip of a running timer has only room for the small ones
  document.querySelectorAll('#strip .k').forEach((k, i) => { if (k.dataset.i) return; const [w, p] = slim(k.textContent), at = `#strip .k:nth-child(${i + 1})`; rules += `html.pixel body #app ${at}{position:relative;font-size:0}html.pixel ${at}::before{content:"";position:absolute;left:calc(50% - ${w / 2}px);top:calc(50% - 6px);width:${w}px;height:10px;background:currentColor;-webkit-mask:url(${p}) 0 0/100% 100%;mask:url(${p}) 0 0/100% 100%;image-rendering:pixelated}`; });
  const e = document.createElement('style'); e.textContent = rules + `html.pixel{--px-glass:url(${plain(glassMark()).toDataURL()})}`; document.head.appendChild(e);
  return marksHtml = marks_tidy(s);
}
/* The keys above the phone's keyboard are narrower than the word "Shift" in the letters of this theme: five words in slim letters, for these keys only */
const SLIM = { E: '#####/#####/##.../##.../####./####./##.../##.../#####/#####', s: '...../...../...../.####/#####/##.../.###./...##/#####/####.', c: '...../...../...../.###./#####/##.../##.../##.../#####/.###.', T: '######/######/..##../..##../..##../..##../..##../..##../..##../..##..',
  a: '...../...../...../####./#####/...##/.####/##.##/#####/.####', b: '##.../##.../##.../####./#####/##.##/##.##/##.##/#####/####.', C: '.###./#####/##.##/##.../##.../##.../##.../##.##/#####/.###.', t: '..../##../##../####/####/##../##../##../####/.###',
  r: '..../..../..../####/####/##../##../##../##../##..', l: '##/##/##/##/##/##/##/##/##/##', A: '.###./#####/##.##/##.##/##.##/#####/#####/##.##/##.##/##.##', S: '.####/#####/##.../##.../####./.####/...##/...##/#####/####.', h: '##.../##.../##.../####./#####/##.##/##.##/##.##/##.##/##.##', i: '##/##/../##/##/##/##/##/##/##', f: '.###/####/##../####/####/##../##../##../##../##..' };
const slim = w => { const l = [...w].map(c => SLIM[c].split('/')), W = l.reduce((n, r) => n + r[0].length + 1, -1), c = document.createElement('canvas'), x = c.getContext('2d'); c.width = W; c.height = 10; let at = 0; for (const r of l) { r.forEach((s, y) => [...s].forEach((v, i) => { if (v === '#') x.fillRect(at + i, y, 1, 1); })); at += r[0].length + 1; } return [W, c.toDataURL()]; };
const marks_tidy = s => { const e = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); e.innerHTML = s; return e.innerHTML; };      // as the browser writes it, so that it can be compared
