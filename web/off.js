/* ---- the screen while there is no connection ----
   There is one, and two places where it is seen: the page that comes from the PC, and the little page on the internet as long as that one is not here (door/). Both show it with this file,
   off.html and off.css. It says what is the matter, leads to every PC that this phone knows and to a new connection. Nobody is ever left without a button.
   What can be done depends on where it stands. `off.at` is told by whoever uses it, and what is missing there is left out:
     name()           what the PC is called, "" if nobody knows yet
     pcs()            all that this phone knows, the one that was used last first: [{ id, name, used, gone, me }]
     look(id)         promises whether one of them is there: true, false, or null if that cannot be found out
     home()           the PC's address at home
     turn(why, more)  shows another reason. Goes through whoever uses this, as there is more on the page than this screen
     rest()           nothing may try to connect by itself now: somebody types, or waits for an answer
     again()          tries to connect now
     to(id)           connects to another PC
     meet(digits)     promises to connect to the PC that shows these, or fails with { why, s }
     take(invitation) connects to the PC whose QR code says this. Only where a page may use the camera, see scan.js
     beg(tell)        asks the PC to let this phone in again, gives what takes that back. tell.wait(digits), tell.yes(), tell.no(why, ms)
     sized()          it has another size now
     alone            there is nothing else on the page. steady: it tries all the time. aside: a word of advice for a PC that is not there */
