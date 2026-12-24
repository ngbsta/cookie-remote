/* ---- settings kept on this phone ---- */
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} },
};
const S = Object.assign({ lang: '', view: 'pad', speed: 1.8, scroll: 4, natural: true, glide: true, buzz: true, corr: true, quality: 1, touch: true, mon: 0 }, store.get('s', {}));
/* Before 1.1 a finger sliding over Aa was enough to switch autocorrect off for good, without a word about it. So it starts out on again, once. */
if (!(S.v >= 2)) { S.v = 2; S.corr = true; }
const save = () => store.set('s', S);
const app = $('app');

/* ---- SHA-256 and HMAC: the browser's own are off limits on a plain http page ---- */
const sha256 = (() => {
  const K = [], H = [];
  for (let n = 2; K.length < 64; n++) {
    let p = true;
    for (let d = 2; d * d <= n; d++) if (n % d === 0) { p = false; break; }
    if (!p) continue;
    if (H.length < 8) H.push((Math.sqrt(n) % 1) * 4294967296 | 0);
    K.push((Math.cbrt(n) % 1) * 4294967296 | 0);
  }
  return msg => {
    const l = msg.length, b = new Uint8Array(((l + 72) >> 6) << 6), v = new DataView(b.buffer), h = H.slice(), w = new Int32Array(64);
    b.set(msg); b[l] = 128; v.setUint32(b.length - 4, l * 8);
    const r = (x, n) => x >>> n | x << 32 - n;
    for (let o = 0; o < b.length; o += 64) {
      for (let i = 0; i < 64; i++) {
        if (i < 16) w[i] = v.getInt32(o + i * 4);
        else { const x = w[i - 15], y = w[i - 2]; w[i] = w[i - 16] + (r(x, 7) ^ r(x, 18) ^ x >>> 3) + w[i - 7] + (r(y, 17) ^ r(y, 19) ^ y >>> 10); }
      }
      let [a, c, d, e, f, g, j, k] = h;
      for (let i = 0; i < 64; i++) {
        const t1 = k + (r(f, 6) ^ r(f, 11) ^ r(f, 25)) + (f & g ^ ~f & j) + K[i] + w[i] | 0, t2 = (r(a, 2) ^ r(a, 13) ^ r(a, 22)) + (a & c ^ a & d ^ c & d) | 0;
        k = j; j = g; g = f; f = e + t1 | 0; e = d; d = c; c = a; a = t1 + t2 | 0;
      }
      [a, c, d, e, f, g, j, k].forEach((x, i) => { h[i] = h[i] + x | 0; });
    }
    const o = new Uint8Array(32); h.forEach((x, i) => new DataView(o.buffer).setInt32(i * 4, x));
    return o;
  };
})();
const bytes = s => new TextEncoder().encode(s);
const hex = b => [...b].map(x => x.toString(16).padStart(2, '0')).join('');
function hmac(key, msg) {
  const k = new Uint8Array(64), kb = bytes(key); k.set(kb.length > 64 ? sha256(kb) : kb);
  const join = (a, b) => { const o = new Uint8Array(a.length + b.length); o.set(a); o.set(b, a.length); return o; };
  return hex(sha256(join(k.map(x => x ^ 92), sha256(join(k.map(x => x ^ 54), bytes(msg))))));
}

