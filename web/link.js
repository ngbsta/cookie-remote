/* ---- the connection: whether it is there, and what goes to and fro ----
   How it comes about is the business of the way (way.js). What the PC says is heard by whoever has put a handler into "on". */
const SPEAKS = 3;      // the language both ends speak, see docs/protocol.md
const S = Object.assign({ view: 'pad', speed: 1.8, scroll: 4, natural: true, glide: true, buzz: true, corr: true, quality: 1, touch: true, mon: 0 }, store.get('s', {}));
/* Before 1.1 a finger sliding over Aa was enough to switch autocorrect off for good, without a word about it. So it starts out on again, once. */
if (!(S.v >= 2)) { S.v = 2; S.corr = true; }
const save = () => { store.set('s', S); if (on.saved) on.saved(); };
onTablet = host.tablet;
const app = $('app');

let live = false, visits = 0, info = { mons: [], favs: [], addr: [] }, rtt = 0, again = 0, tries = 0, heard = 0, since = 0, seq = 0, sent = {}, why = '', slow = 0, resting = false;
const on = {};               // message type -> handler, filled in by the other files
const after = (k, f) => { const g = on[k]; on[k] = (...a) => { if (g) g(...a); f(...a); }; };      // one more, after what is there already
const now = () => performance.now();
function send(m) { if (live) way.send(m); }
const ask = o => send(JSON.stringify(o));

/* on: the PC is there. wait: it is being looked for, and for a moment that is all there is to say. slow: that takes its time. off, pair: it is not there, and pair is the screen for the
   six digits. What is said then and what can be done about it is the business of off.js; `why` is the reason, `screen` another word for it there. */
