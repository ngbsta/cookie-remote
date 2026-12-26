/* The introduction service: who may take a hub, who reaches whom, and what a stranger learns (nothing). */
import { createHash, randomBytes } from 'node:crypto';
import { hub } from './hub.mjs';
let bad = 0; const check = (what, ok, more) => { if (!ok) bad++; console.log(ok ? 'ok   ' : 'FAIL ', what, ok || more === undefined ? '' : JSON.stringify(more)); };
const DOOR = 'https://door.test', PORT = 8793, id = () => randomBytes(16).toString('base64url'), nameOf = k => createHash('sha256').update(k).digest().subarray(0, 16).toString('base64url'), sleep = ms => new Promise(r => setTimeout(r, ms));
/* A connection that remembers what it heard. */
function call(path, headers = {}, port = PORT) {
  const s = new WebSocket(`ws://127.0.0.1:${port}/${path}`, { headers }), me = { s, heard: [], shut: null, open: false, say: o => s.send(typeof o === 'string' ? o : JSON.stringify(o)) };
  s.onopen = () => { me.open = true; }; s.onmessage = e => e.data === 'pong' ? me.pong = true : me.heard.push(JSON.parse(e.data)); s.onclose = e => { me.shut = e.code; }; s.onerror = () => {}; return me;
}
const until = async (f, ms = 2500) => { for (const end = Date.now() + ms; Date.now() < end; await sleep(10)) if (f()) return true; return f(); };
const phone = (h, slot, port, from = DOOR) => call(`1/${h}/${slot}`, { Origin: from, 'CF-Connecting-IP': '203.0.113.7' }, port), ends = (c, t) => until(() => c.shut !== null && c.heard.length === 1 && c.heard[0].t === t);
async function pc(key, slots, ver = '3.0.0', port = PORT) { const c = call('1/' + nameOf(key), { 'X-Cookimote-Key': key, 'CF-Connecting-IP': '198.51.100.9' }, port); await until(() => c.open || c.shut !== null); if (c.open) { c.say({ t: 'hello', ver, slots }); await until(() => c.heard.length || c.shut !== null); } return c; }

/* A phone that gets no line: its letter is a request, and what comes back is read line by line. */
async function plain(h, slot, m, { call = '', from = DOOR, port = PORT } = {}) {
  const cut = new AbortController(), me = { heard: [], over: false, end: () => cut.abort() }, r = await fetch(`http://127.0.0.1:${port}/1/${h}/${slot}${call && '/' + call}`, { method: 'POST', body: m, signal: cut.signal, headers: { 'CF-Connecting-IP': '203.0.113.7', ...(from && { Origin: from }) } });
  me.status = r.status; me.may = r.headers.get('access-control-allow-origin'); let t = ''; const d = new TextDecoder();
  if (r.body) (async () => { for await (const c of r.body) { t += d.decode(c, { stream: true }); const l = t.split('\n'); t = l.pop(); me.heard.push(...l.map(x => { try { return JSON.parse(x); } catch (e) { return x; } })); } })().catch(() => {}).then(() => { me.over = true; }); else me.over = true;
  return me;
}

const m = await hub(PORT, DOOR), key = id() + id(), h = nameOf(key), [a, b] = [id(), id()];
const one = await pc(key, [a, b]); check('a PC takes its hub', one.heard[0]?.t === 'hello', one);
one.say('ping'); check('and hears that somebody is there', await until(() => one.pong)); const thief = call('1/' + h, { 'X-Cookimote-Key': id() }), bare = call('1/' + h); await until(() => thief.shut !== null && bare.shut !== null); check('nobody else can, with another key or none', !thief.open && !bare.open && one.shut === null, [thief, bare]);
const p = phone(h, a); await until(() => p.open); p.say({ t: 'letter', m: 'sealed' }); await until(() => one.heard.length > 1); const l = one.heard[1]; check('a letter arrives, with the slot it came through', l?.m === 'sealed' && l.slot === a, l);
one.say({ t: 'letter', to: l.from, m: 'answer' }); await until(() => p.heard.length); check('and so does the answer', p.heard[0]?.m === 'answer', p.heard);
const q = phone(h, b); await until(() => q.open); q.say({ t: 'letter', m: 'other' }); await until(() => one.heard.length > 2); one.say({ t: 'letter', to: one.heard[2].from, m: 'for the other' }); await until(() => q.heard.length); check('to the one it is for', q.heard[0].m === 'for the other' && p.heard.length === 1, [p.heard, q.heard]);
const said = one.heard.length, away = nameOf('nobody'), strange = phone(h, id()), nobody = phone(away, id());
check('a slot the PC does not know gets the same answer as a PC that is away', await ends(strange, 'away') && await ends(nobody, 'away') && JSON.stringify(strange.heard) === JSON.stringify(nobody.heard) && strange.shut === nobody.shut, [strange, nobody]);
check('and the PC hears nothing of it', one.heard.length === said, one.heard.slice(said));
one.say({ t: 'hello', ver: '3.0.0', slots: [b] }); await sleep(150); check('a slot that was taken back is closed for new ones', await ends(phone(h, a), 'away'));
const other = phone(h, b, PORT, 'https://elsewhere.test'); await until(() => other.shut !== null); check('no other page can send its visitors here', !other.open, other);
const two = await pc(key, [a]); check('the PC that came last has the hub', two.heard[0]?.t === 'hello' && await until(() => one.shut === 4001), one.shut);
const n = phone(h, a); await until(() => n.open); n.say('no letter'); check('nonsense ends the call', await until(() => n.shut === 1008), n.shut);
const big = phone(h, a); await until(() => big.open); big.say({ t: 'letter', m: 'x'.repeat(20000) }); check('so does a letter that is too long', await until(() => big.shut === 1008) && two.heard.length === 1, big.shut);
const many = phone(h, a); await until(() => many.open); for (let i = 0; i < 20; i++) many.say({ t: 'letter', m: 'a' + i }); await until(() => many.shut !== null); check('and too many of them', many.shut === 1008 && two.heard.length === 13, [many.shut, two.heard.length]);
const crowd = []; for (let i = 0; i < 26; i++) { const c = phone(h, a); await until(() => c.open || c.shut !== null); crowd.push(c); } await sleep(200); check('only so many wait at one PC: the oldest give way', q.s.readyState > 1 && crowd.map(c => c.s.readyState > 1 ? '-' : 'x').join('') === '--' + 'x'.repeat(24), crowd.map(c => c.s.readyState));

