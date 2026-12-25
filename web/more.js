/* ---- favourites, sending things to the PC, shortcuts ----
   What starts with @ opens a list on the phone instead of pressing keys on the PC. */
const CUTS = [
  ['gWin', [['desk', 'w,d'], ['swap', '@wins'], ['tasks', 'w,tab'], ['closeW', 'a,f4'], ['maxi', 'w,up'], ['explorer', 'w,e'], ['find', 'w,s'], ['taskmgr', 'cs,esc'], ['project', 'w,p']]],
  ['gEdit', [['copy', 'c,c'], ['paste', 'c,v'], ['cutE', 'c,x'], ['undo', 'c,z'], ['all', 'c,a'], ['findP', 'c,f']]],
  ['gWeb', [['wBack', 'a,left'], ['wFwd', 'a,right'], ['reload', ',f5'], ['tabNew', 'c,t'], ['tabEnd', 'c,w'], ['bar', 'c,l'], ['zIn', 'c,plus'], ['zOut', 'c,minus'], ['fullW', ',f11']]],
  ['gMedia', [['prev', ',prev'], ['playpause', ',play'], ['next', ',next'], ['volDn', ',voldn'], ['muteK', ',mute'], ['volUp', ',volup'], ['outNo', '@outs']]],
];
const KEYS = [['Home', 'home'], ['End', 'end'], ['PgUp', 'pgup'], ['PgDn', 'pgdn'], ['Del', 'del'], ['Ins', 'ins'], ['PrtSc', 'prtsc'], ['', 'space']];
let editing = false;
/* Well known places get a drawing of what they are for, the rest their first letter. An emoji of one's own beats both. */
const KINDS = [['note', /spotify|music\.|soundcloud|deezer|tidal\.|radio/], ['tv', /youtu\.?be|twitch|kick\.com|exxen|blutv|gain\.tv|tabii|trtizle|puhutv/], ['film', /netflix|primevideo|disneyplus|hbomax|\bmax\.com|mubi|skyshowtime|plex\.|jellyfin|stremio|imdb|tv\.apple|hulu/], ['game', /^steam:|steampowered|epicgames|gog\.com|xbox|playstation|battle\.net|riotgames/]];
const badge = f => { const k = !f.icon && KINDS.find(x => x[1].test(f.url.toLowerCase())); return k ? icon(k[0], 35) : `<b>${esc(f.icon || [...f.name][0].toLocaleUpperCase(LANG))}</b>`; };
function favHtml() {
  const l = info.favs || [];
  return `<div class="hd"><h2>${esc(t('favs'))}</h2><span>${l.length && l.length < 12 ? `<button class="fa">${esc(t('add'))}</button>` : ''}${l.length ? `<button class="fe">${esc(t(editing ? 'editDone' : 'edit'))}</button>` : ''}</span></div><div class="favs">${l.map((f, i) => `<button class="fav" data-n="${i}">${badge(f)}<span>${esc(f.name)}</span>${editing ? `<i class="pn">${icon('pen', 16)}</i>` : ''}</button>`).join('')}${l.length ? '' : `<button class="fav add">${icon('plus', 28)}<span>${esc(t('add'))}</span></button>`}</div>`;
}
function moreHtml(short) {
  const cut = (k, l, c = '') => `<div class="hd"><h2>${esc(t(k))}</h2></div><div class="cut${c}">${l.map(([n, x]) => `<button data-x="${x}">${esc(t(n))}</button>`).join('')}</div>`;
  const two = short ? [CUTS[3], CUTS[0], CUTS[2], CUTS[1]] : CUTS;      // sideways the page has two columns of about the same length
  return `<div class="col"><div class="fv">${favHtml()}</div>` + (short ? '' : `<div class="hd"><h2>${esc(t('sendT'))}</h2></div><div class="two"><button class="btn" data-f="p">${icon('photo', 23)}${esc(t('photo'))}</button><button class="btn" data-f="f">${icon('file', 22)}${esc(t('file'))}</button></div>
    ${boxHtml()}<div id="ups"></div><div class="hd"><h2>${esc(t('clip'))}</h2></div>${clipHtml()}`)
    + two.map(([k, l], i) => cut(k, l) + (i === 1 ? '</div><div class="col">' : '')).join('') + `<div class="hd"><h2>${esc(t('gKeys'))}</h2></div><div class="cut six">${[...Array(12)].map((_, i) => `<button data-x=",f${i + 1}">F${i + 1}</button>`).join('')}</div><div class="cut four">${KEYS.map(([n, x]) => `<button data-x=",${x}">${esc(n || t(x))}</button>`).join('')}</div></div>`;
}
/* In a list that scrolls, a button answers when the finger lifts: otherwise every scroll would press something. */
function bindMore(b, short) {
  bindFavs(b, short);
  const lists = { '@outs': askOuts, '@wins': askWins };
  $$('[data-x]', b).forEach(e => { e.onclick = () => { const l = lists[e.dataset.x]; if (l) return l(); buzz(); act('k' + e.dataset.x); }; });
  if (short) return;
  $$('[data-f]', b).forEach(e => { e.onclick = () => { buzz(); pick(e.dataset.f === 'p'); }; });
  bindBox(b); drawUps();
}
function bindFavs(b, short) {
  $$('.fav', b).forEach(e => { e.onclick = () => { buzz(); if (e.classList.contains('add')) editFav(-1); else if (editing) editFav(+e.dataset.n); else { ask({ t: 'open', i: +e.dataset.n }); if (short) closeSheet(); } }; });
  const a = b.querySelector('.fa'); if (a) a.onclick = () => { buzz(); editFav(-1); };
  const f = b.querySelector('.fe'); if (f) f.onclick = () => { buzz(); editing = !editing; b.querySelector('.fv').innerHTML = favHtml(); bindFavs(b, short); };
}
function drawMore() { const e = $('more'), y = e.scrollTop; e.innerHTML = moreHtml(); bindMore(e); e.scrollTop = y; }
on.favs2 = () => { const f = $('more').querySelector('.fv'); if (f) { f.innerHTML = favHtml(); bindFavs($('more')); } else drawMore(); };
on.moreSheet = () => { editing = false; sheet(() => moreHtml(true), b => bindMore(b, true)); };
on.language = () => { drawMore(); drawPower(); showMode(); };