function state(s, reason, more, screen) {
  why = reason || '';
  ['on', 'wait', 'off', 'pair', 'slow'].forEach(c => app.classList.toggle(c, c === s || (c === 'wait' && s === 'slow')));
  $('moon').innerHTML = cookie(s === 'off' || s === 'pair' ? 'ckm' : 'ck', 32);
  $('stt').textContent = t(s === 'on' ? 'on' : s === 'off' || s === 'pair' ? 'off' : 'wait');
  $('ms').textContent = ''; $('st').disabled = s !== 'on';
  if (s !== 'on' && s !== 'wait') return off.show(screen || (s === 'slow' ? 'wait' : s === 'pair' ? 'pair' : why || 'away'), more);
  off.hide(s === 'on'); sized();
}
const sized = () => { if (on.state) queueMicrotask(on.state); };
off.at = {
  name: () => info.pc || (way.home ? store.get('pc', '') : way.name) || '', pcs: way.pcs, look: way.look, to: way.to, beg: way.beg, home: () => !way.home && way.local(), sized, steady: way.home, aside: way.home && host.home && 'offIcon',
  turn(w, more) { if (w === 'wait' || w === 'late') state('slow', why, more, w); else state(w === 'pair' ? 'pair' : 'off', w, more); },
  rest() { resting = true; clearTimeout(again); off.soon(); drop(); },
  again() { host.tick(); resting = false; tries = 0; off.soon(); if (way.home) way.code(''); if (GIVEN_UP.includes(why)) state('slow'); connect(); },
  /* At home the digits go straight to the PC that this page came from. */
  meet: way.home ? d => new Promise((ok, no) => { coding = no; way.code(d); connect(); }) : way.meet,
  /* The page is opened anew with the invitation in its address, as by a link: so it works with every little page, however old that is. */
  take: !way.home && (i => { host.page.hold('i=' + i); host.page.anew(); }),
};
/* From these nobody comes back without having asked for it. */
const GIVEN_UP = ['ended', 'gone', 'used', 'refused', 'key'];
let coding = null;      // whoever waits to hear what became of the six digits
const coded = (w, s) => { const no = coding; coding = null; if (no) no({ why: w, s }); return !!no; };
/* Somebody has had enough for now. Nothing connects by itself then until the page is opened anew, and nothing is lost: this phone stays paired. */
function hangUp() { off.at.rest(); tries = 0; state('off', 'ended'); }
const later = () => off.later(connect);
/* A small mark beside "Connected": at home by the encrypted way, or from afar. A page that came from the PC itself is at home anyway and has none. */
function road(v) { info.road = v; const n = { near: ['house', 'roadNear'], far: ['globe', 'roadFar'] }[v], e = $('road'); e.innerHTML = n ? icon(n[0], 17) : ''; if (n) { e.setAttribute('role', 'img'); e.dataset.a = n[1]; e.setAttribute('aria-label', t(n[1])); } else for (const a of ['role', 'aria-label', 'data-a']) e.removeAttribute(a); app.classList.toggle('afar', v === 'far'); }
function drop() {            // the connection is dead or about to be: let go of everything that hangs on it
  way.close();
  if (live) { live = false; if (on.gone) on.gone(); }
}
function lost() {
  const was = live;
  drop(); if (was) oops.add(`the connection broke after ${Math.round((now() - since) / 1000)} s, ${Math.round(now() - heard)} ms after the last word`);
  if (coded('far') || resting || app.classList.contains('pair')) return;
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
      info = v; live = true; visits++; heard = since = now(); tries = 0; rtt = 0; sent = {}; resting = false; coding = null; if (way.home) store.set('pc', v.pc);
      clearTimeout(slow); state('on'); road(v.road); ask({ t: 'agent', v: host.agent, home: host.home }); ping();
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
    hint(k) { if (!live && app.classList.contains('wait')) { if (!app.classList.contains('slow')) state('slow', why); off.hint(k); } },
    lost,
    refused(w, more) {
      drop(); oops.add('no way in: ' + w + (typeof more === 'string' ? ', ' + more : ''));
      if ((w === 'code' || w === 'wait') && coded(w, more)) return; coding = null;
      // On a phone that has just come back, or changed its network, the first call may well come to nothing. If the second one does too there is something to say.
      if ((w === 'net' || w === 'hub') && !off.tries && app.classList.contains('wait')) return later();
      clearTimeout(slow);
      if (w === 'wait') return blocked(more);
      state('off', { ticket: 'used', code: 'used', old: more === 'pc' ? 'oldPc' : 'oldPhone' }[w] || w);
      if (w === 'ask') again = setTimeout(connect, 2200); else if (['away', 'net', 'hub', 'busy', 'direct', 'faroff'].includes(w)) later();
    },
  });
}
let bl = 0, free = 0;
function blocked(s) { clearInterval(bl); state('off', 'blocked'); free = Date.now() + s * 1000; showBlocked(); bl = setInterval(showBlocked, 1000); }
function showBlocked() { const l = Math.ceil((free - Date.now()) / 1000); if (l <= 0) { clearInterval(bl); why = ''; tries = 0; connect(); } else off.note(t('waitB', l)); }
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
  if (resting || !way.paired() || app.classList.contains('pair')) return;
  if (!live) { if (GIVEN_UP.includes(why)) return; tries = 0; off.soon(); if (!way.home && !app.classList.contains('off')) seen(); connect(); return; }
  const h = heard; ping();
  setTimeout(() => { if (live && heard === h) lost(); }, 1300);
}
document.addEventListener('visibilitychange', wake); addEventListener('pageshow', e => { if (e.persisted) wake(); }); host.moved(wake); addEventListener('pagehide', () => { if (on.away) on.away(); });
let unasked = false;
on.no = v => { drop(); state('off', unasked ? 'used' : v.why === 'faroff' ? 'faroff' : v.why === 'gone' || !way.home ? 'gone' : 'key'); };
on.road = v => road(v.v);
let byeT = 0;
on.bye = v => { clearTimeout(byeT); if (v.why === 'failed') { why = ''; return; } why = { sleep: 'sleep', restart: 'again' }[v.why] || 'shut'; byeT = setTimeout(() => { if (live) lost(); }, 1500); };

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
