/* ---- typing with the phone's own keyboard ----
   What is typed stays in the field, so the keyboard can correct it. After every change the common beginning with the old text is
   kept, the rest is deleted on the PC and typed again: there the caret is always at the end of what was typed here. */
/* Between an ordinary field and the keyboard Chrome on Android lays a strip of its own for passwords, cards and addresses, and our keys disappear below it. A field that may
   hold many lines has no such strip, and what "autocomplete" switches off there are the corrections too. So there it is one, and looks as if it had a single line. */
if (host.droid) { const a = $('tc'), b = document.createElement('textarea'); for (const { name, value } of a.attributes) if (name !== 'type' && name !== 'autocomplete') b.setAttribute(name, value); b.rows = 1; a.replaceWith(b); }
const fc = $('tc'), fp = $('tp'), hintE = $('tph');
const ZW = '\u200B'.repeat(8), PAD = ZW + ' ';     // catches Backspace in an empty field; the space makes iOS see a new word
const cut = window.Intl && Intl.Segmenter ? new Intl.Segmenter() : null;
const units = s => cut ? Array.from(cut.segment(s), x => x.segment) : Array.from(s);
const tidy = s => s.replace(/[\u200B\uFFFC]/g, '').replace(/\u00A0|\s*[\r\n]\s*/g, ' ').replace(/[\u2018\u2019]/g, "'").replace(/[\u201C\u201D]/g, '"').normalize('NFC');
let typed = '', midWord = false, enterT = 0, swap = false;
/* Before 124 Chrome on Android does not tell the keyboard when the page lets go of a word in the middle, after a click for example. The keyboard goes on with all of it: `held` is that word. */
const deaf = host.droid && host.chrome < 124;
let word = '', held = '';

function setTyped(b) {
  typed = b; if (deaf && midWord && !b) held = word;
  const f = S.corr ? fc : fp, end = () => { try { f.setSelectionRange(f.value.length, f.value.length); } catch (e) {} };
  if (f.value !== PAD + b) {
    f.value = PAD + b; end();
    // Chrome on Android goes on with its own idea of the caret when this returns: one place too far left after a Backspace.
    if (host.droid) setTimeout(() => { if (typed === b && document.activeElement === f) end(); });
  }
  hintE.classList.toggle('has', !!b);
}
const forget = () => { if (typed || (S.corr ? fc : fp).value !== PAD) setTyped(''); };
function sendEnter() { if (!enterT) return; clearTimeout(enterT); enterT = 0; send('k,enter'); forget(); }
/* A click, an arrow or a shortcut may have moved the caret on the PC: stop tracking, or a correction would delete the wrong text. */
on.moved = () => { sendEnter(); forget(); };

const BYNAME = { '+': 'plus', '-': 'minus', ' ': 'space' };
function changed(f) {
  if (!live) { forget(); return; }                  // never reached the PC, so there is nothing to correct there
  const v = f.value; let old = typed;
  let gone = 0, body;
  if (v.startsWith(PAD)) body = tidy(v.slice(PAD.length));
  else if (old) body = tidy(v).replace(/^ /, '');   // everything was selected and replaced
  else if (v === ZW + '. ') body = ' ';             // the double-space full stop, tricked by our own space
  else {
    // Something of the padding is gone, and each of its letters stands for one on the PC. Its space may still be there, behind the caret and whatever came in before it.
    let p = 0; while (p < ZW.length && v[p] === ZW[p]) p++;
    const own = v.endsWith(' ') && f.selectionStart === v.length - 1;
    gone = Math.min(8, ZW.length - p + !own); body = tidy(own ? v.slice(p, -1) : v.slice(p));
  }
  if (held && (body || gone)) { if (!gone && !old && midWord && body.startsWith(held) && body !== held) typed = old = held; held = ''; }
  const a = units(old), b = units(body);
  let p = 0; while (p < a.length && p < b.length && a[p] === b[p]) p++;
  const back = gone || a.length - p, add = b.slice(p).join('');
  if (!back && !add) { if (body !== old || !v.startsWith(PAD)) setTyped(body); return; }
  if (mods.size) {
    if (back) send('k' + takeMods() + ',back');
    else for (const c of add) send('k' + takeMods() + ',' + (BYNAME[c] || c.toLowerCase()));
    setTyped(''); return;
  }
  if (back && add) send('r' + back + ',' + add);
  else if (add) send('t' + add);
  else for (let i = 0; i < back; i++) send('k,back');
  if (enterT) { sendEnter(); return; }              // the next key would have sent it already, so this is the correction Enter brought along
  if (!S.corr) { setTyped(''); return; }
  typed = body; hintE.classList.toggle('has', !!body);
  if (!v.startsWith(PAD)) setTyped(body);
  else if (body.length > 400 && body.endsWith(' ')) setTyped(body.slice(body.indexOf(' ', body.length - 120) + 1));
}
/* Keyboards for Japanese, Chinese and Korean put a word together first and change it several times: that is sent when it is done. Android's keyboards
   treat every word like that, also in languages where each letter counts at once. So there only the scripts decide. */
