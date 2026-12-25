/* ---- player: what is playing on the PC, with a cookie that rolls along the time ----
   A button that the player of the moment has no use for is not there. */
let P = null, web = true, pAt = 0, scrub = null, showTotal = store.get('total', false), covOf = '', covOn = '';
const clock = ms => { const s = Math.max(0, Math.floor(ms / 1000)), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60; return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(s % 60).padStart(2, '0'); };
const playPos = () => !P ? 0 : clamp(P.pos + (P.play ? (now() - pAt) * P.rate : 0), 0, P.dur || 0);

on.now = v => {
  P = v.on ? v : null; web = !!v.web; pAt = now();
  app.classList.toggle('idle', !P);
  $('bplay').innerHTML = icon(P && P.play ? 'pause' : 'play', 32);
  $('bsub').hidden = !(P ? P.subs || P.langs : web); $('bfull').hidden = !(P ? P.full : web);
  $('bb10').disabled = $('bf10').disabled = !(P ? P.seek || P.skip : web);
  if (!P) { cover(''); ['bmix', 'bloop', 'brate'].forEach(k => { $(k).hidden = true; }); few(); trackSheet(true); $('bprev').disabled = $('bnext').disabled = false; return; }
  $('ttl').textContent = P.title || P.app || t('unknown');
  const same = (P.album || '').toLowerCase() === (P.title || '').toLowerCase();
  $('by').textContent = [P.by, same ? '' : P.album, P.list.length > 1 ? '' : P.app].filter((x, i, a) => x && a.indexOf(x) === i).join(', ');
  $('srcb').hidden = P.list.length < 2; $('srcb').innerHTML = icon('keys', 18) + `<span>${esc(P.app)}</span>`;
  $('pl').classList.toggle('live', !P.dur); $('pl').classList.toggle('fixed', !P.seek); $('pl').classList.toggle('run', P.play);
  $('bprev').disabled = !P.prev; $('bnext').disabled = !P.next;
  $('bmix').hidden = P.mix === null; $('bmix').classList.toggle('on', !!P.mix); $('bmix').setAttribute('aria-pressed', !!P.mix);
  $('bloop').hidden = P.loop === null; $('bloop').classList.toggle('on', P.loop > 0); $('bloop').innerHTML = icon(P.loop === 1 ? 'repeat1' : 'repeat', 20);
  $('brate').hidden = !P.rates; showRate(); few();
  cover(P.art); drawTime(true); trackSheet(true); tip(P.hint);
};
/* One switch in a player can make more possible than it does by itself. That is worth saying, but only once. */
function tip(k) { if (!k || store.get('tip-' + k, false)) return; store.set('tip-' + k, true); toast(t('tip_' + k), false, 9000); }
function showRate() { $('brate').innerHTML = `<span>${esc(t('rate'))}</span>${dec(P.rate)}×`; $('brate').classList.toggle('on', P.rate !== 1); }
/* Few buttons leave room to say what they do, unless the words are too long for them in this language. */
function few() {
  const o = $('opts'), l = $$('.k:not([hidden])', o); o.className = 'only-play n' + l.length;      // without any of them their place stays free, so that nothing else moves
  if (l.some(e => e.offsetWidth && e.firstElementChild && e.firstElementChild.getBoundingClientRect().left < e.getBoundingClientRect().left + 5)) o.classList.add('mute');
}
/* "SAMSUNG (NVIDIA High Definition Audio)": the part in brackets only helps when the name itself says nothing. */
// Windows numbers a device it has met in another socket: "2- Realtek"
const outName = d => { d = d.replace(/(^|\()\d+- /, '$1'); const m = d.match(/^(.*?)\s*\((.*)\)$/); return !m ? d : /^(hoparl|kulakl|speaker|head|digital|dijital|audio|ses|line|realtek|reproduktor|sluch|slúch|lautspr|kopfh|głośn|słuch|haut-parl|casque|écouteur|altavo|auricular)/i.test(m[1]) ? m[1] + ', ' + m[2] : m[1]; };
/* The new cover takes over only once it is loaded, so songs do not flicker past an empty square. */
function cover(v) {
  if (v === covOf) return;
  covOf = v;
  if (!v) { app.classList.remove('art'); return; }
  const i = new Image(); $('cov').classList.add('old');
  i.onload = () => {
    if (covOf !== v) return;
    covOn = v; $('cov').src = i.src; $('cov').classList.remove('old'); app.classList.add('art');
    try { $('glow').getContext('2d').drawImage(i, 0, 0, 16, 16); } catch (e) {}
    fitCover(i);
  };
  i.onerror = () => { if (covOf === v) { app.classList.remove('art'); covOf = ''; } };
  way.src('/art?v=' + encodeURIComponent(v)).then(u => { i.src = u; }, i.onerror);
}
/* Small covers are drawn as large as the space allows, but never blown up beyond recognition. */
function fitCover(i) {
  i = i || $('cov'); const b = $('art').getBoundingClientRect(), w = i.naturalWidth, h = i.naturalHeight;
  if (!w || !b.width) return;
  const k = Math.min(b.width / w, b.height / h, w < 200 ? 2 : 9); $('cov').style.width = Math.round(w * k) + 'px'; $('cov').style.height = Math.round(h * k) + 'px';
}
function drawTime(jump) {
  if (!P || !P.dur) return;
  const p = scrub === null ? playPos() : scrub, e = $('seek'), w = e.clientWidth, x = p / P.dur * w;
  if (jump) $('pl').classList.remove('run');
  e.style.setProperty('--p', p / P.dur); e.style.setProperty('--x', x + 'px'); e.style.setProperty('--r', x / (28 * Math.PI) * 360 + 'deg');
  if (jump && P.play) { void e.offsetWidth; $('pl').classList.add('run'); }
  $('tpos').textContent = clock(p); $('tleft').textContent = showTotal ? clock(P.dur) : '−' + clock(P.dur - p);
  e.setAttribute('aria-valuetext', clock(p)); e.setAttribute('aria-valuenow', Math.round(p / P.dur * 100));
  if (on.time) on.time();
  if (scrub !== null) { $('bub').textContent = clock(p); e.style.setProperty('--bx', clamp(x, 26, w - 26) + 'px'); }
}
setInterval(() => { if (P && P.play && shows('play') && !document.hidden && scrub === null) drawTime(); }, 250);

function seekTo(ms) { if (!P) return; ms = clamp(Math.round(ms), 0, P.dur); P.pos = ms; pAt = now(); act('Pseek,' + ms); drawTime(true); }
(() => {
  const e = $('seek'); let id = null, x0 = 0, y0 = 0;
  const begin = (x, y) => { const r = e.getBoundingClientRect(); x0 = x; y0 = y; scrub = clamp((x - r.left) / r.width, 0, 1) * P.dur; e.classList.add('on'); buzz(); drawTime(); };
  // Sliding the finger away from the bar makes it finer, like in Apple's own player: two hours do not fit in 300 pixels.
  const move = (x, y) => { const d = Math.abs(y - y0), k = d > 140 ? .1 : d > 80 ? .25 : d > 40 ? .5 : 1; scrub = clamp(scrub + (x - x0) / e.clientWidth * k * P.dur, 0, P.dur); x0 = x; drawTime(); };
  const done = ok => { const p = scrub; id = null; scrub = null; e.classList.remove('on'); if (ok && P) seekTo(p); else drawTime(true); };
  e.addEventListener('touchstart', v => { v.preventDefault(); if (id !== null || !P || !P.seek) return; const c = v.changedTouches[0]; id = c.identifier; begin(c.clientX, c.clientY); }, { passive: false });
  e.addEventListener('touchmove', v => { v.preventDefault(); for (const c of v.changedTouches) if (c.identifier === id && P) move(c.clientX, c.clientY); }, { passive: false });
  e.addEventListener('touchend', v => { v.preventDefault(); for (const c of v.changedTouches) if (c.identifier === id) done(true); }, { passive: false });
  e.addEventListener('touchcancel', () => { if (id !== null) done(false); });
  e.addEventListener('mousedown', v => { if (!P || !P.seek) return; begin(v.clientX, v.clientY); const m = w => move(w.clientX, y0), u = () => { removeEventListener('mousemove', m); removeEventListener('mouseup', u); done(true); }; addEventListener('mousemove', m); addEventListener('mouseup', u); });
  e.addEventListener('keydown', v => { const d = { ArrowLeft: -10000, ArrowRight: 10000 }[v.key]; if (d && P) { v.preventDefault(); skip(d); } });
  stops.push(() => { if (id !== null) done(false); });
})();
/* Some players are more exact when they take such a step by themselves. */
function skip(d) {
  if (P && P.seek && !P.skip) return seekTo(playPos() + d);
  if (P && P.dur) { P.pos = clamp(playPos() + d, 0, P.dur); pAt = now(); drawTime(true); }
  act('Pskip,' + d);
}
press($('bprev'), () => { buzz(); act('Pprev'); }); press($('bnext'), () => { buzz(); act('Pnext'); });
repeat($('bb10'), () => skip(-10000), 260); repeat($('bf10'), () => skip(10000), 260);
press($('bmix'), () => { buzz(); if (!P) return; P.mix = !P.mix; $('bmix').classList.toggle('on', P.mix); act('Pmix,' + (P.mix ? 1 : 0)); });
press($('bloop'), () => { buzz(); if (!P) return; P.loop = { 0: 2, 2: 1, 1: 0 }[P.loop]; $('bloop').classList.toggle('on', P.loop > 0); $('bloop').innerHTML = icon(P.loop === 1 ? 'repeat1' : 'repeat', 20); act('Ploop,' + P.loop); });
press($('brate'), () => { buzz(); if (!P) return; const r = [1, 1.25, 1.5, 1.75, 2, .5, .75], n = r[(r.indexOf(P.rate) + 1) % r.length]; P.pos = playPos(); pAt = now(); P.rate = n; showRate(); act('Prate,' + n); });
on.toggled = () => { if (!P) return; P.pos = playPos(); pAt = now(); P.play = !P.play; $('bplay').innerHTML = icon(P.play ? 'pause' : 'play', 32); $('pl').classList.toggle('run', P.play); drawTime(true); };
$('tleft').addEventListener('click', () => { showTotal = !showTotal; store.set('total', showTotal); drawTime(); });
/* A line to choose, with a second one below it if there is more to say. */
const pickRow = (n, name, more, on) => `<button class="pick" data-n="${esc(n)}"><span>${esc(name)}${more ? `<small>${esc(more)}</small>` : ''}</span>${on ? icon('check', 22) : ''}</button>`;
$('srcb').addEventListener('click', () => { buzz(); if (!P) return; const l = P.list; sheet(() => `<h2>${esc(t('sources'))}</h2>` + l.map(([i, n, m]) => pickRow(i, n, m === n ? '' : m, P && i === P.src)).join(''), b => $$('.pick', b).forEach(x => { x.onclick = () => { buzz(); act('Psrc,' + x.dataset.n); closeSheet(); }; })); });

/* ---- subtitles and languages: where there is no more to it than on and off, the button does it at once ---- */
press($('bsub'), () => { buzz(); if (P && (P.langs || (P.subs && (P.subs.step || P.subs.l)))) trackSheet(); else act('Psub,t'); });
press($('bfull'), () => { buzz(); act('Pfull'); });
/* "tur<tab>Forced": a player that knows the language only as a code leaves its name to us. */
function trackName(n, i) {
  const [c, more] = n.includes('\t') ? n.split('\t') : ['', n]; let l = '';
  try { l = c && !/^(und|mis|zxx|mul)$/.test(c) ? new Intl.DisplayNames([LANG], { type: 'language', fallback: 'none' }).of(c) || c : ''; } catch (e) { l = c; }
  l = l && l[0].toLocaleUpperCase(LANG) + l.slice(1);
  return [l, more !== l ? more : ''].filter(Boolean).join(', ') || t('ccNo', i + 1);
}
function trackSheet(again) {
  const open = app.classList.contains('sheet') && $('trk');
  if (again && !open) return;
  if (!P || !(P.subs || P.langs)) return again && closeSheet();
  const part = (v, k, title) => {
    if (!v) return '';
    const l = v.l ? (v.off ? pickRow('-1', t('ccOff'), '', v.i < 0) : '') + v.l.map((n, i) => pickRow(i, trackName(n, i), '', i === v.i)).join('')
      : `<div class="two">${v.off ? `<button class="btn" data-n="t">${esc(t('ccOnOff'))}</button>` : ''}${v.step ? `<button class="btn" data-n="n">${esc(t(k === 'sub' ? 'ccNext' : 'langNext'))}</button>` : ''}</div>`;
    const h = `<h2>${esc(t(title))}</h2>`;
    return `${k === 'lang' && P.subs ? `<div class="hd">${h}</div>` : h}<div data-w="${k}">${l}</div>`;
  };
  const html = () => `<div id="trk"></div>` + part(P.subs, 'sub', 'ccL') + part(P.langs, 'lang', 'langT');
  if (again && $('trk').dataset.is === html()) return;
  const y = $('sheetb').scrollTop;
  sheet(html, b => {
    $('trk').dataset.is = html();
    $$('[data-w] button', b).forEach(x => { x.onclick = () => { buzz(); act(`P${x.closest('[data-w]').dataset.w},${x.dataset.n}`); if (x.classList.contains('pick')) closeSheet(); }; });
  });
  if (again) $('sheetb').scrollTop = y;
}

/* ---- where the sound goes, and how loud every program is ---- */
let outsAt = 0, outAt = 0, outsNow = null, outHeld = false;       // the list goes to every phone; only the one that asked opens it
const askOuts = () => { buzz(); outsAt = now(); act('Pouts'); }, outsOpen = () => app.classList.contains('sheet') && !!$('outbox');
$('outb').addEventListener('click', askOuts);
setInterval(() => { if (outsOpen() && !outHeld && live && !document.hidden) act('Pouts'); }, 1500);
on.outs = v => {
  outsNow = v;
  if (outsOpen()) return drawOuts();
  if (now() - outsAt > 4000) return; outsAt = 0;
  sheet(() => `<h2>${esc(t('outNo'))}</h2><div id="outbox"></div>`, drawOuts);
};
/* The programs come and go while the sheet is open. Only what has changed is drawn anew, and nothing under a finger. */
function drawOuts() {
  const v = outsNow, e = $('outbox'), is = JSON.stringify([v.l, v.cur, v.apps.map(a => a[0])]);
  if (outHeld) return;
  if (e.dataset.is !== is) {
    e.dataset.is = is;
    e.innerHTML = (v.l.map(([i, n]) => pickRow(i, outName(n), '', i === v.cur)).join('') || `<p>${esc(t('outNone'))}</p>`)
      + (v.apps.length ? `<div class="hd"><h2>${esc(t('appVol'))}</h2></div>` + v.apps.map(([i, n], k) => `<div class="row app"><span>${esc(i === '' ? t('appSys') : n)}</span><button class="ib" data-m="${k}"></button><div class="sl" data-p="${k}"></div></div>`).join('') : '');
    $$('.pick', e).forEach(x => { x.onclick = () => { buzz(); outAt = now(); if (x.dataset.n !== v.cur) act('Pout,' + x.dataset.n); closeSheet(); }; });
    $$('.sl', e).forEach(x => {
      const a = () => outsNow.apps[+x.dataset.p]; x.setAttribute('aria-label', a()[1]);
      slider(x, () => a()[2] / 100, p => { const n = Math.round(p * 100); outHeld = true; if (n !== a()[2]) { a()[2] = n; act(`Papp,${n},${a()[0]}`); } }, () => { outHeld = false; });
    });
    $$('[data-m]', e).forEach(x => { x.onclick = () => { const a = outsNow.apps[+x.dataset.m]; buzz(); a[3] = !a[3]; act(`Papp,m,${a[0]}`); drawOuts(); }; });
  }
  v.apps.forEach((a, k) => {
    const m = e.querySelector(`[data-m="${k}"]`), sl = e.querySelector(`[data-p="${k}"]`);
    if (m.dataset.is !== String(a[3])) { m.dataset.is = a[3]; m.innerHTML = icon(a[3] ? 'mute' : 'vol', 21); m.setAttribute('aria-label', t('muteK') + ', ' + a[1]); m.setAttribute('aria-pressed', a[3]); }
    sl.classList.toggle('off', a[3]); sl.style.setProperty('--p', a[2] / 100);
  });
}
on.outbad = () => { if (now() - outAt < 4000) toast(t('outBad'), true); };
on.volume = () => { $('outb').innerHTML = icon('out', 19) + `<span>${esc(outName(V.d) || t('outNo'))}</span>`; $('outb').setAttribute('aria-label', t('out')); };
on.favs = v => { if (v) info.favs = v.l; $('nonef').innerHTML = (info.favs || []).slice(0, 4).map((f, i) => `<button class="btn" data-n="${i}">${esc(f.name)}</button>`).join(''); $$('#nonef .btn').forEach(b => { b.onclick = () => { buzz(); ask({ t: 'open', i: +b.dataset.n }); }; }); if (on.favs2) on.favs2(); };
on.opened = v => { toast(t(v.ok ? 'openOk' : 'openNo', v.name || t('theLink')), !v.ok); };
app.classList.add('idle');
