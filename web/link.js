/* ---- the connection: whether it is there, and what goes to and fro ----
   How it comes about is the business of the way (way.js). What the PC says is heard by whoever has put a handler into "on". */
const SPEAKS = 3;      // the language both ends speak, see docs/protocol.md
const S = Object.assign({ view: 'pad', speed: 1.8, scroll: 4, natural: true, glide: true, buzz: true, corr: true, quality: 1, touch: true, mon: 0 }, store.get('s', {}));
/* Before 1.1 a finger sliding over Aa was enough to switch autocorrect off for good, without a word about it. So it starts out on again, once. */
if (!(S.v >= 2)) { S.v = 2; S.corr = true; }
const save = () => { store.set('s', S); if (on.saved) on.saved(); };
onTablet = host.tablet;
const app = $('app');

let live = false, visits = 0, info = { mons: [], favs: [], addr: [] }, rtt = 0, again = 0, tries = 0, heard = 0, since = 0, seq = 0, sent = {}, why = '', slow = 0;
const on = {};               // message type -> handler, filled in by the other files
const after = (k, f) => { const g = on[k]; on[k] = (...a) => { if (g) g(...a); f(...a); }; };      // one more, after what is there already
const now = () => performance.now();
function send(m) { if (live) way.send(m); }
const ask = o => send(JSON.stringify(o));

function state(s, reason) {
  why = reason || '';
  ['on', 'wait', 'off', 'pair', 'slow'].forEach(c => app.classList.toggle(c, c === s || (c === 'wait' && s === 'slow')));
  $('moon').innerHTML = cookie(s === 'off' || s === 'pair' ? 'ckm' : 'ck', 32);
  $('stt').textContent = s === 'on' ? t('on') : s === 'off' ? t('off') : s === 'pair' ? 'Cookimote' : t('wait');
  $('ms').textContent = '';
  if (on.state) queueMicrotask(on.state);
  if (s === 'on' || s === 'wait') return;
  const said = { away: ['awayT', 'awayB'], net: ['netT', 'netB'], hub: ['hubT', 'hubB'], busy: ['busyT', 'busyB'], direct: ['directT', ''], fargone: ['farGoneT', 'farGoneB'], link: ['linkT', 'emptyB'], faroff: ['farOffT', 'farOffB'], ask: ['netAskT', 'netAskB'],
    sleep: ['sleepT', 'sleepB'], shut: ['shutT', 'shutB'], again: ['againT', 'againB'], key: ['keyT', 'keyB'], gone: ['goneT', 'keyB'], ticket: ['ticketT', 'ticketB'], fake: ['fakeT', 'fakeB'], blocked: ['waitT', ''], oldPc: ['oldT', 'oldPc'], oldPhone: ['oldT', 'oldPhone'] };
  const [a, b] = s === 'slow' ? ['wait', ''] : said[why] || (s === 'pair' ? ['pairT', 'pairB'] : way.home ? ['offT', host.home ? 'offIcon' : 'offB'] : ['awayT', 'awayB']);
  $('lostc').innerHTML = cookie(s === 'slow' || s === 'pair' ? 'ckl' : 'ckx', 132); $('lostt').textContent = t(a); $('lostb').textContent = b && t(b);
  $('codef').hidden = s !== 'pair' || why === 'blocked'; advise(s);
}
/* What can be done when a PC cannot be reached from afar: two pieces of advice if only the direct way is missing, the PC's address at home, another try. */
function advise(s) {
  const tip = k => `<div class="tip"><b>${esc(t(k + 'T'))}</b><span>${esc(t(k + 'B'))}</span></div>`, home = !way.home && way.local(), over = ['fargone', 'link', 'oldPc', 'oldPhone'].includes(why);
  $('lostx').innerHTML = s !== 'off' || way.home ? '' : (why === 'direct' ? tip('beside') + tip('else') : '') + (over ? '' : `<button class="btn main" id="lostr">${esc(t('retry'))}</button>`) + (home && !over ? `<a class="btn" href="${esc(home)}">${esc(t('homeGo'))}</a>` : '');
  if ($('lostr')) $('lostr').onclick = () => { host.tick(); pause = 0; tries = 0; why = ''; state('wait'); connect(); };
}
/* From afar every attempt costs somebody a call. So they come less and less often, until something changes or somebody asks for one. The first comes
   soon: a network that has just come back often needs a moment. */
