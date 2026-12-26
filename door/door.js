/* ---- the door ----
   A small page on the internet that finds the way to a PC of one's own. The page one really uses comes from that PC, over the connection that was made
   here, and is kept for the next time. Whoever can change this page can use the PCs of everybody who opens it. So it is small, takes nothing from
   anywhere else, and knows no more than which PCs this phone may reach.
   A phone is paired once. What it knows of a PC is never given up here, whatever the PC answers and whatever link somebody opens. */
/* The address of the PC at home, for when something on the internet is missing. Not every Android knows what to do with a name there, so it gets the number. */
function atHome(p) {
  const l = p.addr || [], a = /iPhone|iPad|Mac/.test(navigator.platform) ? l[0] : l.find(x => /^http:\/\/\d/.test(x)) || l[0];
  return p.home && a ? a + '/#k=' + p.home : '';
}
/* What the way of the page that comes from the PC can do besides, because it stands in a browser and at this address. */
let moved = null, shown = null;
const moves = v => { if (v.t !== 'move') return false; if (moved) moved(v.i); return true; };
const pageWay = (p, way) => ({
  carried: p.carried, local: () => atHome(p), settle: async () => 'name', where: () => ({ at: location.host + location.pathname.replace(/\/$/, '') }),
  /* Files of the themes stay here for as long as the PC has this version. */
  async keep(path) {
    const at = '/keep/' + way.build + path, box = await caches.open('cookimote-themes').catch(() => null);
    let r = box && await box.match(at);
    if (!r) {
      const a = await way.fetch(path);
      r = new Response(a.body, { headers: { 'Content-Type': a.kind } });
      if (box) {
        for (const k of await box.keys()) if (!k.url.includes('/keep/' + way.build + '/')) box.delete(k);
        box.put(at, r.clone());
      }
    }
    return URL.createObjectURL(await r.blob());
  },
  /* An iPhone keeps what an icon on the home screen knows apart from Safari. So while the page shows how to make one, the address carries an invitation for
     it, good for one time. Nothing of it stays behind here. */
  async icon(on, kept) {
    const mine = shown = on && {};
    if (!on) { if (location.hash) history.replaceState(history.state, '', location.pathname); return; }
    // The connection may break in between. An icon without an invitation would lead nowhere, so it asks until it has one.
    for (let m = ''; !m && shown === mine;) {
      m = await Promise.race([new Promise(r => { moved = r; way.send('{"t":"move"}'); }), pause(3000, '')]);
      if (m && shown === mine) history.replaceState(history.state, '', `${location.pathname}#${m.replace(/^i=/, 'm=')}&s=${encodeURIComponent(JSON.stringify(kept))}`);
    }
  },
});

