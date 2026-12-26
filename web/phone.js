/* ---- volume, on every tab: tap the ends for steps, slide anywhere for an exact level, tap the number to mute ---- */
const V = { v: null, m: false, d: '' }, VOLS = [$('vol'), $('xvol')];
function drawVol() {
  const k = V.v !== null;
  VOLS.forEach((e, i) => {
    e.style.setProperty('--v', k ? V.v / 100 : 0); e.classList.toggle('mute', V.m);
    e.setAttribute('aria-valuenow', V.v || 0); e.setAttribute('aria-valuetext', V.m ? t('muted') : pct(V.v || 0));
    e.querySelector('b').innerHTML = V.m ? icon('mute', 25 - i) : k ? pct(V.v) : icon('vol', 25 - i);
  });
  if (on.volume) on.volume();
}
on.vol = v => { if (volHold) return; V.v = v.v; V.m = !!v.m; V.d = v.d || ''; drawVol(); };
let volHold = false;
VOLS.forEach((e, tall) => {
  const ends = $$('.end', e), along = c => tall ? -c.clientY : c.clientX, size = () => tall ? e.clientHeight : e.clientWidth;
  let x0 = 0, v0 = 0, side = 0, a = 0, b = 0, sent = 0, late = 0;
  const step = d => { act('k,' + (d < 0 ? 'voldn' : 'volup')); if (V.v !== null) { V.v = clamp(V.v + d * 2, 0, 100); if (d > 0) V.m = false; drawVol(); } };
  const stop = () => { clearTimeout(a); clearInterval(b); ends.forEach(x => x.classList.remove('dn')); };
  const put = v => { V.v = v; drawVol(); clearTimeout(late); const go = () => { sent = now(); send('V' + V.v); }; if (now() - sent > 40) go(); else late = setTimeout(go, 40); };
  const down = c => {
    const r = e.getBoundingClientRect(), f = tall ? (r.bottom - c.clientY) / r.height : (c.clientX - r.left) / r.width; x0 = along(c); v0 = V.v; side = f < .34 ? -1 : f > .66 ? 1 : 0; buzz();
    if (side) { ends[side < 0 ? 0 : 1].classList.add('dn'); a = setTimeout(() => { const d = side; side *= 2; step(d); b = setInterval(() => step(d), 90); }, 380); }
  };
  const move = c => {
    if (V.v === null || Math.abs(side) === 2) return;
    const x = along(c);
    if (!volHold && Math.abs(x - x0) > 9) { volHold = true; x0 += Math.sign(x - x0) * 9; stop(); e.classList.add('drag'); }
    if (volHold) { const n = Math.round(clamp(v0 + (x - x0) / size() * 125, 0, 100)); if (n !== V.v) put(n); }
  };
  const up = lifted => { stop(); e.classList.remove('drag'); if (volHold) setTimeout(() => { volHold = false; }, 400); else if (!lifted) return; else if (side === 0) { V.m = !V.m; drawVol(); act('Vm'); } else if (Math.abs(side) === 1) step(side); };
  slide(e, down, move, up);
  e.addEventListener('keydown', v => { const d = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1 }[v.key]; if (d) { v.preventDefault(); step(d); } });
  stops.push(() => { stop(); volHold = false; });
});
press($('bplay'), () => { buzz(); act('Pplay'); if (on.toggled) on.toggled(); });
$('bplay').innerHTML = icon('play', 32);

/* ---- tabs ---- */
const VIEWS = ['pad', 'play', 'scr', 'more'];
function go(v) {
  if (LAY) v = LAY.go(v); const old = S.view; S.view = VIEWS.includes(v) ? v : 'pad'; save();
  VIEWS.forEach(n => app.classList.toggle('v-' + n, n === S.view));
  $$('#tabs button').forEach((b, i) => { const s = b.dataset.v === S.view; b.setAttribute('aria-selected', s); if (s) $('mark').style.setProperty('--i', i); });
  if (typing() && old !== S.view) closeType();
  if (shows('play')) { fitCover(); drawTime(true); few(); }
  if (on.view) on.view(S.view, old);
  if (LAY) LAY.went(old);
}
$$('#tabs button').forEach(b => b.addEventListener('click', () => { buzz(); go(b.dataset.v); }));

