/* ---- the box for text and links, and the clipboards of both sides ----
   The same piece stands among the shortcuts and in a sheet that opens from the typing bar. Nobody looks into a clipboard on his own: something
   goes from one to the other because the button for it was pressed, to this one device, and nothing of it is kept. */
let draft = '';
const HOME = /^(\d+(\.\d+){3}|[\w.-]+\.(local|lan|home|internal))([:/?#]|$)/i;      // what stands at home hardly ever speaks https
const isLink = s => /^(https?:\/\/)?[\w-]+(\.[\w-]+)+(:\d+)?([/?#]\S*)?$/i.test(s.trim()) && !/^\d+([.,]\d+)+$/.test(s.trim());
const openLink = s => ask({ t: 'link', u: /^https?:/i.test(s) ? s : (HOME.test(s) ? 'http://' : 'https://') + s });
const boxHtml = () => `<div class="note2"><textarea class="words" rows="1" autocapitalize="off" placeholder="${esc(t('noteP'))}"></textarea><div><button class="btn noteE" disabled>${esc(t('writeE'))}</button><button class="btn main noteW" disabled>${esc(t('write'))}</button></div></div>`;
const clipHtml = () => `<div class="two clip"><button class="btn" data-clip="in">${icon('pcin', 23)}<span>${esc(t('clipPc'))}</span></button><button class="btn" data-clip="out">${icon(host.tablet ? 'tabin' : 'phonein', 23)}<span>${esc(t('clipMe'))}</span></button></div><div class="clipr" role="status" hidden></div>`;
function bindBox(b) {
  const q = s => b.querySelector(s), n = q('.words'), w = q('.noteW'), e = q('.noteE');
  const show = () => { draft = n.value; n.style.height = ''; if (n.value) n.style.height = Math.min(n.scrollHeight, 180) + 'px'; const v = n.value.trim(); w.disabled = e.disabled = !v && !LAY; w.textContent = t(isLink(v) ? 'openL' : 'write'); e.textContent = t(isLink(v) ? 'write' : 'writeE'); };
  const type = enter => { act('t' + n.value + (enter ? '\n' : '')); toast(t('written')); n.value = ''; show(); n.blur(); };
  n.value = draft; n.oninput = show; show();
  w.onclick = () => { buzz(); const v = n.value.trim(); if (!v) return n.focus(); if (isLink(v)) { openLink(v); n.value = ''; show(); n.blur(); } else type(false); };
  e.onclick = () => { buzz(); if (!n.value.trim()) return n.focus(); type(!isLink(n.value.trim())); };
  if (!q('[data-clip=in]')) return;      // the box alone
  q('[data-clip=in]').onclick = async () => {
    buzz(); if (!host.clip.read) return pasteHere(b);
    let v; try { v = await host.clip.read(); } catch (x) { return pasteHere(b); }      // the phone said no, and by hand it still goes
    if (v) toPc(b, v); else toast(t('clipOwn'), true);
  };
  fromPc(q('[data-clip=out]'));
}
/* Only what is meant to scroll does: scrollIntoView would push the whole page as well. */
function inView(e) {
  const m = e.closest('.scroll,#sheetb'); if (!m) return;
  const r = e.getBoundingClientRect(), q = m.getBoundingClientRect(), low = Math.min(q.bottom, $('deck').contains(document.elementFromPoint(r.left + r.width / 2, q.bottom - 9)) ? $('deck').getBoundingClientRect().top : 9999) - 26;
  if (r.top < q.top) m.scrollTop += r.top - q.top - 12; else if (r.bottom > low) m.scrollTop += Math.min(r.bottom - low, Math.max(0, r.top - q.top - 12));
}
/* Without https no page may look into the phone's clipboard. It only gets what is pasted into it: so the box becomes the place for that, for pictures too,
   and what comes in goes on to the PC at once. */
function pasteHere(b) {
  const n = b.querySelector('.words'), d = document.createElement('div'); let over = false;
  const seen = () => requestAnimationFrame(() => inView(d)), end = v => { if (over) return; over = true; visualViewport.removeEventListener('resize', seen); const typed = d.innerText.trim(); d.blur(); d.remove(); if (v) toPc(b, v); else if (typed) { n.value = typed; n.oninput(); } };
  d.className = 'drop'; d.contentEditable = 'true'; d.spellcheck = false; d.setAttribute('role', 'textbox'); d.setAttribute('aria-label', d.dataset.say = t('clipHere'));
  d.addEventListener('paste', e => {
    e.preventDefault(); const c = e.clipboardData, s = c.getData('text/plain') || c.getData('text/uri-list'), f = [...c.files].find(x => x.type.startsWith('image/'));
    if (f && (!s || isLink(s))) end({ picture: f }); else if (s) end({ text: s }); else toast(t('clipOwn'), true);      // a picture out of a web page brings its address along
  });
  d.addEventListener('input', e => { if ((e.data || '').length > 1 && d.innerText.trim().length > 1) end({ text: d.innerText.trim() }); });      // Android's keyboards have a clipboard of their own and type what is chosen there, all at once
  d.addEventListener('blur', () => setTimeout(end, 250));
  b.querySelector('.note2').append(d); d.focus({ preventScroll: true });
  // The keyboard comes up in a moment, sooner or later, and leaves little room. The box has to be in it.
  seen(); visualViewport.addEventListener('resize', seen); setTimeout(seen, 600);
}
const TEXT = 1, PICTURE = 20, big = (size, most) => size > most * 1048576 && { why: 'big', size };      // in MB, as in clip.rs
const tooBig = size => toast(t('clipBig', weight(size)), true);
/* Every program on the PC understands a PNG. A photo is made smaller until it fits. */
async function asPng(f) {
  if (f.type === 'image/png' && !big(f.size, PICTURE)) return f;
  const p = await createImageBitmap(f); let k = Math.min(1, 4096 / Math.max(p.width, p.height));
  for (;; k *= .7) {
    const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(p.width * k)); c.height = Math.max(1, Math.round(p.height * k)); c.getContext('2d').drawImage(p, 0, 0, c.width, c.height);
    const o = await new Promise(r => c.toBlob(r, 'image/png')); if (!o) throw Error('picture'); if (!big(o.size, PICTURE)) return o;
  }
}
async function toPc(b, v) {
  const r = b.querySelector('.clipr'); r.hidden = true;
  try {
    const body = v.picture ? await asPng(v.picture) : new Blob([v.text]), no = big(body.size, v.picture ? PICTURE : TEXT); if (no) throw no;
    await way.post('/clip?k=' + (v.picture ? 'i' : 't'), body);
  } catch (e) { if (e.why === 'big' && e.size) tooBig(e.size); else toast(t('clipNo'), true); return; }
  buzz(); const link = !v.picture && isLink(v.text) && v.text.trim(); v = null;
  r.innerHTML = `<span>${icon('check', 20)}${esc(t('clipOn'))}</span>${link ? `<button class="btn">${esc(t('openL'))}</button>` : ''}<button class="btn main">${esc(t('clipPut'))}</button>`; r.hidden = false; inView(r);
  if (link) r.querySelector('.btn').onclick = () => { buzz(); openLink(link); r.hidden = true; };
  r.querySelector('.main').onclick = () => { buzz(); act('kc,v'); r.hidden = true; };
}
/* The PC is asked when the finger comes down, so that its answer is there when the finger lifts: only at that moment a page may put something on the
   phone's clipboard. If it takes longer, or if it is a picture without https, what came is shown and one more tap takes it. */
function fromPc(e, sure) {
  let asked = null;
  const go = () => {
    const p = { v: null }; p.all = way.get('/clip' + (sure ? '?sure=1' : '')).then(a => {
      const u = new Uint8Array(a), k = String.fromCharCode(u[0]), rest = u.subarray(1);
      return p.v = k === 't' ? { k, text: new TextDecoder().decode(rest) } : k === 'i' ? { k, picture: new Blob([rest], { type: 'image/png' }) } : k === 'b' ? { k, size: +new TextDecoder().decode(rest) } : k === 'f' ? { k, id: new TextDecoder().decode(rest) } : { k };
    }, () => p.v = { k: '' }); return p;
  };
  e.addEventListener('touchstart', () => { asked = go(); }, { passive: true }); e.addEventListener('touchcancel', () => { asked = null; });
  e.onclick = async () => {
    buzz(); const p = asked || go(); asked = null; const v = p.v || await p.all;
    if (v.text || v.picture) { if (await host.clip.write(v)) { if (sure) chosen(); toast(t('clipGot')); } else shown(v); return; }
    if (v.k === 's') return isSecret();
    if (v.k === 'f' && v.id) { if (sure) closeSheet(); return fromClip(v.id); }
    if (v.k === 'b') tooBig(v.size); else toast(t(v.k === 'n' || v.k === 't' ? 'clipNone' : v.k === 'f' ? 'clipFiles' : 'clipNo'), true);
  };
}
const isSecret = () => sheet(() => `<h2>${esc(t('clipSecT'))}</h2><p>${esc(t('clipSecB'))}</p><div class="acts"><button class="btn" id="no">${esc(t('cancel'))}</button><button class="btn main" id="ok">${esc(t('clipYes'))}</button></div>`, () => { $('no').onclick = () => chosen(); fromPc($('ok'), true); }, null, 'secret');
function shown(v) {
  const u = v.picture && URL.createObjectURL(v.picture);
  sheet(() => `<h2>${esc(t('clipShow'))}</h2>${u ? `<p>${esc(t('clipPic'))}</p><img class="got" src="${u}" alt="">` : '<textarea class="got" readonly rows="5"></textarea>'}<button class="btn main wide" id="ok">${esc(t(u ? 'done' : 'copy'))}</button>`, b => {
    if (!u) b.querySelector('.got').value = v.text;
    $('ok').onclick = async () => { buzz(); if (u) return chosen(); if (await host.clip.write(v)) { chosen(); toast(t('clipGot')); } else { const g = $('sheetb').querySelector('.got'); g.focus(); g.select(); } };
  }, () => { if (u) URL.revokeObjectURL(u); v = null; setTimeout(() => { if (!app.classList.contains('sheet')) $('sheetb').textContent = ''; }, 400); }, 'shown');      // nothing of it stays in the page
}
/* From the typing bar */
const clipSheet = () => sheet(() => `<h2>${esc(t('clip'))}</h2>${boxHtml()}${clipHtml()}`, bindBox, () => drawMore(), 'clip');
