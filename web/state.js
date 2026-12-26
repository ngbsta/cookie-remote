/* ---- what the phone keeps for itself, and what it shows of the connection (see core/link.js) ---- */
const S = Object.assign({ view: 'pad', speed: 1.8, scroll: 4, natural: true, glide: true, buzz: true, corr: true, quality: 1, touch: true, mon: 0 }, store.get('s', {}));
/* Before 1.1 a finger sliding over Aa was enough to switch autocorrect off for good, without a word about it. So it starts out on again, once. */
if (!(S.v >= 2)) { S.v = 2; S.corr = true; }
const save = () => { store.set('s', S); if (on.saved) on.saved(); };
onTablet = host.tablet;
const app = $('app');

/* What is said while there is no connection and what can be done about it is the business of off.js; `why` is the reason, `screen` another word for it there. */
const view = {
  state(s, why, more, screen) {
    ['on', 'wait', 'off', 'pair', 'slow'].forEach(c => app.classList.toggle(c, c === s || (c === 'wait' && s === 'slow')));
    $('moon').innerHTML = cookie(s === 'off' || s === 'pair' ? 'ckm' : 'ck', 32);
    $('stt').textContent = t(s === 'on' ? 'on' : s === 'off' || s === 'pair' ? 'off' : 'wait');
    $('ms').textContent = ''; $('st').disabled = s !== 'on';
    if (s !== 'on' && s !== 'wait') return off.show(screen || (s === 'slow' ? 'wait' : s === 'pair' ? 'pair' : why || 'away'), more);
    off.hide(s === 'on'); sized();
  },
  /* A small mark beside "Connected": at home by the encrypted way, or from afar. A page that came from the PC itself is at home anyway and has none. */
  road(v) { const n = { near: ['house', 'roadNear'], far: ['globe', 'roadFar'] }[v], e = $('road'); e.innerHTML = n ? icon(n[0], 17) : ''; if (n) { e.setAttribute('role', 'img'); e.dataset.a = n[1]; e.setAttribute('aria-label', t(n[1])); } else for (const a of ['role', 'aria-label', 'data-a']) e.removeAttribute(a); app.classList.toggle('afar', v === 'far'); },
  delay(ms) { $('ms').textContent = ms + ' ms'; },
  hint: k => off.hint(k), later: go => off.later(go), left: s => off.note(t('waitB', s)),
};
const sized = () => { if (on.state) queueMicrotask(on.state); };
off.at = {
  name: () => info.pc || (way.home ? store.get('pc', '') : way.name) || '', pcs: way.pcs, look: way.look, to: way.to, beg: way.beg, home: () => !way.home && way.local(), sized, steady: way.home, aside: way.home && host.home && 'offIcon',
  turn(w, more) { if (w === 'wait' || w === 'late') state('slow', why, more, w); else state(w === 'pair' ? 'pair' : 'off', w, more); },
  rest: stopTrying, again() { host.tick(); if (way.home) way.code(''); tryAgain(); },
  /* At home the digits go straight to the PC that this page came from. */
  meet: way.home ? byCode : way.meet,
  /* The page is opened anew with the invitation in its address, as by a link: so it works with every little page, however old that is. */
  take: !way.home && (i => { host.page.hold('i=' + i); host.page.anew(); }),
};
on.arrived = v => { if (way.home) store.set('pc', v.pc); };
on.known = () => { if (!way.home) addHint(); };

/* ---- the lasting address: a page in the browser moves there, once it is sure that it leads to this same PC ---- */
let settled = '';
async function settle() {
  if (settled) return;
  settled = await way.settle(S);
  if (settled && on.settled) on.settled(settled);
}
/* What a page at another address has sent along counts once. The little page on the internet hands it over anew whenever it is opened, and whatever was changed here in between would be
   lost with it. A phone that was here before anybody took note of that has it already. */
if (way.carried) {
  if (way.carried !== store.get('carried', store.get('s', null) && way.carried)) try { Object.assign(S, JSON.parse(way.carried)); save(); } catch (e) {}
  store.set('carried', way.carried);
}
