/* ---- the PCs that this device knows ----
   A device is paired once. What it knows of a PC is never given up by itself, whatever the PC answers and whatever link somebody opens. For each of them:
     hub, pc        the name of its hub and its public key
     me, slot       a pair of keys of our own, and the slot our letters go through
     n              the number of the last letter
     name, addr     what it is called, and its addresses at home
     used, gone     when it was there last, and since when it has us off its list
     ticket, made   an invitation that is still open, in the place of the slot, and since when
   Where that is kept is the business of the platform, which brings `store.pcs`: all(), put(p) and drop(hub), each as a promise. */
const known = (() => {
  let all = [];
  const paired = () => all.filter(p => p.slot);
  const byUse = (a, b) => !!a.gone - !!b.gone || (b.used || 0) - (a.used || 0);
  const mac = (secret, what) => letters.mac(secret, letters.raw(what));
  return {
    async load() { all = await store.pcs.all(); return all; },
    /* The one that was used last first. */
    list: () => paired().sort(byUse),
    latest: () => paired().sort(byUse)[0] || all[0],
    find: hub => all.find(p => p.hub === hub),
    has: p => all.includes(p),
    async keep(p) {
      const i = all.findIndex(q => q.hub === p.hub);
      if (i < 0) all.push(p); else all[i] = p;
      await store.pcs.put(p);
    },
    /* An invitation that did not lead to anything is not a PC that this device knows. */
    async forget(p) {
      if (p.slot || !all.includes(p)) return;
      all = all.filter(q => q !== p);
      await store.pcs.drop(p.hub);
    },
    /* What an invitation says: version, hub, secret, and the PC's public key in its short form. Null if it is none, "new" if it is from a later version than this. */
    async read(text) {
      let b;
      try { b = unb64(text); } catch (e) { return null; }
      if (b.length !== 82 || b[0] !== 1) return b[0] > 1 ? 'new' : null;
      const secret = b.slice(17, 49), pc = curve.lift(b.slice(50), b[49] & 1);
      return pc && { hub: b64(b.slice(1, 17)), pc, ticket: { slot: b64((await mac(secret, 'slot')).slice(0, 16)), psk: await mac(secret, 'psk') } };
    },
  };
})();