/* ---- sheet: comes up from below, goes away with a tap outside or a pull down ---- */
let sheetGone = null, sheetFill = null, sheetId = '';
function sheet(make, ready, gone, id) {      // make() gives what stands in it, ready(b) brings it to life. id: the same page again is no new one
  closeType(); sheetGone = null; sheetId = id || '';
  const b = LAY ? LAY.opens({ id, make, ready, gone }) : $('sheetb'); sheetFill = () => { b.innerHTML = make(); draw(b); paint(b); if (ready) ready(b); if (LAY) LAY.fills(b); };
  sheetFill(); b.scrollTop = 0; sheetGone = gone || null; app.classList.add('sheet'); if (LAY) LAY.opened();
}
/* Something has been chosen in it. The sheet goes away, or `then` comes; a layout with pages behind one another goes one back. */
const chosen = (then = closeSheet) => LAY ? LAY.back() : then();
/* The open sheet once more, because the language has changed: at the place where it was, and with what has been typed into it. */
function sheetAnew() {
  const b = $('sheetb'), y = b.scrollTop, typed = $$('input,textarea', b).map(e => [e.id, e.value]);
  sheetFill(); for (const [k, v] of typed) if ($(k)) $(k).value = v; b.scrollTop = y;
}
function closeSheet() { if (!app.classList.contains('sheet')) return; if ($('sheetb').contains(document.activeElement)) document.activeElement.blur(); app.classList.remove('sheet'); $('sheet').style.removeProperty('--dy'); const f = sheetGone; sheetGone = null; if (LAY) LAY.closed(); if (f) f(); }
$('veil').addEventListener('click', closeSheet);
function pulls(g) {      // whatever the sheet can be pulled down by
  const s = $('sheet'); let y = 0, d = 0;
  g.addEventListener('touchstart', e => { y = e.touches[0].clientY; d = 0; s.classList.add('pull'); }, { passive: true });
  g.addEventListener('touchmove', e => { e.preventDefault(); d = Math.max(0, e.touches[0].clientY - y); s.style.setProperty('--dy', d + 'px'); }, { passive: false });
  const up = () => { s.classList.remove('pull'); if (d > 70) closeSheet(); else s.style.setProperty('--dy', '0px'); };
  g.addEventListener('touchend', up); g.addEventListener('touchcancel', up);
}
pulls($('grab'));
let toastT = 0;
/* `go` is a way out of it: what its button says, and what that does. */
function toast(m, bad, ms = bad ? 3600 : 2200, go) {
  const e = $('toast'), c = bad ? ' bad' : ''; e.textContent = m; e.className = (go ? 'on go' : 'on') + c; clearTimeout(toastT); toastT = setTimeout(() => { e.className = c; }, ms);
  if (go) { const b = document.createElement('button'); b.textContent = go[0]; b.onclick = () => { buzz(); e.className = c; go[1](); }; e.append(b); }
}

