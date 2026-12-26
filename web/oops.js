/* ---- what went wrong here, for the log on the PC ----
   The last few faults and failed attempts, kept while there is no connection and handed over with the next one. Only what the browser calls a fault and where
   in the code it was: what stands in quotation marks could be something that was typed, and an address could be anybody's. The PC looks at it once more, see src/log.rs. */
const oops = (() => {
  const clean = s => String(s).replace(/(["`]).*?\1|“.*?”|„.*?”|‘.*?’|«.*?»|(^|\W)'.*?'/g, '$2…').replace(/\w+:\/\/\S+/g, '…').slice(0, 200);
  const say = () => { const l = store.get('oops', []); if (!live || !l.length) return; ask({ t: 'oops', l: l.map(([at, what]) => [Math.max(0, Math.round((Date.now() - at) / 1000)), what]) }); store.set('oops', []); };
  const add = what => { const l = store.get('oops', []), text = clean(what); if (l.length && l[l.length - 1][1] === text) l.pop(); l.push([Date.now(), text]); store.set('oops', l.slice(-10)); say(); };
  host.faults((name, message, where) => add(`${name}: ${message} (${where})`));
  return { add, say };
})();
