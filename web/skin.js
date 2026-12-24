/* ---- themes ----
   Milk is the page as it always was, and nothing here touches it. The others lay a skin over the same page: other letters, other light,
   other drawings. A skin never adds, moves or resizes a button, so the thumb finds every key without looking.
   The PC keeps which one is worn. The page comes dressed from there and changes when the PC says so. */
const LOOKS = ['milk', 'oven', 'pixel'], SKINS = {}, page = document.documentElement, marks = document.querySelector('body>svg'), milkMarks = marks.innerHTML;
let SKIN = 'milk', NEXT = 'milk';
const skinSay = (k, ...a) => { const s = SKINS[SKIN]; if (s && s[k]) s[k](...a); };
function wear(n) {
  skinSay('off'); page.classList.remove(...LOOKS); page.classList.add(n); SKIN = n;
  const s = SKINS[n], m = s && s.marks ? s.marks() : milkMarks;
  if (marks.innerHTML !== m) marks.innerHTML = m;
  const c = document.querySelector('meta[name=theme-color]'); if (c) c.content = s ? s.bar : '#152151';
  document.querySelectorAll('.skin').forEach(e => e.setAttribute('aria-checked', e.dataset.look === n)); document.querySelectorAll('.skin-name').forEach(e => { e.textContent = t(n); }); skinSay('on');
}
/* From one theme to the other. Browsers that can keep a picture of the old page let the new one grow out of it, see skins.css. The page itself
   changes in one go and stays in use all the time: no field loses the keyboard, nothing that runs is stopped. */
let pickedAt = null;      // the button that was pressed for it
/* A page that dies while it is being filmed is loaded again by the browser, only to die again with the next change. So films that never came to their end are counted, and after two of them the theme changes without one. */
const films = v => { try { if (v !== undefined) localStorage.films = v; return +localStorage.films || 0; } catch { return 0; } };
function change(n, then, plain) {      // plain: at once, for a page that has only just found its PC again
  if (!LOOKS.includes(n)) n = 'milk';
  if (n === NEXT) return;
  NEXT = n; const go = () => { if (NEXT === SKIN) return; page.classList.add('still'); wear(NEXT); if (then) then(); void page.offsetWidth; page.classList.remove('still'); };      // in one go: no colour and no size wanders from the old theme to the new one
  const r = pickedAt && pickedAt.isConnected && pickedAt.getBoundingClientRect(); pickedAt = null;
  if (plain || films() > 1 || !document.startViewTransition || document.hidden || !page.dataset.live || matchMedia('(prefers-reduced-motion:reduce)').matches) return go();
  page.style.setProperty('--cx', (r ? r.left + r.width / 2 : innerWidth / 2) + 'px'); page.style.setProperty('--cy', (r ? r.top + r.height / 2 : innerHeight / 2) + 'px');
  films(films() + 1); try { const v = document.startViewTransition(go), off = through(v); v.ready.catch(() => {}); v.finished.catch(() => {}).finally(() => { films(0); off(); }); } catch { go(); }
}
/* As long as the old picture gives way, browsers let no finger through to the page. The first one that comes ends the change, and gets to what lies under it. */
function through(v) {
  const kinds = ['touchstart', 'touchmove', 'touchend', 'touchcancel', 'click']; let to = null;
  const off = () => kinds.forEach(k => document.removeEventListener(k, f, true)), f = e => {
    if (e.target !== page) return;
    if (!to) { v.skipTransition(); const p = e.touches ? e.touches[0] : e; to = p && document.elementFromPoint(p.clientX, p.clientY); }
    if (!to) return;
    if (e.type === 'click') { to.click(); return off(); }
    const c = Object.assign(new Event(e.type, { bubbles: true, cancelable: true }), { touches: e.touches, targetTouches: e.targetTouches, changedTouches: e.changedTouches });
    to.dispatchEvent(c); if (c.defaultPrevented && e.cancelable) e.preventDefault(); if (!e.touches.length) setTimeout(off, 400);
  };
  kinds.forEach(k => document.addEventListener(k, f, { capture: true, passive: false })); return () => { if (!to) off(); };
}
/* Every theme has letters of its own. They are in the page, but not ready before something is written in them, and until then the page stands in borrowed ones,
   wider or narrower. So those that will be needed are made ready beforehand, one after the other, and whoever has measured the page measures again when some arrive. */
function letters(again) {
  const next = () => { const l = [...document.fonts].filter(f => f.status === 'unloaded'), f = l.find(f => /Gabarito/.test(f.family)) || l[0]; if (f) f.load().catch(() => {}).then(() => setTimeout(next, 60)); };
  document.fonts.addEventListener('loadingdone', () => { if (SKINS[SKIN]) again(); }); setTimeout(next, page.classList.contains('milk') ? 900 : 0);
}
/* a picture of a theme that did not come through is asked for again, and nobody sees a broken one meanwhile */
for (const k of ['error', 'load']) document.addEventListener(k, e => {
  const i = e.target; if (i.tagName !== 'IMG' || !i.src.includes('/skin/')) return;
  i.style.visibility = k === 'load' ? '' : 'hidden'; if (k === 'load') return;
  const n = i.tries = (i.tries || 0) + 1; if (n < 8) setTimeout(() => { i.src = i.src.replace(/(&n=\d+)?$/, '&n=' + n); }, 400 * n);
}, true);
/* three buttons with a small picture each, and the name of the one that is worn */
const skinPick = (b, f) => b.querySelectorAll('.skin').forEach(e => { e.onclick = () => { pickedAt = e; f(e.dataset.look); }; });
const skinHtml = () => LOOKS.map(k => `<button class="skin s-${k}" role="radio" aria-checked="${k === NEXT}" data-look="${k}" aria-label="${esc(t(k))}" title="${esc(t(k))}"></button>`).join('');
