/* ---- a call: how a PC is reached over the internet, and in the same house past its web server ----
   First a letter goes to the PC through the introduction service. It is sealed (seal.js) and says how this device can be reached. The PC answers in the same manner,
   the two look for each other, and from then on everything goes directly from one to the other, encrypted from end to end. See docs/remote.md and docs/protocol.md.

   Who carries the letters is the business of the platform. It brings `line`:
     line.open(hub, slot)   something like a WebSocket that is connected to this slot of this PC
     line.stun              the servers that tell a device its own address, as "stun:host:port"
     line.missing()         promises what is in the way when no line can be opened: "net" (this device has no internet) or "hub" (the service does not answer)
     line.asking()          promises whether the browser may be asking somebody right now if this page may reach devices at home

   What is kept about a PC is called `p` here, see known.js. */
const SPEAKS_DOOR = 1;      // the version of the letters
const PIECE = 16000;        // no message in a data channel is longer

const b64 = bytes => btoa(String.fromCharCode(...bytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unb64 = text => Uint8Array.from(atob(text.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
const textOf = bytes => new TextDecoder().decode(bytes);
const pause = (ms, value) => new Promise(done => setTimeout(done, ms, value));

/* What a letter is about: it only opens for that. */
const aboutOf = (p, slot) => what => ({ info: letters.raw('cookimote remote 1'), aad: letters.raw([what, p.hub, slot].join('\n')) });
/* The four digits that the window on the PC and this device both show for a letter in which somebody asks to be let in. */
const digitsOf = async letter => String(new DataView(await crypto.subtle.digest('SHA-256', letter)).getUint32(0) % 10000).padStart(4, '0');
const slotOf = p => p.slot || p.ticket.slot;
/* A letter has to carry a larger number than any before. */
const nextNumber = p => { p.n = Math.max(Date.now(), (p.n || 0) + 1); return p.n; };
/* What the introduction service says instead of handing on a letter. */
const NOBODY = { away: 'away', busy: 'busy' };

/* Whether a PC is there. If it is not, the introduction service says so at once, and otherwise nothing. Nobody is woken for this, but it costs a call. */
const there = p => new Promise(ok => {
  const w = line.open(p.hub, slotOf(p));
  let limit = setTimeout(end, 6000, null);
  function end(value) {
    w.onopen = w.onmessage = w.onerror = w.onclose = null;
    clearTimeout(limit);
    w.close();
    ok(value);
  }
  w.onopen = () => { clearTimeout(limit); limit = setTimeout(end, 900, true); };
  w.onmessage = e => end(JSON.parse(e.data).t === 'away' ? false : null);
  w.onerror = w.onclose = () => end(null);
});

/* Asks a PC that has taken this device off its list to let it in again. Only the letter with the key it knows us by can do that.
   on: wait(digits) while the window there asks, yes(), and no(why, ms): refused, late if nobody answered or it is too soon to ask again (in ms), old if it does not know
   of this, or what is in the way. What comes back takes the question back. */
function plead(p, keep, on) {
  const about = aboutOf(p, p.slot);
  let w = null, n = 0, over = false, limit = 0;
  const seal = async (what, o) => JSON.stringify({ t: 'letter', m: b64(await letters.seal(p.me, p.pc, about(what), letters.raw(JSON.stringify(o)))) });
  function quit() {
    over = true;
    clearTimeout(limit);
    if (!w) return;
    w.onclose = w.onerror = w.onmessage = null;
    w.close();
  }
  function end(what, ...more) {
    if (over) return;
    quit();
    on[what](...more);
  }
  const soon = ms => { clearTimeout(limit); limit = setTimeout(end, ms, 'no', 'away'); };
  async function heard(e) {
    const v = JSON.parse(e.data);
    if (v.t !== 'letter') return end('no', NOBODY[v.t] || 'hub');
    let a;
    try { a = JSON.parse(textOf(await letters.open(p.me, p.pc, about('answer ' + n), unb64(v.m)))); } catch (x) { return; }
    if (over) return;
    if (a.yes) end('yes');
    else if (a.no) end('no', { gone: 'old', used: 'late' }[a.no] || a.no, a.ms);
    else if (a.wait) { soon(330000); on.wait(digits); }      // the window on the PC does not wait for a phone that sleeps
  }
  let digits = '';
  async function go() {
    const open = new Promise((ok, no) => { w = line.open(p.hub, p.slot); w.onopen = ok; w.onerror = w.onclose = no; });
    soon(12000);
    try { await open; } catch (e) { return end('no', await line.missing()); }
    n = nextNumber(p);
    await keep();
    const letter = await seal('offer', { v: SPEAKS_DOOR, min: 1, n, beg: true });
    digits = await digitsOf(unb64(JSON.parse(letter).m));
    if (over) return;
    w.onmessage = heard;
    w.onclose = async () => end('no', await line.missing());
    w.onerror = null;
    soon(9000);
    w.send(letter);
  }
  go().catch(() => end('no', 'hub'));
  return async () => {
    if (over) return;
    over = true;
    try { w.send(await seal('more', { n, stop: true })); } catch (e) {}
    setTimeout(quit, 300);
  };
}

/* The requests of one connection. Each has a number; a message is that number, what this piece is, and the piece. */
function requests(channel, going) {
  const open = new Map();
  let number = 0;
  function put(id, kind, piece) {
    const message = new Uint8Array(5 + piece.length);
    new DataView(message.buffer).setUint32(0, id);
    message[4] = kind;
    message.set(piece, 5);
    channel.send(message);
  }
  function answered(message) {
    const id = new DataView(message.buffer).getUint32(0), kind = message[4], piece = message.subarray(5), a = open.get(id);
    if (!a) return;
    if (kind === 3) {
      a.got = +textOf(piece);
      a.pace();
      if (a.more) a.more();
      return;
    }
    if (kind === 0) a.head = JSON.parse(textOf(piece));
    else { a.parts.push(piece); a.have += piece.length; }
    if (a.head && a.have >= a.head.size) finish(id, a);
  }
  function finish(id, a) {
    open.delete(id);
    a.over = true;
    if (a.more) a.more();
    const body = letters.join(...a.parts);
    if (a.head.code === 200) return a.ok({ kind: a.head.kind, body });
    let why = a.head.code;
    try { why = JSON.parse(textOf(body)).why || why; } catch (e) {}
    a.no({ why: a.head.code === 507 ? 'full' : why });
  }
  /* How much may be on its way: never more than the PC has written down, plus as much as the network carries without a queue. For behind such a queue the finger on the
     touchpad would have to wait as well. */
  function pacer(a) {
    let quick = 1e9, cut = 0;
    return () => {
      const t = performance.now();
      let ms = 0;
      while (a.marks.length && a.marks[0][0] <= a.got) ms = t - a.marks.shift()[1];
      if (!ms) return;
      quick = Math.min(quick, ms);
      if (ms < quick + 40) a.room = Math.min(1 << 20, a.room + PIECE);
      else if (t - cut > ms) { cut = t; a.room = Math.max(2 * PIECE, a.room * .8); }
    };
  }
  async function hand(id, a, blob, how) {
    const goes = () => !a.over && going();
    for (let at = 0; at < blob.size && goes();) {
      const part = new Uint8Array(await blob.slice(at, at + (1 << 18)).arrayBuffer());
      for (let i = 0; i < part.length && goes(); i += PIECE) {
        while (goes() && (at + i - a.got > a.room || channel.bufferedAmount > 1 << 18)) {
          if (how) how(a.got / blob.size);
          await Promise.race([new Promise(r => { a.more = r; }), pause(100)]);
        }
        if (!goes()) break;
        put(id, 1, part.subarray(i, i + PIECE));
        a.marks.push([Math.min(at + i + PIECE, blob.size), performance.now()]);
      }
      at += part.length;
    }
  }
  return {
    answered,
    /* The answer to a path, as { kind, body }. With `blob` something is handed in, and how(0…1) hears how far that is. */
    ask: (path, blob, how) => new Promise((ok, no) => {
      if (!going()) return no({ why: 'failed' });
      const id = ++number, a = { ok, no, parts: [], have: 0, got: 0, room: 1 << 16, marks: [] };
      a.pace = pacer(a);
      open.set(id, a);
      put(id, 0, letters.raw(JSON.stringify({ p: path, ...(blob && { size: blob.size }) })));
      if (blob) hand(id, a, blob, how).catch(() => {
        open.delete(id);
        if (going()) put(id, 2, new Uint8Array(0));
        no({ why: 'failed' });
      });
    }),
    end() {
      for (const a of open.values()) a.no({ why: 'failed' });
      open.clear();
    },
  };
}

/* One attempt to reach a PC. `on` hears: wait(digits) while the window on the PC asks, up(answer) once the channels stand, text(string), frame(buffer),
   hint(key) if the browser may be asking something, and over(why, more) exactly once, when it failed or came to its end.
   `says` is what stands in the first letter besides: who has screens of his own says so there. */
function call(p, keep, on, says = {}) {
  const joining = !p.slot, slot = slotOf(p), about = aboutOf(p, slot);
  let done = false, up = false, w = null, rtc = null, talk = null, asks = null, answer = null, digits = '', limit = 0, n = 0;

  /* How long something may take. Only the time counts in which the page was awake: a phone that is locked, or lays a menu of its own over the page, lets it stand still. */
  function soon(ms, why) {
    clearTimeout(limit);
    const step = () => {
      if (ms <= 0) return over(why);
      const d = Math.min(ms, 500);
      ms -= d;
      limit = setTimeout(step, d);
    };
    step();
  }
  function quit() {
    done = true;
    clearTimeout(limit);
    if (w) { w.onclose = w.onerror = w.onmessage = null; w.close(); }
    if (rtc) rtc.close();
    if (asks) asks.end();
  }
  function over(why, more) {
    if (done) return;
    quit();
    on.over(why, more);
  }
  const dead = async () => { if (!done) over(await line.missing()); };

  /* ---- the letters ---- */
  async function seal(what, o, proof) {
    const letter = await letters.seal(p.me, p.pc, { ...about(what), ...proof }, letters.raw(JSON.stringify(o)));
    return joining ? letters.join(p.me.p, letter) : letter;
  }
  const post = letter => { if (w && w.readyState === 1) w.send(JSON.stringify({ t: 'letter', m: b64(letter) })); };
  /* Another address of this device, or of the PC. Whatever was not known yet when the letter went goes after it. */
  const also = async candidate => post(await seal('more', { n, also: [candidate] }));
  function heard(a) {
    if (a.no) return over(a.no, a.who);
    if (a.wait) {
      clearTimeout(limit);
      limit = setTimeout(over, 330000, 'used');      // the window on the PC does not wait for a phone that sleeps
      return on.wait(digits);
    }
    for (const c of a.also || []) rtc.addIceCandidate({ candidate: c, sdpMid: '0', sdpMLineIndex: 0 }).catch(() => {});
    if (!a.sdp) return;
    answer = a;
    soon(15000, 'direct');
    // The browser may ask whether this page can reach devices at home, and until somebody answers nothing happens there.
    setTimeout(async () => { if (!up && !done && await line.asking() && !up && !done) on.hint('lnaB'); }, 2000);
    rtc.setRemoteDescription({ type: 'answer', sdp: a.sdp }).catch(() => over('direct'));
  }
  /* One after the other, as they were sent. One that does not open is not from our PC, and nothing follows from it. */
  function listen() {
    let read = Promise.resolve();
    w.onmessage = e => {
      const v = JSON.parse(e.data);
      if (v.t !== 'letter') return over(NOBODY[v.t] || 'hub');
      read = read.then(async () => {
        let a;
        try { a = JSON.parse(textOf(await letters.open(p.me, p.pc, about('answer ' + n), unb64(v.m)))); } catch (x) { return; }
        if (!done && !up) heard(a);
      });
    };
    w.onclose = () => { if (!answer) dead(); };
    w.onerror = null;
  }

  /* ---- the connection: three channels, and nothing is said before all of them are open ---- */
  function channels() {
    const all = ['talk', 'screen', 'asks'].map(name => rtc.createDataChannel(name));
    let open = 0;
    for (const c of all) {
      c.binaryType = 'arraybuffer';
      c.onclose = () => over('lost');
      c.onopen = () => {
        if (++open < all.length || done) return;
        up = true;
        clearTimeout(limit);
        w.onclose = null;
        w.close();
        on.up(answer);
      };
    }
    talk = all[0];
    talk.onmessage = whole(text => on.text(text));
    all[1].onmessage = picture_(buffer => on.frame(buffer));
    asks = requests(all[2], () => up && !done);
    all[2].onmessage = e => asks.answered(new Uint8Array(e.data));
  }
  /* A long message comes in parts: every one but the last begins with U+0001, the last one with U+0002. */
  function whole(tell) {
    let long = '';
    return e => {
      const mark = e.data[0];
      if (mark !== '\u0001' && mark !== '\u0002') return tell(e.data);
      long += e.data.slice(1);
      if (mark === '\u0001') return;
      const text = long;
      long = '';
      tell(text);
    };
  }
  /* A picture comes in pieces. The first byte is 1 in the last one and 0 before. */
  function picture_(tell) {
    let pieces = [];
    return e => {
      const b = new Uint8Array(e.data);
      pieces.push(b.subarray(1));
      if (!b[0]) return;
      const all = letters.join(...pieces);
      pieces = [];
      tell(all.buffer);
    };
  }
  /* A moment without an answer may pass. If it does not, a new connection is there sooner than the old one comes back. */
  function watch() {
    const s = rtc.iceConnectionState;
    if (s === 'failed') over(up ? 'lost' : 'direct');
    else if (s === 'disconnected' && up) setTimeout(() => { if (!done && rtc.iceConnectionState === s) over('lost'); }, 900);
  }

  async function go() {
    rtc = new RTCPeerConnection({ iceServers: line.stun.length ? [{ urls: line.stun }] : [] });
    channels();
    rtc.oniceconnectionstatechange = watch;
    // What finds the way home comes at once, what others see of us a moment later. Whatever is still missing then goes after the letter.
    let sent = false;
    const gathered = new Promise(enough => {
      rtc.onicecandidate = e => {
        const c = e.candidate && e.candidate.candidate;
        if (!e.candidate) enough();
        else if (/ srflx /.test(c)) setTimeout(enough, 120);
        if (c && sent && !up) also(c);
      };
    });
    await rtc.setLocalDescription(await rtc.createOffer());
    const open = new Promise((ok, no) => { w = line.open(p.hub, slot); w.onopen = ok; w.onerror = w.onclose = no; });
    soon(12000, 'hub');
    try { await open; } catch (e) { return dead(); }
    listen();
    await Promise.race([gathered, pause(1100)]);
    if (done) return;
    n = nextNumber(p);
    await keep();
    const offer = { v: SPEAKS_DOOR, min: 1, n, sdp: rtc.localDescription.sdp, ...says, ...(joining ? p.says : {}) };
    const letter = await seal(joining ? 'join' : 'offer', offer, joining ? { psk: p.ticket.psk, id: letters.raw('invitation') } : {});
    digits = joining ? await digitsOf(letter) : '';
    if (done) return;
    // A PC that does not know us says nothing at all. So silence means the same as "nobody there".
    soon(9000, 'away');
    post(letter);
    sent = true;
  }
  go().catch(() => over('direct'));
  return {
    ask: (path, blob, how) => asks ? asks.ask(path, blob, how) : Promise.reject({ why: 'failed' }),
    close: quit,
    send: text => { if (up && !done) talk.send(text); },
  };
}
