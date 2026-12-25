const BAD = /wrong|failed|^late|full|no-name|no-webview|gdi|fault|far-(none|strict|idle|unsafe)|send-(bad|folder$|many)/;
const who = n => n === 'Phone' ? t('phone') : n;      // a phone that did not say what it is
const pc = $('pc');
let st = null, ws = null, showQr = false, codeOn = false, asked = 0, at = 0, had = 0;
const tell = o => ws && ws.readyState === 1 && ws.send(JSON.stringify(o));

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
  const q = question(); $('answer').hidden = !q; $('acts').hidden = !!q; if (q) [$('yes').textContent, $('no').textContent] = [q.yes || '', q.no]; $('yes').hidden = !(q && q.yes);
  pc.className = (on ? 'on' : 'off') + (q ? ' asks' + (q.n ? ' code' : q.qr ? ' qr' : '') : (codeOn ? ' code' : '') + (showQr ? ' qr' : '')) + (devsOpen ? ' devs' : '') + (farOpen ? ' far' : '') + (q && q.to ? ' whom' : filesOpen ? ' files' : '');
  $('head').textContent = q ? q.head : on ? t('on') : t(st.paired ? 'idle' : 'first'); $('head').classList.toggle('long', !!q && q.head.length > 40);
  const where = (st.host || (st.addr.find(a => !/\.local/.test(a)) || '').replace('http://', '')) + (st.ports[0] === 80 || !st.host ? '' : ':' + st.ports[0]);
  $('sub').innerHTML = q ? esc(q.sub) : codeOn ? esc(t('codeB', '\u0001')).replace('\u0001', `<b>${esc(where)}</b>`)
    : on ? here().map(p => `<span class="who"><i>${esc(who(p.name))}</i>` + (p.more ? '' : `<span class="ms">${p.ms ? `, ${p.ms} ms` : ''}</span>` + esc(p.live ? `, ${t('looks')}` : '')) + '</span>').join('') : esc(t(st.paired ? 'idleB' : 'firstB'));
  $('copy').textContent = t('copy'); $('copy').hidden = on && !showQr;
  $('code').textContent = codeOn ? t('codeoff') : on ? t(showQr ? 'hide' : 'another') : t('code'); $('code').className = on && !showQr && !codeOn ? 'btn' : 'btn ghost';
  const code = q && q.qr || st.qr, key = JSON.stringify(code); if (key !== qrKey) { qrKey = key; $('qr').innerHTML = qr(code); }
  if (q && q.n) { $('dig').textContent = q.n; $('digt').textContent = ''; } else if (st.code) $('dig').textContent = st.code.d.slice(0, 3) + ' ' + st.code.d.slice(3);
  const pow = st.power, wall = (st.wall === 'blocked' || (st.wall === 'closed' && performance.now() > 12000)) && !on, out = st.net === 'no', a = $('alert');
  a.hidden = !(pow || (!q && (wall || out || (!st.host && !on && st.seq > 0 && performance.now() > 4000))));      // one thing at a time, but what ends the session can always be stopped
  a.className = pow ? 'calm' : '';
  $('alertb').hidden = !(pow || wall || out); $('alertb').textContent = t(pow ? 'cancel' : wall ? 'fix' : 'netYes');
  $('alertt').textContent = pow ? '' : t(wall ? 'wall' : out ? 'netNo' : 'ip');
  $('send').hidden = !on || showQr || codeOn; devices(); far(); files(); choices(q);
  $('langn').textContent = LANGS[LANG].name; $$('#langs button').forEach(b => b.setAttribute('aria-selected', b.dataset.l === LANG));
  $('auto').classList.toggle('on', st.auto); $('auto').setAttribute('aria-checked', st.auto);
  if (!$('forget').classList.contains('sure')) $('forget').textContent = t('forgetB');
  $('log').innerHTML = st.log.map(e => `<div${BAD.test(e.id) ? ' class="bad"' : ''}><time>${new Date(e.t).toTimeString().slice(0, 5)}</time><span>${esc(t('e:' + e.id, ...e.a.map(e.id === 'timer-on' ? a => duration(+a) : who)))}${e.n > 1 ? ' ×' + e.n : ''}</span></div>`).join('');
  tick(); skinSay('state', st);
}
/* Who is connected, in the words under "Connected": four at most, the rest as a number. */
const here = () => st.phones.length <= 4 ? st.phones : [...st.phones.slice(0, 3), { name: '+' + (st.phones.length - 3), more: true }];