/* ---- settings ---- */
function slider(e, get, set, done = save) {
  const at = c => { const r = e.getBoundingClientRect(), p = clamp((c.clientX - r.left - 15) / (r.width - 30), 0, 1); set(p); e.style.setProperty('--p', get()); };
  e.innerHTML = '<i></i>' + cookie('ckb', 30); e.style.setProperty('--p', get());
  slide(e, at, at, () => { done(); buzz(); });
}
const rowSw = (k, w, small) => `<div class="row"><span>${esc(t(w))}${small ? `<small>${esc(t(small))}</small>` : ''}</span><button class="sw${S[k] ? ' on' : ''}" role="switch" aria-checked="${!!S[k]}" data-s="${k}" data-a="${w}"></button></div>`;
const rowSeg = (k, w, list, now = S[k]) => `<div class="row"><span>${esc(t(w))}</span><div class="seg" data-g="${k}">${list.map(([v, n]) => `<button data-n="${v}"${String(now) === String(v) ? ' class="on"' : ''}>${esc(n)}</button>`).join('')}</div></div>`;
/* a row that leads to a list of its own, with what is chosen there */
const rowTo = (w, id, now) => `<div class="row"><span>${esc(t(w))}</span><button class="btn to" id="${id}"><span>${esc(now)}</span>${icon('right', 18)}</button></div>`;
function bindRows(b) {
  $$('.sw', b).forEach(e => e.addEventListener('click', () => { const k = e.dataset.s; S[k] = !S[k]; save(); e.classList.toggle('on', S[k]); e.setAttribute('aria-checked', S[k]); buzz(); if (on.setting) on.setting(k); }));
  $$('.seg', b).forEach(e => $$('button', e).forEach(x => x.addEventListener('click', () => {
    const k = e.dataset.g, v = x.dataset.n; S[k] = v === 'true' ? true : v === 'false' ? false : /^\d+$/.test(v) ? +v : v; save(); buzz();
    $$('button', e).forEach(y => y.classList.toggle('on', y === x)); if (on.setting) on.setting(k);
  })));
}
/* Every line of the settings by itself, so that a layout may put them elsewhere. */
const SETS = {
  lang: () => rowTo('lang', 'tongue', LANGS[LANG].name), skin: () => rowTo('skin', 'worn', themeName(NEXT)),
  speed: () => `<div class="row"><span>${esc(t('speed'))}</span><div class="sl" id="s1"></div></div>`, scroll: () => `<div class="row"><span>${esc(t('scroll'))}</span><div class="sl" id="s2"></div></div>`,
  natural: () => rowSw('natural', 'natural', 'naturalB'), glide: () => rowSw('glide', 'glide', 'glideB'), buzz: () => rowSw('buzz', 'buzz'),
  name: () => info.me ? rowTo('nameL', 'called', info.me.name) : '', devs: () => info.me ? rowTo('devL', 'devs', '') : '', add: () => iconRow() ? rowTo('addT', 'addicon', '') : '',
  about: () => `<p class="foot">${esc(t('about', info.pc || 'PC', info.ver || '%VER%'))}<br>${(info.mons || []).map(m => esc((m.name ? m.name + ', ' : '') + m.w + '×' + m.h)).join('<br>')}<br>${esc(whereText())}</p>`,
};
const setRows = (...l) => l.map(k => SETS[k]()).join('');
function bindSets(b) {
  bindRows(b); for (const [id, f] of Object.entries({ tongue: tongues, worn: looks, called: () => nameSheet(), devs: () => ask({ t: 'devs' }), addicon: iconSheet })) if ($(id)) $(id).onclick = () => { buzz(); f(); };
  if ($('s1')) slider($('s1'), () => (S.speed - .6) / 3, p => { S.speed = Math.round((.6 + p * 3) * 20) / 20; });
  if ($('s2')) slider($('s2'), () => (S.scroll - 1) / 9, p => { S.scroll = Math.round((1 + p * 9) * 2) / 2; });
}
function settings() {
  if (LAY) return LAY.settings();
  sheet(() => `<h2>${esc(t('settings'))}</h2>` + setRows('lang', 'skin') + (on.extraRows ? on.extraRows() : '') + setRows('speed', 'scroll', 'natural', 'glide', 'buzz', 'name', 'devs', 'add', 'about'), bindSets, null, 'settings');
}
/* ---- what this device is called on the PC. Asked once, right after pairing, with a name that is free: one tap is enough ---- */
function nameSheet(first) {
  const keep = () => { const v = $('f1').value.trim(); if (v && v !== info.me.name) { wished = v; ask({ t: 'name', v }); } buzz(); if (first) closeSheet(); else chosen(settings); };
  sheet(() => `<h2>${esc(t(first ? 'nameT' : 'nameL'))}</h2><p>${esc(t('nameB'))}</p><label class="fld"><input id="f1" maxlength="30" autocomplete="off" autocorrect="off" spellcheck="false" enterkeyhint="done" data-a="nameL"></label><button class="btn main wide" id="ok">${esc(t('done'))}</button>`, () => {
    const f = $('f1'); f.value = info.me.name; f.onfocus = () => setTimeout(() => f.setSelectionRange(0, 99), 0); f.onkeydown = e => { if (e.key === 'Enter' && !e.isComposing) keep(); }; $('ok').onclick = keep;
  }, first && addHint, 'name');
}
let wished = '';
/* The icon comes first: whoever leaves for the home screen right away has all that is needed. */
on.joined = me => { if (!me) return; if (!way.home && !host.home && host.kind && !store.get('add', 0)) { store.set('add', 1); addSheet(host.menu, () => nameSheet(true)); } else nameSheet(true); };
on.me = v => {
  info.me = { ...info.me, name: v.name }; if ($('called')) $('called').firstChild.textContent = v.name;
  if (wished && wished !== v.name) toast(t('nameDup', v.name)); wished = '';
};
$('bpw').addEventListener('click', () => { buzz(); powerSheet(); }); $('pwc').addEventListener('click', () => { buzz(); powerSheet(); });
$('bset').addEventListener('click', () => { buzz(); settings(); });