/* ---- a secret made together over an open line (X25519), so the key cannot be read on its way when pairing by code ---- */
const unhex = s => Uint8Array.from(s.match(/../g) || [], x => parseInt(x, 16));
const x25519 = (() => {
  const p = 2n ** 255n - 19n, m = n => (n % p + p) % p, num = b => b.reduceRight((n, x) => n * 256n + BigInt(x), 0n);
  return (key, half) => {
    const k = Uint8Array.from(key), u = Uint8Array.from(half); k[0] &= 248; k[31] = k[31] & 127 | 64; u[31] &= 127;
    const s = num(k), x = m(num(u)); let a = 1n, b = 0n, c = x, d = 1n;
    for (let i = 254n; i >= 0n; i--) {
      const on = s >> i & 1n; if (on) { [a, c] = [c, a]; [b, d] = [d, b]; }
      const e = m((a + b) ** 2n), f = m((a - b) ** 2n), g = e - f, h = (c - d) * (a + b), j = (c + d) * (a - b);
      c = m(m(h + j) ** 2n); d = m(x * m(m(h - j) ** 2n)); a = m(e * f); b = m(g * m(e + 121665n * g));
      if (on) { [a, c] = [c, a]; [b, d] = [d, b]; }
    }
    let r = a; for (let e = p - 2n, g = b; e; e >>= 1n) { if (e & 1n) r = m(r * g); g = m(g * g); }
    return Uint8Array.from({ length: 32 }, () => { const o = Number(r & 255n); r >>= 8n; return o; });
  };
})();

/* ---- the key: in the part of the address that browsers never send ---- */
const frag = new URLSearchParams(location.hash.slice(1));
let KEY = frag.get('k') || store.get('key', '');
function keepKey(k) {
  KEY = k; store.set('key', k);
  // Stays in the address so that "Add to Home Screen" takes it along.
  history.replaceState(null, '', '/#k=' + k);
}
if (KEY) keepKey(KEY);
const standalone = navigator.standalone === true || matchMedia('(display-mode: standalone)').matches || matchMedia('(display-mode: fullscreen)').matches;
// The version in the name of the browser no longer changes, so iOS 26 is known by something only it can do.
document.documentElement.classList.toggle('home', standalone); document.documentElement.classList.toggle('i26', CSS.supports('-webkit-touch-callout', 'none') && CSS.supports('anchor-name', '--a'));
const isIp = /^\d+(\.\d+){3}$/.test(location.hostname);
const device = /iPad/.test(navigator.userAgent) || (/Mac/.test(navigator.platform) && navigator.maxTouchPoints > 1) ? 'iPad' : /iPhone/.test(navigator.userAgent) ? 'iPhone' : /Android/.test(navigator.userAgent) ? 'Android' : 'Phone';

/* ---- connection ---- */
let ws = null, live = false, info = { mons: [], favs: [], addr: [] }, http = '', rtt = 0, base = '', tries = 0, again = 0, heard = 0, seq = 0, sent = {}, why = '', slow = 0;
const on = {};               // message type -> handler, filled in by the other files
const now = () => performance.now();
function send(m) { if (live) ws.send(m); }
const ask = o => send(JSON.stringify(o));

/* Where to knock: at the address that worked last, and in between at all the others. Some of those may lead nowhere, a PC with
   a VPN has such, and each one costs seconds. So the good one gets every other turn. */
