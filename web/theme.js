/* ---- themes ----
   The first theme is the page as it is, and nothing here touches it. The others lay a skin over the same page: other letters, other light,
   other drawings. A skin never adds, moves or resizes a button, so the thumb finds every key without looking. A theme may also bring a layout of
   its own for the phone (LAY). That one puts the page's own elements where it wants them, and puts them back when it goes. What they do is the same.
   The PC keeps which one is worn. The page comes dressed from there and changes when the PC says so. Of the themes that are not worn the
   page knows only name, colour and a small picture: everything else is fetched when somebody wants to see it, so they slow nothing down. */
const THEMES = /*THEMES*/[], FIRST = THEMES[0].id, PART = '%PART%', page = document.documentElement, marks = document.querySelector('body>svg'), firstMarks = marks.innerHTML;
const SKINS = {}, PICTURES = {};      // what the themes that are here can do, and where their pictures are
const aTheme = id => THEMES.find(k => k.id === id), themeName = id => { const n = aTheme(id).name; return n[LANG] || n.en || id; };
let SKIN = FIRST, NEXT = FIRST;
let LAY = null;      // what a theme with a layout of its own does itself, see "Layouts" in web/themes/README.md. null: the page as it is
const skinSay = (k, ...a) => { const s = SKINS[SKIN]; if (s && s[k]) s[k](...a); };
function wear(n) {
  skinSay('off'); page.classList.remove(...THEMES.map(k => k.id)); page.classList.add(n); SKIN = n;
  const s = SKINS[n]; LAY = (s && s.layout) || null; const m = s && s.marks ? s.marks() : firstMarks;
  if (marks.innerHTML !== m) marks.innerHTML = m;
  const c = document.querySelector('meta[name=theme-color]'); if (c) c.content = aTheme(n).bar;
  $$('.look').forEach(e => e.setAttribute('aria-checked', e.dataset.look === n)); $$('#worn span').forEach(e => { e.textContent = themeName(n); }); skinSay('on');
}
/* Brings a theme that did not come with the page: its styles, its letters, its pictures and its code. themeFile() belongs to the page: it tells
   where a file of a theme can be loaded from, now and later. */
const packs = { [FIRST]: true, [THEMES.map(k => k.id).find(k => page.classList.contains(k)) || FIRST]: true };      // true: here. Else: on its way
const bring = id => packs[id] || (packs[id] = (async () => {
  const k = await (await fetch(await themeFile(`/theme/${id}/${PART}`))).json(), at = PICTURES[id] = {};
  await Promise.all(k.pics.map(async n => { at[n] = await themeFile(`/theme/${id}/pics/${n}`); }));
  const s = document.createElement('style'); s.textContent = k.css.replace(/url\(pics\/([\w.-]+)\)/g, (m, n) => at[n] ? `url(${at[n]})` : m); document.head.append(s);
  if (k.js) await new Promise((ok, no) => { const c = document.createElement('script'); c.onload = ok; c.onerror = no; c.src = URL.createObjectURL(new Blob([k.js], { type: 'text/javascript' })); document.head.append(c); });
  // The page never stands there half dressed. A picture that takes too long comes later by itself.
  const ready = [...[...document.fonts].filter(f => f.status === 'unloaded').map(f => f.load().catch(() => {})), ...Object.values(at).map(a => new Promise(r => { const i = new Image(); i.onload = i.onerror = r; i.src = a; }))];
  await Promise.race([Promise.all(ready), new Promise(r => setTimeout(r, 2500))]);
  packs[id] = true;
})().catch(e => { delete packs[id]; throw e; }));
/* From one theme to the other. Browsers that can keep a picture of the old page let the new one grow out of it, see theme.css. The page itself
   changes in one go and stays in use all the time: no field loses the keyboard, nothing that runs is stopped. */
let pickedAt = null;      // the button that was pressed for it
/* A page that dies while it is being filmed is loaded again by the browser, only to die again with the next change. So films that never came to their end are counted, and after two of them the theme changes without one. */
const films = v => { if (v !== undefined) store.set('films', v); return +store.get('films', 0) || 0; };
let wanted = FIRST;      // what the PC wears
function change(n, then, plain, more = 5) {      // more: how often a theme that does not come through is asked for again. plain: at once, for a page that has only just found its PC again
  if (!aTheme(n)) n = FIRST;
  if (n === NEXT) return;
  NEXT = wanted = n;
  if (packs[n] === true) return turn(n, then, plain);
  bring(n).then(() => { if (NEXT === n && SKIN !== n) turn(n, then, plain); }, () => { if (NEXT === n) NEXT = SKIN; if (more) setTimeout(() => { if (wanted === n) change(n, then, plain, more - 1); }, 1000); });
}
function turn(n, then, plain) {
  const go = () => { if (NEXT === SKIN) return; page.classList.add('still'); wear(NEXT); if (then) then(); void page.offsetWidth; page.classList.remove('still'); };      // in one go: no colour and no size wanders from the old theme to the new one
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
  document.fonts.addEventListener('loadingdone', () => { if (SKINS[SKIN]) again(); }); setTimeout(next, SKINS[SKIN] ? 0 : 900);
}
/* a picture of a theme that did not come through is asked for again, and nobody sees a broken one meanwhile */
for (const k of ['error', 'load']) document.addEventListener(k, e => {
  const i = e.target; if (i.tagName !== 'IMG' || !i.src.includes('/theme/')) return;
  i.style.visibility = k === 'load' ? '' : 'hidden'; if (k === 'load') return;
  const n = i.tries = (i.tries || 0) + 1; if (n < 8) setTimeout(() => { i.src = i.src.replace(/(&n=\d+)?$/, '&n=' + n); }, 400 * n);
}, true);
/* The list to choose from: a small picture of what one gets, and its name. It looks the same in every theme and grows by itself. */
const lookList = c => THEMES.map(k => `<button class="look${c}" role="radio" aria-checked="${k.id === NEXT}" data-look="${k.id}"><i style="background-image:url(${k.look})"></i><span>${esc(themeName(k.id))}</span>${icon('check', 22)}</button>`).join('');
const lookPick = (b, f) => $$('.look', b).forEach(e => { e.onclick = () => { pickedAt = e; f(e.dataset.look); }; });
