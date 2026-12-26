/* ---- files from the PC ----
   Somebody has chosen them there for this phone. They knock at the top of the page, whatever is open, and those that are not wanted right now wait among the shortcuts.
   How something gets from here into the phone's own photos and files is the business of the browser, see host.keep. */
let inbox = [];             // what the PC has for this phone, the newest first
/* What has become of it here, by its id. at: "new" it may knock, "later" it waits, "take" it is on its way into this page, "here" it is in it, "out" the browser fetches it by itself.
   from: the file with which the next part begins, if it is more than a page may hold at once. */
const notes = {};
const HAND = 30 << 20, LIGHT = 3 << 20;      // so much is fetched before anybody has said yes: then one tap is enough. Less of it where every byte may cost something

/* "310 KB", "4.2 MB", "1.4 GB", counted the way Windows does. */
const weight = n => { let i = 0; for (; n >= 1000 && i < 3; i++) n /= 1024; return (i > 1 && n < 100 ? dec1(n) : dec(Math.round(n))) + '\u00a0' + (LANG === 'fr' ? ['o', 'Ko', 'Mo', 'Go'] : ['B', 'KB', 'MB', 'GB'])[i]; };
const many = x => x.f.length > 1, fileTitle = x => many(x) ? t('filesN', x.f.length) : x.f[0][0], isPic = f => f[2].startsWith('image/'), isFilm = f => f[2].startsWith('video/');
const bad = x => !['wait', 'go', 'there'].includes(x.s), waits = x => (x.s === 'wait' || x.s === 'go') && notes[x.id].at !== 'out';
const nearby = () => way.home || info.road !== 'far';
/* Which way it takes: into the phone's own menu ("hand"), among the downloads ("put"), photos that are kept with a long press ("show"), fetched by the browser from an address of the PC
   ("open"). Or it is too much for a page that is not at home ("far"). */
const waysIn = x => { const k = host.keep, small = x.f.every(f => f[1] <= k.most); return (notes[x.id] || {}).only || (small && k.hand ? 'hand' : small && k.put && !(k.single(x.f) && x.f.length > 3 && nearby()) ? 'put' : !nearby() ? 'far' : way.home && !k.put && x.f.every(isPic) ? 'show' : 'open'); };
/* Where the part ends that begins with file i. What is put among the downloads leaves the page at once, so there one file after the other will do. */
const partOf = (x, i) => { const from = i; let n = 0; for (; i < x.f.length && (i === from || (host.keep.put ? !host.keep.single(x.f) : n + x.f[i][1] <= host.keep.most)); i++) n += x.f[i][1]; return i; };
const partNo = (x, at) => { let n = 0, k = 0; for (let i = 0; i < x.f.length; i = partOf(x, i)) { n++; if (i <= at) k++; } return n > 1 && (!host.keep.put || host.keep.single(x.f)) ? ` ${k}/${n}` : ''; };
const warned = x => host.keep.warns(waysIn(x)) && !x.f.every(isPic);

on.files = v => {
  // The PC keeps what has arrived for a while, should a browser ask once more. Here nobody has to see it any longer, unless this page still has it in its hands.
  inbox = v.l.filter(x => x.s !== 'there' || ['take', 'here'].includes((notes[x.id] || {}).at)); const off = store.get('put', []).filter(id => inbox.some(x => x.id === id));
  for (const id in notes) if (!inbox.some(x => x.id === id)) { notes[id].run = 0; delete notes[id]; }
  for (const x of inbox) {
    const n = notes[x.id]; if (!n) { notes[x.id] = { at: off.includes(x.id) ? 'later' : 'new', run: 0, p: 0, files: null, from: 0 }; if (x.id === fetchId) takeNow(x); continue; }
    if (bad(x) && (n.at === 'take' || n.at === 'here' || now() - n.fell < 4000)) { n.run = n.asked = 0; n.files = null; n.at = 'new'; awakeAgain(); }      // it was wanted just now, so it is said why nothing comes
    if (n.at === 'out') { if (x.s === 'go') n.went = true; else if (x.s === 'wait' && n.went) { n.at = 'later'; n.went = false; } }      // the browser has given up
  }
  store.set('put', off); knock(); drawInbox();
};
after('live', v => on.files({ l: v.files || [] })); after('road', () => { knock(); drawInbox(); });
on.sent = v => { const n = notes[v.id]; if (n && n.at !== 'take') { n.p = v.p; knock(); drawInbox(); } };
let fetchId = '';           // somebody has just asked for the PC's clipboard, and these files are on it. Whichever comes first, that or the files themselves
const takeNow = x => { fetchId = ''; if (['hand', 'put', 'show'].includes(waysIn(x))) setTimeout(() => take(x.id), 0); };      // a window of its own only opens with a tap, and what is too big says so
const fromClip = id => { fetchId = id; const x = find(id); if (x) takeNow(x); };
const find = id => inbox.find(x => x.id === id);
function putOff(id) { const n = notes[id]; if (!n) return; if (n.at === 'new' || n.at === 'out') n.at = 'later'; store.set('put', [...new Set([...store.get('put', []), id])].slice(-40)); knock(); drawInbox(); }
/* It is where it should be, or nobody wants it. */
function over(id, what) { ask({ t: 'file', id, do: what }); if (notes[id]) notes[id].run = 0; delete notes[id]; inbox = inbox.filter(x => x.id !== id); knock(); drawInbox(); }

