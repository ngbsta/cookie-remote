'use strict';
/* Helpers used by the phone page and the PC window. */
const $ = id => document.getElementById(id);
const $$ = (s, r) => [...(r || document).querySelectorAll(s)];
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const icon = (n, s = 24) => `<svg class="i" width="${s}" height="${s}"><use href="#i-${n}"/></svg>`;
const cookie = (n, s) => `<svg class="ck" width="${s}" height="${s}"><use href="#${n}"/></svg>`;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

let LANG = 'tr', WORDS = {};
/* Text in the current language. %1, %2 … are filled in. */
function t(k, ...a) {
  const w = WORDS[k];
  return w ? w[LANG === 'tr' ? 0 : 1].replace(/%(\d)/g, (_, i) => a[i - 1] ?? '') : k;
}
/* "25 min", "2 h", "1 h 25 min". A line may end between the two, but not between a number and its unit. */
const duration = m => [m >= 60 && t('hours', Math.floor(m / 60)), (m % 60 || m < 60) && t('mins', m % 60)].filter(Boolean).map(x => x.replace(' ', '\u00a0')).join(' ');
/* data-t: text, data-a: label for screen readers, data-p: placeholder, data-i: icon, data-c: cookie "name size" */
function paint(root) {
  $$('[data-t]', root).forEach(e => { e.textContent = t(e.dataset.t); });
  $$('[data-a]', root).forEach(e => { e.setAttribute('aria-label', t(e.dataset.a)); });
  $$('[data-p]', root).forEach(e => { e.placeholder = t(e.dataset.p); });
}
function draw(root) {
  $$('[data-i]', root).forEach(e => { const [n, s] = e.dataset.i.split(' '); e.innerHTML = icon(n, s || 24) + (e.dataset.l ? `<span data-t="${e.dataset.l}"></span>` : ''); });
  $$('[data-c]', root).forEach(e => { const [n, s] = e.dataset.c.split(' '); e.innerHTML = cookie(n, s); });
  $$('.sw', root).forEach(e => { e.innerHTML = cookie('ck', 28); });
}
