/* ---- what a theme on the phone gets to hear: the film, the volume, the fingers, the tab ---- */
const after = (k, f) => { const g = on[k]; on[k] = (...a) => { if (g) g(...a); f(...a); }; };      // comes after what is already there
/* where the film is, 0 to 1. The finger on the bar counts more than the film itself. */
const filmAt = () => !P || !P.dur ? 0 : clamp((scrub === null ? playPos() : scrub) / P.dur, 0, 1);
/* A device that is too weak for the scene gets less of it: the touchpad comes first. Watched are how long a drawing takes, how late the moves of a
   finger get here, and on Android how many pictures the browser manages while nothing happens (an iPhone that saves power makes fewer on purpose).
   less: 0 all of it, 1 half as often and not under a finger, 2 it stands still, as with "Reduce Motion". */
let less = 0;
const calmly = () => calm.matches || less > 1;
const strain = (() => {
  const me = { cost: 0, drawings: 0, late: 0, moves: 0, under: false };
  function lessen() { if (less > 1) return; less++; me.cost = me.drawings = me.late = me.moves = 0; page.classList.add('less'); page.classList.toggle('least', less > 1); skinSay('size'); }
  me.timed = (draw, ...a) => { const t = now(); draw(...a); me.cost += (now() - t - me.cost) * .08; if ((me.drawings = me.cost > 11 ? me.drawings + 1 : 0) > 40) lessen(); };      // over and over: a hiccup does not count
  document.addEventListener('touchmove', e => { me.late += (clamp(now() - e.timeStamp, 0, 250) - me.late) * .05; if ((me.moves = me.late > 45 ? me.moves + 1 : 0) > 120) lessen(); }, { passive: true, capture: true });
  for (const k of ['touchstart', 'touchend', 'touchcancel']) document.addEventListener(k, e => { me.under = e.touches.length > 0; }, { passive: true, capture: true });
  function paces() {
    let last = 0, n = 0, long = 0;
    const f = t => { if (document.hidden || me.under || S.view === 'scr') return; if (last && t - last > 34) long++; last = t; if (++n < 50) requestAnimationFrame(f); else if (long > 20) { lessen(); setTimeout(paces, 2500); } };
    if (less < 2) requestAnimationFrame(f);
  }
  if (host.droid) setTimeout(paces, 4000);
  return me;
})();
/* draws with the next picture of the page, or after a while when nothing is in a hurry */
const pulse = draw => {
  let a = 0, b = 0, at = 0;
  const go = () => { a = requestAnimationFrame(n => { a = 0; at = n; strain.timed(draw, n); }); };
  const me = {
    now() { if (a) return; clearTimeout(b); b = 0; const wait = less ? at + 60 - now() : 0; if (wait > 0) a = -1, b = setTimeout(go, wait); else go(); },
    later(ms) { if (!a && !b) b = setTimeout(() => { b = 0; me.now(); }, less ? ms * 2 : ms); },
    stop() { if (a > 0) cancelAnimationFrame(a); clearTimeout(b); a = b = 0; }, rests: () => !a,
  };
  return me;
};
/* Every key stays where it is in Milk. Nearly all do by themselves. Where the words above them are longer or shorter in other letters, the page
   is laid out in Milk for a moment that is never painted, and the difference is taken back. */
const milkSays = f => { const was = page.classList.contains('still'); page.classList.add('still'); page.classList.remove(SKIN); const v = f(); page.classList.add(SKIN); void page.offsetWidth; page.classList.toggle('still', was); return v; };
function pin() {
  const box = id => $(id).getBoundingClientRect(), i = $('none').firstElementChild, x = $('xmode'); i.style.marginBottom = x.style.width = '';
  if (!SKINS[SKIN]) return;
  if (S.view === 'scr') x.style.width = milkSays(() => box('xmode').width) + 'px';
  if (!shows('play') || !live) return;
  if (!P) i.style.marginBottom = 2 * (milkSays(() => box('nonef').top) - box('nonef').top) + 'px';
  else if (!app.classList.contains('art')) $('pl').style.setProperty('--gap', Math.max(0, milkSays(() => box('pl').bottom - box('chips').bottom)) + 'px');
}
after('now', () => { pin(); skinSay('film'); }); after('volume', () => skinSay('vol')); after('time', () => skinSay('time'));
let art = false; new MutationObserver(() => { const a = app.classList.contains('art'); if (a !== art) { art = a; pin(); skinSay('film'); } }).observe(app, { attributes: true, attributeFilter: ['class'] });      // a cover comes a little later than its film, and the page makes room for it
for (const k of ['view', 'state', 'fit']) after(k, () => { pin(); skinSay('size'); });
/* The iPhone's own keyboard takes a moment to come up, and "fit" tells when it is there. One on Bluetooth tells nothing. */
let keysAt = 0; after('typed', open => { const f = () => { pin(); skinSay('size'); }; clearTimeout(keysAt); if (open) keysAt = setTimeout(f, 450); else f(); });
after('fingers', l => skinSay('fingers', l)); after('tapped', q => skinSay('tapped', q)); after('held', (c, q) => skinSay('held', c, q));
document.addEventListener('visibilitychange', () => skinSay('size')); new MutationObserver(() => skinSay('sheet')).observe($('sheetb'), { childList: true });
const themeFile = p => way.keep(p);
const dress = (n, plain) => change(n, () => { pin(); drawVol(); fitCover(); drawTime(true); few(); skinSay('size'); }, plain);
/* The list of themes. A choice shows at once, and the list stays for the next one. At home the others are fetched as soon as somebody looks at it,
   so they are there with the tap. */
function looks() {
  sheet(() => `<h2>${esc(t('skin'))}</h2><div class="looks" role="radiogroup" data-a="skin">${lookList(' pick')}</div>`, b => lookPick(b, v => { buzz(); ask({ t: 'skin', v }); dress(v); }));
  if (way.home) (async () => { for (const k of THEMES) if (app.classList.contains('sheet') && $('sheetb').querySelector('.looks')) try { await bring(k.id); } catch (e) {} })();
}
on.skin = v => dress(v.v); letters(() => { few(); pin(); skinSay('film'); });