/* The files from one up to another into this page, piece by piece, whatever way leads to the PC. If the connection breaks it goes on where it was. how(0…1) hears how far all of it is; run says whether it is still wanted. */
async function fetched(x, from, to, look, how, run) {
  const files = []; let done = x.f.slice(0, from).reduce((n, f) => n + f[1], 0), step = 1 << 18;
  for (let i = from; i < to; i++) {
    const [name, size, kind] = x.f[i], parts = [];
    for (let at = 0, fails = 0; at < size;) {
      if (!run()) return null;
      const n = Math.min(step, size - at), t0 = now(); let a;
      try { if (!live) throw { why: 'failed' }; a = await way.get(`/get?id=${x.id}&i=${i}&from=${at}&n=${n}${look ? '&look=1' : ''}`); } catch (e) {
        if (!run()) return null;
        const w = e && e.why; if (w === 'left' || w === 'gone' || w === 'changed' || w === 410 || w === 404) return null;      // the PC has said what is the matter with it
        if ((w === 'locked' || w === 423) && ++fails > 6) throw { why: 'locked' };
        await new Promise(r => setTimeout(r, live ? 500 : 250)); continue;
      }
      fails = 0; if (a.byteLength !== n) throw { why: 'failed' };
      parts.push(new Blob([a])); at += n; done += n; how(x.size ? done / x.size : 1);
      if (now() - t0 < 250) step = Math.min(step * 2, 1 << 20); else if (now() - t0 > 1500) step = Math.max(step / 2, 1 << 16);
    }
    files.push(new File(parts, name, { type: kind }));
  }
  return files;
}
/* Quietly in advance, while it is still being decided. */
function ahead(x) {
  const n = notes[x.id]; if (n.run || n.files || !['hand', 'put'].includes(waysIn(x)) || x.size > (nearby() ? HAND : LIGHT) || partOf(x, 0) < x.f.length) return;
  const run = n.run = ++turns; n.early = fetched(x, 0, x.f.length, true, p => { n.p = p; if (n.at === 'take') { knock(); drawInbox(); } }, () => n.run === run && live).catch(() => null).then(l => { if (n.run === run) { n.run = 0; hold(n, l); } n.early = null; return l; });
}
let turns = 0;
async function take(id) {
  const x = find(id), n = notes[id]; if (!x || !n || n.at === 'take' || (n.asked && n.at !== 'here')) return;      // the menu is on its way
  // The phone has said nothing about its menu, twice now, and it was no help: then the browser fetches it by itself.
  if (n.asked) { unheard(); n.mute = (n.mute || 0) + 1; if (n.mute > 1 && nearby()) { n.only = 'open'; n.files = null; } n.asked = 0; }
  const kind = waysIn(x);
  if (kind === 'far') return putOff(id);
  if (kind === 'show') { putOff(id); return pictures(x); }
  if (kind === 'open') { n.at = 'out'; n.p = 0; host.keep.open(address(x, many(x) ? 'all' : 0, host.keep.aside)); store.set('put', [...store.get('put', []), id].slice(-40)); knock(); drawInbox(); return; }
  for (let tapped = true; ; tapped = false) {
    const to = partOf(x, n.from);
    if (!n.files) {
      n.at = 'take'; n.why = ''; if (!n.early && !n.from) n.p = 0; knock(); drawInbox();
      let l = n.early && await n.early;
      if (!l) {
        if (notes[id] !== n || n.at !== 'take') return;      // it was called off meanwhile
        const run = n.run = ++turns; host.awake(true); try { l = await fetched(x, n.from, to, false, p => { n.p = p; knock(); drawInbox(); }, () => n.run === run); } catch (e) { n.why = e.why === 'locked' ? 'file-locked' : 'clipNo'; if (e.why !== 'locked') oops.add('a file did not get here: ' + (e.why || e)); }
        awakeAgain(); if (n.run !== run) return; n.run = 0;
      }
      if (!l) { if (notes[id] === n) { n.at = 'later'; n.fell = now(); if (n.why) toast(t(n.why), true, 5000); putOff(id); } return; }
      hold(n, l);
    }
    if (kind === 'put') {      // whoever taps once more meanwhile does not get everything twice
      if (host.keep.single(x.f) && !tapped) { n.at = 'here'; knock(); drawInbox(); return; }
      if (n.at !== 'take') { n.at = 'take'; n.p = 1; knock(); drawInbox(); }
      for (const f of n.files) { const next = host.keep.put(f); if (f === n.files.at(-1) && to >= x.f.length) break; await next; if (notes[id] !== n || n.at !== 'take') return; }
    }
    else {
      /* The menu only opens with a tap. The one that asked for it still counts for a few seconds, and if that was too long ago another one is needed. What was done in there the phone may keep to
         itself, or say much later. So once the menu had its time to open the files count as being here: whoever has saved them says so with "Done", and whoever has not gets the menu again. */
      const mine = n.asked = ++turns; n.back = false; setTimeout(() => { if (notes[id] === n && n.asked === mine) { n.at = 'here'; knock(); drawInbox(); } }, 1500 + Math.min(x.size, host.keep.most) / 5e4);
      const no = await Promise.race([host.keep.hand(n.files), new Promise(r => { n.have = () => { unheard(); r(''); }; })]);
      if (notes[id] !== n || (n.asked !== mine && (no || to < x.f.length))) return;
      n.asked = 0; n.late = no === 'late' ? (n.late || 0) + 1 : 0;
      if (no === 'late' && n.late < 4) { n.at = 'here'; knock(); drawInbox(); return; }
      if (no === 'never' && nearby()) { n.only = 'open'; n.files = null; n.at = 'new'; ask({ t: 'file', id, do: 'back' }); knock(); drawInbox(); return; }      // not for this kind of file: then the browser fetches it by itself
      if (no) { if (x.size > HAND) n.files = null; n.at = 'later'; ask({ t: 'file', id, do: 'back' }); putOff(id); if (no !== 'no') { oops.add('saving: ' + no); if (nearby()) { n.only = 'open'; n.files = null; } toast(t('clipNo'), true); } return; }      // then the next tap goes the other way
    }
    n.from = n.files.length > to - n.from ? x.f.length : to; n.files = null; if (n.from >= x.f.length) return over(id, 'got');
    if (notes[id] !== n) return;
  }
}
/* They are here. An iPhone's photos do not take every film, and it is said before somebody has tried in vain. */
function hold(n, l) { n.files = l; if (host.keep.odd && l) for (const f of l) host.keep.odd(f).then(v => { if (v && !n.odd) { n.odd = true; knock(); drawInbox(); } }, () => {}); }
const unheard = () => oops.add('saving: nothing was heard of the menu');
/* A touch arrives here, so the menu is gone. If nothing was heard of it, it is asked at the top how it was, also where the list is on the screen. */
document.addEventListener('pointerdown', () => { for (const x of inbox) { const n = notes[x.id]; if (n.asked && n.at === 'here' && !n.back) { n.back = true; setTimeout(knock, 0); } } }, true);
const awakeAgain = () => host.awake(S.view === 'scr' || Object.values(notes).some(n => n.at === 'take' && n.run));
function giveUp(id) { const n = notes[id]; if (!n) return; n.run = n.asked = 0; n.p = 0; n.at = 'later'; ask({ t: 'file', id, do: 'back' }); awakeAgain(); putOff(id); }
/* The address under which the browser itself can fetch it from the PC. Only this phone can read it. A page that did not come from the PC is told where that is at home. aside: for a window of its own. */
const address = (x, what, aside) => `${way.given ? way.given(x.k, x.n, aside) : x.at + '/get/' + x.k}/${what}/${encodeURIComponent(what === 'all' ? 'Cookimote.zip' : x.f[what][0])}`;

