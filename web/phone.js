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
  let x0 = 0, v0 = 0, side = 0, id = null, a = 0, b = 0, sent = 0, late = 0;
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
  const up = () => { stop(); e.classList.remove('drag'); if (volHold) setTimeout(() => { volHold = false; }, 400); else if (side === 0) { V.m = !V.m; drawVol(); act('Vm'); } else if (Math.abs(side) === 1) step(side); id = null; };
  e.addEventListener('touchstart', v => { v.preventDefault(); if (id !== null) return; id = v.changedTouches[0].identifier; down(v.changedTouches[0]); }, { passive: false });
  e.addEventListener('touchmove', v => { v.preventDefault(); for (const c of v.changedTouches) if (c.identifier === id) move(c); }, { passive: false });
  ['touchend', 'touchcancel'].forEach(n => e.addEventListener(n, v => { v.preventDefault(); for (const c of v.changedTouches) if (c.identifier === id) up(); }, { passive: false }));
  e.addEventListener('mousedown', v => { if (v.button) return; down(v); const u = () => { removeEventListener('mousemove', move); removeEventListener('mouseup', u); up(); }; addEventListener('mousemove', move); addEventListener('mouseup', u); });
  e.addEventListener('keydown', v => { const d = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1 }[v.key]; if (d) { v.preventDefault(); step(d); } });
  stops.push(() => { stop(); id = null; volHold = false; e.classList.remove('drag'); });
});
press($('bplay'), () => { buzz(); act('Pplay'); if (on.toggled) on.toggled(); });
$('bplay').innerHTML = icon('play', 32);

/* ---- tabs ---- */
const VIEWS = ['pad', 'play', 'scr', 'more'];
function go(v) {
  const old = S.view; S.view = VIEWS.includes(v) ? v : 'pad'; save();
  VIEWS.forEach(n => app.classList.toggle('v-' + n, n === S.view));
  $$('#tabs button').forEach((b, i) => { const s = b.dataset.v === S.view; b.setAttribute('aria-selected', s); if (s) $('mark').style.setProperty('--i', i); });
  if (typing() && old !== S.view) closeType();
  if (shows('play')) { fitCover(); drawTime(true); few(); }
  if (on.view) on.view(S.view, old);
}
$$('#tabs button').forEach(b => b.addEventListener('click', () => { buzz(); go(b.dataset.v); }));

/* ---- sheet: comes up from below, goes away with a tap outside or a pull down ---- */
let sheetGone = null, sheetFill = null;
function sheet(make, ready, gone) {      // make() gives what stands in it, ready(b) brings it to life
  closeType(); sheetGone = null;
  const b = $('sheetb'); sheetFill = () => { b.innerHTML = make(); draw(b); paint(b); if (ready) ready(b); };
  sheetFill(); b.scrollTop = 0; sheetGone = gone || null; app.classList.add('sheet');
}
/* The open sheet once more, because the language has changed: at the place where it was, and with what has been typed into it. */
function sheetAnew() {
  const b = $('sheetb'), y = b.scrollTop, typed = $$('input,textarea', b).map(e => [e.id, e.value]);
  sheetFill(); for (const [k, v] of typed) if ($(k)) $(k).value = v; b.scrollTop = y;
}
function closeSheet() { if (!app.classList.contains('sheet')) return; if ($('sheetb').contains(document.activeElement)) document.activeElement.blur(); app.classList.remove('sheet'); $('sheet').style.removeProperty('--dy'); const f = sheetGone; sheetGone = null; if (f) f(); }
$('veil').addEventListener('click', closeSheet);
(() => {
  const g = $('grab'), s = $('sheet'); let y = 0, d = 0;
  g.addEventListener('touchstart', e => { y = e.touches[0].clientY; d = 0; s.classList.add('pull'); }, { passive: true });
  g.addEventListener('touchmove', e => { e.preventDefault(); d = Math.max(0, e.touches[0].clientY - y); s.style.setProperty('--dy', d + 'px'); }, { passive: false });
  const up = () => { s.classList.remove('pull'); if (d > 70) closeSheet(); else s.style.setProperty('--dy', '0px'); };
  g.addEventListener('touchend', up); g.addEventListener('touchcancel', up);
})();
let toastT = 0;
/* `go` is a way out of it: what its button says, and what that does. */
function toast(m, bad, ms = bad ? 3600 : 2200, go) {
  const e = $('toast'), c = bad ? ' bad' : ''; e.textContent = m; e.className = (go ? 'on go' : 'on') + c; clearTimeout(toastT); toastT = setTimeout(() => { e.className = c; }, ms);
  if (go) { const b = document.createElement('button'); b.textContent = go[0]; b.onclick = () => { buzz(); e.className = c; go[1](); }; e.append(b); }
}