let good = location.host;
function host(n) {
  const l = [...new Set([location.host, ...store.get('addr', []).map(a => a.replace('http://', ''))])].filter(x => x !== good);
  return n < 2 || n % 2 || !l.length ? good : l[(n / 2 - 1) % l.length];
}
function state(s, reason) {
  why = reason || '';
  ['on', 'wait', 'off', 'pair', 'slow'].forEach(c => app.classList.toggle(c, c === s || (c === 'wait' && s === 'slow')));
  $('moon').innerHTML = cookie(s === 'off' || s === 'pair' ? 'ckm' : 'ck', 32);
  $('stt').textContent = s === 'on' ? t('on') : s === 'off' ? t('off') : s === 'pair' ? 'Cookie Remote' : t('wait');
  $('ms').textContent = '';
  if (on.state) queueMicrotask(on.state);
  if (s === 'on' || s === 'wait') return;
  const [a, b] = s === 'slow' ? [t('wait'), ''] : why === 'sleep' ? [t('sleepT'), t('sleepB')] : why === 'shut' ? [t('shutT'), t('shutB')] : why === 'key' ? [t('keyT'), t('keyB')]
    : why === 'fake' ? [t('fakeT'), t('fakeB')] : why === 'blocked' ? [t('waitT'), ''] : s === 'pair' ? [t('pairT'), t('pairB')] : [t('offT'), t('offB')];
  $('lostc').innerHTML = cookie(s === 'slow' || s === 'pair' ? 'ckl' : 'ckx', 132); $('lostt').textContent = a; $('lostb').textContent = b;
  $('codef').hidden = s !== 'pair' || why === 'blocked';
}
function drop() {            // the socket is dead or about to be: let go of everything that hangs on it
  const s = ws; ws = null;
  if (s) { s.onopen = s.onclose = s.onmessage = s.onerror = null; try { s.close(); } catch (e) {} }
  if (live) { live = false; if (on.gone) on.gone(); }
}
function lost() {
  const was = live;
  drop();
  if (app.classList.contains('pair')) return;
  if (was) { tries = 0; seen(); }
  tries++;
  if (tries > 2 || why === 'sleep' || why === 'shut') state('off', why);
  clearTimeout(again);
  again = setTimeout(connect, document.hidden ? 4000 : [80, 400, 900, 1600][tries - 1] || 2200);
}
function seen() { state('wait', why); clearTimeout(slow); slow = setTimeout(() => { if (!live && app.classList.contains('wait')) state('slow', why); }, 700); }
function connect() {
  clearTimeout(again);
  if (!KEY) return state('pair');
  drop();
  const at = host(tries), s = ws = new WebSocket('ws://' + at + '/ws'), mine = hex(crypto.getRandomValues(new Uint8Array(12)));
  let nonce = '';
  s.binaryType = 'arraybuffer';
  const limit = setTimeout(() => { if (ws === s && !live) lost(); }, 4000);
  s.onclose = s.onerror = () => { clearTimeout(limit); if (ws === s) lost(); };
  s.onmessage = e => {
    heard = now();
    if (typeof e.data !== 'string') { if (live && on.frame) on.frame(e.data); return; }
    const c = e.data[0];
    if (c === 'p') { const n = +e.data.slice(1).split(',')[0]; if (sent[n]) { const d = now() - sent[n]; rtt = rtt ? rtt * .7 + d * .3 : d; delete sent[n]; $('ms').textContent = Math.max(1, Math.round(rtt)) + ' ms'; } return; }
    if (c === 'c') { if (on.cursor) on.cursor(e.data.slice(1)); return; }
    let v; try { v = JSON.parse(e.data); } catch (x) { return; }
    if (live) { if (on[v.t]) on[v.t](v); return; }
    if (v.t === 'hi') { nonce = v.n; s.send(JSON.stringify({ t: 'auth', c: mine, h: hmac(KEY, 'phone:' + nonce + ':' + mine), name: device })); }
    else if (v.t === 'ok') {
      clearTimeout(limit);
      if (v.h !== hmac(KEY, 'pc:' + mine + ':' + nonce)) { drop(); state('off', 'fake'); return; }
      // The PC was updated while this page stayed open, as one on the home screen does for weeks: fetch the new one. Once, should that
      // not help, and only if the PC still answers where this page came from: elsewhere there would be no page at all.
      const made = v.build || v.ver;
      if (made !== '%BUILD%' && at === location.host && store.get('ver', '') !== made) { store.set('ver', made); if (store.get('ver', '') === made) { location.reload(); return; } }
      http = hmac(KEY, 'http:' + nonce).slice(0, 32); info = v; live = true; good = at; base = at === location.host ? '' : 'http://' + at; tries = 0; rtt = 0; sent = {};
      if (v.addr) store.set('addr', v.addr);
      clearTimeout(slow); state('on'); ping();
      if (on.live) on.live(v);
    } else if (v.t === 'no') {
      clearTimeout(limit); drop();
      if (v.why === 'wait') blocked(v.s); else { state('pair', 'key'); }
    }
  };
}
let bl = 0, free = 0;
function blocked(s) { clearInterval(bl); state('off', 'blocked'); free = Date.now() + s * 1000; showBlocked(); bl = setInterval(showBlocked, 1000); }
function showBlocked() { const l = Math.ceil((free - Date.now()) / 1000); if (l <= 0) { clearInterval(bl); why = ''; tries = 0; connect(); } else $('lostb').textContent = t('waitB', l); }
function ping() { if (!live) return; seq++; sent[seq] = now(); ws.send('p' + seq + ',' + Math.round(rtt)); }
setInterval(() => {
  if (!live || document.hidden) return;
  if (now() - heard > 5200) { lost(); return; }
  ping();
}, 1000);
function wake() {            // back from the lock screen: the old socket may be dead without anyone having noticed
  if (document.hidden) { if (on.away) on.away(); return; }
  if (!KEY || app.classList.contains('pair')) return;
  if (!live) { tries = 0; connect(); return; }
  const s = ws, h = heard; ping();
  setTimeout(() => { if (ws === s && live && heard === h) lost(); }, 1300);
}
document.addEventListener('visibilitychange', wake); addEventListener('pageshow', wake); addEventListener('online', wake); addEventListener('pagehide', () => { if (on.away) on.away(); });
on.no = v => { drop(); state('pair', v.why); };
let byeT = 0;
on.bye = v => { clearTimeout(byeT); if (v.why === 'failed') { why = ''; return; } why = v.why === 'sleep' ? 'sleep' : 'shut'; byeT = setTimeout(() => { if (live) lost(); }, 1500); };

