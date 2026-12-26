/* ---- sealed letters, as RFC 9180 (HPKE) describes them ----
   DHKEM(P-256, HKDF-SHA256), HKDF-SHA256, AES-128-GCM, all done by the browser itself. A letter can only be opened by the one it is for and shows
   who sent it. With a third secret in the mix (psk, what an invitation carries) it also shows that the sender has seen that.
   A pair is { k: the private key, which the browser never gives out, p: the 65 bytes of the public one }. The same on the PC: src/remote/hpke.rs. */
const letters = (() => {
  const S = crypto.subtle, P = { name: 'ECDH', namedCurve: 'P-256' }, none = new Uint8Array(0), raw = s => new TextEncoder().encode(s);
  const join = (...l) => { const o = new Uint8Array(l.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of l) { o.set(x, i); i += x.length; } return o; };
  const KEM = join(raw('KEM'), [0, 16]), HPKE = join(raw('HPKE'), [0, 16, 0, 1, 0, 1]), V1 = raw('HPKE-v1');
  const mac = async (key, m) => new Uint8Array(await S.sign('HMAC', await S.importKey('raw', key.length ? key : new Uint8Array(32), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']), m));
  const extract = (suite, salt, label, ikm) => mac(salt, join(V1, suite, raw(label), ikm));
  // Nothing here needs more than the 32 bytes that one round gives.
  const expand = async (suite, prk, label, info, n) => (await mac(prk, join([0, n], V1, suite, raw(label), info, [1]))).slice(0, n);
  const meet = async (k, p) => new Uint8Array(await S.deriveBits({ name: 'ECDH', public: await S.importKey('raw', p, P, false, []) }, k, 256));
  const shared = async (first, second, enc, to, from) => expand(KEM, await extract(KEM, none, 'eae_prk', join(first, second)), 'shared_secret', join(enc, to, from), 32);
  async function cipher(secret, { info = none, aad = none, psk = none, id = none }, use) {
    const ctx = join([psk.length ? 3 : 2], await extract(HPKE, none, 'psk_id_hash', id), await extract(HPKE, none, 'info_hash', info)), s = await extract(HPKE, secret, 'secret', psk);
    return [{ name: 'AES-GCM', iv: await expand(HPKE, s, 'base_nonce', ctx, 12), additionalData: aad }, await S.importKey('raw', await expand(HPKE, s, 'key', ctx, 16), 'AES-GCM', false, [use])];
  }
  async function pair() { const k = await S.generateKey(P, false, ['deriveBits']); return { k: k.privateKey, p: new Uint8Array(await S.exportKey('raw', k.publicKey)) }; }
  return {
    pair, raw, join, mac, meet,
    async seal(from, to, about, msg, once) {
      const e = once || await pair(), [how, key] = await cipher(await shared(await meet(e.k, to), await meet(from.k, to), e.p, to, from.p), about, 'encrypt');
      return join(e.p, new Uint8Array(await S.encrypt(how, key, msg)));
    },
    /* Fails if it is not for us, not from them, not about this, or was changed on its way. */
    async open(me, from, about, letter) {
      const enc = letter.slice(0, 65), [how, key] = await cipher(await shared(await meet(me.k, enc), await meet(me.k, from), enc, me.p, from), about, 'decrypt');
      return new Uint8Array(await S.decrypt(how, key, letter.slice(65)));
    },
  };
})();
