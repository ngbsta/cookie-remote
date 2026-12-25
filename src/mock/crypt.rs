//! The stand-in for the cryptography that Windows brings: the same three things, done by crates that are only there for the tests.
use aes_gcm::aead::{Aead, KeyInit, Payload};
use aes_gcm::Aes128Gcm;
use p256::elliptic_curve::sec1::ToSec1Point;
use p256::{PublicKey, SecretKey};

pub fn pair() -> Option<([u8; 32], [u8; 65])> {
    let d = SecretKey::from_slice(&crate::util::random::<32>()).ok()?;
    Some((d.to_bytes().into(), d.public_key().to_sec1_point(false).as_bytes().try_into().ok()?))
}
/// What both ends arrive at: one with its private key and the other's public one, the other the other way round.
pub fn meet(private: &[u8; 32], _mine: &[u8; 65], theirs: &[u8; 65]) -> Option<[u8; 32]> {
    let (d, q) = (SecretKey::from_slice(private).ok()?, PublicKey::from_sec1_bytes(theirs).ok()?);
    p256::ecdh::diffie_hellman(d.to_nonzero_scalar(), q.as_affine()).raw_secret_bytes().as_slice().try_into().ok()
}
pub fn lock(key: &[u8; 16], nonce: &[u8; 12], aad: &[u8], msg: &[u8]) -> Option<Vec<u8>> {
    Aes128Gcm::new(key.into()).encrypt(nonce.into(), Payload { msg, aad }).ok()
}
pub fn unlock(key: &[u8; 16], nonce: &[u8; 12], aad: &[u8], msg: &[u8]) -> Option<Vec<u8>> {
    Aes128Gcm::new(key.into()).decrypt(nonce.into(), Payload { msg, aad }).ok()
}
