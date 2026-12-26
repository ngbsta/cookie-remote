/* ---- what only the browser around the little page can do ----
   The core asks for these and does not know who answers, see docs/layers.md. The page that comes from the PC has a host.js and a store.js of its own. */
const host = {
  hidden: () => document.hidden,
};
/* The PCs that this phone knows. An iPhone keeps what an icon on the home screen knows apart from Safari, but both under this same name. */
const store = {
  pcs: (() => {
    const box = new Promise((ok, no) => {
      const q = indexedDB.open('cookimote', 1);
      q.onupgradeneeded = () => q.result.createObjectStore('pcs', { keyPath: 'hub' });
      q.onsuccess = () => ok(q.result);
      q.onerror = no;
    });
    async function run(mode, what) {
      const t = (await box).transaction('pcs', mode), r = what(t.objectStore('pcs'));
      return new Promise((ok, no) => { t.oncomplete = () => ok(r.result); t.onerror = t.onabort = no; });
    }
    return {
      all: () => run('readonly', s => s.getAll()),
      put: p => run('readwrite', s => s.put(p)),
      drop: hub => run('readwrite', s => s.delete(hub)),
    };
  })(),
};
/* Who carries the letters: a line of its own to the introduction service. */
const line = {
  stun: /*STUN*/[],
  open: (hub, slot) => new WebSocket(`%SIGNAL%/1/${hub}/${slot}`),
  /* Whether it is this phone that has no internet, or the introduction service that does not answer. */
  async missing() {
    if (!navigator.onLine) return 'net';
    const here = fetch('manifest.webmanifest?' + Date.now(), { cache: 'no-store' }).then(r => r.ok, () => false);
    return await Promise.race([here, pause(4000, false)]) ? 'hub' : 'net';
  },
  /* Chrome may ask whether this page can reach devices at home. */
  async asking() {
    if (!navigator.permissions) return false;
    const s = await navigator.permissions.query({ name: 'local-network' }).catch(() => null);
    return !!s && s.state !== 'granted';
  },
};