/* ---- the devices: who is paired, who is here right now. Every line keeps its element, so a name that is being typed survives whatever the PC has to tell ---- */
let devsOpen = false, renaming = '', sureOf = '';
const lines = {}, RTF = {};
/* "now", "5 minutes ago", "yesterday", "3 weeks ago", as the language puts it */
function ago(ms) {
  const f = RTF[LANG] || (RTF[LANG] = new Intl.RelativeTimeFormat(LANG, { numeric: 'auto' })), s = Math.max(0, (Date.now() - ms) / 1000), day = d => new Date(d).setHours(0, 0, 0, 0), days = Math.round((day(Date.now()) - day(ms)) / 864e5);
  return s < 60 ? f.format(0, 'second') : s < 3600 ? f.format(-Math.floor(s / 60), 'minute') : days < 1 || s < 21600 ? f.format(-Math.floor(s / 3600), 'hour') : days < 7 ? f.format(-days, 'day') : days < 31 ? f.format(-Math.floor(days / 7), 'week') : days < 365 ? f.format(-Math.floor(days / 30.5), 'month') : f.format(-Math.floor(days / 365), 'year');
}
function line(d) {
  const e = document.createElement('div'); e.className = 'dev'; e.dataset.d = d.id;
  e.innerHTML = `<i class="dk"></i><div class="dn"><b></b><span></span></div><button class="lk sq dr" data-a="rename">${icon('pen', 17)}</button><button class="lk sq dx" data-a="remove">${icon('bin', 18)}</button>`;
  const r = e.querySelector('.dr'); r.onpointerdown = v => { if (renaming === d.id) v.preventDefault(); }; r.onclick = () => { if (renaming === d.id) e.querySelector('input').blur(); else rename(d.id); }; e.querySelector('b').ondblclick = () => rename(d.id);
  sure(e.querySelector('.dx'), b => { b.innerHTML = icon('bin', 18); sureOf = ''; warn(); }, () => { sureOf = d.id; warn(); }, () => tell({ t: 'remove', id: d.id }));
  return lines[d.id] = e;
}
/* Phones that still have the key of an older version cannot be told apart from the one that has to go, so they lose it as well. */
const warn = () => { $('devn').textContent = sureOf && st.late ? t('late') : ''; };
function devices() {
  const l = st.devices, box = $('devl'); $('devb').firstChild.textContent = l.length; $('devb').setAttribute('aria-expanded', devsOpen); $('forget').hidden = !l.length;
  if (!l.length) { box.innerHTML = `<p id="devo">${esc(t('devNone'))}</p>`; for (const k in lines) delete lines[k]; return; }
  if ($('devo')) $('devo').remove();
  for (const k in lines) if (!l.some(d => d.id === k)) { lines[k].remove(); delete lines[k]; if (renaming === k) renaming = ''; if (sureOf === k) { sureOf = ''; warn(); } }
  for (const d of l) {
    const e = lines[d.id] || line(d), p = st.phones.find(p => p.id === d.id), k = d.tablet ? 'tablet' : 'phone', i = e.querySelector('.dk'); e.classList.toggle('on', d.on);
    if (i.dataset.k !== k) { i.dataset.k = k; i.innerHTML = icon(k, 22); }
    const b = e.querySelector('b'), s = e.querySelector('.dn span'); if (b && b.textContent !== d.name) b.textContent = d.name;
    s.innerHTML = d.on ? esc(t('on')) + `<span class="ms">${p && p.ms ? `, ${p.ms} ms` : ''}</span>` + esc(p && p.live ? `, ${t('looks')}` : '') : esc(t('lastOn', ago(d.seen)));
    e.querySelector('.dr').title = t('rename'); e.querySelector('.dx').title = t('remove'); paint(e);
  }
  if (!renaming) l.forEach((d, i) => { if (box.children[i] !== lines[d.id]) box.insertBefore(lines[d.id], box.children[i] || null); }); else for (const d of l) if (!lines[d.id].isConnected) box.append(lines[d.id]);
}
/* The name turns into a field where it stands. Enter, the tick that takes the place of the pen, or a click elsewhere keep what was typed, Esc does not. */
function rename(id) {
  const b = lines[id].querySelector('b'); if (!b) return;
  const f = document.createElement('input'); f.maxLength = 30; f.value = b.textContent; f.spellcheck = false; f.setAttribute('aria-label', t('rename')); renaming = id; b.replaceWith(f); f.focus(); f.select(); const pen = lines[id].querySelector('.dr'); pen.innerHTML = icon('check', 18); let over = false;
  const end = keep => { if (over) return; over = true; const v = f.value.trim(), was = b.textContent; if (keep && v && v !== was) { b.textContent = v; tell({ t: 'rename', id, v }); } f.replaceWith(b); pen.innerHTML = icon('pen', 17); renaming = ''; if (st) devices(); };
  f.onkeydown = e => { const yes = e.key === 'Enter' && !e.isComposing; if (!yes && e.key !== 'Escape') return; e.preventDefault(); e.stopPropagation(); end(yes); pen.focus(); }; f.onblur = () => end(true);
}
/* A button that asks once more. Without the second click it soon looks as before. */
function sure(b, calm, ask, go) {
  let k = 0; const off = () => { clearTimeout(k); b.classList.remove('sure'); calm(b); };
  b.addEventListener('click', () => { if (b.classList.contains('sure')) { off(); go(); return; } document.querySelectorAll('.sure').forEach(e => e.dispatchEvent(new Event('calm'))); b.classList.add('sure'); b.textContent = t('sure'); ask(); k = setTimeout(off, st.late ? 6000 : 3000); });
  b.addEventListener('calm', off);
}
const showDevs = on => { if (on === devsOpen) return; devsOpen = on; render(); $(on ? 'devx' : 'devb').focus({ preventScroll: true }); if (!on) document.querySelectorAll('#devs .sure').forEach(e => e.dispatchEvent(new Event('calm'))); };
$('devb').onclick = () => showDevs(true); $('devx').onclick = () => showDevs(false);
addEventListener('keydown', e => { if (e.key === 'Escape' && devsOpen && !renaming) showDevs(false); });
setInterval(() => { if (devsOpen && st && !document.hidden) devices(); }, 20000);

