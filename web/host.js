/* ---- what only the browser around this page can do ----
   Where it stands, the tick under the finger, keeping the screen on, choosing files, the home screen. Nothing else in the page asks the
   browser for any of it, so an app that shows the same page only has to bring its own version of this file (and of store.js). */
const host = (() => {
  const ua = navigator.userAgent, pad = /iPad/.test(ua) || (/Mac/.test(navigator.platform) && navigator.maxTouchPoints > 1), droid = /Android/.test(ua);
  const chrome = +(/Chrome\/(\d+)/.exec(ua) || [])[1] || 0;
  const other = /CriOS|EdgiOS|FxiOS|OPT\//.test(ua), home = navigator.standalone === true || ['standalone', 'fullscreen'].some(m => matchMedia(`(display-mode: ${m})`).matches);
  // Browsers tell neither the name of a phone nor the model of an iPhone. An Android tablet leaves out the word "Mobile".
  const kind = pad ? 'iPad' : /iPhone|iPod/.test(ua) ? 'iPhone' : droid ? 'Android' : '';
  // The version in the name of the browser no longer changes, so iOS 26 is known by something only it can do.
  document.documentElement.classList.toggle('home', home); document.documentElement.classList.toggle('i26', CSS.supports('-webkit-touch-callout', 'none') && CSS.supports('anchor-name', '--a'));
  document.documentElement.classList.toggle('droid', droid);
  /* Android: something invisible that knows how high the page could be without the browser's own bars, and where the notch is. As long as the page has not the whole screen,
     what is missing to the height of the glass is what the phone keeps for itself, at the top and at the bottom. It is noted for both ways a phone can be held. */
  const probe = document.createElement('i'), kept = {}, px = k => parseFloat(getComputedStyle(probe)[k]) || 0, wide = () => innerWidth > innerHeight; let glass = [0, 0];
  const note = () => { if (document.fullscreenElement || !px('height')) return; kept[wide()] = [screen.height - px('height'), px('marginBottom')]; glass = [screen.width, screen.height].sort((a, b) => a - b); };
  probe.style.cssText = 'position:fixed;top:0;left:0;width:0;height:100lvh;visibility:hidden;padding:env(safe-area-inset-top,0px) env(safe-area-inset-right,0px) 0 env(safe-area-inset-left,0px);margin-bottom:env(safe-area-max-inset-bottom,0px)';
  if (droid) { let t = 0; const soon = () => { clearTimeout(t); t = setTimeout(note, 500); }; document.body.append(probe); note(); soon(); addEventListener('resize', soon); }      // on the way into the whole screen and out of it nothing is right
  // Another link that is opened in the tab in which this page stands only changes what comes after the #, and no browser loads the page again for that. What this page writes there itself is not heard here.
  addEventListener('hashchange', () => { if (/^#[imtk]=/.test(location.hash)) location.reload(); });
  let film = null, want = false, lock = null, gave = 0, asked = null;      // gave: when a file was handed to the browser last. asked: the whole screen, until the browser has answered
  const play = () => film.play().catch(() => {});      // refused without a touch: the next one tries again
  for (const k of ['touchend', 'click']) document.addEventListener(k, () => { if (want && film && film.paused) play(); }, { passive: true });
  return {
    /* Where this page stands: the address to knock at first, whether the PC there has sent this very page, and what the link carried. An app has the page
       itself, so `own` is false there, `at` is the PC it was connected to last or the one in the link, and it is never sent anywhere else. */
    page: {
      at: location.host, own: true, link: location.hash.slice(1),
      anew() { location.reload(); },
      go(to, link) { location.replace(to + '/#' + link); },
      /* What stays in the address goes along with "Add to Home Screen". */
      hold(link) { history.replaceState(history.state, '', location.pathname + '#' + link); },
      /* To the page that works everywhere, if this phone can reach it at all right now. */
      leave: to => fetch(to.split('#')[0], { mode: 'no-cors' }).then(() => location.replace(to)),
    },
    languages: (navigator.languages || [navigator.language]).map(l => l.slice(0, 2).toLowerCase()),
    /* Held sideways, with the upper end to the right. */
    turned: () => window.orientation === -90 || (screen.orientation || {}).angle === 270,
    kind, home, droid, chrome, ios: pad || kind === 'iPhone', tablet: pad || (droid && !/Mobile/.test(ua)),
    // Where the way to the home screen begins: Safari's own menu, that of another browser on an iPhone, Samsung's, or the three dots of all others.
    menu: pad || kind === 'iPhone' ? (other ? 'c' : '') : /SamsungBrowser/.test(ua) ? 's' : 'a',
    /* A tick under the finger. Android has a call for it, iOS 18 and later gives one when a hidden switch flips. */
    tick() {
      if (droid) { if (navigator.vibrate) navigator.vibrate(12); return; }
      const a = document.activeElement, box = $('hapt').firstElementChild;
      if (a && a !== box && a.matches('input,textarea,[contenteditable]')) return;   // it would take the keyboard away
      try { $('hapt').click(); if (document.activeElement === box) { box.blur(); if (a && a.matches('[role=slider]')) a.focus({ preventScroll: true }); } } catch (e) {}
    },
    /* Keeps this phone awake. A plain http page may not ask for that. Phones do stay awake while a film with a sound track plays, so a silent
       one does. "ambient" lets music on the phone play on. Android only counts a film that takes up some of the page. */
    async awake(yes) {
      want = yes;
      if (navigator.wakeLock) {
        if (!yes) { if (lock) lock.release().catch(() => {}); lock = null; } else if (!lock) try { lock = await navigator.wakeLock.request('screen'); lock.onrelease = () => { lock = null; }; if (!want) { lock.release(); lock = null; } return; } catch (e) {}
      }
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
    /* The phone's clipboard. Only a page with https may look into it (read is missing otherwise) or put a picture on it. Text goes everywhere, but on
       plain http only while a finger lifts. write says whether it worked. */
    clip: {
      read: window.isSecureContext && navigator.clipboard && navigator.clipboard.read && (async () => {
        for (const i of await navigator.clipboard.read()) {
          const p = i.types.find(x => x.startsWith('image/')), s = ['text/plain', 'text/uri-list'].find(x => i.types.includes(x));
          if (p) return { picture: await i.getType(p) }; if (s) { const v = await (await i.getType(s)).text(); if (v) return { text: v }; }
        }
        return null;
      }),
      async write(v) {
        if (window.isSecureContext && navigator.clipboard) try { await (v.picture ? navigator.clipboard.write([new ClipboardItem({ 'image/png': v.picture })]) : navigator.clipboard.writeText(v.text)); return true; } catch (e) {}
        if (v.picture) return false;
        const e = document.createElement('textarea'), was = document.activeElement, set = x => { x.clipboardData.setData('text/plain', v.text); x.preventDefault(); }; let ok = false;
        e.value = '-'; e.readOnly = true; e.style.cssText = 'position:fixed;left:0;top:0;opacity:0;font-size:16px;-webkit-user-select:text;user-select:text'; document.body.append(e); e.focus({ preventScroll: true }); e.setSelectionRange(0, 1);
        document.addEventListener('copy', set, true); try { ok = document.execCommand('copy'); } catch (x) {}
        document.removeEventListener('copy', set, true); e.remove(); if (was && was !== document.body) was.focus({ preventScroll: true }); return ok;
      },
    },
    /* Whether nobody can see this page right now, and a word whenever that changes. leaves: it is about to be put away. */
    hidden: () => document.hidden,
    seen(f) { document.addEventListener('visibilitychange', f); addEventListener('pageshow', e => { if (e.persisted) f(); }); },
    leaves(f) { addEventListener('pagehide', f); },
    /* Another network, or the first one after none. */
    moved(f) { addEventListener('online', f); const c = navigator.connection; if (c && c.addEventListener) c.addEventListener('change', f); },
    /* Faults that nobody caught: what the browser calls them, what it says, and where they were, as line and column with the names on the way there. */
    faults(f) {
      const where = e => (String(e && e.stack || '').match(/[^\s@(/]*[@(]?[^\s]*:\d+:\d+/g) || []).slice(0, 4).map(l => (l.match(/^(?:\w+:\/\/)?[^@(:]*/)[0].replace(/^(at|blob|http.*)$/, '') + ' ' + l.match(/\d+:\d+$|\d+:\d+(?=\)?$)/)[0]).trim()).join(' < ');
      addEventListener('error', e => { if (e.message) f(e.error && e.error.name || 'Error', e.error && e.error.message || e.message, where(e.error) || e.lineno + ':' + e.colno); });
      addEventListener('unhandledrejection', e => { const r = e.reason; if (r instanceof Error) f(r.name, r.message, where(r)); });
    },
    /* What this browser is, for the log on the PC. */
    agent: ua,
    /* Photos or any files, as a list. */
    pick(photo) {
      return new Promise(done => {
        const i = document.createElement('input'); i.type = 'file'; i.multiple = true;
        if (photo) i.accept = 'image/jpeg,image/png,image/gif,image/webp,video/mp4,video/quicktime';   // naming the types makes iOS turn HEIC into JPEG
        i.onchange = () => done([...i.files]); i.click();
      });
    },
    /* Files that came from the PC, into the place where this phone keeps such things. No page can put anything there by itself, and how it goes depends on the browser:
         hand(files)   the phone's own menu with the files in it, as in any other app. An iPhone has that, on a page with https, for somebody who has just tapped.
                       Promises "" if something was done with them, else "late" (the tap was too long ago), "no" (closed again), "never" (not with such files) or what the browser calls
                       it, if it does not want to. An iPhone may also say nothing at all, whatever was done in there: nobody may have to wait for it
         odd(file)     promises whether this is a film that the phone's own photos refuse, although its menu offers to put it there: nothing comes of that, and nobody says why
         put(file)     among the downloads. Everything but an iPhone does that. Promises when the next one may come: a browser that has something to ask forgets one while its question is up
         single(files) one at a time, each with a tap of its own, because the browser has a question for every one of them and loses a file when the next one begins meanwhile. Brave asks where
                       to put it and does not even take the focus away for that. Chrome without https asks whether to keep it, but for pictures, films and sound
         open(at)      the browser fetches it by itself from this address, and the page stays where it is. aside: that needs a window of its own, and so another name of the PC than the one of this page
         most          how many bytes a page may hold in its hands for one of the first two
         warns(way)    whether the browser may call it insecure, if it goes that way: "put", or "open", which never has https */
    keep: (() => {
      const safe = window.isSecureContext, apple = pad || kind === 'iPhone', aside = safe || (apple && home);
      // What the browser asks about a file ends the whole screen. If that happens while the page is still getting it, the browser never gives it again. So one waits for the other.
      const press = async (href, more) => { if (asked) await Promise.race([asked, new Promise(r => setTimeout(r, 2000))]); gave = Date.now(); const a = Object.assign(document.createElement('a'), { href, ...more }); document.body.append(a); a.click(); a.remove(); };
      /* As long as an iPhone has not said what became of its menu, it opens no other one for the window that asked, and there are times when it never says it. An empty window beside this
         one still gets one. It has to be there before the tap, so whenever all of them are waiting there is a new one. */
      const windows = [{ w: window }], spare = () => { if (windows.some(x => !x.waits)) return; const f = document.createElement('iframe'); f.className = 'aside'; f.tabIndex = -1; f.setAttribute('aria-hidden', 'true'); document.body.append(f); windows.push({ w: f.contentWindow }); };
      async function menu(files, left = 2) {
        const x = windows.find(x => !x.waits); let e = null; x.waits = true; try { const its = x.w.navigator.share({ files }); spare(); await its; } catch (why) { e = why; }
        if (e && e.name === 'InvalidStateError' && left) return menu(files, left - 1);      // it is waiting for something that this page knows nothing of
        x.waits = false; return e ? { AbortError: 'no', NotAllowedError: 'late' }[e.name] || `${e.name}: ${e.message}` : '';
      }
      return {
        aside, single: files => !apple && (!!navigator.brave || (chrome > 0 && !safe && files.some(f => !/^(image|video|audio)\//.test(f[2])))), most: apple ? 200 << 20 : 500 << 20, warns: way => !apple && chrome > 0 && (!safe || way === 'open'),
        hand: apple && safe && navigator.canShare && (files => navigator.canShare({ files }) ? menu(files) : Promise.resolve('never')),
        // VP9 and AV1, as films from YouTube have them, and HEVC with the name that ffmpeg gives it. What is in a film stands in its box "moov", at the beginning of the file or at its end.
        odd: apple && (async f => {
          if (/mp4|quicktime/.test(f.type)) for (let i = 0, n = 0; i + 16 <= f.size; i += n) {
            const h = new DataView(await f.slice(i, i + 16).arrayBuffer()); n = h.getUint32(0); if (n === 1) n = h.getUint32(8) * 2 ** 32 + h.getUint32(12); if (n < 8) break;
            if (h.getUint32(4) === 0x6d6f6f76) return /stsd[^]{12}(vp0[89]|av01|hev1)/.test(new TextDecoder('latin1').decode(await f.slice(i, i + Math.min(n, 1 << 23)).arrayBuffer()));
          }
          return false;
        }),
        put: !apple && (async file => {
          // The page loses the focus while a question is up: from the second file on, whether there may be several at once.
          const u = URL.createObjectURL(file), had = document.hasFocus(), t = Date.now(); let away = 0; await press(u, { download: file.name }); setTimeout(() => URL.revokeObjectURL(u), 120000);
          do { await new Promise(r => setTimeout(r, 350)); if (had && !document.hasFocus()) away = Date.now(); } while (away && Date.now() - away < 1500 && Date.now() - t < 90000);
        }),
        open(at) { press(at + (aside ? '?page=1' : apple ? '?keep=1' : ''), aside ? { target: '_blank', rel: 'noopener' } : {}); },
      };
    })(),
    /* The whole screen, without an address bar, where the browser gives it away: on Android with the first touch, and again after something else
       has ended it, such as unfolding the phone. Whoever leaves it on purpose keeps it like that. `close` is told when Back ends it, because then
       Back meant what lies on top. */
    full(close) {
      const d = document.documentElement; if (!droid || home || !d.requestFullscreen) return;
      let wish = true, was = 0, cover = false, left = 0; const file = () => Date.now() - gave < 30000, size = () => Math.min(screen.width, screen.height);      // the longer side is not the same in every browser with and without the bars
      // A moment later, when it is known whether this very touch has handed over a file. The next one will do then.
      document.addEventListener('touchend', () => setTimeout(() => {
        if (!wish || asked || document.fullscreenElement || Date.now() - gave < 2000) return;
        asked = d.requestFullscreen({ navigationUI: 'hide' }).then(() => { was = size(); cover = false; }, () => {}).finally(() => { asked = null; });
      }, 250), { passive: true });
      document.addEventListener('fullscreenchange', async () => {
        // A browser that asks something about a file, or opens it in another app, ends it as well, and nobody wanted that. That comes at once, or the page has no focus a moment later.
        const over = () => !document.fullscreenElement && !document.hidden && size() === was; if (!over() || cover || (file() && (navigator.brave || Date.now() - gave < 4000))) return;
        if (file()) for (let i = 0; i < 4; i++) { await new Promise(r => setTimeout(r, 300)); if (!over() || !document.hasFocus()) return; }
        wish = close() || file(); left = Date.now();      // a slow phone asks later than that
      });
      addEventListener('resize', () => { if (size() !== was && Date.now() - left < 3000) wish = true; });      // unfolded: some versions say that only afterwards
      // The same on a slow phone. And what ended while something else lay over the page is only heard of afterwards.
      const clear = () => setTimeout(() => { if (document.fullscreenElement) cover = false; }, 3000); addEventListener('focus', clear); addEventListener('blur', () => { if (file()) wish = cover = true; });
      document.addEventListener('visibilitychange', () => { if (!document.hidden) return clear(); cover = true; if (file()) wish = true; });
    },
    /* How much of the page a keyboard leaves free, if the browser says `h`. While the page has the whole screen Chrome on Android gets that wrong: it takes the phone's own bar at
       the bottom off the height of the keyboard, although the page reaches below that bar, and before version 159 it says nothing of the strip for passwords and cards that it lays
       over the keyboard for every field with a single line. At times it makes the page itself shorter by one of them, and then that part is accounted for.
       Measured on Android 13 to 16, with gestures and with three buttons, with the engines of Chrome 109 to 159. */
    free(h) {
      if (!droid || !document.fullscreenElement || chrome < 120) return h;
      const w = wide(), notch = Math.max(24, px('paddingTop'), px('paddingLeft'), px('paddingRight')), bar = w => kept[w] && Math.min(56, Math.max(kept[w][1], kept[w][0] - (w ? 24 : notch))), other = bar(!w) ?? 24, a = document.activeElement;
      // Not seen this way round yet: when a phone is turned its three buttons go to the side, and only the line for the gestures stays at the bottom.
      const turned = glass[0] > 599 ? other : w ? other > 36 ? 0 : other : other < 12 ? 48 : other;
      return h - Math.max(0, Math.ceil((bar(w) ?? turned) + (chrome < 159 && a && a.tagName === 'INPUT' ? 48 : 0) - Math.max(0, glass[+!w] - innerHeight)) + 1);
    },
    /* The Back button of Android. close() closes what lies on top and says whether there was anything; if not, warn() is called and the next press
       leaves. The entry in the history that catches the press is made with a touch: Chrome passes over one that nobody asked for. */
    back(close, warn) {
      if (!droid) return;
      const arm = () => { if (!(history.state || {}).cookimote) history.pushState({ cookimote: 1 }, ''); };
      document.addEventListener('touchend', arm, { passive: true });
      addEventListener('popstate', () => { if (close()) arm(); else warn(); });
    },
  };
})();