let pause = 0;
function later() { clearTimeout(again); again = setTimeout(() => { if (!document.hidden) connect(); }, [1.2, 4, 8, 15, 30][pause++] * 1000 || 60000); }
/* A small mark beside "Connected": at home by the encrypted way, or from afar. A page that came from the PC itself is at home anyway and has none. */
function road(v) { info.road = v; const n = { near: ['house', 'roadNear'], far: ['globe', 'roadFar'] }[v], e = $('road'); e.innerHTML = n ? icon(n[0], 17) : ''; if (n) { e.setAttribute('role', 'img'); e.dataset.a = n[1]; e.setAttribute('aria-label', t(n[1])); } else for (const a of ['role', 'aria-label', 'data-a']) e.removeAttribute(a); app.classList.toggle('afar', v === 'far'); }
function drop() {            // the connection is dead or about to be: let go of everything that hangs on it
  way.close();
  if (live) { live = false; if (on.gone) on.gone(); }
}
function lost() {
  const was = live;
  drop(); if (was) oops.add(`the connection broke after ${Math.round((now() - since) / 1000)} s, ${Math.round(now() - heard)} ms after the last word`);
  if (app.classList.contains('pair')) return;
  if (was) { tries = 0; seen(); }
  tries++;
  if (tries > 2 || why === 'sleep' || why === 'shut' || why === 'again') state('off', why);
  clearTimeout(again);
  again = setTimeout(connect, document.hidden ? 4000 : [80, 400, 900, 1600][tries - 1] || 2200);
}
function seen() { state('wait', why); clearTimeout(slow); slow = setTimeout(() => { if (!live && app.classList.contains('wait')) state('slow', why); }, 700); }
function connect() {
  clearTimeout(again);
  if (!way.paired()) return state('pair');
  drop();
  way.open({
    ready(v, fresh) {
      info = v; live = true; visits++; heard = since = now(); tries = 0; rtt = 0; sent = {};
      clearTimeout(slow); label($('codee')); state('on'); road(v.road); pause = 0; ask({ t: 'agent', v: host.agent, home: host.home }); ping();
      // The link for an icon, opened in a browser: the PC lets nobody in with that.
      if (v.icon && !host.home) { unasked = true; return; }
      if (on.live) on.live(v);
      oops.say();
      if (fresh && v.new !== false && on.joined) on.joined(v.me); else if (fresh && !way.home) addHint();
    },
    text(m) {
      heard = now();
      const c = m[0];
      if (c === 'p') { const n = +m.slice(1).split(',')[0]; if (sent[n]) { const d = now() - sent[n]; rtt = rtt ? rtt * .7 + d * .3 : d; delete sent[n]; $('ms').textContent = Math.max(1, Math.round(rtt)) + ' ms'; } return; }
      if (c === 'c') { if (on.cursor) on.cursor(m.slice(1)); return; }
      let v; try { v = JSON.parse(m); } catch (x) { return; }
      if (on[v.t]) on[v.t](v);
    },
    frame(b) { heard = now(); if (on.frame) on.frame(b); },
    /* The browser may be asking something that nobody understands without a word about it. */
    hint(k) { if (!live && app.classList.contains('wait')) { if (!app.classList.contains('slow')) state('slow', why); $('lostb').textContent = t(k); } },
    lost,
    refused(w, more) {
      drop(); oops.add('no way in: ' + w + (typeof more === 'string' ? ', ' + more : ''));
      // On a phone that has just come back, or changed its network, the first call may well come to nothing. If the second one does too there is something to say.
      if ((w === 'net' || w === 'hub') && !pause && app.classList.contains('wait')) return later();
      clearTimeout(slow);
      if (['away', 'net', 'hub', 'busy', 'direct', 'faroff', 'ask'].includes(w)) { state('off', w); if (w === 'ask') again = setTimeout(connect, 2200); else later(); }
      else if (w === 'gone' && !way.home) state('off', 'fargone'); else if (w === 'wait') blocked(more); else if (w === 'fake') state('off', 'fake'); else if (w === 'old') state('off', more === 'pc' ? 'oldPc' : 'oldPhone');
      else if (w === 'code') { state('pair', why); label($('codee'), 'codeNo'); } else state('pair', w);
    },
  });
}
let bl = 0, free = 0;
function blocked(s) { clearInterval(bl); state('off', 'blocked'); free = Date.now() + s * 1000; showBlocked(); bl = setInterval(showBlocked, 1000); }
function showBlocked() { const l = Math.ceil((free - Date.now()) / 1000); if (l <= 0) { clearInterval(bl); why = ''; tries = 0; connect(); } else $('lostb').textContent = t('waitB', l); }
function ping() { if (!live) return; seq++; sent[seq] = now(); send('p' + seq + ',' + Math.round(rtt)); }
let beat = 0;
setInterval(() => {
  const still = now() - beat > 3000; beat = now();
  if (!live || document.hidden) return;
  // A page that stood still itself could not hear anything. From afar it asks first, as a new connection takes a while there. At home that is quicker than asking.
  if (now() - heard > 5200) { if (still && !way.home) wake(); else lost(); return; }
  ping();
}, 1000);
function wake() {            // back from the lock screen: the old connection may be dead without anyone having noticed
  if (document.hidden) { if (on.away) on.away(); return; }
  if (!way.paired() || app.classList.contains('pair')) return;
  if (!live) { if (why === 'fargone' || why === 'link') return; tries = pause = 0; if (!way.home) seen(); connect(); return; }
  const h = heard; ping();
  setTimeout(() => { if (live && heard === h) lost(); }, 1300);
}
document.addEventListener('visibilitychange', wake); addEventListener('pageshow', e => { if (e.persisted) wake(); }); host.moved(wake); addEventListener('pagehide', () => { if (on.away) on.away(); });
let unasked = false;
on.no = v => { drop(); if (!way.home) { state('off', unasked ? 'link' : v.why === 'faroff' ? 'faroff' : 'fargone'); return; } state('pair', v.why === 'gone' ? 'gone' : 'key'); };
on.road = v => road(v.v);
let byeT = 0;
on.bye = v => { clearTimeout(byeT); if (v.why === 'failed') { why = ''; return; } why = { sleep: 'sleep', restart: 'again' }[v.why] || 'shut'; byeT = setTimeout(() => { if (live) lost(); }, 1500); };

/* ---- pairing with the six digits ---- */
$('code').addEventListener('input', e => {
  const v = e.target.value.replace(/\D/g, '').slice(0, 6); e.target.value = v; label($('codee')); if (v.length < 6) return;
  e.target.value = ''; e.target.blur(); way.code(v); tries = 0; why = ''; state('wait'); connect();
});
$('codef').addEventListener('submit', e => e.preventDefault());

/* ---- the lasting address: a page in the browser moves there, once it is sure that it leads to this same PC ---- */
let settled = '';
async function settle() {
  if (settled) return;
  settled = await way.settle(S);
  if (settled && on.settled) on.settled(settled);
}
/* What a page at another address has sent along counts once. The little page on the internet hands it over anew whenever it is opened, and whatever was changed here in between would be
   lost with it. A phone that was here before anybody took note of that has it already. */
if (way.carried) {
  if (way.carried !== store.get('carried', store.get('s', null) && way.carried)) try { Object.assign(S, JSON.parse(way.carried)); save(); } catch (e) {}
  store.set('carried', way.carried);
}
