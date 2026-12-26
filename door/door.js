/* ---- the door ----
   A small page on the internet that finds the way to a PC of one's own. The page one really uses comes from that PC, over the connection that was made
   here, and is kept for the next time. Whoever can change this page can use the PCs of everybody who opens it. So it is small, takes nothing from
   anywhere else, and knows no more than which PCs this phone may reach. */
(async () => {
  /* Where the page has moved to, if it ever does. Every phone that opens this one then takes its permission along to the new address. */
  const MOVED = '%MOVED%';
  const SAYS = /*SAYS*/{}, l = SAYS[(navigator.languages || [navigator.language]).map(x => x.slice(0, 2).toLowerCase()).find(x => SAYS[x])] || SAYS.en;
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

  /* An icon on an iPhone that has no way to a PC, or none any more: it cannot get one by itself. So it says how to make one that has. */
  const icon = navigator.standalone === true, steps = () => show(says('iconT'), '', `<ol>${[1, 2, 3, 4].map(n => `<li>${esc(says('icon' + n))}</li>`).join('')}</ol>`, false);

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
    if (p.slot) delete p.carried;      // it is in already: what it took along then has been changed there since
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
      if (icon && (w === 'used' || w === 'gone')) return steps();
      const k = why[w] || 'away', home = atHome(p) ? `<a href="${esc(atHome(p))}">${esc(says('homeGo'))}</a>` : '';
      if (w === 'old') show(says('oldT'), says(more === 'pc' ? 'oldPc' : 'oldPhone'), again, false);
      else if (w === 'direct') show(says('directT'), '', `<details open><summary>${esc(says('besideT'))}</summary><p>${esc(says('besideB'))}</p></details><details open><summary>${esc(says('elseT'))}</summary><p>${esc(says('elseB'))}</p></details>` + home + again, false);
      else show(says(k + 'T'), says(k + 'B'), (['net', 'hub', 'busy', 'away', 'farOff'].includes(k) ? home : '') + (['used', 'refused', 'farGone'].includes(k) ? '' : again), false);
      if ($('a')) $('a').onclick = () => { plain(); first(); };
    };
    const first = () => way.open({ ready() { if (MOVED) return away(way); way.lend(); go(); }, text() {}, frame() {}, hint: k => { if (!p.ui) $('b').textContent = says(k); }, lost: () => fail('away'), refused: fail });
    // The page is here already: it shows by itself that it is connecting, and says what is wrong if it cannot.
    if (p.ui && p.slot && !MOVED) return go();
    plain(); first();
  }
  /* Takes the permission along to another address of this page. */
  async function away(way) { await way.icon(true, {}); location.replace(MOVED + location.hash.replace('#m=', '#i=')); }

  // An icon on an iPhone remembers nothing of this page. All it takes along is the address it was made from, and with a manifest not even that.
  if (!ios) { const m = document.createElement('link'); m.rel = 'manifest'; m.href = 'manifest.webmanifest'; document.head.append(m); }
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).catch(() => {});
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
  const frag = new URLSearchParams(location.hash.slice(1)), given = frag.get('i') || frag.get('m');
  // Nothing that is worth anything stays in the address.
  if (location.hash) history.replaceState(null, '', location.pathname);
  // Another link that is opened in this same tab only changes what stands behind the #, and no browser loads a page again for that.
  addEventListener('hashchange', () => { if (/^#[im]=/.test(location.hash)) location.reload(); });
  let all; try { all = await box.all(); } catch (e) { return show(says('boxT'), says('boxB'), '', false); }
  if (given) {
    // An invitation that stands in the address for an icon is of no use to anybody else, a browser that got the link for example. It stays as it is.
    const mine = frag.get('m') && await read(given); if (mine && mine.hub && !icon && !all.some(p => p.hub === mine.hub && p.slot)) return show(says('linkT'), says('emptyB'), '', false);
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
  if (!all.length && icon) return steps();
  if (!all.length) return show(says('emptyT'), says('emptyB'), '', false);
  if (all.length === 1) return visit(all[0]);
  show(says('whichT'), '', all.sort((a, b) => (b.used || 0) - (a.used || 0)).map((p, i) => `<button data-i="${i}">${esc(p.name || 'PC')}</button>`).join(''));
  for (const b of $('x').querySelectorAll('button')) b.onclick = () => visit(all[b.dataset.i]);
})();
