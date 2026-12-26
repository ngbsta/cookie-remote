/* ---- the way to a PC over the internet, and past its web server at home ----
   First a letter goes to the PC through the introduction service. It is sealed (seal.js) and says how this phone can be reached. The PC answers in the
   same manner, the two look for each other, and from then on everything goes directly from one to the other, encrypted from end to end.
   What a way has to be able to do says web/way.js: the page that comes from the PC does not notice which one it has. See docs/remote.md. */
const SIGNAL = '%SIGNAL%', STUN = /*STUN*/[], SPEAKS_DOOR = 1, PIECE = 16000;
const b64 = b => btoa(String.fromCharCode(...b)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unb64 = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
const later = (ms, v) => new Promise(r => setTimeout(r, ms, v));
/* What a letter is about: it only opens for that. And the four digits that the window on the PC and this phone both show for a letter in which somebody asks to be let in. */
const aboutOf = (p, slot) => what => ({ info: letters.raw('cookimote remote 1'), aad: letters.raw([what, p.hub, slot].join('\n')) });
const digitsOf = async l => String(new DataView(await crypto.subtle.digest('SHA-256', l)).getUint32(0) % 10000).padStart(4, '0');
const lineTo = (hub, slot) => new WebSocket(`${SIGNAL}/1/${hub}/${slot}`), slotOf = p => p.slot || p.ticket.slot;

/* Whether it is this phone that has no internet, or the introduction service that does not answer. */
const missing = async () => navigator.onLine && await Promise.race([fetch('manifest.webmanifest?' + Date.now(), { cache: 'no-store' }).then(r => r.ok, () => false), later(4000, false)]) ? 'hub' : 'net';
/* Whether a PC is there. If it is not, the introduction service says so at once, and otherwise nothing. Nobody is woken for this, but it costs a call. */
const there = p => new Promise(ok => {
  const w = lineTo(p.hub, slotOf(p)), end = v => { w.onopen = w.onmessage = w.onerror = w.onclose = null; clearTimeout(k); w.close(); ok(v); }; let k = setTimeout(end, 6000, null);
  w.onopen = () => { clearTimeout(k); k = setTimeout(end, 900, true); }; w.onmessage = e => end(JSON.parse(e.data).t === 'away' ? false : null); w.onerror = w.onclose = () => end(null);
});
/* Asks a PC that has taken this phone off its list to let it in again. Only the letter with the key it knows us by can do that. on: wait(digits) while the window there asks, yes(), and
   no(why, ms): refused, late if nobody answered or it is too soon to ask again (in ms), old if it does not know of this, or what is in the way. What comes back takes the question back. */
function plead(p, keep, on) {
  let line = null, n = 0, over = false, limit = 0; const slot = p.slot, about = aboutOf(p, slot), quit = () => { over = true; clearTimeout(limit); if (line) { line.onclose = line.onerror = line.onmessage = null; line.close(); } };
  const end = (k, ...a) => { if (!over) { quit(); on[k](...a); } }, soon = ms => { clearTimeout(limit); limit = setTimeout(end, ms, 'no', 'away'); }, seal = async (what, o) => JSON.stringify({ t: 'letter', m: b64(await letters.seal(p.me, p.pc, about(what), letters.raw(JSON.stringify(o)))) });
  (async () => {
    const open = new Promise((ok, no) => { line = lineTo(p.hub, slot); line.onopen = ok; line.onerror = line.onclose = no; }); soon(12000); try { await open; } catch (e) { return end('no', await missing()); }
    n = p.n = Math.max(Date.now(), (p.n || 0) + 1); await keep(); const m = await seal('offer', { v: SPEAKS_DOOR, min: 1, n, beg: true }), digits = await digitsOf(unb64(JSON.parse(m).m)); if (over) return;
    line.onmessage = async e => {
      const v = JSON.parse(e.data); if (v.t !== 'letter') return end('no', { away: 'away', busy: 'busy' }[v.t] || 'hub');
      let a; try { a = JSON.parse(new TextDecoder().decode(await letters.open(p.me, p.pc, about('answer ' + n), unb64(v.m)))); } catch (x) { return; } if (over) return;
      if (a.yes) end('yes'); else if (a.no) end('no', { gone: 'old', used: 'late' }[a.no] || a.no, a.ms); else if (a.wait) { soon(330000); on.wait(digits); }      // the window on the PC does not wait for a phone that sleeps
    };
    line.onclose = async () => end('no', await missing()); line.onerror = null; soon(9000); line.send(m);
  })().catch(() => end('no', 'hub'));
  return async () => { if (over) return; over = true; try { line.send(await seal('more', { n, stop: true })); } catch (e) {} setTimeout(quit, 300); };
}

/* One attempt to reach a PC. `p` is what is kept about it, see door.js. `on` hears: wait(digits) while the window on the PC asks, up(answer) once the
   channels stand, text(string), frame(buffer), hint(key) if the browser may be asking something, and over(why, more) exactly once, when it failed or came to its end. */
function call(p, keep, on) {
  let done = false, up = false, line = null, rtc = null, half = [], long = '', digits = '', limit = 0; const asks = new Map(); let number = 0;
  /* How long something may take. Only the time counts in which the page was awake: a phone that is locked, or lays a menu of its own over the page, lets it stand still. */
  const soon = (ms, why) => { clearTimeout(limit); const step = () => { if (ms <= 0) return over(why); const d = Math.min(ms, 500); ms -= d; limit = setTimeout(step, d); }; step(); };
  const talk = {}, joining = !p.slot, slot = joining ? p.ticket.slot : p.slot, about = aboutOf(p, slot);
  const seal = async (what, o, more) => { const l = await letters.seal(p.me, p.pc, { ...about(what), ...more }, letters.raw(JSON.stringify(o))); return joining ? letters.join(p.me.p, l) : l; };
  const post = l => { if (line && line.readyState === 1) line.send(JSON.stringify({ t: 'letter', m: b64(l) })); };

  const dead = async () => { if (!done) over(await missing()); };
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
    const there = new Promise((ok, no) => { line = lineTo(p.hub, slot); line.onopen = ok; line.onerror = line.onclose = no; });
    soon(12000, 'hub'); try { await there; } catch (e) { return dead(); }
    let read = Promise.resolve();
    line.onmessage = e => { const v = JSON.parse(e.data); if (v.t !== 'letter') return over({ away: 'away', busy: 'busy' }[v.t] || 'hub');
      // One after the other, as they were sent. One that does not open is not from our PC, and nothing follows from it.
      read = read.then(async () => { let a; try { a = JSON.parse(new TextDecoder().decode(await letters.open(p.me, p.pc, about('answer ' + n), unb64(v.m)))); } catch (x) { return; } if (!done && !up) heard(a); }); };
    line.onclose = () => { if (!talk.answer) dead(); }; line.onerror = null;
    await Promise.race([gathered, later(1100)]); if (done) return;
    n = p.n = Math.max(Date.now(), (p.n || 0) + 1); await keep();
    const o = { v: SPEAKS_DOOR, min: 1, n, sdp: rtc.localDescription.sdp, ...(joining ? p.says : {}) }, l = await seal(joining ? 'join' : 'offer', o, joining ? { psk: p.ticket.psk, id: letters.raw('invitation') } : {});
    digits = joining ? await digitsOf(l) : ''; if (done) return;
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
function wayTo(p, { keep, lose, ask: wait, page, ...more }) {
  let link = null, tell = null, spare = false, said = [], hello = null, moved = null, shown = null; const urls = [];
  const url = r => { const u = URL.createObjectURL(new Blob([r.body], { type: r.kind })); urls.push(u); if (urls.length > 12) URL.revokeObjectURL(urls.shift()); return u; };
  const start = () => {
    let fresh = false, seen = false;
    const mine = link = call(p, keep, {
      wait, hint(k) { if (tell && tell.hint) tell.hint(k); },
      up(a) { if (a.slot) { p.slot = a.slot; if (p.ticket) p.by = p.ticket.slot; delete p.ticket; delete p.made; delete p.says; fresh = !!a.new; keep(); } },
      text(m) {
        if (!seen) {
          const v = JSON.parse(m); if (v.t !== 'ok') { if (v.t === 'no') { if (v.why === 'gone') lose(); end(v.why); } return; }
          seen = true; p.name = v.pc; p.used = Date.now(); p.addr = v.addr; delete p.gone;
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
  const end = (why, more) => { const s = tell; been(); if (link) link.close(); link = hello = null; said = []; spare = false; if (s) { if (why === 'lost') s.lost(); else s.refused(why, more); } };
  const been = () => { if (hello) { p.used = Date.now(); keep(); } };      // the last time it was there
  const far = path => link ? link.ask(path) : Promise.reject({ why: 'failed' });
  return {
    home: false, lend() { spare = true; tell = null; },
    open(t) { if (spare && link) { spare = false; tell = t; if (hello) { const { v, fresh } = hello, l = said; said = []; queueMicrotask(() => { t.ready(v, fresh); l.forEach(m => t.text(m)); }); } return; } this.close(); tell = t; start(); },
    close() { if (spare) return; tell = null; been(); if (link) link.close(); link = hello = null; said = []; },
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
    local: () => atHome(p), get name() { return p.name || ''; }, ...more,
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
