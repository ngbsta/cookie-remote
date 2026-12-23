/* ---- player: what is playing on the PC, with a cookie that rolls along the time ---- */
let P = null, pAt = 0, scrub = null, showTotal = store.get('total', false), covOf = '';
const clock = ms => { const s = Math.max(0, Math.floor(ms / 1000)), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60; return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(s % 60).padStart(2, '0'); };
const playPos = () => !P ? 0 : clamp(P.pos + (P.play ? (now() - pAt) * P.rate : 0), 0, P.dur || 0);

on.now = v => {
  P = v.on ? v : null; pAt = now();
  app.classList.toggle('idle', !P);
  $('bplay').innerHTML = icon(P && P.play ? 'pause' : 'play', 32);
  if (!P) { cover(''); ['bmix', 'bloop', 'brate'].forEach(k => { $(k).hidden = true; }); few(); $('bprev').disabled = $('bnext').disabled = false; return; }
  $('ttl').textContent = P.title || P.app || t('unknown');
  const same = (P.album || '').toLowerCase() === (P.title || '').toLowerCase();
  $('by').textContent = [P.by, same ? '' : P.album, P.list.length > 1 ? '' : P.app].filter((x, i, a) => x && a.indexOf(x) === i).join(', ');
  $('srcb').hidden = P.list.length < 2; $('srcb').innerHTML = icon('keys', 18) + `<span>${esc(P.app)}</span>`;
  $('pl').classList.toggle('live', !P.dur); $('pl').classList.toggle('fixed', !P.seek); $('pl').classList.toggle('run', P.play);
  $('bb10').disabled = $('bf10').disabled = false; $('bprev').disabled = !P.prev; $('bnext').disabled = !P.next;
  $('bmix').hidden = P.mix === null; $('bmix').classList.toggle('on', !!P.mix); $('bmix').setAttribute('aria-pressed', !!P.mix);
  $('bloop').hidden = P.loop === null; $('bloop').classList.toggle('on', P.loop > 0); $('bloop').innerHTML = icon(P.loop === 1 ? 'repeat1' : 'repeat', 20);
  $('brate').hidden = !P.rates; showRate(); few();
  cover(P.art); drawTime(true);
};
function showRate() { $('brate').innerHTML = `<span>${esc(t('rate'))}</span>${String(P.rate).replace('.', LANG === 'tr' ? ',' : '.')}×`; $('brate').classList.toggle('on', P.rate !== 1); }
/* Few buttons leave room to say what they do. */
function few() { $('opts').className = 'only-play n' + $$('#opts .k:not([hidden])').length; }
/* "SAMSUNG (NVIDIA High Definition Audio)": the part in brackets only helps when the name itself says nothing. */
// Windows numbers a device it has met in another socket: "2- Realtek"
const outName = d => { d = d.replace(/(^|\()\d+- /, '$1'); const m = d.match(/^(.*?)\s*\((.*)\)$/); return !m ? d : /^(hoparl|kulakl|speaker|head|digital|dijital|audio|ses|line|realtek|reproduktor|sluch)/i.test(m[1]) ? m[1] + ', ' + m[2] : m[1]; };
/* The new cover takes over only once it is loaded, so songs do not flicker past an empty square. */
function cover(v) {
  if (v === covOf) return;
  covOf = v;
  if (!v) { app.classList.remove('art'); return; }
  const i = new Image(); $('cov').classList.add('old');
  i.onload = () => {
    if (covOf !== v) return;
    $('cov').src = i.src; $('cov').classList.remove('old'); app.classList.add('art');
    try { $('glow').getContext('2d').drawImage(i, 0, 0, 16, 16); } catch (e) {}
    fitCover(i);
  };
  i.onerror = () => { if (covOf === v) { app.classList.remove('art'); covOf = ''; } };
  i.src = base + '/art?s=' + http + '&v=' + encodeURIComponent(v);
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
  const end = new Date(Date.now() + (P.dur - p) / (P.rate || 1)); $('tend').textContent = P.play || scrub !== null ? t('ends', LANG === 'tr' ? atHour(end) : end.toTimeString().slice(0, 5)) : '';
  if (scrub !== null) { $('bub').textContent = clock(p); e.style.setProperty('--bx', clamp(x, 26, w - 26) + 'px'); }
}
/* "23:41'de", "22:10'da": the ending follows how the last number is read aloud. */
function atHour(d) {
  const h = d.getHours(), m = d.getMinutes(), n = m || h;
  const ONE = ['', 'de', 'de', 'te', 'te', 'te', 'da', 'de', 'de', 'da'], TEN = ['', 'da', 'de', 'da', 'ta', 'de'];
  const s = n === 0 ? 'da' : n % 10 ? ONE[n % 10] : TEN[n / 10 | 0];
  return String(h).padStart(2, '0') + ':' + String(m).padStart(2, '0') + "'" + s;
}
setInterval(() => { if (P && P.play && S.view === 'play' && !document.hidden && scrub === null) drawTime(); }, 250);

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
function skip(d) { if (P && P.seek) seekTo(playPos() + d); else act('Pskip,' + d); }
press($('bprev'), () => { buzz(); act('Pprev'); }); press($('bnext'), () => { buzz(); act('Pnext'); });
repeat($('bb10'), () => skip(-10000), 260); repeat($('bf10'), () => skip(10000), 260);
press($('bmix'), () => { buzz(); if (!P) return; P.mix = !P.mix; $('bmix').classList.toggle('on', P.mix); act('Pmix,' + (P.mix ? 1 : 0)); });
press($('bloop'), () => { buzz(); if (!P) return; P.loop = { 0: 2, 2: 1, 1: 0 }[P.loop]; $('bloop').classList.toggle('on', P.loop > 0); $('bloop').innerHTML = icon(P.loop === 1 ? 'repeat1' : 'repeat', 20); act('Ploop,' + P.loop); });
press($('brate'), () => { buzz(); if (!P) return; const r = [1, 1.25, 1.5, 1.75, 2, .5, .75], n = r[(r.indexOf(P.rate) + 1) % r.length]; P.pos = playPos(); pAt = now(); P.rate = n; showRate(); act('Prate,' + n); });
on.toggled = () => { if (!P) return; P.pos = playPos(); pAt = now(); P.play = !P.play; $('bplay').innerHTML = icon(P.play ? 'pause' : 'play', 32); $('pl').classList.toggle('run', P.play); drawTime(true); };
$('tleft').addEventListener('click', () => { showTotal = !showTotal; store.set('total', showTotal); drawTime(); });
$('srcb').addEventListener('click', () => { buzz(); if (!P) return; sheet(`<h2>${esc(t('sources'))}</h2>` + P.list.map(([i, n]) => `<button class="pick" data-n="${esc(i)}">${esc(n)}${i === P.src ? icon('check', 22) : ''}</button>`).join(''), b => $$('.pick', b).forEach(x => { x.onclick = () => { buzz(); send('Psrc,' + x.dataset.n); closeSheet(); }; })); });
let outsAt = 0, outAt = 0;       // the list goes to every phone; only the one that asked opens it
const askOuts = () => { buzz(); outsAt = now(); act('Pouts'); };
$('outb').addEventListener('click', askOuts);
on.outs = v => {
  if (now() - outsAt > 4000) return; outsAt = 0;
  sheet(`<h2>${esc(t('outNo'))}</h2>` + (v.l.map(([i, n]) => `<button class="pick" data-n="${esc(i)}"><span>${esc(outName(n))}</span>${i === v.cur ? icon('check', 22) : ''}</button>`).join('') || `<p>${esc(t('outNone'))}</p>`), b => $$('.pick', b).forEach(x => { x.onclick = () => { buzz(); outAt = now(); if (x.dataset.n !== v.cur) act('Pout,' + x.dataset.n); closeSheet(); }; }));
};
on.outbad = () => { if (now() - outAt < 4000) toast(t('outBad'), true); };
on.volume = () => { $('outb').innerHTML = icon('out', 19) + `<span>${esc(outName(V.d) || t('outNo'))}</span>`; $('outb').setAttribute('aria-label', t('out')); };
on.favs = v => { if (v) info.favs = v.l; $('nonef').innerHTML = (info.favs || []).slice(0, 4).map((f, i) => `<button class="btn" data-n="${i}">${esc(f.name)}</button>`).join(''); $$('#nonef .btn').forEach(b => { b.onclick = () => { buzz(); ask({ t: 'open', i: +b.dataset.n }); }; }); if (on.favs2) on.favs2(); };
on.opened = v => { toast(t(v.ok ? 'openOk' : 'openNo', v.name || t('theLink')), !v.ok); };
app.classList.add('idle');
