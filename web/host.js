/* ---- what only the browser around this page can do ----
   Keeping things, the tick under the finger, keeping the screen on, choosing files, the home screen. Nothing else in the page asks the
   browser for any of it, so an app that shows the same page only has to bring its own version of this file. */
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} },
};
const host = (() => {
  const ua = navigator.userAgent, pad = /iPad/.test(ua) || (/Mac/.test(navigator.platform) && navigator.maxTouchPoints > 1), droid = /Android/.test(ua);
  const home = navigator.standalone === true || ['standalone', 'fullscreen'].some(m => matchMedia(`(display-mode: ${m})`).matches);
  // Browsers tell neither the name of a phone nor the model of an iPhone. An Android tablet leaves out the word "Mobile".
  const kind = pad ? 'iPad' : /iPhone|iPod/.test(ua) ? 'iPhone' : droid ? 'Android' : '';
  // The version in the name of the browser no longer changes, so iOS 26 is known by something only it can do.
  document.documentElement.classList.toggle('home', home); document.documentElement.classList.toggle('i26', CSS.supports('-webkit-touch-callout', 'none') && CSS.supports('anchor-name', '--a'));
  let film = null, want = false;
  const play = () => film.play().catch(() => {});      // refused without a touch: the next one tries again
  for (const k of ['touchend', 'click']) document.addEventListener(k, () => { if (want && film && film.paused) play(); }, { passive: true });
  return {
    kind, home, ios: pad || kind === 'iPhone', tablet: pad || (droid && !/Mobile/.test(ua)),
    /* A tick under the finger. iOS 18 and later gives one when a hidden switch flips. */
    tick() {
      const a = document.activeElement, box = $('hapt').firstElementChild;
      if (a && a !== box && a.matches('input,textarea')) return;   // it would take the keyboard away
      try { $('hapt').click(); if (document.activeElement === box) { box.blur(); if (a && a.matches('[role=slider]')) a.focus({ preventScroll: true }); } } catch (e) {}
    },
    /* Keeps this phone awake. A plain http page may not ask for that. iOS does stay awake while a film with a sound track plays, so a silent
       one does. "ambient" lets music on the phone play on. */
    awake(yes) {
      want = yes;
      if (!yes) { if (film) film.pause(); return; }
      if (!film) {
        film = document.createElement('video'); film.id = 'film'; film.setAttribute('playsinline', ''); film.setAttribute('disableremoteplayback', ''); film.tabIndex = -1;
        film.src = 'data:video/mp4;base64,%WAKE%';
        film.addEventListener('timeupdate', () => { if (film.currentTime > 34) film.currentTime = 1; });
        film.addEventListener('pause', () => { if (want && !document.hidden) setTimeout(() => { if (want) play(); }, 300); });
        document.body.appendChild(film);
      }
      try { if (navigator.audioSession) navigator.audioSession.type = 'ambient'; } catch (e) {}
      play();
    },
    /* Photos or any files, as a list. */
    pick(photo) {
      return new Promise(done => {
        const i = document.createElement('input'); i.type = 'file'; i.multiple = true;
        if (photo) i.accept = 'image/jpeg,image/png,image/gif,image/webp,video/mp4,video/quicktime';   // naming the types makes iOS turn HEIC into JPEG
        i.onchange = () => done([...i.files]); i.click();
      });
    },
    /* The whole screen for the picture of the PC, where the browser gives it away. */
    full(yes) {
      try { const d = document.documentElement; if (!yes) { if (document.fullscreenElement) document.exitFullscreen(); } else if (d.requestFullscreen && !home && !document.fullscreenElement) d.requestFullscreen().catch(() => {}); } catch (e) {}
    },
  };
})();
