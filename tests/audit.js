/* Looks at the page the way a strict designer would: returns everything that is cut, covered, colliding, outside or under the notch. */
window.audit = function (notch) {
  const W = innerWidth, H = Math.min(innerHeight, visualViewport.height), out = [], say = (k, e, x) => out.push(k + ': ' + name(e) + (x ? ' ' + x : ''));
  const name = e => (e.id ? '#' + e.id : e.className && e.className.baseVal === undefined && e.className ? '.' + String(e.className).trim().split(/\s+/).join('.') : e.tagName.toLowerCase()) + (e.textContent && e.textContent.trim() ? ' "' + e.textContent.trim().slice(0, 26) + '"' : '');
  const app = document.getElementById('app') || document.getElementById('pc'), open = app.classList.contains('sheet'), list = app.querySelector('.list:not([hidden]),#conn:not([hidden])');      // an open list lies on top of everything else
  const own = document.getElementById('p-key'), layer = e => own && e.closest('#deck') ? 'deck' : e.closest('#sheet') ? 'sheet' : e.closest('#note') ? 'note' : e.closest('#toast,#shint,#zoomx') ? 'float' : e.closest('#hapt,#film') ? '' : 'base';
  const shown = e => { let o = 1; for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const c = getComputedStyle(n); if (c.display === 'none') return false; o *= +c.opacity; } return o > .06 && getComputedStyle(e).visibility !== 'hidden'; };
  const clip = e => { const r = [-1e5, -1e5, 1e5, 1e5]; let scroll = false; for (let n = e.parentElement; n && n !== document.body; n = n.parentElement) { const c = getComputedStyle(n); if (c.overflowX !== 'visible' || c.overflowY !== 'visible') { const b = n.getBoundingClientRect(); if (/auto|scroll/.test(c.overflowY)) { scroll = true; const h = [...n.children].find(x => getComputedStyle(x).position === 'sticky'); if (h && !h.contains(e)) r[1] = Math.max(r[1], h.getBoundingClientRect().bottom); } r[0] = Math.max(r[0], b.left); r[1] = Math.max(r[1], b.top); r[2] = Math.min(r[2], b.right); r[3] = Math.min(r[3], b.bottom); } } return { r, scroll }; };
  const cut = (a, b) => [Math.max(a[0], b[0]), Math.max(a[1], b[1]), Math.min(a[2], b[2]), Math.min(a[3], b[3])], box = e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; }, big = (r, t = 0) => r[2] - r[0] > t && r[3] - r[1] > t;
  const all = [...app.querySelectorAll('*')].filter(e => !e.closest('#sky,#stars,#hz,#plane,#near,#cur,.fd,.ring,.hear,svg') && layer(e) && (!open || ['sheet', 'note', 'deck'].includes(layer(e))) && (!list || list.contains(e)) && !e.matches('#bub') && shown(e));
  const texts = [], ctrl = [], pen = document.createElement('canvas').getContext('2d'), air = {};      // some letters come with more air above and below than their lines have: only the ink counts
  const ink = st => air[st.font] ||= (() => { pen.font = st.font; const m = pen.measureText('\u00c1\u015eQgj'), z = parseFloat(st.fontSize), a = m.fontBoundingBoxAscent, d = m.fontBoundingBoxDescent; return a + d > z * 1.4 ? [Math.max(0, a - m.actualBoundingBoxAscent), Math.max(0, d - m.actualBoundingBoxDescent)] : [0, 0]; })();
  for (const e of all) {
    const b = box(e); if (!big(b)) continue;
    const c = clip(e), isC = e.matches('button,input,textarea,[role=slider],[role=switch]') && !e.matches('#pad,#vp,#vt') && getComputedStyle(e).pointerEvents !== 'none';
    for (const n of e.childNodes) {
      if (n.nodeType !== 3 || !n.data.trim()) continue;
      const g = document.createRange(); g.selectNodeContents(n); const st = getComputedStyle(e), soft = st.textOverflow === 'ellipsis' || st.webkitLineClamp !== 'none';
      for (const q of g.getClientRects()) {
        const u = ink(st), r = [q.left, q.top + u[0], q.right, q.bottom - u[1]]; if (!big(r, 1)) continue;
        const v = cut(r, cut(c.r, soft ? b : [-1e5, -1e5, 1e5, 1e5])); if (!big(v, 1)) continue;
        if (!soft && !c.scroll && (r[0] < c.r[0] - 1 || r[2] > c.r[2] + 1 || r[1] < c.r[1] - 3 || r[3] > c.r[3] + 3)) say('text cut off', e, JSON.stringify(r.map(Math.round)));
        if (c.scroll && !soft && !(own && e.closest('#strip')) && (r[0] < c.r[0] - 1 || r[2] > c.r[2] + 1)) say('text overflows sideways', e);
        const p = e.closest('button'); if (p && !soft) { const pb = box(p); const g = getComputedStyle(p).backgroundColor === 'rgba(0, 0, 0, 0)' ? -1 : 2; if (r[0] < pb[0] + g || r[2] > pb[2] - g) say('does not fit its button', p, Math.round(r[2] - r[0]) + '/' + Math.round(pb[2] - pb[0])); if (r[1] < pb[1] - 1 || r[3] > pb[3] + 1) say('leaves its button vertically', p); }
        if (soft && e.scrollWidth > e.clientWidth + 1 && !e.matches('#by,#ttl,#tph,#stt') && !e.closest('#chips,.up,.fav,.dn,.who,.win,#called,.gotb,#note,#p-line,.r em,#pc.whom #sub')) say('shortened', e);
        if (e.matches('#notet') && e.clientWidth < 110) say('no room for its name', e);
        texts.push({ e, r: v, c });
      }
    }
    if (isC) ctrl.push({ e, r: b, v: cut(b, c.r), c });
  }
  for (const { e, r, v, c } of [...ctrl, ...texts.map(t => ({ ...t, v: t.r }))]) {
    if (!big(v, 1)) continue;
    if (v[0] < -1 || v[2] > W + 1) say('leaves the screen sideways', e, JSON.stringify(v.map(Math.round)));
    if (!c.scroll && (v[1] < -1 || v[3] > H + 1)) say('leaves the screen vertically', e, JSON.stringify(v.map(Math.round)) + ' H=' + H);
    if (notch && big(cut(v, notch), 1) && !e.matches('#scr *')) say('under the notch', e); else if (notch && e.matches('#scr *') && big(cut(v, notch), 1)) say('under the notch (screen)', e);
  }
  for (const x of ctrl) {                                                        // what a finger would really hit in the middle of each button
    if (!big(x.v, 6) || x.e.disabled) continue;
    const mx = (x.v[0] + x.v[2]) / 2, my = (x.v[1] + x.v[3]) / 2; if (my > H) continue;
    const t = document.elementFromPoint(mx, my);
    if (t && t !== x.e && !x.e.contains(t) && !t.contains(x.e) && !(x.c.scroll && t.closest('#deck')) && !t.closest('#toast') && !(t.closest('#note') && !x.e.closest('#deck,#tabs,#bar'))) say('covered', x.e, '← ' + name(t));
    if (!x.c.scroll && Math.min(x.r[2] - x.r[0], x.r[3] - x.r[1]) < 28) say('too small', x.e, Math.round(x.r[2] - x.r[0]) + '×' + Math.round(x.r[3] - x.r[1]));
  }
  const pairs = (l, t, k) => l.forEach((a, i) => l.slice(i + 1).forEach(b => { if (layer(a.e) === layer(b.e) && a.e !== b.e && !a.e.contains(b.e) && !b.e.contains(a.e) && !(a.c.scroll !== b.c.scroll) && big(cut(a.v || a.r, b.v || b.r), t)) say(k, a.e, '× ' + name(b.e)); }));
  pairs(ctrl.filter(x => !x.e.matches('#tc,#tp,.up')), 1.5, 'buttons collide'); pairs(texts, 3, 'texts overlap');
  return [...new Set(out)];
};0
