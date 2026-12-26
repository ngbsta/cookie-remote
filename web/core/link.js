/* ---- the conversation with the PC: whether there is one, and what goes to and fro ----
   How it comes about is the business of the way. What the PC says is heard by whoever has put a handler into "on", see docs/protocol.md.
   What somebody sees of all this is the business of the screens. They bring `view`:
     state(s, why, more, screen)   on: the PC is there. wait: it is being looked for, and for a moment that is all there is to say. slow: that takes its time.
                                   off: it is not there, and `why` is the reason. pair: neither is any way to it
     road(v)                       "near" or "far", and nothing at the PC's own address at home
     delay(ms)                     how long the PC takes to answer
     hint(k)                       somebody may be asked something right now that nobody understands without a word about it
     later(go)                     calls go() when it is time for the next attempt, see retry.js
     left(seconds)                 there were too many wrong attempts, and the next one has to wait for so long */
const SPEAKS = 3;      // the language both ends speak
/* From these nobody comes back without having asked for it. */
const GIVEN_UP = ['ended', 'gone', 'used', 'refused', 'key'];
/* Here the next attempt comes by itself. */
const PASSES = ['away', 'net', 'hub', 'busy', 'direct', 'faroff'];

let live = false, phase = 'wait', why = '';                      // whether the PC is there, what is shown (see view.state) and the reason
let info = { mons: [], favs: [], addr: [] }, visits = 0;         // the PC's first message, and how many there have been
let again = 0, tries = 0, slow = 0, resting = false;             // the next attempt, how many have failed, and whether nobody wants one
let heard = 0, since = 0, seq = 0, sent = {}, rtt = 0, beat = 0;
const on = {};               // message type -> handler, filled in by the other files
/* One more, after what is there already. */
const after = (k, f) => { const g = on[k]; on[k] = (...a) => { if (g) g(...a); f(...a); }; };
const now = () => performance.now();
function send(m) { if (live) way.send(m); }
const ask = o => send(JSON.stringify(o));

function state(s, reason, more, screen) {
  why = reason || '';
  phase = s;
  view.state(s, why, more, screen);
}
const waiting = () => phase === 'wait' || phase === 'slow';

/* ---- one attempt ---- */
function connect() {
  clearTimeout(again);
  if (!way.paired()) return state('pair');
  drop();
  way.open({ ready, text: hear, frame, hint: explain, lost, refused });
}
function ready(v, fresh) {
  info = v; live = true; visits++; resting = false; coding = null;
  heard = since = now();
  tries = rtt = 0; sent = {};
  clearTimeout(slow);
  if (on.arrived) on.arrived(v);
  state('on');
  view.road(v.road);
  ask({ t: 'agent', v: host.agent, home: host.home });
  ping();
  // The link for an icon, opened in a browser: the PC lets nobody in with that.
  if (v.icon && !host.home) { unasked = true; return; }
  if (on.live) on.live(v);
  oops.say();
  if (!fresh) return;
  if (v.new !== false && on.joined) on.joined(v.me); else if (on.known) on.known();
}
function hear(m) {
  heard = now();
  if (m[0] === 'p') return pong(+m.slice(1).split(',')[0]);
  if (m[0] === 'c') { if (on.cursor) on.cursor(m.slice(1)); return; }
  let v;
  try { v = JSON.parse(m); } catch (x) { return; }
  if (on[v.t]) on[v.t](v);
}
function frame(buffer) {
  heard = now();
  if (on.frame) on.frame(buffer);
}
/* The browser may be asking something that nobody understands without a word about it. */
function explain(k) {
  if (live || !waiting()) return;
  if (phase !== 'slow') state('slow', why);
  view.hint(k);
}
function refused(w, more) {
  drop();
  oops.add('no way in: ' + w + (typeof more === 'string' ? ', ' + more : ''));
  if ((w === 'code' || w === 'wait') && coded(w, more)) return;
  coding = null;
  // On a phone that has just come back, or changed its network, the first call may well come to nothing. If the second one does too there is something to say.
  if ((w === 'net' || w === 'hub') && !retry.tries && waiting()) return view.later(connect);
  clearTimeout(slow);
  if (w === 'wait') return blocked(more);
  state('off', { ticket: 'used', code: 'used', old: more === 'pc' ? 'oldPc' : 'oldPhone' }[w] || w);
  if (w === 'ask') again = setTimeout(connect, 2200); else if (PASSES.includes(w)) view.later(connect);
}