(async () => {
  /* Where the page has moved to, if it ever does. Every phone that opens this one then takes its permission along to the new address. */
  const MOVED = '%MOVED%';
  const ua = navigator.userAgent, ios = /iPhone|iPad|iPod/.test(ua) || (/Mac/.test(navigator.platform) && navigator.maxTouchPoints > 1), pad = /iPad/.test(ua) || (ios && !/iPhone|iPod/.test(ua)) || (/Android/.test(ua) && !/Mobile/.test(ua)), icon_ = navigator.standalone === true;
  let own = ''; try { own = JSON.parse(localStorage.getItem('pclang')); } catch (e) {}      // the language of the page that came from a PC
  onTablet = pad; LANG = [own, ...(navigator.languages || [navigator.language])].map(x => String(x).slice(0, 2).toLowerCase()).find(x => LANGS[x]) || 'en'; document.documentElement.lang = LANG; paint();

  let now = null, way = null, inside = false, resting = false, go = null;      // now: the PC this is about. go: the next attempt to reach it

  function show(why, more) {
    const busy = why === 'wait' || why === 'late'; $('app').className = `sky out ${busy ? 'wait slow' : why === 'pair' ? 'pair' : 'off'}`; $('moon').innerHTML = cookie(busy ? 'ck' : 'ckm', 32); $('stt').textContent = t(busy ? 'wait' : 'off'); off.show(why, more);
  }
  /* To another PC, to an invitation, or to the start again. From inside the page of a PC only by way of the address, as there is no way back out of it. */
  const leave = to => { history.replaceState(null, '', location.pathname + (to ? '#' + to : '')); location.reload(); return new Promise(() => {}); };
  const offers = {
    pcs: () => known.list().map(p => ({ id: p.hub, name: p.name || '', used: p.used, gone: !!p.gone, me: p === now })), look: id => there(known.find(id)),
    to: id => inside ? leave('p=' + id) : visit(known.find(id)), beg: tell => plead(now, () => known.keep(now), tell),
    async meet(d) { const { i, pc } = await meet(d); return inside ? leave(`i=${i}&c=1&n=${encodeURIComponent(pc)}`) : invited(i, { code: true, name: pc }); },
  };
  off.at = {
    alone: true, name: () => now && now.name || '', home: () => now ? atHome(now) : '', turn: show, ...offers, take: i => invited(i), rest() { resting = true; off.soon(); if (way) way.close(); },
    again() { resting = false; if (['box', 'oldPhone'].includes(off.why) || !go) return leave(''); if (off.why === 'direct' || !off.why) show('wait'); off.soon(); go(); },
  };
  const back = () => known.latest() ? visit(known.latest()) : show('pair');

  /* Puts the page that came from the PC in the place of this one, part by part, so that for the browser it is still the page that was opened. It keeps the rules of this
     one (only its own code, nothing from elsewhere), and finds its way under WAY. */
  function enter(html) {
    inside = true; off.stop(); window.WAY = way; const page = new DOMParser().parseFromString(html, 'text/html'), js = [...page.querySelectorAll('script')].map(e => (e.remove(), e.textContent)), links = document.querySelectorAll('link');
    page.querySelectorAll('link').forEach(e => e.remove()); for (const a of page.documentElement.attributes) document.documentElement.setAttribute(a.name, a.value);
    document.head.replaceChildren(...page.head.childNodes, ...links); document.body.replaceWith(page.body);
    for (const s of js) { const e = document.createElement('script'); e.async = false; e.src = URL.createObjectURL(new Blob([s], { type: 'text/javascript' })); document.body.append(e); }
  }
  /* Whether a page knows this screen itself. One from before 3.2 does not: then this one stays until there is a connection, and comes back when the PC has us off its list. */
  const modern = p => p.ui.html.includes('id="losto"');

  /* Goes to a PC. spare: an invitation from there that somebody has just opened. This phone is in already, so it goes in with its own key, and the invitation only counts if the PC does not
     know that one any more. code: it comes from the six digits. was: what this phone knew already, and how that failed. */
  async function visit(p, { spare = null, code = false, was = null } = {}) {
    if (way) way.close(); resting = false; now = p; if (p.slot) delete p.carried;      // it is in already: what it took along then has been changed there since
    const keep = () => was && !p.slot ? Promise.resolve() : known.keep(p);      // nothing takes the place of what still works before it works itself
    const mine = way = wayTo(p, {
      more: w => ({ ...pageWay(p, w), ...offers }), hears: v => { if (v.t !== 'home') return moves(v); p.home = v.k; keep(); return true; }, keep, lose() { p.gone = p.gone || Date.now(); keep().then(() => { if (inside && !modern(p)) location.reload(); }); }, wait: n => show('asks', { n, stop() { way.close(); known.forget(p); show('pair', { back: known.list().length ? back : null }); } }),
      /* The page belongs to the version on the PC, and to the theme that is worn there. It is packed, for browsers that can open that. */
      async page(v, get) {
        if (!p.home) mine.send('{"t":"home"}');
        const fetched = async () => {
          const z = !!window.DecompressionStream, b = await get(z ? '/' : '/?plain=1');
          p.ui = { build: v.build, skin: v.skin, html: await new Response(z ? new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip')) : b).text() }; await keep();
        };
        if (!p.ui || p.ui.build !== v.build) { await fetched(); if (inside) location.reload(); return !inside; }
        if (p.ui.skin !== v.skin) fetched().catch(() => {});
        return true;
      },
    });
    let misses = 0; const fail = async (w, more) => {
      if (mine !== way || inside) return; const why = { lost: 'away', old: more === 'pc' ? 'oldPc' : 'oldPhone' }[w] || w;
      if (spare && (why === 'gone' || why === 'away')) return visit({ ...spare, me: p.me, n: p.n, says: says(), carried: p.carried, name: p.name, used: p.used, home: p.home, addr: p.addr, ui: p.ui }, { code, was: { p, why } });
      // An invitation out of a link lives for a few minutes, and after that the PC does not know it any more. So if nobody is there for it, and a moment later nobody either, it is too old.
      if (why === 'away' && !p.slot && !p.its && !code && !was) { if (++misses > 2) { await known.forget(p); return show('used'); } show('wait'); setTimeout(() => { if (mine === way && !resting) first(); }, misses * misses * 1200); return; }
      if (!p.slot && (code || why === 'used' || why === 'refused')) { if (!was) await known.forget(p); }
      if (code && (why === 'away' || why === 'direct')) return show('pair', { back: known.list().length ? back : null, fault: 'codeFar' });
      if (was) { if (why === 'used' && was.why === 'gone' || why === 'away') { now = was.p; go = () => visit(was.p); } if (why === 'away' || why === 'used') return tell(why === 'used' && was.why === 'away' ? 'used' : was.why); }
      else { p.trouble = [...(p.trouble || []).slice(-5), [Date.now(), w]]; if (known.has(p)) known.keep(p); }
      tell(why);
    };
    const tell = why => { show(why); if (['away', 'net', 'hub', 'busy', 'direct', 'faroff'].includes(why)) off.later(() => { if (!resting) go(); }); };
    const first = go = () => mine.open({ ready() { if (mine !== way) return; if (MOVED) return away(); mine.lend(); enter(p.ui.html); }, text() {}, frame() {}, hint: k => off.hint(k), lost: () => fail('away'), refused: fail });
    // The page is here already: it shows by itself that it is connecting, and says what is wrong if it cannot.
    if (p.ui && p.slot && !p.gone && !spare && !MOVED && modern(p)) return enter(p.ui.html);
    show('wait'); first();
  }
  /* Takes the permission along to another address of this page. */
  async function away() { await way.icon(true, {}); location.replace(MOVED + location.hash.replace('#m=', '#i=')); }

  const says = () => ({ name: ios ? (pad ? 'iPad' : 'iPhone') : t(pad ? 'nTablet' : /Android/.test(ua) ? 'nAndroid' : 'nPhone'), tablet: pad });
  /* Somebody has opened an invitation. its: it is the one that an icon carries in its address for ever. */
  async function invited(text, { its = false, code = false, name = '', kept = '' } = {}) {
    const v = await known.read(text); if (v === 'new') return show('oldPhone'); if (!v) return show('used');
    const old = known.find(v.hub);
    // Once an icon is in, its address means nothing any more. And in a browser, where such a link may have got, it stays unused for its icon.
    if (its && icon_ && known.list().length) return visit(known.latest()); if (its && !icon_) return old && old.slot ? visit(old) : show('used');
    if (old && old.slot) return visit(old, { spare: old.by === v.ticket.slot ? null : v, code });
    if (old && old.ticket.slot === v.ticket.slot) return visit(old, { code });
    const p = { ...v, me: old ? old.me : await letters.pair(), n: old ? old.n : 0, made: Date.now(), its, says: says(), carried: kept, name }; await known.keep(p); visit(p, { code });
  }

  // An icon on an iPhone remembers nothing of this page. All it takes along is the address it was made from, and with a manifest not even that.
  if (!ios) { const m = document.createElement('link'); m.rel = 'manifest'; m.href = 'manifest.webmanifest'; document.head.append(m); }
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).catch(() => {});
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
  const frag = new URLSearchParams(location.hash.slice(1)), given = frag.get('i') || frag.get('m');
  // Nothing that is worth anything stays in the address.
  if (location.hash) history.replaceState(null, '', location.pathname);
  // Another link that is opened in this same tab only changes what stands behind the #, and no browser loads a page again for that.
  addEventListener('hashchange', () => { if (/^#[im]=/.test(location.hash)) location.reload(); });
  // Back from the lock screen, or in another network: no reason to wait any longer.
  const wake = () => { if (!inside && !resting && !document.hidden && go && /^(away|net|hub|busy|direct|faroff)$/.test(off.why)) off.at.again(); }; document.addEventListener('visibilitychange', wake); addEventListener('online', wake);
  let all = []; try { all = await known.load(); } catch (e) { return show('box'); }
  // An invitation that was never used is worth nothing after a day.
  for (const p of all) if (!p.slot && !(p.made > Date.now() - 864e5)) if (p.made) known.forget(p); else known.keep({ ...p, made: Date.now() });
  if (given) return invited(given, { its: !frag.get('i'), code: !!frag.get('c'), name: frag.get('n') || '', kept: frag.get('s') || '' });
  const p = known.find(frag.get('p')) || known.latest(); if (p) visit(p); else show('pair');
})();