/* ---- the small menu under "Connected": to another PC that this phone knows, or to none for now. A tap anywhere else only closes it ---- */
const places = () => (way.pcs ? way.pcs() : []).filter(p => !p.me && !p.gone), sayPc = p => t('goPc', p.name || 'PC');
function connMenu(is) {
  const e = $('conn'); if (is !== e.hidden) return; e.hidden = !is; $('st').setAttribute('aria-expanded', is); if (!is) { if (e.contains(document.activeElement)) $('st').focus({ preventScroll: true }); e.textContent = ''; return; }
  const l = places(), line = (i, s, n = '') => `<button role="menuitem" data-n="${n}">${icon(i, 20)}<span>${esc(s)}</span></button>`; e.innerHTML = l.map((p, i) => line('pc', sayPc(p), i)).join('') + line('x', t('cutOff'));
  // It hangs from the word it belongs to, wherever that stands, and stays on the screen.
  const a = app.getBoundingClientRect(), r = $('st').getBoundingClientRect(), y = r.bottom - a.top; e.style.top = y + 'px'; e.style.maxHeight = a.height - y - 10 + 'px'; e.style.left = Math.max(8, Math.min(r.left - a.left - 2, a.width - (parseFloat(getComputedStyle($('bar')).paddingRight) || 0) - e.offsetWidth - 4)) + 'px';
  $$('button', e).forEach(b => { b.onclick = () => { const p = l[b.dataset.n]; buzz(); connMenu(false); if (p) way.to(p.id); else hangUp(); }; });
}
$('st').addEventListener('click', () => { buzz(); connMenu($('conn').hidden); }); $('conn').addEventListener('click', e => { if (e.target === $('conn')) connMenu(false); });
$('conn').addEventListener('keydown', e => { const l = $$('button', $('conn')), n = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (e.key === 'Escape') connMenu(false); else if (n) { e.preventDefault(); l[(l.indexOf(document.activeElement) + n + l.length) % l.length].focus(); } });
after('state', () => { if (!live) connMenu(false); }); addEventListener('resize', () => connMenu(false));

/* ---- the paired devices, also from here: one of them may be lost ---- */
after('no', closeSheet);      // nothing may lie on top of what is said then
on.devs = v => {
  if (LAY && LAY.devs(v)) return;
  const twice = (e, go) => { let k = 0; const was = e.textContent; e.onclick = () => { buzz(); if (e.classList.contains('sure')) return go(); e.classList.add('sure'); e.textContent = t('devSure'); clearTimeout(k); k = setTimeout(() => { e.classList.remove('sure'); e.textContent = was; }, 3500); }; };
  sheet(() => `<h2>${esc(t('devL'))}</h2><p>${esc(t('devB'))}</p><div class="fars">${v.l.map((d, i) => `<div class="win"><span class="fd">${icon(d.tablet ? 'tablet' : 'phone', 22)}</span><span><b>${esc(d.name)}</b><small>${esc(d.id === v.me ? t('devMe') : d.on ? t('on') : when('at', new Date(d.seen)))}</small></span><button class="btn" data-n="${i}">${esc(t('devRm'))}</button></div>`).join('')}</div>`, b => {
    $$('[data-n]', b).forEach(e => twice(e, () => ask({ t: 'remove', id: v.l[e.dataset.n].id })));
  }, null, 'devs');
};

/* ---- from the address at home to the page that works everywhere ----
   A page in a browser goes there by itself, once and without a word, and takes along what is set here. An icon made from the address at home cannot go anywhere: it says so where one asks
   for a new one. */