/* ---- the end of a connection, and the way back ---- */
/* The connection is dead or about to be: let go of everything that hangs on it. */
function drop() {
  way.close();
  if (!live) return;
  live = false;
  if (on.gone) on.gone();
}
function lost() {
  const was = live;
  drop();
  if (was) oops.add(`the connection broke after ${Math.round((now() - since) / 1000)} s, ${Math.round(now() - heard)} ms after the last word`);
  if (coded('far') || resting || phase === 'pair') return;
  if (was) { tries = 0; seek(); }
  tries++;
  if (tries > 2 || why === 'sleep' || why === 'shut' || why === 'again') state('off', why);
  clearTimeout(again);
  again = setTimeout(connect, host.hidden() ? 4000 : [80, 400, 900, 1600][tries - 1] || 2200);
}
/* It is being looked for. If that takes longer than a moment there is more to say about it. */
function seek() {
  state('wait', why);
  clearTimeout(slow);
  slow = setTimeout(() => { if (!live && waiting()) state('slow', why); }, 700);
}
/* Somebody has had enough for now. Nothing connects by itself then until somebody asks for it, and nothing is lost: this device stays paired. */
function hangUp() { stopTrying(); tries = 0; state('off', 'ended'); }
function stopTrying() { resting = true; clearTimeout(again); retry.anew(); drop(); }
/* Somebody asked for the next attempt. */
function tryAgain() {
  resting = false; tries = 0;
  retry.anew();
  if (GIVEN_UP.includes(why)) state('slow');
  connect();
}
let blockedT = 0, blockedUntil = 0;
function blocked(seconds) {
  clearInterval(blockedT);
  blockedUntil = Date.now() + seconds * 1000;
  state('off', 'blocked');
  stillBlocked();
  blockedT = setInterval(stillBlocked, 1000);
}
/* Says for how long it still is, and tries again when that is over. */
function stillBlocked() {
  const left = Math.ceil((blockedUntil - Date.now()) / 1000);
  if (left > 0) return view.left(left);
  clearInterval(blockedT);
  why = ''; tries = 0;
  connect();
}

/* ---- whoever waits to hear what became of the six digits, where they go straight to the PC ---- */
let coding = null;
const byCode = digits => new Promise((ok, no) => { coding = no; way.code(digits); connect(); });
function coded(w, s) {
  const no = coding;
  coding = null;
  if (no) no({ why: w, s });
  return !!no;
}

/* ---- is anybody there? Asked once a second ---- */
function ping() {
  if (!live) return;
  sent[++seq] = now();
  send('p' + seq + ',' + Math.round(rtt));
}
function pong(n) {
  if (!sent[n]) return;
  const d = now() - sent[n];
  rtt = rtt ? rtt * .7 + d * .3 : d;
  delete sent[n];
  view.delay(Math.max(1, Math.round(rtt)));
}
setInterval(() => {
  const still = now() - beat > 3000;
  beat = now();
  if (!live || host.hidden()) return;
  if (now() - heard <= 5200) return ping();
  // A page that stood still itself could not hear anything. From afar it asks first, as a new connection takes a while there. At home that is quicker than asking.
  if (still && !way.home) wake(); else lost();
}, 1000);
/* Back from the lock screen: the old connection may be dead without anyone having noticed. */
function wake() {
  if (host.hidden()) { if (on.away) on.away(); return; }
  if (resting || !way.paired() || phase === 'pair') return;
  if (!live) {
    if (GIVEN_UP.includes(why)) return;
    tries = 0;
    retry.anew();
    if (!way.home && phase !== 'off') seek();
    return connect();
  }
  const h = heard;
  ping();
  setTimeout(() => { if (live && heard === h) lost(); }, 1300);
}
host.seen(wake); host.moved(wake); host.leaves(() => { if (on.away) on.away(); });

/* ---- what the PC says about the connection itself ---- */
let unasked = false, byeT = 0;
on.no = v => {
  drop();
  state('off', unasked ? 'used' : v.why === 'faroff' ? 'faroff' : v.why === 'gone' || !way.home ? 'gone' : 'key');
};
on.road = v => { info.road = v.v; view.road(v.v); };
on.bye = v => {
  clearTimeout(byeT);
  if (v.why === 'failed') { why = ''; return; }
  why = { sleep: 'sleep', restart: 'again' }[v.why] || 'shut';
  byeT = setTimeout(() => { if (live) lost(); }, 1500);
};