const PIECES = /[\u1100-\u11ff\u3040-\u30ff\u3130-\u318f\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff]/;
function unfinished(f) {
  if (!midWord || !host.droid) return midWord;
  const v = f.value.slice(PAD.length); let p = 0; while (p < typed.length && v[p] === typed[p]) p++;
  return PIECES.test(v.slice(p));
}
const isEnter = e => e.key === 'Enter' || e.keyCode === 13;
/* Chrome on Android does not always press a key at the end of a line: it may also want to put that end into the field, as a letter. */
function line() { if (enterT) sendEnter(); else if (mods.size) key('enter'); else { send('k,enter'); forget(); } }
/* Keys that only a real keyboard has, one next to a tablet for example. They are meant for the PC, not for the field here. */
const FAR = { Escape: 'esc', Tab: 'tab', ArrowLeft: 'left', ArrowUp: 'up', ArrowDown: 'down', ArrowRight: 'right', Home: 'home', End: 'end', PageUp: 'pgup', PageDown: 'pgdn', Delete: 'del' };
[fc, fp].forEach(f => {
  f.addEventListener('compositionstart', () => { midWord = true; });
  f.addEventListener('compositionend', () => { midWord = false; changed(f); });
  f.addEventListener('input', e => {
    if (e.isComposing) { midWord = true; word = e.data || ''; }
    // The end of a line, and nothing that came in together with it
    const v = f.value, body = host.droid && /^[^\n]*\n$/.test(v) && tidy(v.slice(PAD.length, -1));
    if (body !== false && (body === typed || !body.startsWith(typed))) { f.value = v.slice(0, -1); midWord = false; changed(f); line(); } else if (!unfinished(f)) changed(f);
  });
  /* Phones correct the last word when Enter is pressed, but only if the page lets the key through. So Enter waits for that: a
     moment after it came up again, or until the next key. The field itself has only one line, there is nothing to undo in it. */
  f.addEventListener('keydown', e => {
    if (!isEnter(e)) {
      sendEnter(); if (!FAR[e.key] || midWord || e.isComposing) return;
      e.preventDefault(); act('k' + [...new Set([...takeMods(), ...(e.ctrlKey ? 'c' : ''), ...(e.altKey ? 'a' : ''), ...(e.shiftKey ? 's' : '')])].join('') + ',' + FAR[e.key]); return;
    }
    if (midWord || e.isComposing) return;
    if (mods.size) { e.preventDefault(); key('enter'); return; }
    sendEnter(); enterT = setTimeout(sendEnter, 160);
  });
  f.addEventListener('keyup', e => { if (enterT && isEnter(e)) { clearTimeout(enterT); enterT = setTimeout(sendEnter, 40); } });
  f.addEventListener('beforeinput', e => { if (e.inputType === 'insertLineBreak' || e.inputType === 'insertParagraph') e.preventDefault(); else if (host.droid && e.data === '\n') { e.preventDefault(); line(); } });
  f.addEventListener('focus', () => { midWord = false; held = ''; setTyped(''); app.classList.add('typing'); });
  f.addEventListener('blur', () => { if (!swap) { app.classList.remove('typing'); if (on.typed) on.typed(false); } });
});
const typing = () => document.activeElement === fc || document.activeElement === fp;
function showCorr() { app.classList.toggle('corr', S.corr); hintE.textContent = t(S.corr ? 'type' : 'typeP'); $('bcorr').setAttribute('aria-pressed', S.corr); }
/* With corrections off nothing may be suggested either. Android's keyboards only leave a field alone that is made for passwords. */
if (host.droid) { fp.type = 'password'; fp.autocomplete = 'one-time-code'; }      // and one that nobody wants to remember
/* The field has to be visible before it gets the focus, or iOS will not offer corrections. */
function openType() { if (LAY) closeSheet(); showCorr(); app.classList.add('typing'); setTyped(''); (S.corr ? fc : fp).focus({ preventScroll: true }); if (on.typed) on.typed(true); }
function closeType() { if (typing()) document.activeElement.blur(); app.classList.remove('typing'); }
/* Runs when the finger lifts (iOS opens the keyboard only then) and never takes the focus away. A finger that slid away meant something else. */
function release(e, fn, slip = 40) {
  let last = 0, x = 0, y = 0;
  e.addEventListener('touchstart', v => { v.preventDefault(); const c = v.changedTouches[0]; x = c.clientX; y = c.clientY; e.classList.add('dn'); }, { passive: false });
  e.addEventListener('touchend', v => { v.preventDefault(); const c = v.changedTouches[0]; e.classList.remove('dn'); last = now(); if (Math.hypot(c.clientX - x, c.clientY - y) < slip) fn(); }, { passive: false });
  e.addEventListener('touchcancel', () => e.classList.remove('dn'));
  e.addEventListener('mousedown', v => v.preventDefault());
  e.addEventListener('click', () => { if (now() - last > 700) fn(); });
}
release($('bkb'), () => typing() ? closeType() : openType());
release($('bkbx'), closeType);
release($('bclip'), () => { buzz(); clipSheet(); });
/* It is remembered, and it sits next to the button that closes the keyboard: so it says what it did, and only a real tap counts. */
release($('bcorr'), () => { S.corr = !S.corr; save(); swap = true; showCorr(); (S.corr ? fc : fp).focus({ preventScroll: true }); swap = false; setTyped(''); toast(t(S.corr ? 'corrOn' : 'corrOff')); }, 14);
$('typef').addEventListener('touchstart', e => { if (![fc, fp].includes(e.target) && !typing()) openType(); }, { passive: true });
