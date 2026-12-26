/* ---- the picture of the PC's screen ----
   Takes in what the PC sends, unpacks it and draws it into canvases that somebody else has put somewhere. Which part of the screen is wanted, and where it is shown, is
   not decided here. See "The live screen" in docs/protocol.md.
     picture.open(make, tell)   make() gives new canvases by name, as { name: canvas, … }. A canvas that was handed to a thread can never be taken back, so it is called again
                                if that thread fails. tell.drawn(m, first): a picture was drawn, and it is the first one of what was asked for last. tell.again(): ask anew
     picture.want(what)         { r, w, h, q, name }: this part of the screen, in this size and quality, into the canvas of this name
     picture.frame(buffer)      a picture from the PC
     picture.drawn, picture.lately   how many there have been since fresh(), and since somebody last counted them */

/* Unpacks and draws. This function goes over to a thread of its own when the browser has one, so that fingers never wait for pictures: it may use nothing from outside. */
function painter(say) {
  const canvases = {};
  let line = Promise.resolve();
  /* The head of a picture and its pieces, each a JPEG file with its place. */
  function read(buffer) {
    const d = new DataView(buffer), pieces = [], n = d.getUint16(20);
    for (let i = 0, at = 24; i < n; i++) {
      const length = d.getUint32(at + 8), file = new Blob([new Uint8Array(buffer, at + 12, length)], { type: 'image/jpeg' });
      pieces.push({ x: d.getUint16(at), y: d.getUint16(at + 2), image: createImageBitmap(file) });
      at += 12 + length;
    }
    return { id: d.getUint32(4), w: d.getUint16(8), h: d.getUint16(10), r: [12, 14, 16, 18].map(k => d.getUint16(k)), pieces };
  }
  async function draw(name, picture) {
    const images = await Promise.all(picture.pieces.map(p => p.image)), { canvas, context } = canvases[name];
    if (canvas.width !== picture.w || canvas.height !== picture.h) { canvas.width = picture.w; canvas.height = picture.h; }
    images.forEach((image, i) => { context.drawImage(image, picture.pieces[i].x, picture.pieces[i].y); image.close(); });
  }
  return m => {
    if (m.canvas) { canvases[m.name] = { canvas: m.canvas, context: m.canvas.getContext('2d', { alpha: false }) }; return; }
    const p = read(m.buffer);
    line = line.then(() => draw(m.name, p)).then(() => say({ id: p.id, name: m.name, view: m.view, r: p.r, w: p.w, h: p.h }), e => say({ id: p.id, fail: String(e) }));
  };
}

const picture = (() => {
  let threads = !!(window.Worker && window.OffscreenCanvas && HTMLCanvasElement.prototype.transferControlToOffscreen);
  let worker = null, paint = null, own = false;      // own: drawn in here and not by a thread
  let make = null, tell = null, views = {}, id = 0, asked = 0, dry = 0;
  const me = {
    drawn: 0, lately: 0,
    get threads() { return threads; }, get own() { return own; }, get view() { return views[id]; },
    open(m, t) { make = m; tell = t; begin(); },
    fresh() { me.drawn = 0; },
    want({ r, w, h, q, name }) {
      id++;
      views[id] = { id, r, name, shown: false };
      for (const k in views) if (k < id - 3) delete views[k];
      asked = now();
      ask({ t: 'view', on: true, v: id, r, w, h, q });
    },
    enough() { ask({ t: 'view', on: false }); },
    frame(buffer) {
      const d = new DataView(buffer), v = views[d.getUint32(0)];
      if (!v) return seen(d.getUint32(4));
      if (worker) worker.postMessage({ buffer, name: v.name, view: v.id }, [buffer]); else paint({ buffer, name: v.name, view: v.id });
    },
    /* Nothing at all came through although something was asked for: ask again, and if the thread is to blame, do without it. */
    check() {
      if (!live || me.drawn || !asked || now() - asked <= 4000 || host.hidden()) return;
      if (threads && !own && dry++ > 1) { threads = false; begin(); }
      tell.again();
    },
  };
  /* That is how the PC knows how much the way can carry. */
  const seen = number => send('f' + number);
  function begin() {
    if (worker) { worker.terminate(); worker = null; }
    const canvases = Object.entries(make());
    own = !threads;
    if (own) {
      paint = painter(done);
      for (const [name, canvas] of canvases) paint({ name, canvas });
      return;
    }
    const code = `const go=(${painter})(m=>postMessage(m));onmessage=e=>go(e.data)`;
    worker = new Worker(URL.createObjectURL(new Blob([code], { type: 'text/javascript' })));
    worker.onmessage = e => done(e.data);
    worker.onerror = without;
    for (const [name, c] of canvases) {
      const canvas = c.transferControlToOffscreen();
      worker.postMessage({ name, canvas }, [canvas]);
    }
  }
  function without() {
    threads = false;
    begin();
    tell.again();
  }
  function done(m) {
    if (m.fail && !own) return without();
    seen(m.id);
    if (m.fail) return;
    me.drawn++; me.lately++;
    const v = views[m.view], first = !!v && !v.shown;
    if (first) v.shown = true;
    tell.drawn(m, first && m.view === id);
  }
  return me;
})();

/* The PC's own pointer in its own shape, drawn into a canvas: what it says in a message "shape". */
function drawShape(v, canvas) {
  canvas.width = v.w;
  canvas.height = v.h;
  const context = canvas.getContext('2d'), image = context.createImageData(v.w, v.h), bytes = atob(v.d);
  for (let i = 0; i < bytes.length; i++) image.data[i] = bytes.charCodeAt(i);
  context.putImageData(image, 0, 0);
}