const at = two.heard.length, w = await plain(h, a, 'sealed too'); check('without a line: the first letter is a request, and the page may read the answer', await until(() => two.heard.length > at && w.heard[0]?.t === 'call') && w.status === 200 && w.may === DOOR && two.heard[at].m === 'sealed too' && two.heard[at].slot === a && two.heard[at].from === w.heard[0].n, [w, two.heard.slice(at)]);
two.say({ t: 'letter', to: w.heard[0].n, m: 'one' }); await until(() => w.heard.length > 1); two.say({ t: 'letter', to: w.heard[0].n, m: 'two' }); check('what the PC says comes at once, one after the other', await until(() => w.heard.length > 2) && w.heard[1].m === 'one' && w.heard[2].m === 'two' && !w.over, w);
const add = await plain(h, a, 'and more', { call: w.heard[0].n }); check('it has something to add', add.status === 204 && await until(() => two.heard.length > at + 1) && two.heard[at + 1].from === w.heard[0].n && two.heard[at + 1].m === 'and more', [add, two.heard.slice(at)]);
const [f1, f2, f3, f4] = [await plain(h, a, 'x', { call: crypto.randomUUID() }), await plain(h, b, 'x', { call: w.heard[0].n }), await plain(h, a, 'x', { from: 'https://elsewhere.test' }), await plain(h, a, 'x'.repeat(20000))]; check('a call that nobody has, or in another place, another page, a letter that is too long: nothing', f1.status === 404 && f2.status === 404 && f3.status === 403 && !f3.may && f4.status === 413 && two.heard.length === at + 2, [f1.status, f2.status, f3.status, f4.status, two.heard.length - at]);
let left = 0; for (let i = 0; i < 20; i++) left += (await plain(h, a, 'a' + i, { call: w.heard[0].n })).status === 204; check('only so many letters', left === 10, left);
const s1 = await plain(h, id(), 'x'), s2 = await plain(nameOf('nobody'), id(), 'x'); await until(() => s1.over && s2.over); check('a stranger learns nothing from it either', s1.heard.length === 1 && s1.heard[0].t === 'away' && JSON.stringify([s1.heard, s1.status]) === JSON.stringify([s2.heard, s2.status]), [s1, s2]);
w.end(); const lots = []; for (let i = 0; i < 26; i++) lots.push(await plain(h, a, 'crowd')); await sleep(200); check('only so many of them wait at one PC', lots.slice(0, 2).every(x => x.over) && lots.slice(-20).every(x => !x.over), lots.map(x => x.over)); lots.forEach(x => x.end());

two.s.close(); check('a PC that leaves is away', await until(() => two.shut !== null) && await sleep(100) === undefined && await ends(phone(h, a), 'away'));
await m.dispose();

const old = await hub(PORT + 1, DOOR, '3.0.5'), o = await pc(key, [a], '3.0.4', PORT + 1), fine = await pc(id(), [a], '3.0.10', PORT + 1); check('a version that is no longer safe is told so, and let go', o.heard[0]?.t === 'unsafe' && await until(() => o.shut !== null) && fine.heard[0]?.t === 'hello', [o.heard, fine.heard]); check('its phones find nobody', await ends(phone(h, a, PORT + 1), 'away')); await old.dispose();
const few = await hub(PORT + 2, DOOR, '3.0.0', 5), calls = []; for (let i = 0; i < 9; i++) { const c = phone(h, id(), PORT + 2); await until(() => c.shut !== null); calls.push(c.heard[0]?.t); } const same = await plain(h, id(), 'x', { port: PORT + 2 }); await until(() => same.over); check('nor with plain requests', same.heard[0]?.t === 'busy' && same.may === DOOR, same); check('one home cannot use it all up', calls.filter(t => t === 'away').length === 5 && calls.filter(t => t === 'busy').length === 4, calls); await few.dispose();
console.log(bad ? `${bad} failed` : 'all well'); process.exit(bad ? 1 : 0);