function editFav(i) {
  const l = [...(info.favs || [])], f = i < 0 ? { name: '', url: '', icon: '' } : l[i], put = v => { info.favs = v; ask({ t: 'favs', l: v }); on.favs(); closeSheet(); };
  sheet(() => `<h2>${esc(t(i < 0 ? 'favNew' : 'favEdit'))}</h2><div class="fld2"><label class="fld"><span>${esc(t('fName'))}</span><input id="f1" maxlength="24" autocomplete="off"></label><label class="fld"><span>${esc(t('fIcon'))}</span><input id="f3" maxlength="8" autocomplete="off" autocorrect="off"></label></div><label class="fld"><span>${esc(t('fUrl'))}</span><input id="f2" maxlength="500" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" placeholder="${esc(t('fUrlP'))}"></label>
    <div class="acts">${i < 0 ? '' : `<button class="btn bad" id="fd">${esc(t('del'))}</button><button class="btn sq" id="fl" data-a="earlier"${i ? '' : ' disabled'}>${icon('left', 22)}</button><button class="btn sq" id="fr" data-a="later"${i < l.length - 1 ? '' : ' disabled'}>${icon('right', 22)}</button>`}<button class="btn main" id="fs">${esc(t('saveF'))}</button></div>`, () => {
    $('f1').value = f.name; $('f2').value = f.url; $('f3').value = f.icon || '';
    const get = () => ({ name: $('f1').value.trim(), url: $('f2').value.trim(), icon: $('f3').value.trim() });
    $('fs').onclick = () => { const v = get(); const e = !v.name ? 'f1' : !v.url ? 'f2' : ''; if (e) { $(e).focus(); return; } buzz(); if (i < 0) l.push(v); else l[i] = v; put(l); };
    if (i < 0) return;
    $('fd').onclick = () => { buzz(); l.splice(i, 1); if (!l.length) editing = false; put(l); };
    const mv = d => { buzz(); l[i] = get(); [l[i], l[i + d]] = [l[i + d], l[i]]; info.favs = l; ask({ t: 'favs', l }); on.favs(); editFav(i + d); };
    $('fl').onclick = () => mv(-1); $('fr').onclick = () => mv(1);
  });
}

