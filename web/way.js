/* ---- the way to the PC over the home network ----
   The page wants no more from a way than this, and knows no more about it:
     open(tell)              one attempt. tell.ready(info, new) once it is in, `new` if it was paired just now; then tell.text(string) and tell.frame(buffer).
                             It ends with tell.lost() or tell.refused(why, more). In between tell.hint(text) may say what holds it up. Reasons:
                             key, gone, ticket, code, ask, wait (more: seconds), old (more: who), fake; from afar also away, net, hub, busy, direct, faroff, used, refused
     close(), send(string)
     src(path)               an address an <img> can show, as a promise
     keep(path)              the same for what never changes: files of the themes. Good for as long as the page is there
     get(path)               the bytes behind a path, as a promise
     post(path, body)        hands something in under a path, as a promise that fails with { why }
     put(file, name, how)    sends a file, how(0…1) hears how far it is; promises the name it got, or fails with { why }
     paired()                whether there is a key to come in with
     code(digits)            the next attempt pairs with the six digits. "" takes them back
     carried                 what a page at another address has kept and sent along, as text
     settle(kept)            moves a page that stands at a passing address to a lasting one, with what it keeps. Promises "name", "ip" or "icon", see on.settled, or "" if it goes
     where()                 { at, lasts }: the address in the settings, and whether it stays (left out if there is nothing to say about that)
     home                    whether it leads over the home network and nowhere else
   Only at home:   wider(v, kept)    the address that makes this phone one from afar as well, out of the invitation the PC has sent
                   given(k, n, aside) where the browser itself finds what the PC has for this phone. aside: under another name of the PC than the one of this page
   Only from afar: local()           the PC's address at home
                   name              what the PC is called, as far as that is known without a connection
                   pcs()             all PCs that this phone knows, the one that was used last first: [{ id, name, used, gone, me }]. gone: it took this phone off its list
                   look(id)          promises whether one of them is there: true, false, or null if that cannot be found out. Costs a call
                   to(id)            goes to another one of them
                   meet(digits)      promises to pair with the PC that shows these six digits, wherever that is, or fails with { why, s }
                   beg(tell)         asks the PC to let this phone in again after it was taken off the list, gives what takes that back. tell.wait(digits), tell.yes(), tell.no(why, ms)
   A page that comes from the internet brings a way of its own, see door/. tests/test_code.py compares this list with what the page uses. */
