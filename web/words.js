/* ---- what the pages say: every language has a file of its own under web/lang ---- */
const LANGS = /*LANGS*/{};      // { tr: { name: 'Türkçe', w: { key: text, … } }, … }
let LANG = 'en';
/* Some texts are different on a tablet: those have a second one with "_t" behind the key. */
let onTablet = false;
/* Text in the current language. %1, %2 … are filled in. */
function t(k, ...a) {
  const all = (LANGS[LANG] || LANGS.en).w, w = (onTablet && all[k + '_t']) || all[k];
  return w === undefined ? k : filled(w, a);
}
const filled = (w, a) => w.replace(/Wi-Fi/g, 'Wi-\u2060Fi').replace(/%(\d)/g, (_, i) => a[i - 1] ?? '');      // no line may end in the middle of Wi-Fi
/* The same for words that belong to somebody else, a theme for example: { key: { en: text, … }, … } */
const sayer = words => (k, ...a) => filled(words[k][LANG] || words[k].en, a);
/* "25 min", "2 h", "1 h 25 min". A line may end between the two, but not between a number and its unit. */
const duration = m => [m >= 60 && t('hours', Math.floor(m / 60)), (m % 60 || m < 60) && t('mins', m % 60)].filter(Boolean).map(x => x.replace(' ', '\u00a0')).join(' ');
/* The same out of milliseconds, down to seconds near the end. */
const span = ms => ms >= 90000 ? duration(Math.round(ms / 60000)) : t('secs', Math.max(0, Math.ceil(ms / 1000)));
/* "40%", "%40", "40 %" and "1.5", "1,5": every language writes numbers its own way. */
const FMT = {}, fmt = o => FMT[LANG + o] || (FMT[LANG + o] = new Intl.NumberFormat(LANG, JSON.parse(o)));
const pct = v => fmt('{"style":"percent"}').format(v / 100), dec = v => fmt('{"maximumFractionDigits":2}').format(v), dec1 = v => fmt('{"minimumFractionDigits":1,"maximumFractionDigits":1}').format(v);
/* A text around a time of day. %1 is the time, %2 the time together with what has to change along with it: the Turkish ending
   ("23:41'de", "22:10'da") follows how the last number is read aloud, Czech and Spanish have two forms of "at". */
const SAID = {
  tr: (c, h, m) => { const n = m || h, ONE = ['', 'de', 'de', 'te', 'te', 'te', 'da', 'de', 'de', 'da'], TEN = ['', 'da', 'de', 'da', 'ta', 'de']; return c + "'" + (n === 0 ? 'da' : n % 10 ? ONE[n % 10] : TEN[n / 10 | 0]); },
  cs: (c, h) => (/^([234]|1[234]|2\d)$/.test(h) ? 've' : 'v') + '\u00a0' + c,
  es: (c, h) => (h === 1 ? 'a la' : 'a las') + '\u00a0' + c,
};
const when = (k, d) => { const c = d.toTimeString().slice(0, 5); return t(k, c, SAID[LANG] ? SAID[LANG](c, d.getHours(), d.getMinutes()) : c); };
/* "now", "5 minutes ago", "yesterday", "3 weeks ago", as the language puts it */
const RTF = {};
function ago(ms) {
  const f = RTF[LANG] || (RTF[LANG] = new Intl.RelativeTimeFormat(LANG, { numeric: 'auto' })), s = Math.max(0, (Date.now() - ms) / 1000), day = d => new Date(d).setHours(0, 0, 0, 0), days = Math.round((day(Date.now()) - day(ms)) / 864e5);
  return s < 60 ? f.format(0, 'second') : s < 3600 ? f.format(-Math.floor(s / 60), 'minute') : days < 1 || s < 21600 ? f.format(-Math.floor(s / 3600), 'hour') : days < 7 ? f.format(-days, 'day') : days < 31 ? f.format(-Math.floor(days / 7), 'week') : days < 365 ? f.format(-Math.floor(days / 30.5), 'month') : f.format(-Math.floor(days / 365), 'year');
}
