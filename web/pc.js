WORDS = {
  first: ['Telefonunu bağla', 'Connect your phone'], firstB: ['Telefonun aynı Wi-Fi\'dayken kamerasını aç ve kodu okut.', 'With your phone on the same Wi-Fi, open its camera and scan the code.'],
  idle: ['Telefon bekleniyor', 'Waiting for your phone'], idleB: ['Telefonda Cookie Remote\'u aç. Yeni bir telefon için kodu okut.', 'Open Cookie Remote on your phone. For a new phone, scan the code.'],
  on: ['Bağlı', 'Connected'], looks: ['ekranı izliyor', 'watching the screen'], more: ['%1 telefon', '%1 phones'],
  copy: ['Bağlantıyı kopyala', 'Copy link'], copied: ['Kopyalandı', 'Copied'], notcopied: ['Kopyalanamadı', 'Could not copy'], code: ['Kodla bağlan', 'Use a code'], codeoff: ['QR koda dön', 'Back to the QR code'], another: ['Telefon ekle', 'Add a phone'], hide: ['QR kodu gizle', 'Hide the QR code'],
  codeB: ['Telefonda %1 adresini aç ve bu kodu yaz.', 'Open %1 on the phone and type this code.'], codeT: ['%1 geçerli', 'valid for %1'],
  ready: ['Ekran, dokunma ve ses', 'Screen, touch and sound'], ok: ['Hazır', 'Ready'], notouch: ['Dokunma kapalı', 'Touch is off'], nosound: ['Ses aygıtı yok', 'No sound device'],
  lang: ['Dil', 'Language'], auto: ['Windows açılınca başlat', 'Start with Windows'], inbox: ['Telefondan gelen dosyalar', 'Files from your phone'], folder: ['Klasörü aç', 'Open folder'],
  forget: ['Eşleşen telefonlar', 'Paired phones'], forgetB: ['Hepsini unut', 'Forget all'], sure: ['Emin misin?', 'Are you sure?'], log: ['Olaylar', 'Events'],
  wall: ['Windows Güvenlik Duvarı telefonu engelliyor.', 'Windows Firewall is keeping your phone out.'], fix: ['Düzelt', 'Fix'], ends: ['Bilgisayar %1 sonra kapanacak.', 'This PC shuts down in %1.'], sleeps: ['Bilgisayar %1 sonra uyuyacak.', 'This PC goes to sleep in %1.'], cancel: ['İptal et', 'Cancel'],
  ip: ['Ağ kalıcı adrese izin vermiyor: PC\'nin IP\'si değişirse telefondaki kısayol bozulur.', 'The network does not allow the lasting address: if the PC\'s IP changes, the shortcut on the phone stops working.'],
  phone: ['Telefon', 'Phone'], gone: ['Cookie Remote kapandı.', 'Cookie Remote has closed.'], hours: ['%1 sa', '%1 h'], mins: ['%1 dk', '%1 min'], sec: ['%1 sn', '%1 s'],
  'e:started': ['Cookie Remote %1 çalışıyor', 'Cookie Remote %1 is running'], 'e:phone-on': ['%1 bağlandı', '%1 connected'], 'e:phone-off': ['%1 ayrıldı', '%1 disconnected'], 'e:wrong-key': ['Yanlış anahtar ya da kod: %1', 'Wrong key or code: %1'],
  'e:new-key': ['Telefonlar unutuldu, yeni anahtar yapıldı', 'Phones forgotten, new key made'], 'e:opened': ['Açıldı: %1', 'Opened: %1'], 'e:open-failed': ['Açılamadı: %1', 'Could not open: %1'], 'e:link': ['Telefondan bağlantı: %1', 'Link from the phone: %1'],
  'e:timer-on': ['%1 sonra kapanacak', 'Shutting down in %1'], 'e:timer-off': ['Kapanma iptal edildi', 'Shutdown cancelled'], 'e:timer-soon': ['1 dakika sonra kapanacak', 'Shutting down in 1 minute'], 'e:sleep': ['Uyku moduna geçiliyor', 'Going to sleep'], 'e:off': ['Bilgisayar kapanıyor', 'Shutting down'], 'e:power-failed': ['Windows bunu kabul etmedi', 'Windows refused that'],
  'e:file': ['Telefondan geldi: %1', 'From the phone: %1'], 'e:file-failed': ['%1 kaydedilemedi: %2', 'Could not save %1: %2'], 'e:file-full': ['Diskte yer yok, dosya alınmadı', 'The disk is full, the file was not taken'],
  'e:touch-failed': ['Windows bir dokunuşu kabul etmedi (%1)', 'Windows refused a touch (%1)'], 'e:save-failed': ['Ayarlar kaydedilemedi: %1', 'Could not save the settings: %1'], 'e:auto-failed': ['Başlangıç ayarı değiştirilemedi', 'Could not change the startup setting'], 'e:no-name': ['Kalıcı adres kurulamadı, IP kullanılacak', 'The lasting address could not be set up, using the IP'], 'e:no-webview': ['Pencere tarayıcıda açıldı (%1)', 'The window opened in the browser (%1)'], 'e:screen-gdi': ['Ekran yavaş yolla yakalanıyor (%1)', 'The screen is captured the slow way (%1)'], 'e:screen-failed': ['Ekran yakalanamadı: %1', 'Could not capture the screen: %1'], 'e:fault': ['Bir bölüm hata verdi ve yeniden başladı (%1)', 'A part failed and was started again (%1)'],
};
const BAD = /wrong|failed|full|no-name|no-webview|gdi|fault/;
const who = n => n === 'Phone' ? t('phone') : n;      // a phone that did not say what it is
const pc = $('pc');
let st = null, ws = null, showQr = false, codeOn = false, asked = 0, at = 0, had = 0;
const tell = o => ws && ws.readyState === 1 && ws.send(JSON.stringify(o));
const span = ms => ms >= 90000 ? duration(Math.round(ms / 60000)) : t('sec', Math.max(0, Math.ceil(ms / 1000)));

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
  const pow = st.power, wall = st.wall === 'blocked' && !on, a = $('alert');
  a.hidden = !(pow || wall || (!st.host && !on && st.seq > 0 && performance.now() > 4000)); a.className = pow ? 'calm' : '';
  $('alertb').hidden = !(pow || wall); $('alertb').textContent = t(pow ? 'cancel' : 'fix');
  $('alertt').textContent = pow ? '' : t(wall ? 'wall' : 'ip');
  $('feat').textContent = !st.touch ? t('notouch') : st.sound === '' ? t('nosound') : t('ok') + (st.mons[0] ? `, ${st.mons[0][0]}×${st.mons[0][1]}` : '');
  $$('#lang button').forEach(b => b.classList.toggle('on', b.dataset.l === LANG));
  $('auto').classList.toggle('on', st.auto); $('auto').setAttribute('aria-checked', st.auto);
  if (!$('forget').classList.contains('sure')) $('forget').textContent = t('forgetB');
  $('log').innerHTML = st.log.map(e => `<div${BAD.test(e.id) ? ' class="bad"' : ''}><time>${new Date(e.t).toTimeString().slice(0, 5)}</time><span>${esc(t('e:' + e.id, ...e.a.map(e.id === 'timer-on' ? a => duration(+a) : who)))}${e.n > 1 ? ' ×' + e.n : ''}</span></div>`).join('');
  tick();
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
$$('#lang button').forEach(b => { b.onclick = () => tell({ t: 'lang', v: b.dataset.l }); });
let sureT = 0;
$('forget').onclick = e => { const b = e.target; clearTimeout(sureT); if (b.classList.contains('sure')) { b.classList.remove('sure'); tell({ t: 'newkey' }); return; } b.classList.add('sure'); b.textContent = t('sure'); sureT = setTimeout(() => { b.classList.remove('sure'); render(); }, 3000); };
$('stars').innerHTML = '<svg>' + [[2.6, 24, 1.2], [18, 6, 1], [31, 12, 1.4], [47, 7, 1], [58, 24, 1.2], [63, 9, .9], [93, 8, 1.3], [97, 38, 1], [60, 58, 1.1], [3, 62, 1], [52, 78, .9], [95, 70, .9]].map(([x, y, r]) => `<circle cx="${x}%" cy="${y}%" r="${r}" fill="#efd7a8" opacity="${.25 + r * .2}"/>`).join('') + '</svg>';
draw(); connect();