/* ---- remote access: a switch, and behind it which phones have it. One gets it with a click here and nowhere else ---- */
let farOpen = false; const farAll = {};
/* What the upper half asks instead of saying who is connected: whether to let a phone in from afar, whether this network is one's own, or to scan the code for a phone. */
function question() {
  const f = st.remote || {}, i = f.invite, d = i && st.devices.find(d => d.id === i.id);
  if (f.ask) return { head: t('farAsk', who(f.ask.name)), sub: t('farAskB'), n: f.ask.n, yes: t('allow'), no: t('deny'), go: v => tell({ t: 'allow', v }) };
  if (st.ask && !f.ask && st.net !== 'ask') { const a = st.ask, go = () => tell({ t: 'to', id: null }); return a.to.length ? { head: t('to'), sub: a.n > 1 ? t('more', a.name, a.n - 1) : a.name, to: a.to, no: t('cancel'), go } : { head: t('first'), sub: t('toNone'), qr: st.qr, no: t('cancel'), go }; }
  if (st.net === 'ask') return { head: t('netT'), sub: t('netB'), yes: t('yes'), no: t('no'), go: v => tell({ t: 'net', v }) };
  if (i) return { head: d ? t('farFor', d.name) : t('farForNew'), sub: t(i.sent ? 'farSent' : 'farScan'), qr: i.qr, no: t('cancel'), go: () => tell({ t: 'uninvite' }) };
  return null;
}
$('yes').onclick = () => { const q = question(); if (q) q.go(true); }; $('no').onclick = () => { const q = question(); if (q) q.go(false); };
function far() {
  const f = st.remote; $('farr').hidden = !f; $('rows').classList.toggle('six', !!f); if (!f) { farOpen = false; return; }
  const l = st.devices, has = l.filter(d => d.far).length, off = f.off || [];
  $('far').classList.toggle('on', f.on); $('far').setAttribute('aria-checked', f.on); $('farb').hidden = !(f.on || f.old || off.length); $('farb').firstChild.textContent = f.on ? has : '!'; $('farb').setAttribute('aria-expanded', farOpen);
  const soon = f.on && !f.up && performance.now() - farAt < 12000;
  $('fart').textContent = f.old ? t('farOld') : off[0] === 'idle' ? t('farIdle') : off[0] === 'phone' ? t('farPhone', off[1]) : !f.on ? '' : t(f.up ? 'farOn' : soon ? 'farUp' : 'farDown'); $('fart').className = f.on && (f.up || soon) ? '' : 'bad';
  if (f.up) farAt = performance.now();
  $('farn').hidden = !f.on && !f.old; $('farn').textContent = t(f.old ? 'farGet' : 'farNew'); for (const k in farAll) if (!f.on || !l.some(d => d.id === k)) { farAll[k].remove(); delete farAll[k]; }
  if (f.on) l.forEach((d, i) => {
    let e = farAll[d.id]; if (!e) {
      e = farAll[d.id] = document.createElement('div'); e.className = 'dev'; e.innerHTML = '<i class="dk"></i><div class="dn"><b></b><span></span></div><button class="lk"></button><button class="lk"></button>'; const [give, take] = $$('.lk', e);
      give.onclick = () => tell({ t: 'invite', id: d.id }); sure(take, b => { b.textContent = t('farTake'); }, () => {}, () => tell({ t: 'unfar', id: d.id }));
    }
    const [b, s] = $$('.dn>*', e), [give, take] = $$('.lk', e), k = d.tablet ? 'tablet' : 'phone', i0 = e.querySelector('.dk'); if (i0.dataset.k !== k) { i0.dataset.k = k; i0.innerHTML = icon(k, 22); }
    e.classList.toggle('on', d.far); b.textContent = d.name; s.textContent = t(d.far ? 'farHas' : 'farHome'); give.hidden = d.far; take.hidden = !d.far; give.textContent = t('farGive'); if (!take.classList.contains('sure')) take.textContent = t('farTake');
    if ($('farl').children[i] !== e) $('farl').insertBefore(e, $('farl').children[i] || null);
  });
}
let farAt = 0;
const showFar = on => { if (on === farOpen) return; farOpen = on; render(); $(on ? 'farx' : 'farb').focus({ preventScroll: true }); };
$('far').onclick = () => { const on = !st.remote.on; farAt = performance.now(); tell({ t: 'remote', v: on }); if (!on) return; showFar(true); if (!st.devices.length) tell({ t: 'invite', id: '' }); };      // with nobody on the list yet, a new one is what it is for
$('farb').onclick = () => showFar(true); $('farx').onclick = () => showFar(false); $('farn').onclick = () => tell(st.remote.old ? { t: 'get' } : { t: 'invite', id: '' });
addEventListener('keydown', e => { if (e.key === 'Escape' && farOpen) showFar(false); });

