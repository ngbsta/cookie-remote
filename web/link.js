/* ---- the connection: whether it is there, and what goes to and fro ----
   How it comes about is the business of the way (way.js). What the PC says is heard by whoever has put a handler into "on". */
const SPEAKS = 3;      // the language both ends speak, see docs/protocol.md
const S = Object.assign({ view: 'pad', speed: 1.8, scroll: 4, natural: true, glide: true, buzz: true, corr: true, quality: 1, touch: true, mon: 0 }, store.get('s', {}));
/* Before 1.1 a finger sliding over Aa was enough to switch autocorrect off for good, without a word about it. So it starts out on again, once. */
if (!(S.v >= 2)) { S.v = 2; S.corr = true; }
const save = () => store.set('s', S);
onTablet = host.tablet;
const app = $('app');

let live = false, visits = 0, info = { mons: [], favs: [], addr: [] }, rtt = 0, again = 0, tries = 0, heard = 0, seq = 0, sent = {}, why = '', slow = 0;
const on = {};               // message type -> handler, filled in by the other files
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
  const said = { sleep: ['sleepT', 'sleepB'], shut: ['shutT', 'shutB'], again: ['againT', 'againB'], key: ['keyT', 'keyB'], gone: ['goneT', 'keyB'], ticket: ['ticketT', 'ticketB'], fake: ['fakeT', 'fakeB'], blocked: ['waitT', ''], oldPc: ['oldT', 'oldPc'], oldPhone: ['oldT', 'oldPhone'] };
  const [a, b] = s === 'slow' ? ['wait', ''] : said[why] || (s === 'pair' ? ['pairT', 'pairB'] : ['offT', 'offB']);
  $('lostc').innerHTML = cookie(s === 'slow' || s === 'pair' ? 'ckl' : 'ckx', 132); $('lostt').textContent = t(a); $('lostb').textContent = b && t(b);
  $('codef').hidden = s !== 'pair' || why === 'blocked';
}
function drop() {            // the connection is dead or about to be: let go of everything that hangs on it
  way.close();
  if (live) { live = false; if (on.gone) on.gone(); }
}
function lost() {
  const was = live;
  drop();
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
      info = v; live = true; visits++; heard = now(); tries = 0; rtt = 0; sent = {};
      clearTimeout(slow); label($('codee')); state('on'); ping();
      if (on.live) on.live(v);
      if (fresh && on.joined) on.joined(v.me);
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
    lost,
    refused(w, more) {
      drop(); clearTimeout(slow);
      if (w === 'wait') blocked(more); else if (w === 'fake') state('off', 'fake'); else if (w === 'old') state('off', more === 'pc' ? 'oldPc' : 'oldPhone');
      else if (w === 'code') { state('pair', why); label($('codee'), 'codeNo'); } else state('pair', w);
    },
  });
}
let bl = 0, free = 0;
function blocked(s) { clearInterval(bl); state('off', 'blocked'); free = Date.now() + s * 1000; showBlocked(); bl = setInterval(showBlocked, 1000); }
function showBlocked() { const l = Math.ceil((free - Date.now()) / 1000); if (l <= 0) { clearInterval(bl); why = ''; tries = 0; connect(); } else $('lostb').textContent = t('waitB', l); }
function ping() { if (!live) return; seq++; sent[seq] = now(); send('p' + seq + ',' + Math.round(rtt)); }
setInterval(() => {
  if (!live || document.hidden) return;
  if (now() - heard > 5200) { lost(); return; }
  ping();
}, 1000);
function wake() {            // back from the lock screen: the old connection may be dead without anyone having noticed
  if (document.hidden) { if (on.away) on.away(); return; }
  if (!way.paired() || app.classList.contains('pair')) return;
  if (!live) { tries = 0; connect(); return; }
  const h = heard; ping();
  setTimeout(() => { if (live && heard === h) lost(); }, 1300);
}
document.addEventListener('visibilitychange', wake); addEventListener('pageshow', e => { if (e.persisted) wake(); }); addEventListener('online', wake); addEventListener('pagehide', () => { if (on.away) on.away(); });
on.no = v => { drop(); state('pair', v.why === 'gone' ? 'gone' : 'key'); };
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
if (way.carried) try { Object.assign(S, JSON.parse(way.carried)); save(); } catch (e) {}