const off = (() => {
  /* title, text, and what can be done, in the order in which it stands there. What comes first is the main thing. */
  const WHY = {
    wait: ['wait', '', ''], late: ['wait', '', 'pcs new'], asks: ['askT', 'askB', 'stop'], pair: ['pairT', 'pairB', 'scan'],
    away: ['awayT', 'awayB', 'again:tryNow home pcs new'], ended: ['endedT', 'endedB', 'again:rejoin pcs new'], used: ['usedT', 'usedB', 'new pcs'],
    gone: ['goneT', 'goneB', 'beg new pcs'], refused: ['refusedT', 'refusedB', 'new pcs'],
    net: ['netT', 'netB', 'again home'], hub: ['hubT', 'hubB', 'again home'], busy: ['busyT', 'busyB', 'again home'], faroff: ['farOffT', 'farOffB', 'again home pcs new'],
    direct: ['directT', '', 'tips again home pcs new'], oldPc: ['oldT', 'oldPc', 'again pcs new'], oldPhone: ['oldT', 'oldPhone', 'again pcs new'], fake: ['fakeT', 'fakeB', 'again pcs new'],
    key: ['keyT', 'keyB', 'new'], ask: ['netAskT', 'netAskB', 'again'], blocked: ['waitT', '', 'again'], box: ['boxT', 'boxB', 'again'],
  }, SLEEPS = { sleep: 'sleepT', shut: 'shutT', again: 'againT' };
  let is = '', more = {}, was = '', drawn = '', seen = {}, rows = [], tries = 0, next = 0, clock = 0, slow = 0, busy = 0, empty = 0, bad = false;
  const me = { at: {}, get why() { return is; }, get more() { return more; }, get tries() { return tries; } }, note = s => { $('lostw').textContent = s; $('lostw').hidden = !s; };
  /* With the name of the PC. As long as nobody knows that, some texts have another form. */
  const named = k => { const n = me.at.name ? me.at.name() : ''; return !n && t(k + '0') !== k + '0' ? t(k + '0') : t(k, n || 'PC'); };
  const button = (k, label, look) => `<button class="btn${look}" data-do="${k}">${esc(t(label))}</button>`, tip = k => `<div class="tip"><b>${esc(t(k + 'T'))}</b><span>${esc(t(k + 'B'))}</span></div>`;

  /* ---- the PCs that this phone knows. Whether they are there is asked once for each, when the screen opens: every such question costs somebody a call ---- */
  const told = p => { const on = seen[p.id], at = p.used ? ago(p.used) : ''; return p.gone ? t('goneT') : on ? t('pcOn') : on === false ? at ? t('pcOffAt', at) : t('pcOff') : at ? t('pcAt', at) : ''; };
  const row = (p, i) => `<button class="dev${seen[p.id] === false ? ' no' : ''}" data-do="to" data-n="${i}"><i class="dk">${icon('pc', 21)}</i><span class="dn"><b>${esc(p.name || 'PC')}</b><span>${esc(told(p))}</span></span>${icon('right', 18)}</button>`;
  function look() {
    for (const p of rows.slice(0, 8)) if (!(p.id in seen)) { seen[p.id] = null; me.at.look(p.id).then(v => { seen[p.id] = v; const i = rows.findIndex(q => q.id === p.id), e = $('losto').querySelector(`.dev[data-n="${i}"]`); if (!e) return; e.classList.toggle('no', v === false); e.querySelector('.dn span').textContent = told(rows[i]); drawn = ''; }, () => {}); }
  }

  /* ---- all of it ---- */
  function show(why, m = {}) {
    clearTimeout(slow); if (why !== 'pair') scan.close(); if (why !== is) note(''); const sleeps = SLEEPS[why]; is = why; more = m; let [title, text, does] = WHY[sleeps ? 'away' : why] || WHY.away; does = does.split(' ').filter(Boolean); const goesOn = why === 'away' || !!sleeps;
    rows = does.includes('pcs') && me.at.pcs ? me.at.pcs().filter(p => why === 'used' || !p.me) : []; const can = { beg: !!me.at.beg, home: !!(me.at.home && me.at.home()), pcs: rows.length > 0, new: !!me.at.meet, scan: !!me.at.take };
    if (why === 'used' && !rows.length) text = 'usedNo'; if (why === 'gone' && !can.beg) text = 'goneNo';
    $('app').classList.toggle('out', why !== 'wait' || !!me.at.alone); $('lost').dataset.why = why; delete $('lost').dataset.hint;
    const calm = ['wait', 'late', 'asks', 'pair'].includes(why); if ($('lostc').dataset.c !== (calm ? 'ckl' : 'ckm')) $('lostc').innerHTML = cookie($('lostc').dataset.c = calm ? 'ckl' : 'ckm', 98);
    const say = (id, s) => { if ($(id).textContent !== s) $(id).textContent = s; }; say('lostt', named(title)); say('lostb', (sleeps ? t(sleeps) + '. ' : '') + (m.text || (text ? named(text) : ['wait', 'late'].includes(why) && me.at.name ? me.at.name() : '')));
    $('lostn').hidden = !m.n; $('lostn').innerHTML = m.n ? `<b aria-hidden="true">${esc(m.n)}</b><span class="hear">${esc([...m.n].join(' '))}</span>` : ''; if (m.note) note(m.note()); else if (goesOn && me.at.steady) note(t('trying'));
    const list = does.map(d => d.split(':')).filter(([d]) => can[d] !== false); if (!list.length && (!calm || why === 'late')) list.push(['again']);
    const html = list.map(([d, label], i) => {
      const main = d !== 'stop' && i === list.findIndex(x => x[0] !== 'tips') ? ' main' : '';
      return d === 'tips' ? tip('beside') + tip('else') : d === 'home' ? `<a class="btn" href="${esc(me.at.home())}">${esc(t('homeGo'))}</a>` : d === 'pcs' ? `<h2>${esc(t('pcs'))}</h2>` + rows.map(row).join('')
        : button(d, { again: label || 'retry', beg: 'beg', new: 'pairT', stop: 'askStop', scan: 'qr' }[d], main || (d === 'new' && i === list.length - 1 ? ' ghost' : ''));
    }).join('') + (why === 'pair' && m.back ? button('back', 'goBack', ' ghost') : '') + (goesOn && me.at.aside ? `<div class="tip"><span>${esc(t(me.at.aside))}</span></div>` : '');
    if (html !== drawn) { drawn = html; $('losto').innerHTML = html; $$('[data-do]', $('losto')).forEach(e => { e.onclick = () => DO[e.dataset.do](e.dataset.n); }); }
    const field = why === 'pair'; if ($('codef').hidden === field) { $('codef').hidden = !field; $('code').value = ''; fault(''); } if (field && m.fault) fault(t(m.fault));
    if (rows.length) look(); if (why === 'wait') slow = setTimeout(() => me.at.turn('late', m), 4000); if (me.at.sized) me.at.sized();
  }
  const DO = {
    again() { note(t('trying')); me.at.again(); }, to(i) { me.at.to(rows[i].id); }, stop() { more.stop(); },
    /* The keyboard only comes for somebody who has just tapped, so the field has it at once. Where there is the QR code to choose as well, it would only cover that. */
    new() { was = is; me.at.rest(); me.at.turn('pair', { back: true }); if (!me.at.take) $('code').focus({ preventScroll: true }); },
    /* What the QR code brings is an invitation, as if somebody had opened its link here. */
    scan() { scan.open(i => { me.at.turn('wait'); me.at.take(i); }); },
    back() { busy++; if (more.back.call) return more.back(); me.at.turn(was); if (/^(late|away|sleep|shut|again|net|hub|busy|direct|faroff|ask)$/.test(was)) me.at.again(); },
    beg() {
      me.at.rest(); me.at.turn('wait'); let over = false; const end = f => (...a) => { if (!over) { over = true; f(...a); } }, stop = end(() => { back_(); me.at.turn('gone'); });
      const back_ = me.at.beg({ wait: n => { if (!over) me.at.turn('asks', { n, stop }); }, yes: end(() => { me.at.turn('wait'); me.at.again(); }),
        no: end((why, ms) => { if (why === 'old') { was = 'gone'; me.at.turn('pair', { back: true }); } else if (why === 'late') me.at.turn('gone', { note: () => t('begLate', span(Math.max(1000, ms || 0))) }); else me.at.turn(why); }) });
    },
  };

  /* ---- the next attempt comes by itself. From afar each one costs somebody a call, so they come less and less often, until something changes or somebody asks for one. The first
     one comes soon: a network that has just come back often needs a moment. That there is no direct way does not change by itself, only with the network, and then nobody waits ---- */
  function later(go) {
    clearTimeout(clock); next = Date.now() + (is === 'direct' ? 30 : [1.2, 4, 8, 15, 30][tries++] || 60) * 1000;
    const step = () => { const ms = next - Date.now(), shows = is === 'away' || is in SLEEPS; if (ms <= 0) { if (shows) note(t('trying')); if (!document.hidden) go(); return; } if (shows) note(t('nextTry', t('secs', Math.ceil(ms / 1000)))); clock = setTimeout(step, ms % 1000 || 1000); }; step();
  }

  /* ---- the six digits. With the last one it tries by itself ---- */
  const fault = (s, calm, quiet) => { const e = $('codee'); bad = false; e.textContent = s; e.classList.toggle('calm', !!calm); if (!quiet) $('losth').textContent = calm ? '' : s; };
  async function enter(d) {
    const mine = ++busy, over = () => mine !== busy || is !== 'pair', f = $('code'); f.blur(); f.readOnly = true; fault(t('trying'), true); let e = null;
    try { await me.at.meet(d); } catch (x) { e = x || {}; }
    if (mine === busy) f.readOnly = false; if (!e || over()) return;
    // Nobody is there who shows this code. Most likely it is a slip or too old. If the next one leads nowhere either, the PC cannot be found this way: it has no internet, or an older version.
    empty = e.why === 'empty' ? empty + 1 : 0; if (e.why !== 'wait') { fault(t({ far: 'codeFar', net: 'netT', hub: 'hubT', busy: 'busyT' }[e.why] || (empty > 1 ? 'codeFar' : 'codeNo'))); bad = true; return; }
    // Nobody has looked at these digits yet. So once the time is over they are tried by themselves.
    const end = Date.now() + e.s * 1000, step = first => { if (over() || f.value.replace(/\D/g, '') !== d) return; const s = Math.ceil((end - Date.now()) / 1000); if (s <= 0) return enter(d); fault(t('codeWait', s), false, !first); setTimeout(step, 1000); }; step(true);
  }
  $('code').addEventListener('input', e => { const f = e.target, d = f.value.replace(/\D/g, '').slice(0, 6); f.value = d.length > 3 ? d.slice(0, 3) + ' ' + d.slice(3) : d; fault(''); if (d.length === 6) enter(d); });
  $('code').addEventListener('focus', e => { if (bad) e.target.value = ''; });      // what was wrong is gone as soon as somebody touches the field
  $('codef').addEventListener('submit', e => { e.preventDefault(); const d = $('code').value.replace(/\D/g, ''); if (d.length === 6 && !$('code').readOnly) enter(d); });

  return Object.assign(me, {
    show, later, note,
    /* What the browser may be asking right now, which nobody understands without a word about it. */
    hint(k) { if (is !== 'wait' && is !== 'late') return; $('lostb').textContent = t(k); $('lost').dataset.hint = k; },
    /* Somebody asked for the next attempt, or something has changed: no more waiting. */
    soon() { tries = 0; clearTimeout(clock); }, stop() { clearTimeout(clock); clearTimeout(slow); scan.close(); busy++; rows = []; },
    /* It gives way. With `on` there is a connection, and the next time everything is asked anew. */
    hide(on) { clearTimeout(slow); scan.close(); is = drawn = ''; more = {}; $('app').classList.remove('out'); note(''); if (on) { clearTimeout(clock); tries = 0; seen = {}; } },
  });
})();
