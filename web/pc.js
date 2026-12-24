const BAD = /wrong|failed|late|full|no-name|no-webview|gdi|fault/;
const who = n => n === 'Phone' ? t('phone') : n;      // a phone that did not say what it is
const pc = $('pc');
let st = null, ws = null, showQr = false, codeOn = false, asked = 0, at = 0, had = 0;
const tell = o => ws && ws.readyState === 1 && ws.send(JSON.stringify(o));
const span = ms => ms >= 90000 ? duration(Math.round(ms / 60000)) : t('secs', Math.max(0, Math.ceil(ms / 1000)));

function qr(q) {
  if (!q) return '';
  let d = ''; const n = q.n, c = (n - 1) / 2;
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (q.m[y * n + x] === '1' && Math.max(Math.abs(x - c), Math.abs(y - c)) > 3.5) { let w = 1; while (x + w < n && q.m[y * n + x + w] === '1' && Math.max(Math.abs(x + w - c), Math.abs(y - c)) > 3.5) w++; d += `M${x} ${y}h${w}v1h-${w}z`; x += w - 1; }
  return `<div><svg width="196" height="196" viewBox="0 0 ${n} ${n}" shape-rendering="crispEdges"><path d="${d}" fill="#101a40"/></svg>${cookie('ck', Math.round(196 / n * 6.6))}</div>`;
}
let qrKey = '';
function render() {
  if (!st) return;
  LANG = st.lang; document.documentElement.lang = LANG; paint();
  change(st.skin, () => skinSay('state', st));
  if ($('skins').lang !== LANG) { $('skins').lang = LANG; $('skins').innerHTML = lookList(''); lookPick($('skins'), v => { tell({ t: 'skin', v }); lists.skins(false); $('worn').focus(); }); $('worn').firstChild.textContent = themeName(NEXT); }
  const n = st.phones.length, on = n > 0;
  if (!st.code && performance.now() - asked > 1500) codeOn = false;
  if (n > had) codeOn = showQr = false;       // someone just connected: that is what they came for
  had = n;
  pc.className = (on ? 'on' : 'off') + (codeOn ? ' code' : '') + (showQr ? ' qr' : '');
  $('head').textContent = on ? t('on') : t(st.paired ? 'idle' : 'first');
  const where = (st.host || (st.addr.find(a => !/\.local/.test(a)) || '').replace('http://', '')) + (st.ports[0] === 80 || !st.host ? '' : ':' + st.ports[0]);
  $('sub').innerHTML = codeOn ? esc(t('codeB', '\u0001')).replace('\u0001', `<b>${esc(where)}</b>`)
    : on ? st.phones.map(p => esc(who(p.name)) + `<span class="ms">${p.ms ? `, ${p.ms} ms` : ''}</span>` + esc(p.live ? `, ${t('looks')}` : '')).join('<br>') : esc(t(st.paired ? 'idleB' : 'firstB'));
  $('copy').textContent = t('copy'); $('copy').hidden = on && !showQr;
  $('code').textContent = codeOn ? t('codeoff') : on ? t(showQr ? 'hide' : 'another') : t('code'); $('code').className = on && !showQr && !codeOn ? 'btn' : 'btn ghost';
  const key = JSON.stringify(st.qr); if (key !== qrKey) { qrKey = key; $('qr').innerHTML = qr(st.qr); }
  if (st.code) $('dig').textContent = st.code.d.slice(0, 3) + ' ' + st.code.d.slice(3);
  const pow = st.power, wall = (st.wall === 'blocked' || (st.wall === 'closed' && performance.now() > 12000)) && !on, a = $('alert');
  a.hidden = !(pow || wall || (!st.host && !on && st.seq > 0 && performance.now() > 4000)); a.className = pow ? 'calm' : '';
  $('alertb').hidden = !(pow || wall); $('alertb').textContent = t(pow ? 'cancel' : 'fix');
  $('alertt').textContent = pow ? '' : t(wall ? 'wall' : 'ip');
  $('feat').textContent = !st.touch ? t('notouch') : st.sound === '' ? t('nosound') : t('ok') + (st.mons[0] ? `, ${st.mons[0][0]}×${st.mons[0][1]}` : '');
  $('langn').textContent = LANGS[LANG].name; $$('#langs button').forEach(b => b.setAttribute('aria-selected', b.dataset.l === LANG));
  $('auto').classList.toggle('on', st.auto); $('auto').setAttribute('aria-checked', st.auto);
  if (!$('forget').classList.contains('sure')) $('forget').textContent = t('forgetB');
  $('log').innerHTML = st.log.map(e => `<div${BAD.test(e.id) ? ' class="bad"' : ''}><time>${new Date(e.t).toTimeString().slice(0, 5)}</time><span>${esc(t('e:' + e.id, ...e.a.map(e.id === 'timer-on' ? a => duration(+a) : who)))}${e.n > 1 ? ' ×' + e.n : ''}</span></div>`).join('');
  tick(); skinSay('state', st);
}
function tick() {
  if (!st) return;
  const d = performance.now() - at;
  if (st.power) $('alertt').textContent = t(st.power.do === 'sleep' ? 'sleeps' : 'ends', span(Math.max(0, st.power.left - d)));
  if (st.code) { const l = Math.max(0, st.code.left - d / 1000); $('digt').textContent = t('codeT', Math.floor(l / 60) + ':' + String(Math.floor(l % 60)).padStart(2, '0')); if (l <= 0) { st.code = null; render(); } }
}
setInterval(tick, 500);
setInterval(() => { if (st && st.phones.length && !document.hidden) tell({ t: 'ms' }); }, 2000);
function connect() {
  ws = new WebSocket(`ws://${location.host}/pcws?t=${new URLSearchParams(location.search).get('t')}`);
  let ok = false;
  ws.onmessage = e => {
    ok = true; const v = JSON.parse(e.data);
    if (v.t === 'state') { st = v; at = performance.now(); render(); }
    if (v.t === 'ms') $$('#sub .ms').forEach((e, i) => { if (v.l[i]) e.textContent = `, ${v.l[i]} ms`; });
    if (v.t === 'copied') { $('copy').textContent = t(v.ok ? 'copied' : 'notcopied'); setTimeout(() => { $('copy').textContent = t('copy'); }, 1600); }
  };
  ws.onclose = () => { if (ok) setTimeout(connect, 400); else document.body.innerHTML = `<div id="gone" class="sky">${cookie('ckl', 120)}${esc(t('gone'))}</div>`; };
}
$('copy').onclick = () => tell({ t: 'copy' });
$('code').onclick = () => { const on = st.phones.length > 0; if (codeOn) codeOn = false; else if (on) showQr = !showQr; else { codeOn = true; asked = performance.now(); tell({ t: 'code' }); } render(); };
$('auto').onclick = () => tell({ t: 'auto', v: !st.auto });
$('inbox').onclick = () => tell({ t: 'inbox' });
$('alertb').onclick = () => tell({ t: st.power ? 'cancel' : 'wall' });
/* A list opens above its button and closes with a choice, Esc or a click anywhere else. The arrows go through it: `wide` is how many stand side by side. */
const lists = {};
function drop(list, button, wide) {
  const l = $(list), b = $(button), open = on => { l.hidden = !on; b.setAttribute('aria-expanded', on); if (on) { const now = l.querySelector('[aria-selected=true],[aria-checked=true]'); now.scrollIntoView({ block: 'nearest' }); now.focus(); } };
  b.onclick = () => open(l.hidden); lists[list] = open;
  addEventListener('pointerdown', e => { if (!l.hidden && !l.contains(e.target) && !b.contains(e.target)) open(false); });
  l.addEventListener('keydown', e => {
    const all = $$('button', l), i = all.indexOf(document.activeElement), n = { ArrowDown: wide, ArrowUp: -wide, ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (n) { e.preventDefault(); (all[i + n] || all[i]).focus(); } else if (e.key === 'Escape' || e.key === 'Tab') { e.preventDefault(); open(false); b.focus(); }
  });
}
$('langs').innerHTML = Object.entries(LANGS).map(([k, l]) => `<button role="option" lang="${k}" data-l="${k}">${esc(l.name)}</button>`).join('');
$$('#langs button').forEach(b => { b.onclick = () => { tell({ t: 'lang', v: b.dataset.l }); lists.langs(false); $('lang').focus(); }; });
drop('langs', 'lang', 2); drop('skins', 'worn', 1);
let sureT = 0;
$('forget').onclick = e => { const b = e.target; clearTimeout(sureT); if (b.classList.contains('sure')) { b.classList.remove('sure'); tell({ t: 'newkey' }); return; } b.classList.add('sure'); b.textContent = t('sure'); sureT = setTimeout(() => { b.classList.remove('sure'); render(); }, 3000); };
$('stars').innerHTML = '<svg>' + [[2.6, 24, 1.2], [18, 6, 1], [31, 12, 1.4], [47, 7, 1], [58, 24, 1.2], [63, 9, .9], [93, 8, 1.3], [97, 38, 1], [60, 58, 1.1], [3, 62, 1], [52, 78, .9], [95, 70, .9]].map(([x, y, r]) => `<circle cx="${x}%" cy="${y}%" r="${r}" fill="#efd7a8" opacity="${.25 + r * .2}"/>`).join('') + '</svg>';
const themeFile = p => Promise.resolve(p + '?v=%BUILD%');
draw(); change(THEMES.map(k => k.id).find(k => page.classList.contains(k))); letters(() => { skinSay('size'); if (st) skinSay('state', st); }); page.dataset.live = 1; connect();