/* ---- settings ---- */
function slider(e, get, set, done = save) {
  let id = null;
  const at = x => { const r = e.getBoundingClientRect(), p = clamp((x - r.left - 15) / (r.width - 30), 0, 1); set(p); e.style.setProperty('--p', get()); };
  e.innerHTML = '<i></i>' + cookie('ckb', 30); e.style.setProperty('--p', get());
  e.addEventListener('touchstart', v => { v.preventDefault(); id = v.changedTouches[0].identifier; at(v.changedTouches[0].clientX); }, { passive: false });
  e.addEventListener('touchmove', v => { v.preventDefault(); for (const c of v.changedTouches) if (c.identifier === id) at(c.clientX); }, { passive: false });
  for (const k of ['touchend', 'touchcancel']) e.addEventListener(k, () => { done(); buzz(); });
  e.addEventListener('mousedown', v => { at(v.clientX); const m = w => at(w.clientX), u = () => { removeEventListener('mousemove', m); removeEventListener('mouseup', u); done(); }; addEventListener('mousemove', m); addEventListener('mouseup', u); });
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
function settings() {
  sheet(() => `<h2>${esc(t('settings'))}</h2>${rowTo('lang', 'tongue', LANGS[LANG].name)}${rowTo('skin', 'worn', themeName(NEXT))}` + (on.extraRows ? on.extraRows() : '') +
    `<div class="row"><span>${esc(t('speed'))}</span><div class="sl" id="s1"></div></div><div class="row"><span>${esc(t('scroll'))}</span><div class="sl" id="s2"></div></div>` +
    rowSw('natural', 'natural', 'naturalB') + rowSw('glide', 'glide', 'glideB') + rowSw('buzz', 'buzz') + (info.me ? rowTo('nameL', 'called', info.me.name) : '') + (info.me && info.me.far ? rowTo('farL', 'fars', t(info.road === 'far' ? 'roadFar' : 'on')) : '') +
    `<p class="foot">${esc(t('about', info.pc || 'PC', info.ver || '%VER%'))}<br>${(info.mons || []).map(m => esc((m.name ? m.name + ', ' : '') + m.w + '×' + m.h)).join('<br>')}<br>${esc(whereText())}</p>`,
  b => {
    bindRows(b); $('tongue').onclick = () => { buzz(); tongues(); }; $('worn').onclick = () => { buzz(); looks(); }; if ($('called')) $('called').onclick = () => { buzz(); nameSheet(); }; if ($('fars')) $('fars').onclick = () => { buzz(); ask({ t: 'fars' }); };
    slider($('s1'), () => (S.speed - .6) / 3, p => { S.speed = Math.round((.6 + p * 3) * 20) / 20; });
    slider($('s2'), () => (S.scroll - 1) / 9, p => { S.scroll = Math.round((1 + p * 9) * 2) / 2; });
  });
}
/* ---- what this device is called on the PC. Asked once, right after pairing, with a name that is free: one tap is enough ---- */
function nameSheet(first) {
  const keep = () => { const v = $('f1').value.trim(); if (v && v !== info.me.name) { wished = v; ask({ t: 'name', v }); } buzz(); if (first) closeSheet(); else settings(); };
  sheet(() => `<h2>${esc(t(first ? 'nameT' : 'nameL'))}</h2><p>${esc(t('nameB'))}</p><label class="fld"><input id="f1" maxlength="30" autocomplete="off" autocorrect="off" spellcheck="false" enterkeyhint="done" data-a="nameL"></label><button class="btn main wide" id="ok">${esc(t('done'))}</button>`, () => {
    const f = $('f1'); f.value = info.me.name; f.onfocus = () => setTimeout(() => f.setSelectionRange(0, 99), 0); f.onkeydown = e => { if (e.key === 'Enter' && !e.isComposing) keep(); }; $('ok').onclick = keep;
  }, first && addHint);
}
let wished = '';
on.joined = me => { if (me) nameSheet(true); };
on.me = v => {
  info.me = { ...info.me, name: v.name }; if ($('called')) $('called').firstChild.textContent = v.name;
  if (wished && wished !== v.name) toast(t('nameDup', v.name)); wished = '';
};
$('bpw').addEventListener('click', () => { buzz(); powerSheet(); }); $('pwc').addEventListener('click', () => { buzz(); powerSheet(); });
$('bset').addEventListener('click', () => { buzz(); settings(); });
$('st').addEventListener('click', settings);

/* ---- remote access, for phones that have it: who else does, and taking it away when one of them is gone ---- */
{ const no = on.no; on.no = v => { closeSheet(); no(v); }; }      // nothing may lie on top of what is said then
on.fars = v => {
  const twice = (e, go) => { let k = 0; const was = e.textContent; e.onclick = () => { buzz(); if (e.classList.contains('sure')) return go(); e.classList.add('sure'); e.textContent = t('farSure'); clearTimeout(k); k = setTimeout(() => { e.classList.remove('sure'); e.textContent = was; }, 3500); }; };
  sheet(() => `<h2>${esc(t('farL'))}</h2><p>${esc(t('farsB'))}</p><div class="fars">${v.l.map((d, i) => `<div class="win"><span class="fd">${icon(d.tablet ? 'tablet' : 'phone', 22)}</span><span><b>${esc(d.name)}</b><small>${esc(d.me ? t('farMe') : d.on ? t('on') : when('at', new Date(d.seen)))}</small></span><button class="btn" data-n="${i}">${esc(t('farRm'))}</button></div>`).join('')}</div>
    <button class="btn wide" id="farx">${esc(t('farEnd'))}</button><p class="foot">${esc(t('farEndB'))}</p>`, b => {
    $$('[data-n]', b).forEach(e => twice(e, () => ask({ t: 'fargone', id: v.l[e.dataset.n].id }))); twice($('farx'), () => ask({ t: 'faroff' }));
  });
};
/* The PC has given this phone the permission. The page on the internet takes over what is set here, speed and all. */
on.invite = v => {
  if (!way.uncover) return;
  sheet(() => `<h2>${esc(t('inviteT'))}</h2><p>${esc(t('inviteB'))}</p>${host.home && host.ios ? `<p class="note calm">${esc(t('inviteS'))}</p>` : ''}<a class="btn main wide" id="ok" href="${esc(v.u + '#i=' + way.uncover(v.i, 'invite:' + v.n) + '&s=' + encodeURIComponent(JSON.stringify(S)))}">${esc(t('inviteGo'))}</a>`, () => {});
};

/* ---- language: like the theme there is one for everybody, chosen here, on another phone or in the window, and the PC keeps it. Until
   somebody chooses, every device speaks its own ---- */
function tongues() {
  sheet(() => `<h2>${esc(t('lang'))}</h2><div class="tongues">${Object.entries(LANGS).map(([k, l]) => `<button class="pick" lang="${k}" data-n="${k}">${esc(l.name)}${k === LANG ? icon('check', 22) : ''}</button>`).join('')}</div>`, b => $$('.pick', b).forEach(e => { e.onclick = () => { buzz(); ask({ t: 'lang', v: e.dataset.n }); on.lang({ v: e.dataset.n }); settings(); }; }));
}
on.lang = v => { store.set('pclang', v.v); language(); };
function language() {
  LANG = [S.lang, store.get('pclang', ''), ...(navigator.languages || [navigator.language]).map(l => l.slice(0, 2).toLowerCase())].find(l => LANGS[l]) || 'en';
  document.documentElement.lang = LANG; paint(); showCorr(); drawVol();
  const c = ['on', 'off', 'pair', 'slow', 'wait'].find(x => app.classList.contains(x)) || 'wait', m = $('ms').textContent;
  state(c, why); $('ms').textContent = m; if (c === 'off' && why === 'blocked') showBlocked();
  if (P) on.now({ ...P, on: true, pos: playPos() });
  if (on.language) on.language();
  if (app.classList.contains('sheet')) sheetAnew();
}

/* The address this page has, or the lasting one of the PC where an icon still leads to an older name of it. */
const whereText = () => { if (!way.home) return t('addr', way.where()); const ip = /^\d+(\.\d+){3}(:|$)/.test(way.where()), lasting = (info.addr || []).map(a => a.replace('http://', '')).find(a => /\.local(:|$)/.test(a)); return t('addr', ip ? way.where() : lasting || way.where()) + ' (' + t(ip ? 'changing' : 'lasting') + ')'; };

/* ---- add to home screen ---- */
on.settled = how => {
  const seen = store.get('add', 0);
  if (host.home) { if (how === 'icon' && seen < 3) { store.set('add', 3); sheet(() => `<h2>${esc(t('reT'))}</h2><p>${esc(t('reB'))}</p><button class="btn main wide" id="ok">${esc(t('done'))}</button>`, () => { $('ok').onclick = closeSheet; }); } return; }
  addHint();
};
function addHint() {
  if (host.home || !host.kind || store.get('add', 0) || !settled) return;
  setTimeout(() => { if (live && !app.classList.contains('sheet') && !typing()) { store.set('add', 1); addSheet(host.menu); } }, 1600);
}
/* How to get there: `menu` says where the way begins in this browser, see host.js. */
function addSheet(menu) {
  const [mark, first, second] = { '': ['share', 'add1', 'add2'], c: ['share', 'add1_c', 'add2'], a: ['dots', 'add1_a', 'add2_a'], s: ['lines', 'add1_a', 'add2_s'] }[menu];
  sheet(() => `<h2>${esc(t('addT'))}</h2><p>${esc(t('addB'))}</p><ol class="steps"><li><span data-i="${mark} 24"></span>${esc(t(first))}</li><li><span data-i="addbox 24"></span>${esc(t(second))}</li></ol>${settled === 'ip' ? `<p class="note">${esc(t('addIp'))}</p>` : ''}<button class="btn main wide" id="ok">${esc(t('done'))}</button>`, () => { $('ok').onclick = closeSheet; if (way.icon && host.ios) way.icon(true, S); }, () => { if (way.icon) way.icon(false); });
}
on.live = v => { dress(v.skin, true); if (covOf !== covOn) covOf = '';      // a cover that was on its way when the connection broke is asked for again
  if (S.lang) { if (!v.lang) ask({ t: 'lang', v: v.lang = S.lang }); delete S.lang; save(); }      // until 3.0 every phone had a language of its own. It counts if nobody has chosen one on the PC
  if (v.lang !== store.get('pclang', '')) on.lang({ v: v.lang }); if (on.info) on.info(v); if (on.favs) on.favs(); if (settled) addHint(); else settle(); };

/* ---- the keyboard covers part of the page: fit into what is left ---- */
const vv = window.visualViewport;
function fit() {
  if (!vv) return;
  const open = vv.height < innerHeight * .8, was = app.classList.contains('kb');
  app.style.bottom = open ? 'auto' : ''; app.style.height = open ? vv.height + 'px' : ''; app.style.transform = open ? `translateY(${vv.offsetTop}px)` : '';
  app.classList.toggle('kb', open); app.classList.toggle('slit', open && vv.height < 135 && lying()); app.classList.toggle('low', open && vv.height < 250);
  // Android puts its keyboard away and leaves the caret where it was. The page takes it as the end of typing, as an iPhone does.
  if (was && !open && host.droid) setTimeout(() => { if (typing() && !app.classList.contains('kb')) closeType(); }, 300);
  if (on.fit) on.fit();
}
if (vv) { vv.addEventListener('resize', fit); vv.addEventListener('scroll', fit); }
addEventListener('resize', () => { reshape(); fitCover(); drawTime(true); few(); if (on.fit) on.fit(); });
document.addEventListener('touchstart', () => {}, { passive: true });   // without one, iOS shows no pressed buttons
['gesturestart', 'dblclick', 'contextmenu'].forEach(n => document.addEventListener(n, e => { if (!/INPUT|TEXTAREA/.test(e.target.tagName)) e.preventDefault(); }));

/* ---- Android: the Back button closes what lies on top, and leaves only when it is pressed twice ---- */
function backOut() {
  if (app.classList.contains('sheet')) closeSheet(); else if (typing()) closeType(); else if (S.view === 'scr' && live) go('pad'); else return false;
  return true;
}
host.back(backOut, () => toast(t('leave'))); host.full(backOut);

/* ---- start ---- */
$('stars').innerHTML = '<svg>' + [[11, 3, 1.3], [26, 23, 1], [90, 4, 1.2], [74, 27, 1.5], [55, 2.5, 1], [33, 22, .9], [92, 35, 1.1], [7, 34, 1.2], [66, 33, .9], [12, 50, 1.1], [91, 49, 1], [50, 29, .8], [6, 61, .9], [95, 62, .8]].map(([x, y, r]) => `<circle cx="${x}%" cy="${y}%" r="${r}" fill="#efd7a8" opacity="${.25 + r * .16}"/>`).join('') + '</svg>';
draw(); bindKeys($('deck')); bindKeys($('strip')); language(); reshape(); go(S.view); dress(THEMES.map(k => k.id).find(k => page.classList.contains(k))); page.dataset.live = 1; seen(); connect();
