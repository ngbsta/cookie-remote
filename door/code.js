/* ---- the six digits ----
   Whoever looks at the PC types what its window shows, and out of that this phone gets an ordinary invitation, as if it had scanned the QR code. Whether it is let in is decided afterwards,
   as always: at home it is, and from anywhere else somebody has to compare the four digits. The first two digits only say where the two meet: in one of a hundred rooms at the introduction
   service, which anybody may enter. The other four never leave this phone, nor does anything out of which they could be found.
   How that goes is called CPace (draft-irtf-cfrg-cpace), here on the curve P-256 and with nothing but the first half of each point, as that is what a browser gives out. Both make the same
   starting point out of the digits, each multiplies it with a number of its own, and what both get out of the two results is their key. Whoever listens learns nothing that a list of all codes
   could be tried on. Whoever takes the place of one of them, the service included, has one guess, and after that the PC shows another code. The same on the PC: src/remote/code.rs. */
const curve = (() => {
  const P = 2n ** 256n - 2n ** 224n + 2n ** 192n + 2n ** 96n - 1n, B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604bn;
  const num = a => a.reduce((n, x) => n * 256n + BigInt(x), 0n), pow = (n, e) => { let r = 1n; for (; e; e >>= 1n, n = n * n % P) if (e & 1n) r = r * n % P; return r; }, bytes = n => Uint8Array.from(n.toString(16).padStart(64, '0').match(/../g), h => parseInt(h, 16));
  /* The whole point out of its first half: y² = x³ − 3x + b. odd: which of the two. Null if there is none. */
  function lift(half, odd = 0) { const x = num(half); if (x >= P) return null; const q = ((x ** 3n - 3n * x + B) % P + P) % P, y = pow(q, (P + 1n) / 4n); return y * y % P === q ? letters.join([4], half, bytes((y & 1n) === BigInt(odd) ? y : P - y)) : null; }
  return { lift };
})();
/* Promises { i, pc }: the invitation as it would stand in the QR code, and what the PC is called. Or fails with { why, s }: code (wrong or too old), empty (nobody
   is there who shows it), wait for so many seconds, or what is in the way of a call. */
async function meet(d) {
  const { raw, join, mac } = letters, hash = async s => new Uint8Array(await crypto.subtle.digest('SHA-256', raw(s))), KIND = 'cookimote code 1', room = 'cookimote-code-' + d.slice(0, 2), fail = (why, s) => { throw { why, s }; };
  let start = null; for (let i = 0; !start; i++) start = curve.lift(await hash([KIND, d, i].join('\n')));
  const me = await letters.pair(), mine = await letters.meet(me.k, start), line = lineTo(b64((await hash(room)).slice(0, 16)), b64((await hash(room + '-slot')).slice(0, 16))), said = []; let open = false, shut = false, wake = null;
  const stir = () => { if (wake) wake(); }, until = async is => { const end = Date.now() + 9000; while (!is() && !shut && Date.now() < end) await Promise.race([new Promise(r => { wake = r; }), later(end - Date.now())]); return is(); };
  line.onopen = () => { open = true; stir(); }; line.onmessage = e => { said.push(JSON.parse(e.data)); stir(); }; line.onerror = line.onclose = () => { shut = true; stir(); };
  /* What the PC answers. If nobody is there who shows this code, the service says so at once. */
  const say = o => line.send(JSON.stringify({ t: 'letter', m: JSON.stringify(o) })), answer = async () => {
    await until(() => said.length); const v = said.shift(); if (!v || v.t !== 'letter') fail(v ? { away: 'empty', busy: 'busy' }[v.t] || 'code' : 'code'); const a = JSON.parse(v.m); if (a.no) fail(a.no === 'wait' ? 'wait' : 'code', a.s); return a;
  };
  try {
    if (!await until(() => open)) fail(await missing());
    say({ v: 1, a: b64(mine) }); const theirs = unb64((await answer()).b), point = theirs.length === 32 && curve.lift(theirs); if (!point) fail('code');
    const key = await mac(await letters.meet(me.k, point), join(raw(KIND + '\n' + d.slice(0, 2) + '\n'), mine, theirs)); say({ p: b64(await mac(key, raw('phone'))) });
    const sealed = unb64((await answer()).i), k = await crypto.subtle.importKey('raw', (await mac(key, raw('key'))).slice(0, 16), 'AES-GCM', false, ['decrypt']);
    try { return JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: (await mac(key, raw('iv'))).slice(0, 12) }, k, sealed))); } catch (e) { return fail('code'); }
  } finally { line.onopen = line.onmessage = line.onerror = line.onclose = null; line.close(); }
}
