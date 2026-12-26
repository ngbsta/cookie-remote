/* ---- the way to a PC over the internet, for the screens ----
   What a way has to be able to do says web/way.js: the screens do not notice which one they have. `p` is what is kept about the PC, see known.js.
     keep()         keeps p
     lose()         the PC has us off its list
     wait(digits)   the window on the PC asks somebody
     page(v, get)   the PC is there, and v is its first message. Promises whether these screens here can stay: a page that comes from the PC belongs to one version of it
     hears(v)       may take a message for itself, before the screens hear it. Says whether it did
     says           what stands in every offer besides
     more           what else this way can do on this platform
   The first attempt may be made before there are any screens: `lend` then hands the connection over, with everything that has been said meanwhile. */
function wayTo(p, { keep, lose, wait, page, hears, says, more }) {
  let link = null, tell = null, spare = false, said = [], hello = null;
  const urls = [];
  function url(r) {
    const u = URL.createObjectURL(new Blob([r.body], { type: r.kind }));
    urls.push(u);
    if (urls.length > 12) URL.revokeObjectURL(urls.shift());
    return u;
  }
  /* The last time it was there. */
  const been = () => { if (hello) { p.used = Date.now(); keep(); } };
  function end(why, what) {
    const s = tell;
    been();
    if (link) link.close();
    link = hello = null; said = []; spare = false;
    if (!s) return;
    if (why === 'lost') s.lost(); else s.refused(why, what);
  }
  function start() {
    let fresh = false, seen = false;
    const mine = link = call(p, keep, {
      wait, frame(buffer) { if (tell) tell.frame(buffer); },
      hint(k) { if (tell && tell.hint) tell.hint(k); },
      up(a) {
        if (!a.slot) return;
        p.slot = a.slot;
        if (p.ticket) p.by = p.ticket.slot;
        delete p.ticket; delete p.made; delete p.says;
        fresh = !!a.new;
        keep();
      },
      text(m) {
        if (!seen) return first(JSON.parse(m));
        if (m[0] === '{') {
          const v = JSON.parse(m);
          if (hears && hears(v)) return;
          if (v.t === 'no' && v.why === 'gone') lose();
        }
        if (tell && hello) tell.text(m); else said.push(m);
      },
      over(why, what) { if (why === 'gone') lose(); end(why, what); },
    }, says);
    function first(v) {
      if (v.t !== 'ok') {
        if (v.t === 'no') { if (v.why === 'gone') lose(); end(v.why); }
        return;
      }
      seen = true;
      p.name = v.pc; p.used = Date.now(); p.addr = v.addr;
      delete p.gone;
      // What went wrong before there was a page that could say it.
      if (p.trouble) mine.send(JSON.stringify({ t: 'oops', l: p.trouble.map(([at, why]) => [Math.round((Date.now() - at) / 1000), 'the first page: ' + why]) }));
      delete p.trouble;
      keep();
      page(v, path => mine.ask(path).then(r => r.body)).then(stays => {
        if (!stays || link !== mine) return;
        hello = { v, fresh };
        if (tell) hand(tell);
      }, () => end('away'));
    }
  }
  /* What the PC has said so far, for screens that have only just come. */
  function hand(to) {
    const { v, fresh } = hello, l = said;
    said = [];
    to.ready(v, fresh);
    for (const m of l) if (tell) to.text(m); else said.push(m);
  }
  const far = (path, ...what) => link ? link.ask(path, ...what) : Promise.reject({ why: 'failed' });
  const way = {
    home: false, get name() { return p.name || ''; }, get build() { return hello && hello.v.build; },
    lend() { spare = true; tell = null; },
    open(t) {
      if (!spare || !link) { this.close(); tell = t; return start(); }
      spare = false;
      tell = t;
      if (hello) queueMicrotask(() => { if (tell === t && hello) hand(t); });
    },
    close() {
      if (spare) return;
      tell = null;
      been();
      if (link) link.close();
      link = hello = null; said = [];
    },
    send(m) { if (link) link.send(m); },
    paired: () => true, code() {},
    src: path => far(path).then(url),
    fetch: far,
    get: path => far(path).then(r => r.body.buffer),
    post: (path, body) => far(path, new Blob([body])).then(() => {}),
    put: (file, name, how) => far('/up?n=' + encodeURIComponent(name), file, how).then(r => JSON.parse(textOf(r.body)).name),
    /* Where these screens stand is of no interest here. A page in a browser has more to say about it, and brings that along in `more`. */
    keep: path => far(path).then(r => URL.createObjectURL(new Blob([r.body], { type: r.kind }))),
    settle: async () => 'name', where: () => ({ at: '' }), local: () => '',
  };
  return more ? Object.defineProperties(way, Object.getOwnPropertyDescriptors(more(way))) : way;
}
