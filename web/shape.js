/* ---- how much room there is, and what stands in it ----
   Decided by the size the page has right now, never by the name of the device: a window on a tablet is made smaller, a phone is unfolded.
   phone.css asks the same question: (min-width:600px) and (min-height:600px). */
const ROOM = matchMedia('(min-width:600px) and (min-height:600px)');
const roomy = () => ROOM.matches;                                   // a tablet, an unfolded phone: the player and the touchpad at once
const lying = () => !roomy() && innerWidth > innerHeight;           // a phone held sideways: the keys stand beside the view
const broad = () => roomy() && innerWidth > innerHeight;            // a tablet held sideways: player and touchpad side by side, not one above the other
/* Whether a view can be seen. Where there is room the first two tabs are one page, and the touchpad stays next to the shortcuts too. */
const shows = v => LAY ? LAY.shows(v) : S.view === v || (roomy() && (v === 'pad' ? S.view === 'play' || (S.view === 'more' && broad()) : v === 'play' && S.view === 'pad'));
/* The page is told when it gets another shape, and lays itself out anew. The connection does not notice. */
let shape = '';
function reshape() { const s = roomy() + ':' + broad() + ':' + lying(); if (s === shape) return; const first = !shape; shape = s; if (!first) go(S.view); }