let going = '';
const goes = () => info.wide && info.me && way.home && !host.home && way.wider && !store.get('moved', 0), occupied = () => typing() || app.classList.contains('sheet');
on.wide = v => { info.wide = v.v; if (!goes() || going) return; if (occupied()) { setTimeout(() => { if (live) on.wide({ v: info.wide }); }, 3000); return; } going = 'go'; setTimeout(() => { going = ''; }, 9000); ask({ t: 'wider' }); };
on.invite = v => {
  const how = going; going = ''; if (!way.wider || !how) return;
  const to = way.wider(v, { ...S, add: store.get('add', 0) });
  if (how === 'go') { host.page.leave(to).then(() => store.set('moved', 1)).catch(() => {}); return; }
  sheet(() => `<h2>${esc(t('inviteT'))}</h2><p>${esc(t('inviteB'))}</p>${host.ios ? `<p class="note calm">${esc(t('inviteS'))}</p>` : ''}<a class="btn main wide" id="ok" href="${esc(to)}">${esc(t('inviteGo'))}</a>`, () => {}, null, 'invite');
};
if (S.add !== undefined) { if (S.add) store.set('add', S.add); delete S.add; save(); }

/* ---- language: like the theme there is one for everybody, chosen here, on another phone or in the window, and the PC keeps it. Until
   somebody chooses, every device speaks its own ---- */
function tongues() {
  sheet(() => `<h2>${esc(t('lang'))}</h2><div class="tongues">${Object.entries(LANGS).map(([k, l]) => `<button class="pick" lang="${k}" data-n="${k}">${esc(l.name)}${k === LANG ? icon('check', 22) : ''}</button>`).join('')}</div>`, b => $$('.pick', b).forEach(e => { e.onclick = () => { buzz(); ask({ t: 'lang', v: e.dataset.n }); on.lang({ v: e.dataset.n }); chosen(settings); }; }), null, 'tongues');
}
on.lang = v => { store.set('pclang', v.v); language(); };
function language() {
  LANG = [S.lang, store.get('pclang', ''), ...host.languages].find(l => LANGS[l]) || 'en';
  document.documentElement.lang = LANG; paint(); showCorr(); drawVol();
  const c = ['on', 'off', 'pair', 'slow', 'wait'].find(x => app.classList.contains(x)) || 'wait', m = $('ms').textContent;
  connMenu(false); state(c, why, off.more, off.why === 'late' ? 'late' : ''); $('ms').textContent = m; if (c === 'off' && why === 'blocked') stillBlocked();
  if (P) on.now({ ...P, on: true, pos: playPos() });
  if (on.language) on.language();
  if (app.classList.contains('sheet')) sheetAnew();
}

const whereText = () => { const w = way.where(); return t('addr', w.at) + (w.lasts === undefined ? '' : ` (${t(w.lasts ? 'lasting' : 'changing')})`); };

/* ---- add to home screen ---- */
on.settled = how => {
  const seen = store.get('add', 0);
  if (host.home) { if (how === 'icon' && seen < 3) { store.set('add', 3); sheet(() => `<h2>${esc(t('reT'))}</h2><p>${esc(t('reB'))}</p><button class="btn main wide" id="ok">${esc(t('done'))}</button>`, () => { $('ok').onclick = closeSheet; }, null, 'anew'); } return; }
  addHint();
};
function addHint() {
  if (host.home || !host.kind || store.get('add', 0) || !settled) return;
  setTimeout(() => { if (live && !goes() && !store.get('add', 0) && !app.classList.contains('sheet') && !typing()) { store.set('add', 1); addSheet(host.menu); } }, 1600);
}
/* How to get there: `menu` says where the way begins in this browser, see host.js. */
function addSheet(menu, then) {
  const [mark, first, second] = { '': ['share', 'add1', 'add2'], c: ['share', 'add1_c', 'add2'], a: ['dots', 'add1_a', 'add2_a'], s: ['lines', 'add1_a', 'add2_s'] }[menu];
  sheet(() => `<h2>${esc(t('addT'))}</h2><p>${esc(t('addB'))}</p><ol class="steps"><li><span data-i="${mark} 24"></span>${LAY ? LAY.step(t(first)) : esc(t(first))}</li><li><span data-i="addbox 24"></span>${esc(t(second))}</li></ol>${settled === 'ip' ? `<p class="note">${esc(t('addIp'))}</p>` : ''}<button class="btn main wide" id="ok">${esc(t('done'))}</button>`,
    () => { $('ok').onclick = () => chosen(); carry(); }, then, 'add');
}
/* Whether there is an icon to be made from here, and how: with the instructions, or, from an icon that only works at home, by the page that works everywhere. */
const iconRow = () => host.kind && (!host.home || (way.home && host.ios && info.wide));
function iconSheet() { if (!host.home) return addSheet(host.menu); going = 'icon'; ask({ t: 'wider' }); }
/* An iPhone keeps what an icon knows apart from Safari, and all it takes along is the address. So in Safari the address always carries an invitation for one, good for one time and one day,
   whether the instructions are open or not. The PC gives the same one for half a day and then a new one; it is asked again now and then, and at once when an icon has used it. */
