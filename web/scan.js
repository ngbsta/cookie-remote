/* ---- the QR code of a PC, read by this page itself ----
   The camera of a phone opens the code in a browser, and an icon on the home screen never hears of it. Here the page looks for itself, so whoever is in the icon stays there.
   There are two ways, because no phone has both for certain: the camera in the page, and a photo that the phone takes with its own. Some iPhones show an icon nothing but black where the
   first one should be, and somebody may have said no to it. No picture leaves the phone: it is looked through and forgotten. `open(f)`: f gets the invitation, as it stands behind #i= in the
   link. It needs https, so there is nothing of this at the address at home. What reads the code is qr.js. */
const scan = (() => {
  const SIZE = { width: { ideal: 1920 }, height: { ideal: 1080 } };
  let box = null, hears = null, stream = null, turn = 0, shot = 0, calm = 0, paper = null;      // shot: 1 while the phone's own camera is open, 2 while its photo is looked through
  const rest = ms => new Promise(r => setTimeout(r, ms)), quiet = s => { if (s) for (const x of s.getTracks()) x.stop(); }, halt = () => { quiet(stream); stream = null; $('scanv').srcObject = null; };
  /* What is said below the picture. passes: only for a moment. */
  const say = (k, passes) => { clearTimeout(calm); const s = t(k); if ($('scanp').textContent !== s) $('scanp').textContent = s; if (passes) calm = setTimeout(say, 6000, 'qrB'); };

  /* The text of the code in a part of a picture, "" if there is none. size: how many points the longer side of it gets here. ms: how long one may look for it. */
  function read(pic, x, y, w, h, size, ms) {
    try {
      const k = size / Math.max(w, h), W = Math.round(w * k), H = Math.round(h * k); paper = paper || document.createElement('canvas'); if (paper.width !== W || paper.height !== H) { paper.width = W; paper.height = H; }
      const c = paper.getContext('2d', { willReadFrequently: true }); c.drawImage(pic, x, y, w, h, 0, 0, W, H); return QR.decodeQR(c.getImageData(0, 0, W, H), { effort: Infinity, timeLimit: ms });
    } catch (e) { return ''; }      // that is how it says that there is none
  }
  /* An invitation is what this is about. With any other code it goes on looking. */
  function heard(s) {
    const i = /#i=([\w-]+)/.exec(s); if (i) { const f = hears; close(); f(i[1]); return true; }
    if (s) say('qrNo', true); return false;
  }

  /* So close that a code would fill the picture no phone sees sharply. So the picture comes nearer instead, where the camera can do that. */
  const near = async eye => { try { const z = eye.getCapabilities().zoom; if (z && z.min <= 2 && z.max >= 2) await eye.applyConstraints({ ...SIZE, advanced: [{ zoom: 2 }] }); } catch (e) {} };
  /* The camera in the page. word: what there is to say first, if not how it goes. */
  async function look(word) {
    const mine = ++turn; halt(); say(word || 'qrB', !!word); let s = null;
    try { s = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: 'environment', ...SIZE } }); } catch (e) {}
    if (mine !== turn) return quiet(s);
    box.classList.toggle('blind', !s); $('scanc').classList.toggle('main', !s); if (!s) return say(word || 'qrOff');
    const v = $('scanv'); stream = s; v.srcObject = s; v.play().catch(() => {}); near(s.getVideoTracks()[0]);
    // The middle of the picture, and every third time only the middle of that, twice as large: for a code that is small in there.
    for (let n = 1; mine === turn; n++) {
      const w = v.videoWidth, h = v.videoHeight, all = Math.min(w, h), a = n % 3 ? all : all / 2;
      if (all && v.readyState > 1 && heard(read(v, (w - a) / 2, (h - a) / 2, a, a, Math.min(all, 1080), 40))) return;
      await rest(90);
    }
  }

  /* The phone's own camera. It only gets going if this page lets go of it first. */
  function photo() { turn++; halt(); shot = 1; $('scani').value = ''; $('scani').click(); }
  async function shown() {
    const f = $('scani').files[0], mine = ++turn; halt(); if (!f) return none(); shot = 2; say('trying'); const u = URL.createObjectURL(f), p = new Image(); let s = '';
    try { await new Promise((ok, no) => { p.onload = ok; p.onerror = no; p.src = u; }); await rest(50); if (mine === turn) s = read(p, 0, 0, p.naturalWidth, p.naturalHeight, Math.min(3000, Math.max(p.naturalWidth, p.naturalHeight)), 2500); } catch (e) {}
    URL.revokeObjectURL(u); if (mine !== turn || heard(s)) return; shot = 0; look(s ? 'qrNo' : 'qrNone');
  }
  const none = () => { if (box && shot === 1) { shot = 0; look(); } };
  // Whoever goes elsewhere takes the camera along. With a photo that comes back there is word of it, only an older iPhone does not say if there is none.
  document.addEventListener('visibilitychange', () => { if (!box || shot === 2) return; if (document.hidden) { turn++; halt(); } else if (shot) setTimeout(none, 1500); else look(); });

  function close() { turn++; clearTimeout(calm); if (!box) return; halt(); box.remove(); box = hears = null; if (paper) paper.width = paper.height = 0; }
  function open(f) {
    close(); hears = f; shot = 0; box = document.createElement('div'); box.id = 'scan'; for (const [k, v] of [['role', 'dialog'], ['aria-modal', 'true'], ['aria-label', t('qr')], ['aria-describedby', 'scanp']]) box.setAttribute(k, v);
    box.innerHTML = `<video id="scanv" autoplay muted playsinline disableremoteplayback></video><i id="scanf"></i><div id="scanb"><p id="scanp" role="status"></p><button class="btn" id="scanc">${esc(t('qrPic'))}</button><button class="btn" id="scanx">${esc(t('askStop'))}</button><input id="scani" type="file" accept="image/*" capture="environment" hidden></div>`;
    $('app').append(box); $('scanv').muted = true; $('scanc').onclick = photo; $('scanx').onclick = close; $('scani').onchange = shown; $('scani').oncancel = none; box.onkeydown = e => { if (e.key === 'Escape') close(); };
    $('scanx').focus({ preventScroll: true }); look();
  }
  return { open, close };
})();