/* ---- files for a phone. In front there is a row, behind it what is on its way, and the switch for the right-click menu ---- */
let filesOpen = false; const sent = {}, ALIVE = ['come', 'wait', 'go'];
function files() {
  const rank = x => x.s === 'go' ? 0 : ALIVE.includes(x.s) ? 1 : 2, l = [...st.sends || []].sort((a, b) => rank(a) - rank(b)), n = l.filter(x => ALIVE.includes(x.s)), g = n.find(x => x.s === 'go'), box = $('fill');
  $('filb').firstChild.textContent = g ? pct(Math.floor(g.p * 100)) : n.length || ''; $('filb').setAttribute('aria-expanded', filesOpen);
  $('menu').classList.toggle('on', st.row); $('menu').setAttribute('aria-checked', st.row); $('tip').textContent = t('tip-' + st.tip);
  if (!l.length) { box.innerHTML = `<p id="filo">${esc(t('sendNone'))}</p>`; for (const k in sent) delete sent[k]; return; }
  if ($('filo')) $('filo').remove();
  for (const k in sent) if (!l.some(x => x.id === k)) { sent[k].remove(); delete sent[k]; }
  l.forEach((x, i) => {
    let e = sent[x.id]; if (!e) {
      e = sent[x.id] = document.createElement('div'); e.className = 'dev'; e.innerHTML = `<i class="dk">${icon('file', 21)}</i><div class="dn"><b></b><span></span></div><button class="lk sq">${icon('x', 17)}</button>`;
      e.querySelector('button').onclick = () => tell({ t: 'unsend', id: x.id });
    }
    const live = ALIVE.includes(x.s), b = e.querySelector('button'), who = x.to || t('phone'), k = live ? 'cancel' : 'remove';
    e.classList.toggle('on', x.s === 'go'); e.classList.toggle('bad', !live && x.s !== 'there'); e.style.setProperty('--p', x.s === 'go' ? x.p : 0);
    e.querySelector('b').textContent = x.n > 1 ? t('more', x.name, x.n - 1) : x.name; e.querySelector('.dn span').textContent = t('s-' + (x.s === 'wait' && !x.on ? 'later' : x.s), who, pct(Math.floor(x.p * 100)));
    b.title = t(k); b.setAttribute('aria-label', t(k)); if (box.children[i] !== e) box.insertBefore(e, box.children[i] || null);
  });
}
const showFiles = on => { if (on === filesOpen) return; filesOpen = on; render(); $(on ? 'filx' : 'filb').focus({ preventScroll: true }); };
$('filb').onclick = () => showFiles(true); $('filx').onclick = () => showFiles(false); $('pick').onclick = $('send').onclick = () => tell({ t: 'pick' }); $('menu').onclick = () => tell({ t: 'row', v: !st.row });
/* Which device gets them: the one that was used last is on top and only waits for Enter. */
let chosen = '';
function choices(q) {
  const is = q && q.to ? JSON.stringify([st.ask.name, st.ask.n, q.to.map(d => [d.id, d.name, d.on])]) : ''; if (is === chosen) return; chosen = is; if (!is) return;
  $('tol').innerHTML = q.to.map(d => `<button class="dev${d.on ? ' on' : ''}" data-d="${esc(d.id)}"><i class="dk">${icon(d.tablet ? 'tablet' : 'phone', 22)}</i><span class="dn"><b>${esc(d.name)}</b><span>${esc(d.on ? t('on') : t('lastOn', ago(d.seen)))}</span></span></button>`).join('');
  const l = $$('#tol button'); l.forEach((b, i) => { b.onclick = () => tell({ t: 'to', id: b.dataset.d }); b.onkeydown = e => { const n = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (n) { e.preventDefault(); (l[i + n] || b).focus(); } }; });
  setTimeout(() => l[0].focus({ focusVisible: true }), 0);
}
addEventListener('keydown', e => { if (e.key !== 'Escape') return; if (st && st.ask && question() && question().to) tell({ t: 'to', id: null }); else if (filesOpen) showFiles(false); });
/* Files that are dropped here. A page never learns where they are, so it hands them on unseen to the program around it. */
(() => {
  const out = window.chrome && chrome.webview; let k = 0; if (!out || !out.postMessageWithAdditionalObjects) return;
  const over = on => { $('dropz').hidden = !on; clearTimeout(k); if (on) k = setTimeout(() => over(false), 500); }, some = e => [...e.dataTransfer.types].includes('Files');
  addEventListener('dragover', e => { if (!some(e)) return; e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; over(true); });
  addEventListener('drop', e => { if (!some(e)) return; e.preventDefault(); over(false); if (e.dataTransfer.files.length) out.postMessageWithAdditionalObjects('files', e.dataTransfer.files); });
})();