/* ---- the open windows: to the front, down, to the other monitor, closed. The PC answers with a new list every time ---- */
let winsAt = 0, winsNow = [], winWas = '';
const winsOpen = () => app.classList.contains('sheet') && !!$('winbox');
function askWins() { buzz(); winsAt = now(); ask({ t: 'wins' }); }
setInterval(() => { if (winsOpen() && live && !document.hidden) ask({ t: 'wins' }); }, 2000);
on.wins = v => {
  winsNow = v.l;
  if (winsOpen()) return drawWins();
  if (now() - winsAt > 4000) return; winsAt = 0;
  sheet(() => `<h2>${esc(t('winT'))}</h2><div id="winbox"></div>`, () => { winWas = ''; drawWins(); });
};
const winTitle = w => { const n = w.title.length - w.app.length; return (w.app && n > 3 && w.title.endsWith(w.app) && / [-–—|] $/.test(w.title.slice(0, n)) ? w.title.slice(0, n - 3) : w.title) || w.app; };
function drawWins() {
  const is = JSON.stringify([winsNow, (info.mons || []).length]), e = $('winbox'); if (is === winWas) return; winWas = is;
  const more = (info.mons || []).length > 1, b = (d, i) => `<button class="ib" data-d="${d}" data-a="${{ move: 'winMove', min: 'winMin', close: 'close' }[d]}">${icon(i, 21)}</button>`;
  e.innerHTML = winsNow.map(w => `<div class="win${w.min ? ' min' : ''}${w.front ? ' on' : ''}" data-n="${esc(w.i)}"><button data-d="front"><span><b>${esc(winTitle(w))}</b><small>${esc(w.app)}${w.admin ? ', ' + esc(t('winAdmin')) : w.min ? ', ' + esc(t('winDown')) : ''}</small></span></button>${w.admin ? '' : (more ? b('move', 'other') : '') + (w.min ? '' : b('min', 'minus')) + b('close', 'x')}</div>`).join('') || `<p>${esc(t('winNone'))}</p>`;
  paint(e);
  $$('[data-d]', e).forEach(x => { x.onclick = () => { buzz(); const d = x.dataset.d, i = x.closest('.win').dataset.n; ask({ t: 'win', i, do: d }); if (d === 'front') closeSheet(); }; });
}
on.win = v => { if (!v.ok) toast(t(v.do === 'front' ? 'winNoFront' : 'winNo'), true); };
/* A window of an administrator: Windows drops whatever the phone sends there. */
/* The lock screen and the question for an administrator's permission belong to Windows alone. */
on.shut = v => { if (v.v) toast(t(v.v === 'lock' ? 'lockT' : 'uacT') + '. ' + t(v.v === 'lock' ? 'lockB' : 'uacB'), true, 9000); };
on.barred = () => toast(t('barred'), true, 9000, [t('winOther'), askWins]);

/* ---- photos and files, one after the other ---- */
let ups = [], busy = null;
const pick = photo => host.pick(photo).then(addFiles);
function addFiles(l) { ups = ups.filter(u => u.s !== 'ok').concat(l.map(f => ({ f, n: f.name || 'photo.jpg', s: 'wait', p: 0 }))); drawUps(); nextUp(); }
function nextUp() {
  if (busy) return;
  const u = busy = ups.find(x => x.s === 'wait'); if (!u) return;
  const end = (s, why) => { u.s = s; u.why = why; busy = null; drawUps(); nextUp(); if (!busy && s === 'ok') buzz(); };
  u.s = 'go';
  way.put(u.f, u.n, p => { u.p = p; const r = document.querySelector(`.up[data-n="${ups.indexOf(u)}"]`); if (r) { r.style.setProperty('--p', p); r.querySelector('small').textContent = pct(Math.floor(p * 100)); } })
    .then(n => { u.n = n; end('ok'); }, e => end('bad', e.why === 'full' ? 'upFull' : 'upBad'));
  drawUps();
}
function drawUps() {
  const e = $('ups'); if (!e) return;
  e.innerHTML = ups.slice(-8).map(u => { const i = ups.indexOf(u); return `<button class="up ${u.s === 'ok' ? 'ok' : u.s === 'bad' ? 'bad' : ''}" data-n="${i}" style="--p:${u.p}"><span>${esc(u.n)}</span><small>${esc(u.s === 'ok' ? t('upOk') : u.s === 'bad' ? t(u.why) : u.s === 'go' ? pct(Math.floor(u.p * 100)) : t('upWait'))}</small><i></i></button>`; }).join('');
  $$('.up.bad', e).forEach(b => { b.onclick = () => { const u = ups[+b.dataset.n]; u.s = 'wait'; u.p = 0; drawUps(); nextUp(); }; });
}