/* A small picture of it, or what kind of thing it is. */
function preview(e, x) {
  const f = x.f[0]; if (e.dataset.of === x.id) return; e.dataset.of = x.id; e.innerHTML = icon(isPic(f) ? 'photo' : isFilm(f) ? 'film' : 'file', 24);
  if (isPic(f) || isFilm(f)) way.src(`/thumb?id=${x.id}&i=0`).then(u => { const i = new Image(); i.alt = ''; i.onload = () => { if (e.dataset.of === x.id) e.replaceChildren(i); }; i.src = u; }, () => {});
}
/* What stands below its name. */
function fileSays(x) {
  const n = notes[x.id] || {};
  return bad(x) ? t('file-' + x.s) : n.at === 'take' || (n.at === 'out' && x.s === 'go') ? pct(Math.floor((n.p || 0) * 100)) : waysIn(x) === 'far' ? `${weight(x.size)}. ${t('fileHome')}` : weight(x.size) + (n.odd ? '. ' + t('filmOdd') : '');
}

/* ---- at the top of the page ---- */
const noteE = $('note'); let noteOf = '', fingers = 0, lifted = 0, soonT = 0;
for (const k of ['touchstart', 'touchend', 'touchcancel']) document.addEventListener(k, e => { fingers = e.touches.length; if (!fingers) { lifted = now(); knock(); } }, { passive: true, capture: true });
const rowSeen = () => LAY ? LAY.sees('got') : live && S.view === 'more' && !app.classList.contains('sheet') && !app.classList.contains('kb');
/* Whose turn it is: what was begun up there, then whatever nobody has seen yet. */
function knocks() {
  const l = inbox.filter(x => { const n = notes[x.id]; return n.at === 'take' || n.at === 'here'; }).filter(x => x.id === noteOf || !rowSeen() || notes[x.id].back);
  return l.find(x => x.id === noteOf) || l[0] || (live && inbox.find(x => notes[x.id].at === 'new' && x.s !== 'there'));
}
/* It comes when no finger is on the glass and nothing is pushed aside for it. For a moment after it has come it takes no touch: whoever was about to press something there still gets what was there. */
function knock() {
  clearTimeout(soonT); const x = knocks(), room = app.clientHeight - ($('type').offsetHeight || 0) > 190;
  if (!x || !room) { if (noteOf) { noteOf = ''; noteE.classList.remove('on', 'open'); app.classList.remove('knock'); lifted = now(); if (LAY) drawInbox(); } return; }
  if (noteOf !== x.id) {
    const wait = fingers ? 1e9 : Math.max(0, lifted + 420 - now()); if (wait) { if (wait < 1e9) soonT = setTimeout(knock, wait); return; }
    noteOf = x.id; if (LAY) drawInbox(); noteE.style.removeProperty('--dy'); noteE.classList.remove('open'); noteE.classList.add('on'); app.classList.add('knock'); setTimeout(() => { if (noteOf === x.id) noteE.classList.add('open'); }, 500);
    if (notes[x.id].at === 'new') { if (!notes[x.id].told) buzz(); notes[x.id].told = true; if (!bad(x)) ahead(x); }
  }
  drawNote(x);
}
function drawNote(x) {
  const n = notes[x.id], far = waysIn(x) === 'far', b = $('notel'), g = $('noteg'), busy = n.at === 'take'; preview($('notep'), x);
  $('notet').textContent = fileTitle(x); $('notes').textContent = bad(x) || busy || far ? fileSays(x) : t('fromS', weight(x.size)) + (warned(x) ? '. ' + t('fileWarn') : n.odd ? '. ' + t('filmOdd') : ''); noteE.classList.toggle('busy', busy); noteE.classList.toggle('bad', bad(x)); noteE.style.setProperty('--p', busy ? n.p : 0);
  b.hidden = bad(x) || far; b.textContent = t(busy ? 'cancel' : n.asked && n.at === 'here' ? 'done' : 'notNow'); g.hidden = busy; g.textContent = n.at === 'here' ? t('saveF') + partNo(x, n.from) : t(bad(x) || far ? 'done' : 'take');
}
for (const e of [$('notel'), $('noteg')]) e.addEventListener('mousedown', v => v.preventDefault());      // or the keyboard would go down
$('notel').onclick = () => { const id = noteOf, n = notes[id]; buzz(); if (!n) return; if (n.at === 'take') giveUp(id); else if (n.asked && n.at === 'here') n.have(); else { if (n.at === 'here') n.at = 'later'; putOff(id); } };
$('noteg').onclick = () => { const x = find(noteOf); buzz(); if (!x) return; if (bad(x)) over(x.id, 'no'); else take(x.id); };
(() => {      // pushed out at the top it is put off as well
  let y = 0, d = 0;
  noteE.addEventListener('touchstart', e => { y = e.touches[0].clientY; d = 0; noteE.classList.add('pull'); }, { passive: true });
  noteE.addEventListener('touchmove', e => { e.preventDefault(); d = Math.min(0, e.touches[0].clientY - y); noteE.style.setProperty('--dy', d + 'px'); }, { passive: false });
  const up = () => { noteE.classList.remove('pull'); const n = notes[noteOf]; if (d < -26 && n && n.at !== 'take') { n.asked = 0; if (n.at === 'here') n.at = 'later'; putOff(noteOf); } else noteE.style.setProperty('--dy', '0px'); };
  noteE.addEventListener('touchend', up); noteE.addEventListener('touchcancel', up);
})();
for (const k of ['fit', 'view', 'state', 'typed']) after(k, () => setTimeout(knock, 0)); after('gone', () => setTimeout(knock, 0));

