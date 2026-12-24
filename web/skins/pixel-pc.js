/* ---- Pixel in the window: the town at night. Without a phone the cookie waits below the hoarding with the code, with one it has its bath ---- */
let U = 2, cv = null, chase = null, timer = 0, st = null;
function size() {
  if (!cv) return; U = unitNow(); page.style.setProperty('--u', U + 'px');
  const r = $('top').getBoundingClientRect(); chase.w = Math.ceil(r.width / U); chase.h = Math.ceil(r.height / U); chase.top = 4; chase.road = Math.round(r.height / U) - 14;
  const s = $('say').getBoundingClientRect(); chase.calm = [[s.left / U - 4, s.top / U - 4, s.left / U + 168, s.bottom / U + 2]];
  cv.style.width = chase.w * U + 'px'; cv.style.height = chase.h * U + 'px';
  const q = document.querySelector('#qr svg:not(.ck)'); if (q) { const n = q.viewBox.baseVal.width, k = Math.max(1, Math.round(198 / n / U)) * U; q.style.width = q.style.height = n * k + 'px'; }
  step();
}
const calmly = () => matchMedia('(prefers-reduced-motion:reduce)').matches;
function step() { clearTimeout(timer); timer = 0; if (!cv || document.hidden) return; if (calmly()) chase.tick = 8; chase.draw(); if (calmly()) return; chase.next(); timer = setTimeout(step, 125); }
document.addEventListener('visibilitychange', () => { if (cv && !document.hidden) step(); }); addEventListener('resize', () => size());
return {
  bar: '#120a28', marks,
  on() { cv = document.createElement('canvas'); cv.id = 'px-sky'; $('top').insertBefore(cv, $('top').firstChild); chase = new Chase(cv); chase.seed = 77; chase.window = true; chase.p = .42; size(); },
  off() { clearTimeout(timer); if (cv) cv.remove(); cv = chase = st = null; page.style.removeProperty('--u'); const q = document.querySelector('#qr svg:not(.ck)'); if (q) q.style.width = q.style.height = ''; },
  state(v) { const f = v.phones.length > 0; if (f !== chase.friends) { chase.friends = f; chase.join = st && !calmly() ? 0 : 99; } chase.shy = !$('alert').hidden && !f; st = v; size(); },      // a message takes the cookie's place
};