const way = window.WAY || (() => {
  const { at: from, own: ours } = host.page, frag = new URLSearchParams(host.page.link), given = frag.get('k') || '', split = k => { const [d, s] = (k || '').split('.'); return s ? { d, s } : null; };
  /* What there is to come in with, best first: the key of its own this phone has, the one in the address (an icon on the home screen carries it), the
     ticket from the QR code, and the key all phones shared before 3.0. That one stays where it was: a key of its own is never overwritten by it. */
  const own = split(store.get('own', '')), carried = split(given), old = !given || carried ? store.get('key', '') : given, ticket = split(frag.get('t'));
  let keys = [own && { own }, carried && (!own || carried.d !== own.d) && { own: carried }, ticket && { ticket }, old && !old.includes('.') && { old }].filter(Boolean);
  if (old && !store.get('key', '')) store.set('key', old);
  const number = a => /^\d+(\.\d+){3}(:|$)/.test(a), pack = o => encodeURIComponent(JSON.stringify(o));
  const proof = (key, who, a, b) => hmac(key, who + ':' + a + ':' + b), word = () => hex(crypto.getRandomValues(new Uint8Array(12)));
  let ws = null, turn = 0, token = '', base = '', tries = 0, covers = '', beside = '';

  /* Where to knock: at the address that worked last, and in between at all the others. Some of those may lead nowhere, a PC with
     a VPN has such, and each one costs seconds. So the good one gets every other turn. */
  let good = from || store.get('addr', []).map(a => a.replace('http://', ''))[0] || '';
  function at(n) {
    const l = [...new Set([...(from ? [from] : []), ...store.get('addr', []).map(a => a.replace('http://', ''))])].filter(x => x !== good);
    return n < 2 || n % 2 || !l.length ? good : l[(n / 2 - 1) % l.length];
  }
  /* Which PC is at an address, if any. */
  const ask = async (a, ms) => { const c = new AbortController(), k = setTimeout(() => c.abort(), ms); try { return await (await fetch(a + '/id', { cache: 'no-store', signal: c.signal })).json(); } catch (e) { return {}; } finally { clearTimeout(k); } };
  /* A lasting address of this same PC, if this page does not have one yet. */
  async function lasting(ms) {
    const me = 'http://' + from, here = await ask(me, ms), l = here.names || []; if (l.includes(me)) return '';
    for (const a of l) if ((await ask(a, ms)).id === here.id) return a;
    return '';
  }
  /* The same PC under another name than the one in the address of this page: what it says of itself, and what the router may call it. Only one that answers this phone. */
  async function around(v) {
    const [h, p] = from.split(':'), l = [...(v.addr || []), 'http://' + String(v.pc).toLowerCase() + (p ? ':' + p : '')].filter(a => a.slice(7).split(':')[0] !== h);
    const r = await Promise.all(l.map(a => ask(a, 3000))); beside = l.find((a, i) => r[i].id === v.id) || '';
  }
  function keep(k) {
    store.set('own', k.d + '.' + k.s); keys = [{ own: k }];
    host.page.hold('k=' + k.d + '.' + k.s);
  }
  function drop() { turn++; const s = ws; ws = null; if (s) { s.onopen = s.onclose = s.onmessage = s.onerror = null; try { s.close(); } catch (e) {} } }

  async function open(tell) {
    drop(); const round = turn;
    // A page from the QR code stands on a plain IP. Better to pair where it will stay: a phone keeps the keys of every address apart.
    if (ours && keys.length && keys[0].ticket && !host.home && !frag.get('moved')) { const a = await lasting(1200); if (round !== turn) return; if (a) return host.page.go(a, 'moved=1&t=' + frag.get('t')); }
    const to = at(tries++), here = ours && to === from, s = ws = new WebSocket('ws://' + to + '/ws'), other = keys.filter(k => k.own)[1];
    let nonce = '', c = '', i = 0, key = null, mine = null, half = '', in_ = false;
    s.binaryType = 'arraybuffer';
    const limit = setTimeout(() => { if (ws === s && !in_) { drop(); tell.lost(); } }, 4000);
    s.onclose = s.onerror = () => { clearTimeout(limit); if (ws === s) { ws = null; tell.lost(); } };
    const say = o => s.send(JSON.stringify(o)), me = () => ({ name: host.ios ? host.kind : t(!host.kind ? 'nPhone' : host.tablet ? 'nTablet' : 'nAndroid'), kind: host.tablet ? 'tablet' : 'phone' });
    const show = () => {
      const k = keys[i]; c = word(); if (!k) return;
      const hello = { v: SPEAKS, min: 3, c };
      if (k.own) { key = k.own; say({ t: 'auth', ...hello, d: key.d, h: proof(key.s, 'phone', nonce, c), ...(other && i === 0 ? { was: { d: other.own.d, h: proof(other.own.s, 'phone', nonce, c) } } : {}) }); return; }
      mine = crypto.getRandomValues(new Uint8Array(32)); half = halfOf(mine); Object.assign(hello, me(), { p: half });
      if (k.ticket) say({ t: 'ticket', ...hello, d: k.ticket.d, h: proof(k.ticket.s, 'phone', nonce, c) });
      else if (k.old) say({ t: 'auth', ...hello, h: proof(k.old, 'phone', nonce, c) });
      else say({ t: 'code', ...hello, d: k.code });
    };
    const over = (why, more) => { clearTimeout(limit); drop(); tell.refused(why, more); };
    s.onmessage = e => {
      if (in_) { if (typeof e.data === 'string') tell.text(e.data); else tell.frame(e.data); return; }
      let v; try { v = JSON.parse(e.data); } catch (x) { return; }
      if (v.t === 'hi') {
        // Somebody went back to an older version, which has a page of its own.
        if (!v.v) return here ? host.page.anew() : over('old', 'pc');
        nonce = v.n; show();
      } else if (v.t === 'yours') key = { d: v.d, s: uncover(v.k, mine, half, v.p, keys[i].ticket ? keys[i].ticket.s : keys[i].old || '') };
      else if (v.t === 'ok') {
        clearTimeout(limit);
        if (!key || v.h !== proof(key.s, 'pc', c, nonce)) return over('fake');
        const how = keys[i]; keep(key);
        // The PC was updated while this page stayed open, as one on the home screen does for weeks: fetch the new one. Once, should that
        // not help, and only if the PC still answers where this page came from: elsewhere there would be no page at all.
        const build = v.build || v.ver;
        if (build !== '%BUILD%' && here && store.get('ver', '') !== build) { store.set('ver', build); if (store.get('ver', '') === build) return host.page.anew(); }
        token = hmac(key.s, 'http:' + nonce).slice(0, 32); covers = hmac(key.s, 'cover:' + nonce); in_ = true; good = to; base = here ? '' : 'http://' + to; tries = 1;      // the next attempt comes after a loss: it already knows that something is wrong
        if (v.addr) store.set('addr', v.addr); if (ours && host.keep.aside) around(v);
        tell.ready(v, !!(v.new && (how.ticket || how.code)));
      } else if (v.t === 'no') {
        if (v.why === 'wait') over('wait', v.s); else if (v.why === 'ask') over('ask'); else if (v.why === 'old') over('old', v.who);
        else if (keys[i].code) { keys = keys.filter(k => !k.code); over('code'); }
        else if (++i < keys.length) show();
        else over(keys[i - 1].ticket ? 'ticket' : v.why === 'gone' ? 'gone' : 'key');
      }
    };
  }
  const url = p => `${base}${p}${p.includes('?') ? '&' : '?'}s=${token}`;
  return {
    home: true, open, close: drop,
    send(m) { if (ws) ws.send(m); },
    paired: () => keys.length > 0,
    code(d) { keys = [...(d ? [{ code: d }] : []), ...keys.filter(k => !k.code)]; },
    src: p => Promise.resolve(url(p)),
    keep: p => Promise.resolve(base + p + '?v=%BUILD%'),
    get: p => fetch(url(p)).then(r => r.ok ? r.arrayBuffer() : Promise.reject({ why: r.status })),
    post: (p, body) => fetch(url(p), { method: 'POST', body }).then(async r => { if (!r.ok) throw await r.json().catch(() => ({ why: r.status })); }),
    put: (file, name, how) => new Promise((ok, bad) => {
      const x = new XMLHttpRequest(); x.open('POST', url('/up?n=' + encodeURIComponent(name)));
      x.upload.onprogress = e => how(e.loaded / e.total);
      x.onload = () => { if (x.status !== 200) return bad({ why: x.status === 507 ? 'full' : 'failed' }); let n = name; try { n = JSON.parse(x.response).name; } catch (e) {} ok(n); };
      x.onerror = x.onabort = () => bad({ why: 'failed' }); x.send(file);
    }),
    async settle(kept) {
      if (!ours) return 'name';
      const ip = number(from), a = await lasting(2500);
      if (!a) return ip ? 'ip' : 'name';
      if (host.home) return ip ? 'icon' : 'name';
      host.page.go(a, 'k=' + store.get('own', '') + '&s=' + pack(kept)); return '';
    },
    carried: frag.get('s'),
    /* An icon may still lead to an older name of the PC. Then its new one counts. */
    where() { const at = ours ? from : good, l = store.get('addr', []).map(a => a.replace('http://', '')).find(a => /\.local(:|$)/.test(a)); return { at: number(at) ? at : l || at, lasts: !number(at) }; },
    /* The invitation is covered, so that nobody else on this network can read it. */
    wider: (v, kept) => v.u + '#i=' + unmask(v.i, covers, 'invite:' + v.n) + '&s=' + pack(kept),
    /* A window of its own gets another name of the PC, as an icon on an iPhone may open whatever is under its own name in the place of its page: iOS 26 does so with every port but its own.
       In a network where no other name is found it stays with this one, and if there is nothing around the small page then, that has a way back. */
    given: (k, n, aside) => ((aside && beside) || base) + '/get/' + unmask(k, covers, 'files:' + n),
  };
})();
