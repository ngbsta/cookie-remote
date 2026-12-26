/* ---- sealed letters, as RFC 9180 (HPKE) describes them ----
   DHKEM(P-256, HKDF-SHA256), HKDF-SHA256, AES-128-GCM, all done by the browser itself. A letter can only be opened by the one it is for and shows
   who sent it. With a third secret in the mix (psk, what an invitation carries) it also shows that the sender has seen that.
   A pair is { k: the private key, which the browser never gives out, p: the 65 bytes of the public one }. The same on the PC: src/remote/hpke.rs. */
const letters = (() => {
  const subtle = crypto.subtle, P256 = { name: 'ECDH', namedCurve: 'P-256' }, none = new Uint8Array(0);
  const raw = text => new TextEncoder().encode(text);
  function join(...parts) {
    const all = new Uint8Array(parts.reduce((n, x) => n + x.length, 0));
    let at = 0;
    for (const x of parts) { all.set(x, at); at += x.length; }
    return all;
  }
  const KEM = join(raw('KEM'), [0, 16]), HPKE = join(raw('HPKE'), [0, 16, 0, 1, 0, 1]), V1 = raw('HPKE-v1');
  async function mac(key, message) {
    const k = await subtle.importKey('raw', key.length ? key : new Uint8Array(32), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
    return new Uint8Array(await subtle.sign('HMAC', k, message));
  }
  const extract = (suite, salt, label, secret) => mac(salt, join(V1, suite, raw(label), secret));
  /* Nothing here needs more than the 32 bytes that one round gives. */
  const expand = async (suite, key, label, info, n) => (await mac(key, join([0, n], V1, suite, raw(label), info, [1]))).slice(0, n);
  /* What two pairs have in common, out of the private key of one and the public key of the other. */
  async function meet(k, p) {
    const theirs = await subtle.importKey('raw', p, P256, false, []);
    return new Uint8Array(await subtle.deriveBits({ name: 'ECDH', public: theirs }, k, 256));
  }
  const shared = async (first, second, enc, to, from) => expand(KEM, await extract(KEM, none, 'eae_prk', join(first, second)), 'shared_secret', join(enc, to, from), 32);
  async function cipher(secret, { info = none, aad = none, psk = none, id = none }, use) {
    const about = join([psk.length ? 3 : 2], await extract(HPKE, none, 'psk_id_hash', id), await extract(HPKE, none, 'info_hash', info));
    const s = await extract(HPKE, secret, 'secret', psk);
    const key = await subtle.importKey('raw', await expand(HPKE, s, 'key', about, 16), 'AES-GCM', false, [use]);
    return [{ name: 'AES-GCM', iv: await expand(HPKE, s, 'base_nonce', about, 12), additionalData: aad }, key];
  }
  async function pair() {
    const k = await subtle.generateKey(P256, false, ['deriveBits']);
    return { k: k.privateKey, p: new Uint8Array(await subtle.exportKey('raw', k.publicKey)) };
  }
  return {
    pair, raw, join, mac, meet,
    async seal(from, to, about, message, once) {
      const e = once || await pair(), secret = await shared(await meet(e.k, to), await meet(from.k, to), e.p, to, from.p);
      const [how, key] = await cipher(secret, about, 'encrypt');
      return join(e.p, new Uint8Array(await subtle.encrypt(how, key, message)));
    },
    /* Fails if it is not for us, not from them, not about this, or was changed on its way. */
    async open(me, from, about, letter) {
      const enc = letter.slice(0, 65), secret = await shared(await meet(me.k, enc), await meet(me.k, from), enc, me.p, from);
      const [how, key] = await cipher(secret, about, 'decrypt');
      return new Uint8Array(await subtle.decrypt(how, key, letter.slice(65)));
    },
  };
})();