/* ---- sleep, restart and shut down ---- */
let W = null, wAt = 0, wAll = 1, wMin = clamp(+store.get('min', 60) || 60, 1, 1439), wShown = false, eaten = 0;
const wLeft = () => W ? Math.max(0, W.left - (now() - wAt)) : 0;
const span = ms => ms > 90000 ? duration(Math.round(ms / 60000)) : t('secs', Math.ceil(ms / 1000));
on.power = v => { const was = W; W = v.p; wAt = now(); if (W && (!was || W.left > was.left + 2000)) wAll = W.left; if (!W) wShown = false; drawPower(); const crumbs = eaten + 480 - now(); if (crumbs > 0) setTimeout(() => { if (pwOpen()) powerSheet(); }, crumbs); else if (pwOpen()) powerSheet(); };      // the crumbs get a moment before the sheet changes
const pwOpen = () => app.classList.contains('sheet') && !!$('pwbox');     // the old content stays in the sheet after it closes
function drawPower() {
  const e = $('pwc'), l = wLeft(), show = !!(W && W.timer); e.hidden = !show;
  if (show) { e.querySelector('span').innerHTML = cookie('ch' + clamp(Math.floor((1 - l / wAll) * 4), 0, 3), 26); e.querySelector('b').textContent = span(l); }
  const b = $('pwleft'); if (b && W) b.textContent = t({ sleep: 'willSleep', restart: 'willAgain' }[W.do] || 'willShut', span(l));
}
const drawEnd = () => { const e = $('pwend'); if (e) e.textContent = when('shutAt', new Date(Date.now() + wMin * 60000)); };      // the time the ring leads to
setInterval(() => {
  if (pwOpen()) drawEnd();
  if (!W) return;
  drawPower();
  if (W.timer && wLeft() < 60000 && !wShown && live && !document.hidden) { wShown = true; if (!pwOpen()) powerSheet(); }
}, 500);
/* The timer's ring: the cookie runs round it, one round is an hour. A finger on the ring takes the cookie there, and
   going on past the top adds the next hour, or takes one away. The two buttons beside it add and take whole hours. */
