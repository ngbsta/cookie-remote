/* ---- what a theme on the phone gets to hear: the film, the volume, the fingers, the tab ---- */
const after = (k, f) => { const g = on[k]; on[k] = (...a) => { if (g) g(...a); f(...a); }; };      // comes after what is already there
/* where the film is, 0 to 1. The finger on the bar counts more than the film itself. */
const filmAt = () => !P || !P.dur ? 0 : clamp((scrub === null ? playPos() : scrub) / P.dur, 0, 1);
const calmly = () => calm.matches;
/* draws with the next picture of the page, or after a while when nothing is in a hurry */
const pulse = draw => { let a = 0, b = 0; const me = { now() { if (a) return; clearTimeout(b); b = 0; a = requestAnimationFrame(n => { a = 0; draw(n); }); }, later(ms) { if (!a && !b) b = setTimeout(() => { b = 0; me.now(); }, ms); }, stop() { cancelAnimationFrame(a); clearTimeout(b); a = b = 0; }, rests: () => !a }; return me; };
/* Every key stays where it is in Milk. Nearly all do by themselves. Where the words above them are longer or shorter in other letters, the page
   is laid out in Milk for a moment that is never painted, and the difference is taken back. */
const milkSays = f => { const was = page.classList.contains('still'); page.classList.add('still'); page.classList.remove(SKIN); const v = f(); page.classList.add(SKIN); void page.offsetWidth; page.classList.toggle('still', was); return v; };
function pin() {
  const box = id => $(id).getBoundingClientRect(), i = $('none').firstElementChild, x = $('xmode'); i.style.marginBottom = x.style.width = '';
  if (!SKINS[SKIN]) return;
  if (S.view === 'scr') x.style.width = milkSays(() => box('xmode').width) + 'px';
  if (S.view !== 'play' || !live) return;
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
const dress = (n, plain) => change(n, () => { pin(); drawVol(); fitCover(); drawTime(true); few(); skinSay('size'); }, plain);
/* The Oven's pictures come from the PC, once for every version. They are fetched in a quiet moment, so they are there when somebody chooses it. */
const ahead = async () => { for (const n of '%PICS%'.split(' ')) { while (document.hidden || !live) await new Promise(r => setTimeout(r, 2000)); await new Promise(r => { const i = new Image(); i.onload = i.onerror = r; i.src = `/skin/${n}.webp?v=%BUILD%`; }); } };
setTimeout(ahead, 3000);
on.skin = v => dress(v.v); letters(() => { few(); pin(); skinSay('film'); });
