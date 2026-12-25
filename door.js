(() => {
'use strict';
/* ---- sealed letters, as RFC 9180 (HPKE) describes them ----
   DHKEM(P-256, HKDF-SHA256), HKDF-SHA256, AES-128-GCM, all done by the browser itself. A letter can only be opened by the one it is for and shows
   who sent it. With a third secret in the mix (psk, what an invitation carries) it also shows that the sender has seen that.
   A pair is { k: the private key, which the browser never gives out, p: the 65 bytes of the public one }. The same on the PC: src/remote/hpke.rs. */
const letters = (() => {
  const S = crypto.subtle, P = { name: 'ECDH', namedCurve: 'P-256' }, none = new Uint8Array(0), raw = s => new TextEncoder().encode(s);
  const join = (...l) => { const o = new Uint8Array(l.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of l) { o.set(x, i); i += x.length; } return o; };
  const KEM = join(raw('KEM'), [0, 16]), HPKE = join(raw('HPKE'), [0, 16, 0, 1, 0, 1]), V1 = raw('HPKE-v1');
  const mac = async (key, m) => new Uint8Array(await S.sign('HMAC', await S.importKey('raw', key.length ? key : new Uint8Array(32), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']), m));
  const extract = (suite, salt, label, ikm) => mac(salt, join(V1, suite, raw(label), ikm));
  // Nothing here needs more than the 32 bytes that one round gives.
  const expand = async (suite, prk, label, info, n) => (await mac(prk, join([0, n], V1, suite, raw(label), info, [1]))).slice(0, n);
  const meet = async (k, p) => new Uint8Array(await S.deriveBits({ name: 'ECDH', public: await S.importKey('raw', p, P, false, []) }, k, 256));
  const shared = async (first, second, enc, to, from) => expand(KEM, await extract(KEM, none, 'eae_prk', join(first, second)), 'shared_secret', join(enc, to, from), 32);
  async function cipher(secret, { info = none, aad = none, psk = none, id = none }, use) {
    const ctx = join([psk.length ? 3 : 2], await extract(HPKE, none, 'psk_id_hash', id), await extract(HPKE, none, 'info_hash', info)), s = await extract(HPKE, secret, 'secret', psk);
    return [{ name: 'AES-GCM', iv: await expand(HPKE, s, 'base_nonce', ctx, 12), additionalData: aad }, await S.importKey('raw', await expand(HPKE, s, 'key', ctx, 16), 'AES-GCM', false, [use])];
  }
  async function pair() { const k = await S.generateKey(P, false, ['deriveBits']); return { k: k.privateKey, p: new Uint8Array(await S.exportKey('raw', k.publicKey)) }; }
  return {
    pair, raw, join,
    async seal(from, to, about, msg, once) {
      const e = once || await pair(), [how, key] = await cipher(await shared(await meet(e.k, to), await meet(from.k, to), e.p, to, from.p), about, 'encrypt');
      return join(e.p, new Uint8Array(await S.encrypt(how, key, msg)));
    },
    /* Fails if it is not for us, not from them, not about this, or was changed on its way. */
    async open(me, from, about, letter) {
      const enc = letter.slice(0, 65), [how, key] = await cipher(await shared(await meet(me.k, enc), await meet(me.k, from), enc, me.p, from), about, 'decrypt');
      return new Uint8Array(await S.decrypt(how, key, letter.slice(65)));
    },
  };
})();
/* ---- the way to a PC over the internet, and past its web server at home ----
   First a letter goes to the PC through the introduction service. It is sealed (seal.js) and says how this phone can be reached. The PC answers in the
   same manner, the two look for each other, and from then on everything goes directly from one to the other, encrypted from end to end.
   What a way has to be able to do says web/way.js: the page that comes from the PC does not notice which one it has. See docs/remote.md. */
const SIGNAL = 'wss://cookimote-signal.pages.dev', STUN = ["stun:stun.cloudflare.com:3478", "stun:stun.l.google.com:19302"], SPEAKS_DOOR = 1, PIECE = 16000;
const b64 = b => btoa(String.fromCharCode(...b)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unb64 = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
const later = (ms, v) => new Promise(r => setTimeout(r, ms, v));

/* One attempt to reach a PC. `p` is what is kept about it, see door.js. `on` hears: wait(digits) while the window on the PC asks, up(answer) once the
   channels stand, text(string), frame(buffer), hint(key) if the browser may be asking something, and over(why, more) exactly once, when it failed or came to its end. */
function call(p, keep, on) {
  let done = false, up = false, line = null, rtc = null, half = [], long = '', digits = '', limit = 0; const asks = new Map(); let number = 0;
  /* How long something may take. Only the time counts in which the page was awake: a phone that is locked, or lays a menu of its own over the page, lets it stand still. */
  const soon = (ms, why) => { clearTimeout(limit); const step = () => { if (ms <= 0) return over(why); const d = Math.min(ms, 500); ms -= d; limit = setTimeout(step, d); }; step(); };
  const talk = {}, joining = !p.slot, slot = joining ? p.ticket.slot : p.slot, about = what => ({ info: letters.raw('cookimote remote 1'), aad: letters.raw([what, p.hub, slot].join('\n')) });
  const seal = async (what, o, more) => { const l = await letters.seal(p.me, p.pc, { ...about(what), ...more }, letters.raw(JSON.stringify(o))); return joining ? letters.join(p.me.p, l) : l; };
  const post = l => { if (line && line.readyState === 1) line.send(JSON.stringify({ t: 'letter', m: b64(l) })); };

  /* Whether it is this phone that has no internet, or the introduction service that does not answer. */
  async function dead() {
    if (done) return;
    const net = navigator.onLine && await Promise.race([fetch('manifest.webmanifest?' + Date.now(), { cache: 'no-store' }).then(r => r.ok, () => false), later(4000, false)]);
    over(net ? 'hub' : 'net');
  }
  function heard(a) {
    if (a.no) return over(a.no, a.who);
    if (a.wait) { clearTimeout(limit); limit = setTimeout(() => over('used'), 330000); return on.wait(digits); }      // the window on the PC does not wait for a phone that sleeps
    for (const c of a.also || []) rtc.addIceCandidate({ candidate: c, sdpMid: '0', sdpMLineIndex: 0 }).catch(() => {});
    if (!a.sdp) return;
    talk.answer = a; soon(15000, 'direct');
    // Chrome may ask whether this page can reach devices at home, and until somebody answers nothing happens there.
    setTimeout(async () => { if (up || done || !navigator.permissions) return; const s = await navigator.permissions.query({ name: 'local-network' }).catch(() => null); if (s && s.state !== 'granted' && !up && !done) on.hint('lnaB'); }, 2000);
    rtc.setRemoteDescription({ type: 'answer', sdp: a.sdp }).catch(() => over('direct'));
  }
  async function go() {
    rtc = new RTCPeerConnection({ iceServers: STUN.length ? [{ urls: STUN }] : [] });
    const ch = ['talk', 'screen', 'asks'].map(n => { const c = rtc.createDataChannel(n); c.binaryType = 'arraybuffer'; return c; }); [talk.c, , talk.asks] = ch; let open = 0, n = 0, sent = false;
    for (const c of ch) { c.onopen = () => { if (++open === 3 && !done) { up = true; clearTimeout(limit); line.onclose = null; line.close(); on.up(talk.answer); } }; c.onclose = () => over('lost'); }
    ch[0].onmessage = e => { const c = e.data[0]; if (c !== '\u0001' && c !== '\u0002') return on.text(e.data); long += e.data.slice(1); if (c === '\u0002') { const l = long; long = ''; on.text(l); } };
    ch[1].onmessage = e => { const b = new Uint8Array(e.data); half.push(b.subarray(1)); if (b[0]) { const f = letters.join(...half); half = []; on.frame(f.buffer); } };
    ch[2].onmessage = e => answered(new Uint8Array(e.data));
    // A moment without an answer may pass. If it does not, a new connection is there sooner than the old one comes back.
    rtc.oniceconnectionstatechange = () => { const s = rtc.iceConnectionState; if (s === 'failed') over(up ? 'lost' : 'direct'); else if (s === 'disconnected' && up) setTimeout(() => { if (!done && rtc.iceConnectionState === s) over('lost'); }, 900); };
    // What finds the way home comes at once, what others see of us a moment later. Whatever is still missing then goes after the letter.
    const gathered = new Promise(r => { rtc.onicecandidate = async e => {
      const c = e.candidate && e.candidate.candidate; if (!e.candidate) r(); else if (/ srflx /.test(c)) setTimeout(r, 120);
      if (c && sent && !up) post(await seal('more', { n, also: [c] }));
    }; });
    await rtc.setLocalDescription(await rtc.createOffer());
    const there = new Promise((ok, no) => { line = new WebSocket(`${SIGNAL}/1/${p.hub}/${slot}`); line.onopen = ok; line.onerror = line.onclose = no; });
    soon(12000, 'hub'); try { await there; } catch (e) { return dead(); }
    let read = Promise.resolve();
    line.onmessage = e => { const v = JSON.parse(e.data); if (v.t !== 'letter') return over({ away: 'away', busy: 'busy' }[v.t] || 'hub');
      // One after the other, as they were sent. One that does not open is not from our PC, and nothing follows from it.
      read = read.then(async () => { let a; try { a = JSON.parse(new TextDecoder().decode(await letters.open(p.me, p.pc, about('answer ' + n), unb64(v.m)))); } catch (x) { return; } if (!done && !up) heard(a); }); };
    line.onclose = () => { if (!talk.answer) dead(); }; line.onerror = null;
    await Promise.race([gathered, later(1100)]); if (done) return;
    n = p.n = Math.max(Date.now(), (p.n || 0) + 1); await keep();
    const o = { v: SPEAKS_DOOR, min: 1, n, sdp: rtc.localDescription.sdp, ...(joining ? p.says : {}) }, l = await seal(joining ? 'join' : 'offer', o, joining ? { psk: p.ticket.psk, id: letters.raw('invitation') } : {});
    digits = joining ? String(new DataView(await crypto.subtle.digest('SHA-256', l)).getUint32(0) % 10000).padStart(4, '0') : ''; if (done) return;
    // A PC that does not know us says nothing at all. So silence means the same as "nobody there".
    soon(9000, 'away'); post(l); sent = true;
  }

  /* ---- requests: a number, what this piece is, and the piece ---- */
  const put = (id, kind, b) => { const o = new Uint8Array(5 + b.length); new DataView(o.buffer).setUint32(0, id); o[4] = kind; o.set(b, 5); talk.asks.send(o); };
  function answered(b) {
    const id = new DataView(b.buffer).getUint32(0), a = asks.get(id), d = b.subarray(5); if (!a) return;
    if (b[4] === 3) { a.got = +new TextDecoder().decode(d); a.pace(); if (a.more) a.more(); return; }
    if (b[4] === 0) a.head = JSON.parse(new TextDecoder().decode(d)); else { a.parts.push(d); a.have += d.length; }
    if (a.head && a.have >= a.head.size) { asks.delete(id); a.over = true; if (a.more) a.more(); const body = letters.join(...a.parts); if (a.head.code === 200) a.ok({ kind: a.head.kind, body }); else { let why = a.head.code; try { why = JSON.parse(new TextDecoder().decode(body)).why || why; } catch (e) {} a.no({ why: a.head.code === 507 ? 'full' : why }); } }
  }
  /* The answer to a path, as { kind, body }. With `blob` something is handed in: never more than the PC has written down, plus as much as the network carries
     without a queue. For behind such a queue the finger on the touchpad would have to wait as well. */
  function ask(path, blob, how) {
    return new Promise((ok, no) => {
      if (!up || done) return no({ why: 'failed' });
      const id = ++number, a = { ok, no, parts: [], have: 0, got: 0, room: 1 << 16, marks: [], quick: 1e9, cut: 0, pace() {
        const t = performance.now(); let ms = 0; while (a.marks.length && a.marks[0][0] <= a.got) ms = t - a.marks.shift()[1];
        if (!ms) return; a.quick = Math.min(a.quick, ms);
        if (ms < a.quick + 40) a.room = Math.min(1 << 20, a.room + PIECE); else if (t - a.cut > ms) { a.cut = t; a.room = Math.max(2 * PIECE, a.room * .8); }
      } }; asks.set(id, a); put(id, 0, letters.raw(JSON.stringify({ p: path, ...(blob && { size: blob.size }) })));
      if (blob) (async () => {
        for (let at = 0; at < blob.size && !a.over && !done;) {
          const part = new Uint8Array(await blob.slice(at, at + (1 << 18)).arrayBuffer());
          for (let i = 0; i < part.length && !a.over && !done; i += PIECE) {
            while (!a.over && !done && (at + i - a.got > a.room || talk.asks.bufferedAmount > 1 << 18)) { if (how) how(a.got / blob.size); await Promise.race([new Promise(r => { a.more = r; }), later(100)]); }
            if (!a.over && !done) { put(id, 1, part.subarray(i, i + PIECE)); a.marks.push([Math.min(at + i + PIECE, blob.size), performance.now()]); }
          }
          at += part.length;
        }
      })().catch(() => { asks.delete(id); if (!done) put(id, 2, new Uint8Array(0)); no({ why: 'failed' }); });
    });
  }
  const quit = () => { done = true; clearTimeout(limit); if (line) { line.onclose = line.onerror = line.onmessage = null; line.close(); } if (rtc) rtc.close(); for (const a of asks.values()) a.no({ why: 'failed' }); asks.clear(); };
  const over = (why, more) => { if (!done) { quit(); on.over(why, more); } };
  go().catch(() => over('direct'));
  return { ask, close: quit, send: m => { if (up && !done) talk.c.send(m); } };
}

/* The address of the PC at home, for when something on the internet is missing. Not every Android knows what to do with a name there, so it gets the number. */
function atHome(p) {
  const l = p.addr || [], a = /iPhone|iPad|Mac/.test(navigator.platform) ? l[0] : l.find(x => /^http:\/\/\d/.test(x)) || l[0];
  return p.home && a ? a + '/#k=' + p.home : '';
}

/* The way itself, for the page that comes from the PC. `page(v)` sees to it that the one that belongs to the version on the PC is here, and says whether this one here
   can stay. The first attempt may be made before there is any: `lend` then hands the connection over, with everything that has been said meanwhile. */
function wayTo(p, { keep, lose, ask: wait, page }) {
  let link = null, tell = null, spare = false, said = [], hello = null, moved = null, shown = null; const urls = [];
  const url = r => { const u = URL.createObjectURL(new Blob([r.body], { type: r.kind })); urls.push(u); if (urls.length > 12) URL.revokeObjectURL(urls.shift()); return u; };
  const start = () => {
    let fresh = false, seen = false;
    const mine = link = call(p, keep, {
      wait, hint(k) { if (tell && tell.hint) tell.hint(k); },
      up(a) { if (a.slot) { p.slot = a.slot; delete p.ticket; delete p.says; fresh = !!a.new; keep(); } },
      text(m) {
        if (!seen) {
          const v = JSON.parse(m); if (v.t !== 'ok') { if (v.t === 'no') { if (v.why === 'gone') lose(); end(v.why); } return; }
          seen = true; p.name = v.pc; p.used = Date.now(); p.addr = v.addr;
          // What went wrong before there was a page that could say it.
          if (p.trouble) mine.send(JSON.stringify({ t: 'oops', l: p.trouble.map(([at, why]) => [Math.round((Date.now() - at) / 1000), 'the first page: ' + why]) })); delete p.trouble; keep(); if (!p.home) mine.send('{"t":"home"}');
          page(v, path => mine.ask(path).then(r => r.body)).then(stays => { if (!stays || link !== mine) return; hello = { v, fresh }; if (tell) { const l = said; said = []; tell.ready(v, fresh); for (const x of l) if (tell) tell.text(x); else said.push(x); } }, () => end('away')); return;
        }
        if (m[0] === '{') { const v = JSON.parse(m); if (v.t === 'home') { p.home = v.k; keep(); return; } if (v.t === 'move') { if (moved) moved(v.i); return; } if (v.t === 'no' && v.why === 'gone') lose(); }
        if (tell && hello) tell.text(m); else said.push(m);
      },
      frame(b) { if (tell) tell.frame(b); },
      over(why, more) { if (why === 'gone') lose(); end(why, more); },
    });
  };
  const end = (why, more) => { const s = tell; if (link) link.close(); link = hello = null; said = []; spare = false; if (s) { if (why === 'lost') s.lost(); else s.refused(why, more); } };
  const far = path => link ? link.ask(path) : Promise.reject({ why: 'failed' });
  return {
    home: false, lend() { spare = true; tell = null; },
    open(t) { if (spare && link) { spare = false; tell = t; if (hello) { const { v, fresh } = hello, l = said; said = []; queueMicrotask(() => { t.ready(v, fresh); l.forEach(m => t.text(m)); }); } return; } this.close(); tell = t; start(); },
    close() { if (spare) return; tell = null; if (link) link.close(); link = hello = null; said = []; },
    send(m) { if (link) link.send(m); },
    paired: () => true, code() {},
    src: path => far(path).then(url),
    /* Files of the themes stay here for as long as the PC has this version. */
    async keep(path) {
      const at = '/keep/' + hello.v.build + path, box = await caches.open('cookimote-themes').catch(() => null); let r = box && await box.match(at);
      if (!r) { const a = await far(path); r = new Response(a.body, { headers: { 'Content-Type': a.kind } }); if (box) { for (const k of await box.keys()) if (!k.url.includes('/keep/' + hello.v.build + '/')) box.delete(k); box.put(at, r.clone()); } }
      return URL.createObjectURL(await r.blob());
    },
    get: path => far(path).then(r => r.body.buffer),
    post: (path, body) => link ? link.ask(path, new Blob([body])).then(() => {}) : Promise.reject({ why: 'failed' }),
    put: (file, name, how) => link ? link.ask('/up?n=' + encodeURIComponent(name), file, how).then(r => JSON.parse(new TextDecoder().decode(r.body)).name) : Promise.reject({ why: 'failed' }),
    settle: async () => 'name', where: () => ({ at: location.host + location.pathname.replace(/\/$/, '') }), carried: p.carried,
    local: () => atHome(p),
    /* An iPhone keeps what an icon on the home screen knows apart from Safari. So while the page shows how to make one, the address carries an invitation for
       it, good for one time. Nothing of it stays behind here. */
    async icon(on, kept) {
      const mine = shown = on && {}; if (!on) { if (location.hash) history.replaceState(history.state, '', location.pathname); return; }
      // The connection may break in between. An icon without an invitation would lead nowhere, so it asks until it has one.
      for (let m = ''; !m && shown === mine;) {
        m = await Promise.race([new Promise(r => { moved = r; if (link) link.send('{"t":"move"}'); }), later(3000, '')]);
        if (m && shown === mine) history.replaceState(history.state, '', `${location.pathname}#${m.replace(/^i=/, 'm=')}&s=${encodeURIComponent(JSON.stringify(kept))}`);
      }
    },
  };
}
/* ---- the door ----
   A small page on the internet that finds the way to a PC of one's own. The page one really uses comes from that PC, over the connection that was made
   here, and is kept for the next time. Whoever can change this page can use the PCs of everybody who opens it. So it is small, takes nothing from
   anywhere else, and knows no more than which PCs this phone may reach. */
(async () => {
  /* Where the page has moved to, if it ever does. Every phone that opens this one then takes its permission along to the new address. */
  const MOVED = 'https://cookimote.github.io/';
  const SAYS = {"cs": {"wait": "Připojování", "lnaB": "Zeptá-li se prohlížeč, zda tato stránka smí k zařízením ve vaší síti, zvolte Povolit. Jde o váš počítač.", "retry": "Zkusit znovu", "homeGo": "Otevřít místní adresu", "askT": "Povolte tento telefon na počítači", "askT_t": "Povolte tento tablet na počítači", "askB": "V okně Cookimote tam musí být stejné číslo.", "usedT": "Tato pozvánka už neplatí", "usedB": "Platí jednou a jen pár minut. Otevřete novou v okně Cookimote na počítači.", "refusedT": "Počítač to odmítl", "refusedB": "Pokud to byl omyl, otevřete v okně Cookimote na počítači novou pozvánku.", "awayT": "Počítač není dostupný", "awayB": "Zkontrolujte, že je zapnutý, nespí a běží na něm Cookimote.", "netT": "Telefon nemá internet", "netT_t": "Tablet nemá internet", "netB": "Zapněte Wi-Fi nebo mobilní data. Doma se k počítači dostanete i bez internetu, přes místní adresu.", "hubT": "Spojovací služba neodpovídá", "hubB": "Možná má výpadek nebo pro dnešek vyčerpaný limit. Doma místní adresa počítače funguje dál.", "busyT": "Příliš mnoho pokusů", "busyB": "Počkejte minutu, pak to zase půjde.", "farGoneT": "Tohle zařízení už nemá vzdálený přístup", "farGoneB": "Povolte ho znovu v okně Cookimote na počítači.", "farOffT": "Vzdálený přístup je vypnutý", "farOffB": "Zapněte ho znovu v okně Cookimote na počítači.", "directT": "Počítač je zapnutý, ale přímé spojení se nenavázalo", "besideT": "Jsem u počítače", "besideB": "Připojte se ke stejné Wi-Fi jako počítač. Pokud ta zařízení od sebe odděluje, zapněte v telefonu hotspot a připojte k němu počítač.", "elseT": "Jsem jinde", "elseB": "Jste-li na Wi-Fi, přejděte na mobilní data. Máte-li mobilní data, přejděte na Wi-Fi.", "oldT": "Verze k sobě nepasují", "oldPc": "Aktualizujte Cookimote na počítači.", "oldPhone": "Aktualizujte aplikaci v telefonu.", "oldPhone_t": "Aktualizujte aplikaci v tabletu.", "emptyT": "Zatím tu není žádný počítač", "emptyB": "Na počítači otevřete okno Cookimote, zapněte Vzdálený přístup a naskenujte kód, který se ukáže.", "whichT": "Který počítač?", "boxT": "Tento prohlížeč si nic neuloží", "boxB": "Opusťte anonymní režim a otevřete pozvánku znovu.", "nPhone": "Telefon", "nTablet": "Tablet s Androidem", "nAndroid": "Telefon s Androidem"}, "de": {"wait": "Wird verbunden", "lnaB": "Fragt der Browser, ob diese Seite Geräte in deinem Netzwerk erreichen darf, wähle „Zulassen“. Gemeint ist dein PC.", "retry": "Noch einmal", "homeGo": "Lokale Adresse öffnen", "askT": "Erlaube dieses Handy am PC", "askT_t": "Erlaube dieses Tablet am PC", "askB": "Im Fenster von Cookimote muss dort dieselbe Zahl stehen.", "usedT": "Diese Einladung gilt nicht mehr", "usedB": "Sie gilt einmal und für wenige Minuten. Öffne im Fenster von Cookimote am PC eine neue.", "refusedT": "Der PC hat abgelehnt", "refusedB": "War das ein Versehen, öffne im Fenster von Cookimote am PC eine neue Einladung.", "awayT": "Dein PC ist nicht erreichbar", "awayB": "Sieh nach, ob er an und wach ist und ob Cookimote darauf läuft.", "netT": "Dieses Handy hat kein Internet", "netT_t": "Dieses Tablet hat kein Internet", "netB": "Schalte WLAN oder mobile Daten ein. Zu Hause ist der PC über seine lokale Adresse auch ohne Internet erreichbar.", "hubT": "Der Verbindungsdienst antwortet nicht", "hubB": "Vielleicht ist er ausgefallen oder für heute aufgebraucht. Zu Hause geht die lokale Adresse des PCs trotzdem.", "busyT": "Zu viele Versuche", "busyB": "Warte eine Minute, dann geht es wieder.", "farGoneT": "Dieses Gerät hat keinen Fernzugriff mehr", "farGoneB": "Gib ihn im Fenster von Cookimote am PC neu frei.", "farOffT": "Der Fernzugriff ist aus", "farOffB": "Schalte ihn im Fenster von Cookimote am PC wieder ein.", "directT": "Der PC ist an, aber eine direkte Verbindung kam nicht zustande", "besideT": "Ich bin beim PC", "besideB": "Geh ins selbe WLAN wie der PC. Trennt das WLAN die Geräte voneinander, schalte den Hotspot des Handys ein und verbinde den PC damit.", "elseT": "Ich bin unterwegs", "elseB": "Bist du im WLAN, wechsle zu mobilen Daten. Nutzt du mobile Daten, wechsle ins WLAN.", "oldT": "Verschiedene Versionen", "oldPc": "Aktualisiere Cookimote auf dem PC.", "oldPhone": "Aktualisiere die App auf dem Handy.", "oldPhone_t": "Aktualisiere die App auf dem Tablet.", "emptyT": "Hier ist noch kein PC", "emptyB": "Öffne am PC das Fenster von Cookimote, schalte den Fernzugriff ein und scanne den Code dort.", "whichT": "Welcher PC?", "boxT": "Dieser Browser merkt sich nichts", "boxB": "Verlasse den privaten Modus und öffne die Einladung noch einmal.", "nPhone": "Handy", "nTablet": "Android-Tablet", "nAndroid": "Android-Handy"}, "en": {"wait": "Connecting", "lnaB": "If the browser asks whether this page may reach devices on your network, choose Allow. It means your PC.", "retry": "Try again", "homeGo": "Open the local address", "askT": "Allow this phone on the PC", "askT_t": "Allow this tablet on the PC", "askB": "The Cookimote window there has to show the same number.", "usedT": "This invitation is no longer valid", "usedB": "It works once and for a few minutes. Open a new one in the Cookimote window on the PC.", "refusedT": "The PC said no", "refusedB": "If that was a mistake, open a new invitation in the Cookimote window on the PC.", "awayT": "Can't reach your PC", "awayB": "Make sure that it is on and awake, and that Cookimote is running on it.", "netT": "This phone has no internet", "netT_t": "This tablet has no internet", "netB": "Turn on Wi-Fi or mobile data. At home the PC can also be reached at its local address, without internet.", "hubT": "The connection service isn't answering", "hubB": "It may be down, or used up for today. At home the local address of the PC still works.", "busyT": "Too many attempts", "busyB": "Wait a minute, then it works again.", "farGoneT": "This device no longer has remote access", "farGoneB": "Give it again in the Cookimote window on the PC.", "farOffT": "Remote access is switched off", "farOffB": "Switch it on again in the Cookimote window on the PC.", "directT": "The PC is on, but no direct connection came about", "besideT": "I'm next to the PC", "besideB": "Join the same Wi-Fi as the PC. If that Wi-Fi keeps devices apart, turn on your phone's hotspot and connect the PC to it.", "elseT": "I'm somewhere else", "elseB": "If you are on Wi-Fi, switch to mobile data. If you are on mobile data, switch to Wi-Fi.", "oldT": "The versions do not match", "oldPc": "Update Cookimote on the PC.", "oldPhone": "Update the app on the phone.", "oldPhone_t": "Update the app on the tablet.", "emptyT": "No PC here yet", "emptyB": "Open the Cookimote window on the PC, switch on Remote access and scan the code there.", "whichT": "Which PC?", "boxT": "This browser keeps nothing", "boxB": "Leave private browsing, then open the invitation again.", "nPhone": "Phone", "nTablet": "Android tablet", "nAndroid": "Android phone"}, "es": {"wait": "Conectando", "lnaB": "Si el navegador pregunta si esta página puede llegar a dispositivos de tu red, elige Permitir. Se refiere a tu PC.", "retry": "Reintentar", "homeGo": "Abrir la dirección local", "askT": "Permite este teléfono en el PC", "askT_t": "Permite esta tableta en el PC", "askB": "La ventana de Cookimote debe mostrar allí el mismo número.", "usedT": "Esta invitación ya no es válida", "usedB": "Sirve una vez y durante unos minutos. Abre otra en la ventana de Cookimote del PC.", "refusedT": "El PC ha dicho que no", "refusedB": "Si fue un error, abre otra invitación en la ventana de Cookimote del PC.", "awayT": "No se puede llegar a tu PC", "awayB": "Comprueba que esté encendido y despierto, y que Cookimote esté abierto en él.", "netT": "Este teléfono no tiene internet", "netT_t": "Esta tableta no tiene internet", "netB": "Activa la Wi-Fi o los datos móviles. En casa también puedes llegar al PC sin internet, por su dirección local.", "hubT": "El servicio de conexión no responde", "hubB": "Puede que esté caído o que haya agotado su límite de hoy. En casa, la dirección local del PC sigue funcionando.", "busyT": "Demasiados intentos", "busyB": "Espera un minuto y volverá a funcionar.", "farGoneT": "Este dispositivo ya no tiene acceso remoto", "farGoneB": "Vuelve a dárselo en la ventana de Cookimote del PC.", "farOffT": "El acceso remoto está desactivado", "farOffB": "Vuelve a activarlo en la ventana de Cookimote del PC.", "directT": "El PC está encendido, pero no se logró una conexión directa", "besideT": "Estoy junto al PC", "besideB": "Conéctate a la misma Wi-Fi que el PC. Si esa Wi-Fi aísla los dispositivos, activa el punto de acceso del teléfono y conecta el PC a él.", "elseT": "Estoy en otro lugar", "elseB": "Si usas Wi-Fi, cambia a los datos móviles. Si usas los datos móviles, cambia a Wi-Fi.", "oldT": "Las versiones no encajan", "oldPc": "Actualiza Cookimote en el PC.", "oldPhone": "Actualiza la app en el teléfono.", "oldPhone_t": "Actualiza la app en la tableta.", "emptyT": "Aquí aún no hay ningún PC", "emptyB": "Abre la ventana de Cookimote en el PC, activa el acceso remoto y escanea el código que aparece.", "whichT": "¿Qué PC?", "boxT": "Este navegador no guarda nada", "boxB": "Sal de la navegación privada y vuelve a abrir la invitación.", "nPhone": "Teléfono", "nTablet": "Tableta Android", "nAndroid": "Teléfono Android"}, "fr": {"wait": "Connexion", "lnaB": "Si le navigateur demande si cette page peut accéder aux appareils de votre réseau, choisissez Autoriser. Il s'agit de votre PC.", "retry": "Réessayer", "homeGo": "Ouvrir l'adresse locale", "askT": "Autorisez ce téléphone sur le PC", "askT_t": "Autorisez cette tablette sur le PC", "askB": "La fenêtre Cookimote doit y afficher le même nombre.", "usedT": "Cette invitation n'est plus valable", "usedB": "Elle sert une seule fois, pendant quelques minutes. Ouvrez-en une autre dans la fenêtre Cookimote du PC.", "refusedT": "Le PC a refusé", "refusedB": "Si c'était une erreur, ouvrez une nouvelle invitation dans la fenêtre Cookimote du PC.", "awayT": "Votre PC est injoignable", "awayB": "Vérifiez qu'il est allumé, qu'il n'est pas en veille et que Cookimote y est ouvert.", "netT": "Ce téléphone n'a pas Internet", "netT_t": "Cette tablette n'a pas Internet", "netB": "Activez le Wi-Fi ou les données mobiles. À la maison, le PC reste joignable sans Internet à son adresse locale.", "hubT": "Le service de connexion ne répond pas", "hubB": "Il est peut-être en panne, ou sa limite du jour est atteinte. À la maison, l'adresse locale du PC fonctionne toujours.", "busyT": "Trop de tentatives", "busyB": "Attendez une minute, puis cela remarchera.", "farGoneT": "Cet appareil n'a plus l'accès à distance", "farGoneB": "Redonnez-le dans la fenêtre Cookimote du PC.", "farOffT": "L'accès à distance est désactivé", "farOffB": "Réactivez-le dans la fenêtre Cookimote du PC.", "directT": "Le PC est allumé, mais aucune connexion directe n'a abouti", "besideT": "Je suis près du PC", "besideB": "Rejoignez le même Wi-Fi que le PC. S'il isole les appareils, activez le partage de connexion du téléphone et connectez-y le PC.", "elseT": "Je suis ailleurs", "elseB": "En Wi-Fi, passez aux données mobiles. En données mobiles, passez au Wi-Fi.", "oldT": "Les versions ne vont pas ensemble", "oldPc": "Mettez Cookimote à jour sur le PC.", "oldPhone": "Mettez l'application à jour sur le téléphone.", "oldPhone_t": "Mettez l'application à jour sur la tablette.", "emptyT": "Aucun PC ici pour l'instant", "emptyB": "Ouvrez la fenêtre Cookimote sur le PC, activez l'accès à distance et scannez le code affiché.", "whichT": "Quel PC ?", "boxT": "Ce navigateur ne garde rien", "boxB": "Quittez la navigation privée, puis rouvrez l'invitation.", "nPhone": "Téléphone", "nTablet": "Tablette Android", "nAndroid": "Téléphone Android"}, "pl": {"wait": "Łączenie", "lnaB": "Jeśli przeglądarka zapyta, czy ta strona może łączyć się z urządzeniami w Twojej sieci, wybierz Zezwól. Chodzi o Twój komputer.", "retry": "Spróbuj ponownie", "homeGo": "Otwórz adres lokalny", "askT": "Zezwól temu telefonowi na komputerze", "askT_t": "Zezwól temu tabletowi na komputerze", "askB": "W oknie Cookimote musi tam być ta sama liczba.", "usedT": "To zaproszenie jest już nieważne", "usedB": "Działa raz i przez kilka minut. Otwórz nowe w oknie Cookimote na komputerze.", "refusedT": "Komputer odmówił", "refusedB": "Jeśli to pomyłka, otwórz nowe zaproszenie w oknie Cookimote na komputerze.", "awayT": "Nie można połączyć się z komputerem", "awayB": "Sprawdź, czy jest włączony, czy nie śpi i czy działa na nim Cookimote.", "netT": "Telefon nie ma internetu", "netT_t": "Tablet nie ma internetu", "netB": "Włącz Wi-Fi albo dane komórkowe. W domu z komputerem połączysz się też bez internetu, przez adres lokalny.", "hubT": "Usługa łącząca nie odpowiada", "hubB": "Może nie działa albo wyczerpała dzisiejszy limit. W domu adres lokalny komputera nadal działa.", "busyT": "Zbyt wiele prób", "busyB": "Poczekaj minutę, potem znowu zadziała.", "farGoneT": "To urządzenie nie ma już zdalnego dostępu", "farGoneB": "Przyznaj go ponownie w oknie Cookimote na komputerze.", "farOffT": "Zdalny dostęp jest wyłączony", "farOffB": "Włącz go ponownie w oknie Cookimote na komputerze.", "directT": "Komputer jest włączony, ale nie udało się połączyć bezpośrednio", "besideT": "Jestem przy komputerze", "besideB": "Połącz się z tą samą siecią Wi-Fi co komputer. Jeśli ta sieć oddziela urządzenia od siebie, włącz hotspot w telefonie i połącz z nim komputer.", "elseT": "Jestem gdzie indziej", "elseB": "Jeśli korzystasz z Wi-Fi, przełącz się na dane komórkowe. Jeśli z danych komórkowych, przełącz się na Wi-Fi.", "oldT": "Wersje do siebie nie pasują", "oldPc": "Zaktualizuj Cookimote na komputerze.", "oldPhone": "Zaktualizuj aplikację w telefonie.", "oldPhone_t": "Zaktualizuj aplikację w tablecie.", "emptyT": "Nie ma tu jeszcze żadnego komputera", "emptyB": "Otwórz na komputerze okno Cookimote, włącz Zdalny dostęp i zeskanuj pokazany tam kod.", "whichT": "Który komputer?", "boxT": "Ta przeglądarka niczego nie zapisuje", "boxB": "Wyjdź z trybu prywatnego i otwórz zaproszenie ponownie.", "nPhone": "Telefon", "nTablet": "Tablet z Androidem", "nAndroid": "Telefon z Androidem"}, "sk": {"wait": "Pripája sa", "lnaB": "Ak sa prehliadač spýta, či táto stránka smie k zariadeniam vo vašej sieti, zvoľte Povoliť. Ide o váš počítač.", "retry": "Skúsiť znova", "homeGo": "Otvoriť miestnu adresu", "askT": "Povoľte tento telefón na počítači", "askT_t": "Povoľte tento tablet na počítači", "askB": "V okne Cookimote tam musí byť rovnaké číslo.", "usedT": "Táto pozvánka už neplatí", "usedB": "Platí raz a len pár minút. Otvorte novú v okne Cookimote na počítači.", "refusedT": "Počítač to odmietol", "refusedB": "Ak to bol omyl, otvorte v okne Cookimote na počítači novú pozvánku.", "awayT": "Počítač nie je dostupný", "awayB": "Skontrolujte, či je zapnutý, nespí a či na ňom beží Cookimote.", "netT": "Telefón nemá internet", "netT_t": "Tablet nemá internet", "netB": "Zapnite Wi-Fi alebo mobilné dáta. Doma sa k počítaču dostanete aj bez internetu, cez miestnu adresu.", "hubT": "Spojovacia služba neodpovedá", "hubB": "Možno má výpadok alebo na dnes vyčerpaný limit. Doma miestna adresa počítača funguje ďalej.", "busyT": "Príliš veľa pokusov", "busyB": "Počkajte minútu, potom to zase pôjde.", "farGoneT": "Toto zariadenie už nemá vzdialený prístup", "farGoneB": "Povoľte ho znova v okne Cookimote na počítači.", "farOffT": "Vzdialený prístup je vypnutý", "farOffB": "Zapnite ho znova v okne Cookimote na počítači.", "directT": "Počítač je zapnutý, ale priame spojenie sa nenadviazalo", "besideT": "Som pri počítači", "besideB": "Pripojte sa k rovnakej Wi-Fi ako počítač. Ak tá zariadenia od seba oddeľuje, zapnite v telefóne hotspot a pripojte k nemu počítač.", "elseT": "Som inde", "elseB": "Ak ste na Wi-Fi, prejdite na mobilné dáta. Ak máte mobilné dáta, prejdite na Wi-Fi.", "oldT": "Verzie k sebe nepasujú", "oldPc": "Aktualizujte Cookimote na počítači.", "oldPhone": "Aktualizujte aplikáciu v telefóne.", "oldPhone_t": "Aktualizujte aplikáciu v tablete.", "emptyT": "Zatiaľ tu nie je žiadny počítač", "emptyB": "Na počítači otvorte okno Cookimote, zapnite Vzdialený prístup a naskenujte kód, ktorý sa ukáže.", "whichT": "Ktorý počítač?", "boxT": "Tento prehliadač si nič neuloží", "boxB": "Opustite anonymný režim a otvorte pozvánku znova.", "nPhone": "Telefón", "nTablet": "Tablet s Androidom", "nAndroid": "Telefón s Androidom"}, "tr": {"wait": "Bağlanıyor", "lnaB": "Tarayıcı bu sayfanın ağındaki cihazlara ulaşmasına izin sorarsa İzin ver'i seç. Kastettiği cihaz senin PC'n.", "retry": "Yeniden dene", "homeGo": "Yerel adresi aç", "askT": "PC'de bu telefona izin ver", "askT_t": "PC'de bu tablete izin ver", "askB": "Oradaki Cookimote penceresinde aynı sayı görünmeli.", "usedT": "Bu davet artık geçerli değil", "usedB": "Bir kez ve birkaç dakika işe yarar. PC'deki Cookimote penceresinden yenisini aç.", "refusedT": "PC izin vermedi", "refusedB": "Yanlışlıkla olduysa PC'deki Cookimote penceresinden yeni bir davet aç.", "awayT": "PC'ne ulaşılamıyor", "awayB": "Açık ve uyanık olduğundan, üzerinde Cookimote'un çalıştığından emin ol.", "netT": "Bu telefonun interneti yok", "netT_t": "Bu tabletin interneti yok", "netB": "Wi-Fi'ı ya da mobil veriyi aç. Evdeysen PC'ye internet olmadan yerel adresinden de ulaşabilirsin.", "hubT": "Bağlantı hizmeti yanıt vermiyor", "hubB": "Çalışmıyor ya da bugünkü sınırı dolmuş olabilir. Evdeysen PC'nin yerel adresi yine çalışır.", "busyT": "Çok fazla deneme", "busyB": "Bir dakika bekle, sonra yeniden çalışır.", "farGoneT": "Bu cihazın uzaktan erişim izni kaldırıldı", "farGoneB": "PC'deki Cookimote penceresinden yeniden izin ver.", "farOffT": "Uzaktan erişim kapalı", "farOffB": "PC'deki Cookimote penceresinden yeniden aç.", "directT": "PC açık ama doğrudan bağlantı kurulamadı", "besideT": "PC'nin yanındayım", "besideB": "PC ile aynı Wi-Fi'a bağlan. Wi-Fi cihazları birbirine göstermiyorsa telefonun hotspot'unu aç, PC'yi ona bağla.", "elseT": "Uzaktayım", "elseB": "Wi-Fi'daysan mobil veriye, mobil verideysen Wi-Fi'a geç.", "oldT": "Sürümler birbirine uymuyor", "oldPc": "PC'deki Cookimote'u güncelle.", "oldPhone": "Telefondaki uygulamayı güncelle.", "oldPhone_t": "Tabletteki uygulamayı güncelle.", "emptyT": "Burada henüz bir PC yok", "emptyB": "PC'deki Cookimote penceresini aç, Uzaktan erişim'i aç ve oradaki kodu okut.", "whichT": "Hangi PC?", "boxT": "Bu tarayıcı hiçbir şey saklamıyor", "boxB": "Gizli sekmeden çık, sonra daveti yeniden aç.", "nPhone": "Telefon", "nTablet": "Android tablet", "nAndroid": "Android telefon"}}, l = SAYS[(navigator.languages || [navigator.language]).map(x => x.slice(0, 2).toLowerCase()).find(x => SAYS[x])] || SAYS.en;
  const ua = navigator.userAgent, ios = /iPhone|iPad|iPod/.test(ua) || (/Mac/.test(navigator.platform) && navigator.maxTouchPoints > 1), pad = /iPad/.test(ua) || (ios && !/iPhone|iPod/.test(ua)) || (/Android/.test(ua) && !/Mobile/.test(ua));
  const says = k => (pad && l[k + '_t']) || l[k] || k, $ = i => document.getElementById(i);

  /* What this phone knows: for each PC the name of its hub, its public key, a pair of keys of our own that the browser never gives out, the slot our letters
     go through (or an invitation that is still open), the number of the last letter, and the page that came from it. */
  const box = (() => {
    const db = new Promise((ok, no) => { const q = indexedDB.open('cookimote', 1); q.onupgradeneeded = () => q.result.createObjectStore('pcs', { keyPath: 'hub' }); q.onsuccess = () => ok(q.result); q.onerror = no; });
    const run = async (mode, f) => { const t = (await db).transaction('pcs', mode), r = f(t.objectStore('pcs')); return new Promise((ok, no) => { t.oncomplete = () => ok(r.result); t.onerror = t.onabort = no; }); };
    return { all: () => run('readonly', s => s.getAll()), put: p => run('readwrite', s => s.put(p)), drop: hub => run('readwrite', s => s.delete(hub)) };
  })();

  function show(title, text, extra = '', calm = true) {
    $('t').textContent = title; $('b').textContent = text; $('x').innerHTML = extra; $('c').classList.toggle('calm', calm);
  }
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const again = `<button id="a">${esc(says('retry'))}</button>`;

  /* The invitation from a QR code, a link or an icon: version, hub, secret, and the PC's public key in its short form. */
  async function read(text) {
    let b; try { b = unb64(text); } catch (e) { return null; }
    if (b.length !== 82 || b[0] !== 1) return b[0] > 1 ? 'new' : null;
    const secret = b.slice(17, 49), key = await crypto.subtle.importKey('raw', secret, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']), mac = async s => new Uint8Array(await crypto.subtle.sign('HMAC', key, letters.raw(s)));
    // The other half of the point follows from the first: y² = x³ − 3x + b on the curve P-256.
    const P = 2n ** 256n - 2n ** 224n + 2n ** 192n + 2n ** 96n - 1n, B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604bn, num = a => a.reduce((n, x) => n * 256n + BigInt(x), 0n), pow = (n, e) => { let r = 1n; for (; e; e >>= 1n, n = n * n % P) if (e & 1n) r = r * n % P; return r; };
    const x = num(b.slice(50)), y = pow((x ** 3n - 3n * x + B) % P, (P + 1n) / 4n), odd = BigInt(b[49] & 1), Y = (y & 1n) === odd ? y : P - y, pc = letters.join([4], b.slice(50), Uint8Array.from(Y.toString(16).padStart(64, '0').match(/../g), h => parseInt(h, 16)));
    return { hub: b64(b.slice(1, 17)), pc, ticket: { slot: b64((await mac('slot')).slice(0, 16)), psk: await mac('psk') } };
  }

  /* Puts the page that came from the PC in the place of this one, part by part, so that for the browser it is still the page that was opened. It keeps the rules of this
     one (only its own code, nothing from elsewhere), and finds its way under WAY. */
  function enter(html, way) {
    window.WAY = way; const page = new DOMParser().parseFromString(html, 'text/html'), js = [...page.querySelectorAll('script')].map(e => (e.remove(), e.textContent)), links = document.querySelectorAll('link');
    page.querySelectorAll('link').forEach(e => e.remove()); for (const a of page.documentElement.attributes) document.documentElement.setAttribute(a.name, a.value);
    document.head.replaceChildren(...page.head.childNodes, ...links); document.body.replaceWith(page.body);
    for (const s of js) { const e = document.createElement('script'); e.async = false; e.src = URL.createObjectURL(new Blob([s], { type: 'text/javascript' })); document.body.append(e); }
  }

  async function visit(p) {
    const why = { away: 'away', used: 'used', refused: 'refused', gone: 'farGone', faroff: 'farOff', net: 'net', hub: 'hub', busy: 'busy', direct: 'direct', lost: 'away' }; let inside = false;
    const way = wayTo(p, {
      keep: () => box.put(p), lose: () => box.drop(p.hub), ask: digits => show(says('askT'), says('askB'), `<b class="n">${digits}</b>`),
      /* The page belongs to the version on the PC, and to the theme that is worn there. It is packed, for browsers that can open that. */
      async page(v, get) {
        const fetched = async () => {
          const z = !!window.DecompressionStream, b = await get(z ? '/' : '/?plain=1');
          p.ui = { build: v.build, skin: v.skin, html: await new Response(z ? new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip')) : b).text() }; await box.put(p);
        };
        if (!p.ui || p.ui.build !== v.build) { await fetched(); if (inside) location.reload(); return !inside; }
        if (p.ui.skin !== v.skin) fetched().catch(() => {});
        return true;
      },
    });
    const go = () => { inside = true; enter(p.ui.html, way); };
    const plain = () => !p.ui && show(says('wait'), p.name || '');
    const fail = (w, more) => {
      if (w === 'used' || w === 'refused') box.drop(p.hub); else { p.trouble = [...(p.trouble || []).slice(-5), [Date.now(), w]]; box.put(p); }
      const k = why[w] || 'away', home = atHome(p) ? `<a href="${esc(atHome(p))}">${esc(says('homeGo'))}</a>` : '';
      if (w === 'old') show(says('oldT'), says(more === 'pc' ? 'oldPc' : 'oldPhone'), again, false);
      else if (w === 'direct') show(says('directT'), '', `<details open><summary>${esc(says('besideT'))}</summary><p>${esc(says('besideB'))}</p></details><details open><summary>${esc(says('elseT'))}</summary><p>${esc(says('elseB'))}</p></details>` + home + again, false);
      else show(says(k + 'T'), says(k + 'B'), (['net', 'hub', 'busy', 'away'].includes(k) ? home : '') + (['used', 'refused', 'farGone'].includes(k) ? '' : again), false);
      if ($('a')) $('a').onclick = () => { plain(); first(); };
    };
    const first = () => way.open({ ready() { if (MOVED) return away(way); way.lend(); go(); }, text() {}, frame() {}, hint: k => { if (!p.ui) $('b').textContent = says(k); }, lost: () => fail('away'), refused: fail });
    // The page is here already: it shows by itself that it is connecting, and says what is wrong if it cannot.
    if (p.ui && p.slot && !MOVED) return go();
    plain(); first();
  }
  /* Takes the permission along to another address of this page. */
  async function away(way) { await way.icon(true, {}); location.replace(MOVED + location.hash); }

  // An icon on an iPhone remembers nothing of this page. All it takes along is the address it was made from, and with a manifest not even that.
  if (!ios) { const m = document.createElement('link'); m.rel = 'manifest'; m.href = 'manifest.webmanifest'; document.head.append(m); }
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).catch(() => {});
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
  const frag = new URLSearchParams(location.hash.slice(1)), given = frag.get('i') || frag.get('m');
  // Nothing that is worth anything stays in the address.
  if (location.hash) history.replaceState(null, '', location.pathname);
  let all; try { all = await box.all(); } catch (e) { return show(says('boxT'), says('boxB'), '', false); }
  if (given) {
    const v = await read(given); if (v === 'new') return show(says('oldT'), says('oldPhone'), again, false); if (!v) return show(says('usedT'), says('usedB'), '', false);
    const old = all.find(p => p.hub === v.hub);
    // An icon keeps its first address for ever. Once it is in, that means nothing any more.
    if (!(old && old.slot && frag.get('m')) && !(old && old.ticket && old.ticket.slot === v.ticket.slot)) {
      const p = { ...v, me: await letters.pair(), n: 0, says: { name: ios ? (pad ? 'iPad' : 'iPhone') : says(pad ? 'nTablet' : /Android/.test(ua) ? 'nAndroid' : 'nPhone'), tablet: pad }, carried: frag.get('s') || '', ...(old && { home: old.home, addr: old.addr, ui: old.ui, name: old.name }) };
      // A permission that still works is not given up before the new one does.
      if (!(old && old.slot)) await box.put(p); return visit(p);
    }
    if (old) return visit(old);
  }
  if (!all.length) return show(says('emptyT'), says('emptyB'), '', false);
  if (all.length === 1) return visit(all[0]);
  show(says('whichT'), '', all.sort((a, b) => (b.used || 0) - (a.used || 0)).map((p, i) => `<button data-i="${i}">${esc(p.name || 'PC')}</button>`).join(''));
  for (const b of $('x').querySelectorAll('button')) b.onclick = () => visit(all[b.dataset.i]);
})();
})();