/* ---- among the shortcuts ---- */
const waitCount = () => inbox.filter(x => waits(x)).reduce((n, x) => n + x.f.length, 0);
const fileLines = l => l.map(x => `<div class="got1" data-n="${x.id}"><button class="gotb"><i class="th"></i><span><b>${esc(fileTitle(x))}</b><small></small></span></button><button class="btn"></button><i class="pr"></i></div>`).join('');
function drawInbox() {
  const c = waitCount(), tab = document.querySelector('#tabs [data-v=more]'); app.classList.toggle('files', c > 0); tab.dataset.c = c > 99 ? '99+' : c || ''; if (c) tab.setAttribute('aria-label', t('more') + ', ' + filesWait(c)); else tab.removeAttribute('aria-label');
  if (on.inbox) on.inbox(c); if (LAY) LAY.waits(c);
  const e = $('inbox'); if (!e) return; const is = LANG + inbox.map(x => x.id).join(); if (e.dataset.is !== is) { e.dataset.is = is; e.innerHTML = inbox.length ? `<div class="hd"><h2>${esc(t('clipShow'))}</h2></div>` + fileLines(inbox) : ''; }
  $$('.got1', e).forEach(r => {
    const x = find(r.dataset.n), n = notes[x.id], [a, b] = $$('button', r), busy = n.at === 'take', far = waysIn(x) === 'far'; preview(a.firstChild, x);
    r.classList.toggle('bad', bad(x)); r.classList.toggle('busy', busy || (n.at === 'out' && x.s === 'go')); r.style.setProperty('--p', n.p || 0); a.querySelector('small').textContent = fileSays(x);
    b.hidden = far && !bad(x); b.innerHTML = bad(x) || busy ? icon('x', 19) : esc(n.at === 'here' ? t('saveF') + partNo(x, n.from) : t('take')); b.classList.toggle('sq', bad(x) || busy); if (bad(x) || busy) b.setAttribute('aria-label', t(busy ? 'cancel' : 'del')); else b.removeAttribute('aria-label');
    b.onclick = () => { buzz(); if (bad(x)) over(x.id, 'no'); else if (busy) giveUp(x.id); else take(x.id); }; a.onclick = () => { buzz(); fileSheet(x.id); };
  });
}
const filesWait = c => t(c === 1 ? 'filesW1' : 'filesW', c);
/* All there is to say about one of them, and the way to be rid of it. */
function fileSheet(id) {
  const x = find(id); if (!x) return;
  sheet(() => `<h2 class="fname">${esc(fileTitle(x))}</h2><p>${esc(fileSays(x))}</p>${many(x) ? `<ul class="names">${x.f.slice(0, 200).map(f => `<li><span>${esc(f[0])}</span><small>${esc(weight(f[1]))}</small></li>`).join('')}</ul>` : ''}<div class="acts"><button class="btn bad" id="fd">${esc(t('del'))}</button>${bad(x) || waysIn(x) === 'far' ? '' : `<button class="btn main" id="fs">${esc(t('take'))}</button>`}</div>`, () => {
    $('fd').onclick = () => { buzz(); chosen(); over(id, 'no'); }; if ($('fs')) $('fs').onclick = () => { buzz(); chosen(); take(id); };
  }, null, 'file');
}
/* Photos on a page that may not hand anything over: they are shown, and a long press keeps them. Whoever does not get on with that has them as a file. */
function pictures(x) {
  sheet(() => `<h2 class="fname">${esc(fileTitle(x))}</h2><p>${esc(t('picHold'))}</p><div class="pics${many(x) ? ' n' : ''}">${x.f.map((f, i) => `<img class="got" loading="lazy" alt="${esc(f[0])}" src="${esc(address(x, i))}?see=1">`).join('')}</div><button class="btn wide" id="fall">${esc(t(many(x) ? 'fileZip' : 'fileDown'))}</button><button class="btn main wide" id="ok">${esc(t('done'))}</button>`, () => {
    $('ok').onclick = () => { buzz(); chosen(); over(x.id, 'got'); }; $('fall').onclick = () => { buzz(); chosen(); host.keep.open(address(x, many(x) ? 'all' : 0, host.keep.aside)); };
  }, null, 'pictures');
}