/* ---- pairing by hand ---- */
function pairByCode(d) {
  const mine = crypto.getRandomValues(new Uint8Array(32)), half = hex(x25519(mine, [9, ...Array(31).fill(0)]));
  const s = new WebSocket('ws://' + location.host + '/ws'), fail = k => { s.onclose = null; s.close(); $('code').value = ''; label($('codee'), k); };
  s.onclose = () => fail('offT');
  s.onmessage = e => {
    const v = JSON.parse(e.data);
    if (v.t === 'hi') s.send(JSON.stringify({ t: 'code', d, p: half }));
    else if (v.t === 'key') { s.onclose = null; s.close(); $('code').blur(); const c = unhex(hmac(hex(x25519(mine, unhex(v.p))), half + ':' + v.p)); keepKey(String.fromCharCode(...unhex(v.k).map((x, i) => x ^ c[i]))); tries = 0; why = ''; state('wait'); connect(); }
    else if (v.t === 'no') { if (v.why === 'wait') { fail(''); blocked(v.s); } else fail('codeNo'); }
  };
}
$('code').addEventListener('input', e => { const v = e.target.value.replace(/\D/g, '').slice(0, 6); e.target.value = v; label($('codee')); if (v.length === 6) pairByCode(v); });
$('codef').addEventListener('submit', e => e.preventDefault());

/* ---- the lasting address: move there from a plain IP, once it is sure that it leads to this same PC ---- */
let settled = isIp ? '' : 'name';
async function findName() {
  if (!isIp || settled) return;
  for (const a of info.addr || []) {
    if (!/\.local(:|$)/.test(a)) continue;
    try {
      const c = new AbortController(), k = setTimeout(() => c.abort(), 2500), r = await fetch(a + '/id', { cache: 'no-store', signal: c.signal });
      clearTimeout(k);
      if ((await r.json()).id !== info.id) continue;
      settled = a;
      if (!standalone) { location.replace(a + '/#k=' + KEY + '&s=' + encodeURIComponent(JSON.stringify(S))); return; }
      if (on.named) on.named(true);
      return;
    } catch (e) {}
  }
  settled = 'ip';
  if (on.named) on.named(false);
}
if (frag.get('s')) try { Object.assign(S, JSON.parse(frag.get('s'))); save(); } catch (e) {}