const DAY = 1439;
function ring(e, set) {
  const R = 74, C = 2 * Math.PI * R, arc = e.querySelector('.arc'), knob = e.querySelector('.ck'), less = $('pwless'), plus = $('pwplus'), dur = $('pwdur');
  let id = null, raw = 0, last = 0, told = 0;
  const show = () => {
    const m = wMin % 60, h = Math.floor(wMin / 60);
    arc.style.strokeDasharray = `${C * m / 60} ${C}`; arc.style.opacity = m ? 1 : 0; e.classList.toggle('lap', h > 0); knob.style.setProperty('--a', m * 6 + 'deg');
    dur.innerHTML = [h && ['hours', h], (m || !h) && ['mins', m]].filter(Boolean).map(([k, n]) => esc(t(k, n)).replace(/^(\d+) (.*)$/, '<span><b>$1</b> $2</span>')).join('');
    e.setAttribute('aria-valuenow', wMin); e.setAttribute('aria-valuetext', duration(wMin)); less.disabled = wMin <= 60; plus.disabled = wMin > DAY - 60;
  };
  const to = m => { m = clamp(m, 1, DAY); if (m === wMin) return; wMin = m; set(); show(); if (now() - told > 45) { told = now(); buzz(); } };
  const turn = v => { const r = e.getBoundingClientRect(), x = v.clientX - r.left - r.width / 2, y = v.clientY - r.top - r.height / 2; return { m: (Math.atan2(x, -y) / Math.PI * 30 + 60) % 60, far: Math.hypot(x, y) / r.width * 176 }; };
  const near = d => ((d + 90) % 60) - 30;      // the short way round
  const down = v => {
    const p = turn(v); if (p.far < 50) return false;
    const d = near(p.m - wMin % 60); last = p.m; raw = wMin;
    if (Math.abs(d) > 3) { raw = Math.floor(wMin / 60) * 60 + p.m; to(Math.round(raw)); }      // beside the cookie: it comes to the finger, within the same hour
    e.classList.add('on'); return true;
  };
  const move = v => { const p = turn(v); raw += near(p.m - last); last = p.m; if (Math.abs(raw - wMin) > .65) to(Math.round(raw)); };      // a little past the half, so that lifting the finger changes nothing
  const up = () => { id = null; e.classList.remove('on'); store.set('min', wMin); };
  e.addEventListener('touchstart', v => { v.preventDefault(); if (id === null && down(v.changedTouches[0])) id = v.changedTouches[0].identifier; }, { passive: false });
  e.addEventListener('touchmove', v => { v.preventDefault(); const f = [...v.changedTouches].find(f => f.identifier === id); if (f) move(f); }, { passive: false });
  for (const k of ['touchend', 'touchcancel']) e.addEventListener(k, v => { if ([...v.changedTouches].some(f => f.identifier === id)) up(); });
  e.addEventListener('mousedown', v => { if (v.button || !down(v)) return; v.preventDefault(); const o = () => { removeEventListener('mousemove', move); removeEventListener('mouseup', o); up(); }; addEventListener('mousemove', move); addEventListener('mouseup', o); });
  e.addEventListener('keydown', v => { const d = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1, PageUp: 10, PageDown: -10 }[v.key]; if (d) { v.preventDefault(); to(wMin + d); store.set('min', wMin); } });
  for (const [b, d] of [[less, -60], [plus, 60]]) b.onclick = () => { to(wMin + d); store.set('min', wMin); };
  show();
}
function powerSheet() {
  const hold = () => `<small>${esc(t('hold'))}</small>`;
  sheet(() => `<div id="pwbox"></div><h2>${esc(t('pwT'))}</h2>${info.road === 'far' ? `<p class="note">${esc(t('pwFar'))}</p>` : ''}${W ? `<div class="soon">${cookie('ch' + clamp(Math.floor((1 - wLeft() / wAll) * 4), 0, 3), 54)}<div><b id="pwleft"></b>${W.timer ? `<small>${esc(when('at', new Date(Date.now() + wLeft())))}</small>` : ''}</div><button class="btn main" id="pwno">${esc(t('keep'))}</button></div>` : ''}
    <div class="eats"><button class="eat" data-do="sleep">${cookie('ch0', 54)}<span><b>${esc(t('sleep'))}</b>${hold()}</span></button><button class="eat" data-do="off">${cookie('ch0', 54)}<span><b>${esc(t('shut'))}</b>${hold()}</span></button>
    <button class="eat" data-do="restart">${cookie('ch0', 54)}<span><b>${esc(t('again'))}</b>${info.boot ? `<small>${esc(t(info.boot === 'hand' ? 'bootHand' : 'bootAsk'))}</small>` : hold()}</span></button>
    <div class="timer"><button class="eat" data-do="timer">${cookie('ch0', 54)}<span><b id="pwend"></b>${hold()}</span></button><div class="dial"><button class="btn" id="pwless">−${esc(t('hours', 1))}</button><div id="pwring" role="slider" tabindex="0" aria-valuemin="1" aria-valuemax="${DAY}" data-a="pick"><svg viewBox="-88 -88 176 176"><circle class="way" r="74"/>${[...Array(12)].map((_, i) => `<circle class="dot" r="1.7" cy="-74" transform="rotate(${i * 30})"/>`).join('')}<circle class="arc" r="74" transform="rotate(-90)"/></svg>${cookie('ckb', 34)}<span id="pwdur"></span></div><button class="btn" id="pwplus">+${esc(t('hours', 1))}</button></div></div></div><p class="foot">${esc(t('unsaved'))}</p>`, b => {
    ring($('pwring'), drawEnd);
    drawEnd(); drawPower();
    if (W) $('pwno').onclick = () => { buzz(); ask({ t: 'power', do: 'cancel' }); toast(t('kept')); };
    $$('.eat', b).forEach(e => {
      let n = 0, k = 0; const use = e.querySelector('use'), face = i => use.setAttribute('href', '#ch' + i);
      const stop = () => { clearInterval(k); k = 0; n = 0; e.classList.remove('go'); face(0); };
      press(e, () => { if (!live) return; buzz(); e.classList.add('go'); n = 0; k = setInterval(() => { n++; if (n < 5) { face(n); buzz(); } if (n === 4) { stop(); face(4); eaten = now(); setTimeout(() => face(0), 500); ask({ t: 'power', do: e.dataset.do, min: wMin }); } }, 280); }, () => { if (k) stop(); });
    });
  });
}
const oldInfo = on.info; on.info = v => { if (oldInfo) oldInfo(v); on.power({ p: v.power }); };
on.boot = v => { info.boot = v.v; if (pwOpen()) powerSheet(); };
const oldBye = on.bye; on.bye = v => { if (v.why === 'failed') toast(t('pwFail'), true); oldBye(v); };