function carry() { if (!way.home && !host.home && host.ios && live) ask({ t: 'icon' }); }
let ticket = '', noted = 0;
const inscribe = () => { if (ticket) host.page.hold(ticket + '&s=' + encodeURIComponent(JSON.stringify(S))); };
on.icon = v => { if (v.i) { ticket = v.i.replace(/^i=/, 'm='); inscribe(); } };
on.saved = () => { clearTimeout(noted); noted = setTimeout(inscribe, 400); };      // what is set here goes along with it
on.iconed = carry; setInterval(carry, 36e5);
on.live = v => { dress(v.skin, true); if (covOf !== covOn) covOf = '';      // a cover that was on its way when the connection broke is asked for again
  if (S.lang) { if (!v.lang) ask({ t: 'lang', v: v.lang = S.lang }); delete S.lang; save(); }      // until 3.0 every phone had a language of its own. It counts if nobody has chosen one on the PC
  if (v.lang !== store.get('pclang', '')) on.lang({ v: v.lang }); if (on.info) on.info(v); if (on.favs) on.favs(); on.files({ l: v.files || [] }); if (settled) addHint(); else settle(); on.wide({ v: v.wide }); carry(); };

/* ---- the keyboard covers part of the page: fit into what is left ----
   The page itself stays as tall as it was: the line about the viewport in its head asks for that, as some browsers would make it lower instead. */
const vv = window.visualViewport;
function fit() {
  if (!vv) return;
  const open = vv.height < innerHeight * .8, h = open ? host.free(vv.height) : vv.height, was = app.classList.contains('kb');
  app.style.bottom = open ? 'auto' : ''; app.style.height = open ? h + 'px' : ''; app.style.transform = open ? `translateY(${vv.offsetTop}px)` : '';
  app.classList.toggle('kb', open); app.classList.toggle('slit', open && h < 135 && lying()); app.classList.toggle('low', open && h < 250);
  // Android puts its keyboard away and leaves the caret where it was. The page takes it as the end of typing, as an iPhone does.
  if (was && !open && host.droid) setTimeout(() => { if (typing() && !app.classList.contains('kb')) closeType(); }, 300);
  if (on.fit) on.fit();
}
if (vv) { vv.addEventListener('resize', fit); vv.addEventListener('scroll', fit); if (host.droid) document.addEventListener('focusin', fit); }      // there it also depends on the field
addEventListener('resize', () => { reshape(); fitCover(); drawTime(true); few(); if (host.droid) fit(); else if (on.fit) on.fit(); });      // there the page itself may become shorter, a moment after its visible part
document.addEventListener('touchstart', () => {}, { passive: true });   // without one, iOS shows no pressed buttons
['gesturestart', 'dblclick', 'contextmenu'].forEach(n => document.addEventListener(n, e => { if (!/INPUT|TEXTAREA/.test(e.target.tagName) && !e.target.closest('.pics')) e.preventDefault(); }));

/* ---- Android: the Back button closes what lies on top, and leaves only when it is pressed twice ---- */
function backOut() {
  if (app.classList.contains('sheet')) chosen(); else if (typing()) closeType(); else if (S.view === 'scr' && live) go('pad'); else return false;
  return true;
}
host.back(backOut, () => toast(t('leave'))); host.full(backOut);

/* ---- start ---- */
$('stars').innerHTML = '<svg>' + [[11, 3, 1.3], [26, 23, 1], [90, 4, 1.2], [74, 27, 1.5], [55, 2.5, 1], [33, 22, .9], [92, 35, 1.1], [7, 34, 1.2], [66, 33, .9], [12, 50, 1.1], [91, 49, 1], [50, 29, .8], [6, 61, .9], [95, 62, .8]].map(([x, y, r]) => `<circle cx="${x}%" cy="${y}%" r="${r}" fill="#efd7a8" opacity="${.25 + r * .16}"/>`).join('') + '</svg>';
draw(); bindKeys($('deck')); bindKeys($('strip')); language(); reshape(); go(S.view); dress(THEMES.map(k => k.id).find(k => page.classList.contains(k))); page.dataset.live = 1; seek(); connect();
