/* ---- proving that one knows a key: the browser's own SHA-256, HMAC and X25519 are off limits on a plain http page ---- */
const sha256 = (() => {
  const K = [], H = [];
  for (let n = 2; K.length < 64; n++) {
    let p = true;
    for (let d = 2; d * d <= n; d++) if (n % d === 0) { p = false; break; }
    if (!p) continue;
    if (H.length < 8) H.push((Math.sqrt(n) % 1) * 4294967296 | 0);
    K.push((Math.cbrt(n) % 1) * 4294967296 | 0);
  }
  return msg => {
    const l = msg.length, b = new Uint8Array(((l + 72) >> 6) << 6), v = new DataView(b.buffer), h = H.slice(), w = new Int32Array(64);
    b.set(msg); b[l] = 128; v.setUint32(b.length - 4, l * 8);
    const r = (x, n) => x >>> n | x << 32 - n;
    for (let o = 0; o < b.length; o += 64) {
      for (let i = 0; i < 64; i++) {
        if (i < 16) w[i] = v.getInt32(o + i * 4);
        else { const x = w[i - 15], y = w[i - 2]; w[i] = w[i - 16] + (r(x, 7) ^ r(x, 18) ^ x >>> 3) + w[i - 7] + (r(y, 17) ^ r(y, 19) ^ y >>> 10); }
      }
      let [a, c, d, e, f, g, j, k] = h;
      for (let i = 0; i < 64; i++) {
        const t1 = k + (r(f, 6) ^ r(f, 11) ^ r(f, 25)) + (f & g ^ ~f & j) + K[i] + w[i] | 0, t2 = (r(a, 2) ^ r(a, 13) ^ r(a, 22)) + (a & c ^ a & d ^ c & d) | 0;
        k = j; j = g; g = f; f = e + t1 | 0; e = d; d = c; c = a; a = t1 + t2 | 0;
      }
      [a, c, d, e, f, g, j, k].forEach((x, i) => { h[i] = h[i] + x | 0; });
    }
    const o = new Uint8Array(32); h.forEach((x, i) => new DataView(o.buffer).setInt32(i * 4, x));
    return o;
  };
})();
const bytes = s => new TextEncoder().encode(s);
const hex = b => [...b].map(x => x.toString(16).padStart(2, '0')).join('');
function hmac(key, msg) {
  const k = new Uint8Array(64), kb = bytes(key); k.set(kb.length > 64 ? sha256(kb) : kb);
  const join = (a, b) => { const o = new Uint8Array(a.length + b.length); o.set(a); o.set(b, a.length); return o; };
  return hex(sha256(join(k.map(x => x ^ 92), sha256(join(k.map(x => x ^ 54), bytes(msg))))));
}

/* ---- a secret made together over an open line (X25519), so the key cannot be read on its way when pairing by code ---- */
const unhex = s => Uint8Array.from(s.match(/../g) || [], x => parseInt(x, 16));
const x25519 = (() => {
  const p = 2n ** 255n - 19n, m = n => (n % p + p) % p, num = b => b.reduceRight((n, x) => n * 256n + BigInt(x), 0n);
  return (key, half) => {
    const k = Uint8Array.from(key), u = Uint8Array.from(half); k[0] &= 248; k[31] = k[31] & 127 | 64; u[31] &= 127;
    const s = num(k), x = m(num(u)); let a = 1n, b = 0n, c = x, d = 1n;
    for (let i = 254n; i >= 0n; i--) {
      const on = s >> i & 1n; if (on) { [a, c] = [c, a]; [b, d] = [d, b]; }
      const e = m((a + b) ** 2n), f = m((a - b) ** 2n), g = e - f, h = (c - d) * (a + b), j = (c + d) * (a - b);
      c = m(m(h + j) ** 2n); d = m(x * m(m(h - j) ** 2n)); a = m(e * f); b = m(g * m(e + 121665n * g));
      if (on) { [a, c] = [c, a]; [b, d] = [d, b]; }
    }
    let r = a; for (let e = p - 2n, g = b; e; e >>= 1n) { if (e & 1n) r = m(r * g); g = m(g * g); }
    return Uint8Array.from({ length: 32 }, () => { const o = Number(r & 255n); r >>= 8n; return o; });
  };
})();
/* Takes off the cover that the PC has put on something: 32 bytes at a time, and "once" never comes a second time. */
const unmask = (hidden, secret, once) => { const m = []; return String.fromCharCode(...unhex(hidden).map((b, i) => { const n = i >> 5; if (!m[n]) m[n] = unhex(hmac(secret, n ? once + ':' + n : once)); return b ^ m[n][i & 31]; })); };
/* A key of its own that the PC has sent, covered with the secret both ends have made: "mix" ties it to something only this phone knows. */
const uncover = (hidden, mine, half, theirs, mix) => { const x = hex(x25519(mine, unhex(theirs))); return unmask(hidden, mix ? hmac(mix, x) : x, half + ':' + theirs); };
const halfOf = secret => hex(x25519(secret, [9, ...Array(31).fill(0)]));
