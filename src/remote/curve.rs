//! The one thing about P-256 that Windows does not do itself: finding the whole point from its first half. For the six digits (code.rs) a point is made out of what somebody types, and
//! browsers give out only the first half of what they calculate. None of the numbers in here is a secret that lasts, and it happens a few times in a day, so it is simple rather than fast.
use super::hpke::Public;

/// Below the prime of the curve, the lowest part first.
type N = [u64; 4];
const P: N = [u64::MAX, 0xffff_ffff, 0, 0xffff_ffff_0000_0001];
const B: N = [0x3bce_3c3e_27d2_604b, 0x651d_06b0_cc53_b0f6, 0xb3eb_bd55_7698_86bc, 0x5ac6_35d8_aa3a_93e7];

/// The sum, or the difference, and whether it went over the edge.
fn plus(a: &N, b: &N) -> (N, bool) {
    let (mut r, mut c) = ([0; 4], false);
    for i in 0..4 {
        let (x, p) = a[i].overflowing_add(b[i]);
        let (x, q) = x.overflowing_add(c as u64);
        (r[i], c) = (x, p || q);
    }
    (r, c)
}
fn minus(a: &N, b: &N) -> (N, bool) {
    let (mut r, mut c) = ([0; 4], false);
    for i in 0..4 {
        let (x, p) = a[i].overflowing_sub(b[i]);
        let (x, q) = x.overflowing_sub(c as u64);
        (r[i], c) = (x, p || q);
    }
    (r, c)
}
fn add(a: &N, b: &N) -> N {
    let (r, over) = plus(a, b);
    let (s, under) = minus(&r, &P);
    if over || !under { s } else { r }
}
fn sub(a: &N, b: &N) -> N {
    let (r, under) = minus(a, b);
    if under { plus(&r, &P).0 } else { r }
}
fn bits(n: &N) -> impl Iterator<Item = bool> + '_ {
    (0..256).rev().map(|i| n[i / 64] >> (i % 64) & 1 == 1)
}
fn mul(a: &N, b: &N) -> N {
    bits(b).fold([0; 4], |r, on| {
        let r = add(&r, &r);
        if on { add(&r, a) } else { r }
    })
}
fn pow(a: &N, e: &N) -> N {
    bits(e).fold([1, 0, 0, 0], |r, on| {
        let r = mul(&r, &r);
        if on { mul(&r, a) } else { r }
    })
}

/// The point with this first half: y² = x³ − 3x + b, and of the two the one that is even. None if there is no such point.
pub fn lift(half: &[u8; 32]) -> Option<Public> {
    let mut x = [0; 4];
    half.chunks_exact(8).rev().zip(&mut x).for_each(|(c, x)| *x = c.iter().fold(0, |n, b| n << 8 | u64::from(*b)));
    if !minus(&x, &P).1 {
        return None;
    }
    let square = add(&sub(&mul(&mul(&x, &x), &x), &add(&add(&x, &x), &x)), &B);
    // The root is the number to the power of (p + 1) / 4, if it has one.
    let y = pow(&square, &[0, 0x4000_0000, 0x4000_0000_0000_0000, 0x3fff_ffff_c000_0000]);
    if mul(&y, &y) != square {
        return None;
    }
    let y = if y[0] & 1 == 1 { sub(&[0; 4], &y) } else { y };
    let mut p = [4; 65];
    p[1..33].copy_from_slice(half);
    y.iter().rev().zip(p[33..].chunks_exact_mut(8)).for_each(|(n, c)| c.copy_from_slice(&n.to_be_bytes()));
    Some(p)
}

#[cfg(test)]
mod tests {
    use super::super::hpke::Pair;
    use super::*;
    #[test]
    fn whole_points_out_of_halves() {
        for _ in 0..20 {
            let k = Pair::new().unwrap().public;
            let p = lift(k[1..33].try_into().unwrap()).unwrap();
            assert_eq!(p[64] & 1, 0);
            if k[64] & 1 == 0 {
                assert_eq!(p, k);
            } else {
                // The other one: together they make the prime.
                let n = |b: &[u8]| { let mut n = [0; 4]; b.chunks_exact(8).rev().zip(&mut n).for_each(|(c, x)| *x = u64::from_be_bytes(c.try_into().unwrap())); n };
                assert_eq!(plus(&n(&p[33..]), &n(&k[33..])), (P, false));
            }
        }
        // About every second number is no first half of anything, and none beyond the prime is.
        let found = (0..=255u8).filter(|i| lift(&[*i; 32]).is_some()).count();
        assert!((90..166).contains(&found) && lift(&[255; 32]).is_none(), "{found}");
    }
}
