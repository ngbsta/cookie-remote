//! Windows' own cryptography (CNG), as far as remote access needs it: P-256 and AES-GCM. What is built of them stands in remote/hpke.rs.
use windows::core::PCWSTR;
use windows::Win32::Security::Cryptography::*;

struct Handle(BCRYPT_KEY_HANDLE);
impl Drop for Handle {
    fn drop(&mut self) {
        let _ = unsafe { BCryptDestroyKey(self.0) };
    }
}
struct Secret(BCRYPT_SECRET_HANDLE);
impl Drop for Secret {
    fn drop(&mut self) {
        let _ = unsafe { BCryptDestroySecret(self.0) };
    }
}

/// The header of a key and what follows it: X, Y and, for a private one, the key itself.
fn blob(magic: u32, parts: &[&[u8]]) -> Vec<u8> {
    let mut b = [magic.to_le_bytes(), 32u32.to_le_bytes()].concat();
    parts.iter().for_each(|p| b.extend_from_slice(p));
    b
}
/// Windows only takes points that are on the curve.
fn import(kind: PCWSTR, b: &[u8]) -> Option<Handle> {
    let mut k = BCRYPT_KEY_HANDLE::default();
    unsafe { BCryptImportKeyPair(BCRYPT_ECDH_P256_ALG_HANDLE, None, kind, &mut k, b, 0) }.ok().ok()?;
    Some(Handle(k))
}

pub fn pair() -> Option<([u8; 32], [u8; 65])> {
    let mut k = BCRYPT_KEY_HANDLE::default();
    let mut b = [0u8; 8 + 96];
    let mut n = 0;
    unsafe {
        BCryptGenerateKeyPair(BCRYPT_ECDH_P256_ALG_HANDLE, &mut k, 256, 0).ok().ok()?;
        let k = Handle(k);
        BCryptFinalizeKeyPair(k.0, 0).ok().ok()?;
        BCryptExportKey(k.0, None, BCRYPT_ECCPRIVATE_BLOB, Some(&mut b), &mut n, 0).ok().ok()?;
    }
    let mut public = [4u8; 65];
    public[1..].copy_from_slice(&b[8..72]);
    Some((b[72..].try_into().ok()?, public))
}
/// What both ends arrive at: one with its private key and the other's public one, the other the other way round.
pub fn meet(private: &[u8; 32], mine: &[u8; 65], theirs: &[u8; 65]) -> Option<[u8; 32]> {
    if theirs[0] != 4 {
        return None;
    }
    let me = import(BCRYPT_ECCPRIVATE_BLOB, &blob(BCRYPT_ECDH_PRIVATE_P256_MAGIC, &[&mine[1..], private]))?;
    let they = import(BCRYPT_ECCPUBLIC_BLOB, &blob(BCRYPT_ECDH_PUBLIC_P256_MAGIC, &[&theirs[1..]]))?;
    let mut s = BCRYPT_SECRET_HANDLE::default();
    let (mut o, mut n) = ([0u8; 32], 0);
    unsafe {
        BCryptSecretAgreement(me.0, they.0, &mut s, 0).ok().ok()?;
        let s = Secret(s);
        BCryptDeriveKey(s.0, BCRYPT_KDF_RAW_SECRET, None, Some(&mut o), &mut n, 0).ok().ok()?;
    }
    // It comes with its smallest digit first.
    o.reverse();
    (n == 32).then_some(o)
}

fn gcm(key: &[u8; 16], nonce: &[u8; 12], aad: &[u8], tag: &mut [u8; 16], msg: &[u8], lock: bool) -> Option<Vec<u8>> {
    let mut k = BCRYPT_KEY_HANDLE::default();
    unsafe { BCryptGenerateSymmetricKey(BCRYPT_AES_GCM_ALG_HANDLE, &mut k, None, key, 0) }.ok().ok()?;
    let k = Handle(k);
    let i = BCRYPT_AUTHENTICATED_CIPHER_MODE_INFO {
        cbSize: size_of::<BCRYPT_AUTHENTICATED_CIPHER_MODE_INFO>() as u32, dwInfoVersion: BCRYPT_AUTHENTICATED_CIPHER_MODE_INFO_VERSION, pbNonce: nonce.as_ptr() as *mut u8, cbNonce: 12,
        pbAuthData: aad.as_ptr() as *mut u8, cbAuthData: aad.len() as u32, pbTag: tag.as_mut_ptr(), cbTag: 16, ..Default::default()
    };
    let (mut o, mut n) = (vec![0u8; msg.len()], 0);
    let i = Some(&i as *const _ as *const _);
    unsafe { if lock { BCryptEncrypt(k.0, Some(msg), i, None, Some(&mut o), &mut n, BCRYPT_FLAGS(0)) } else { BCryptDecrypt(k.0, Some(msg), i, None, Some(&mut o), &mut n, BCRYPT_FLAGS(0)) } }.ok().ok()?;
    (n as usize == msg.len()).then_some(o)
}
pub fn lock(key: &[u8; 16], nonce: &[u8; 12], aad: &[u8], msg: &[u8]) -> Option<Vec<u8>> {
    let mut tag = [0u8; 16];
    let mut o = gcm(key, nonce, aad, &mut tag, msg, true)?;
    o.extend(tag);
    Some(o)
}
pub fn unlock(key: &[u8; 16], nonce: &[u8; 12], aad: &[u8], msg: &[u8]) -> Option<Vec<u8>> {
    let (msg, tag) = msg.split_at_checked(msg.len().checked_sub(16)?)?;
    gcm(key, nonce, aad, &mut tag.try_into().ok()?, msg, false)
}