function tick() {
  if (!st) return;
  const d = performance.now() - at;
  if (st.power) $('alertt').textContent = t({ sleep: 'sleeps', restart: 'restarts' }[st.power.do] || 'ends', span(Math.max(0, st.power.left - d)));
  if (st.code && !question()) { const l = Math.max(0, st.code.left - d / 1000); $('digt').textContent = t('codeT', Math.floor(l / 60) + ':' + String(Math.floor(l % 60)).padStart(2, '0')); if (l <= 0) { st.code = null; render(); } }
}
setInterval(tick, 500);
setInterval(() => { if (st && (st.phones.length || (st.remote && (st.remote.invite || (st.remote.on && !st.remote.up)))) && !document.hidden) { tell({ t: 'ms' }); if (st.remote && st.remote.on && !st.remote.up) far(); } }, 2000);
function connect() {
  ws = new WebSocket(`ws://${location.host}/pcws?t=${new URLSearchParams(location.search).get('t')}`);
  let ok = false;
  ws.onmessage = e => {
    ok = true; const v = JSON.parse(e.data);
    if (v.t === 'state') { st = v; at = performance.now(); render(); }
    if (v.t === 'sends' && st) { st.sends = v.l; files(); }
    if (v.t === 'ms') { st.phones.forEach((p, i) => { if (v.l[i]) p.ms = v.l[i]; }); $$('#sub .ms').forEach((e, i) => { if (v.l[i]) e.textContent = `, ${v.l[i]} ms`; }); if (devsOpen) devices(); }
    if (v.t === 'copied') { $('copy').textContent = t(v.ok ? 'copied' : 'notcopied'); setTimeout(() => { $('copy').textContent = t('copy'); }, 1600); }
  };
  ws.onclose = () => { if (ok) setTimeout(connect, 400); else document.body.innerHTML = `<div id="gone" class="sky">${cookie('ckl', 120)}${esc(t('gone'))}</div>`; };
}
$('copy').onclick = () => tell({ t: 'copy' });
$('code').onclick = () => { const on = st.phones.length > 0; if (codeOn) codeOn = false; else if (on) showQr = !showQr; else { codeOn = true; asked = performance.now(); tell({ t: 'code' }); } render(); };
$('auto').onclick = () => tell({ t: 'auto', v: !st.auto });
$('inbox').onclick = () => tell({ t: 'inbox' });
$('alertb').onclick = () => tell(st.power ? { t: 'cancel' } : st.net === 'no' && $('alertb').textContent === t('netYes') ? { t: 'net', v: true } : { t: 'wall' });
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
sure($('forget'), b => { b.textContent = t('forgetB'); }, () => {}, () => tell({ t: 'forget' }));
$('stars').innerHTML = '<svg>' + [[2.6, 24, 1.2], [18, 6, 1], [31, 12, 1.4], [47, 7, 1], [58, 24, 1.2], [63, 9, .9], [93, 8, 1.3], [97, 38, 1], [60, 58, 1.1], [3, 62, 1], [52, 78, .9], [95, 70, .9]].map(([x, y, r]) => `<circle cx="${x}%" cy="${y}%" r="${r}" fill="#efd7a8" opacity="${.25 + r * .2}"/>`).join('') + '</svg>';
const themeFile = p => Promise.resolve(p + '?v=%BUILD%');
draw(); change(THEMES.map(k => k.id).find(k => page.classList.contains(k))); letters(() => { skinSay('size'); if (st) skinSay('state', st); }); page.dataset.live = 1; connect();
