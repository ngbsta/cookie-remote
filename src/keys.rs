//! Key names used on the wire and the Windows key codes behind them.

pub fn vk(name: &str) -> Option<u16> {
    let b = name.as_bytes();
    if b.len() == 1 && (b[0].is_ascii_lowercase() || b[0].is_ascii_digit()) {
        return Some(b[0].to_ascii_uppercase() as u16);
    }
    if let Some(n) = name.strip_prefix('f').and_then(|n| n.parse::<u16>().ok()).filter(|n| (1..=12).contains(n)) {
        return Some(0x6f + n);
    }
    Some(match name {
        "esc" => 0x1b,
        "tab" => 0x09,
        "enter" => 0x0d,
        "back" => 0x08,
        "del" => 0x2e,
        "space" => 0x20,
        "ins" => 0x2d,
        "left" => 0x25,
        "up" => 0x26,
        "right" => 0x27,
        "down" => 0x28,
        "home" => 0x24,
        "end" => 0x23,
        "pgup" => 0x21,
        "pgdn" => 0x22,
        "prtsc" => 0x2c,
        "menu" => 0x5d,
        "win" => 0x5b,
        "ctrl" => 0x11,
        "alt" => 0x12,
        "shift" => 0x10,
        "plus" => 0x6b,
        "minus" => 0x6d,
        "mute" => 0xad,
        "voldn" => 0xae,
        "volup" => 0xaf,
        "next" => 0xb0,
        "prev" => 0xb1,
        "play" => 0xb3,
        _ => return None,
    })
}

/// Modifier letters: c(trl) a(lt) s(hift) w(in).
pub fn mods(s: &str) -> Vec<u16> {
    s.chars().filter_map(|c| match c {
        'c' => Some(0x11),
        'a' => Some(0x12),
        's' => Some(0x10),
        'w' => Some(0x5b),
        _ => None,
    }).collect()
}

/// Keys that need the "extended" flag to be told apart from the number pad.
#[cfg_attr(not(windows), allow(dead_code))]
pub fn extended(vk: u16) -> bool {
    matches!(vk, 0x21..=0x28 | 0x2c..=0x2e | 0x5b..=0x5d | 0xad..=0xb3)
}

/// Modifiers down, key down and up, modifiers up, as one batch so nothing can slip in between.
pub fn tap(m: &str, name: &str) -> Vec<(u16, bool)> {
    let Some(k) = vk(name) else { return Vec::new() };
    let ms: Vec<u16> = mods(m).into_iter().filter(|x| *x != k).collect();
    let mut v: Vec<(u16, bool)> = ms.iter().map(|x| (*x, true)).collect();
    v.extend([(k, true), (k, false)]);
    v.extend(ms.iter().rev().map(|x| (*x, false)));
    v
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn names_and_order() {
        assert_eq!((vk("a"), vk("7"), vk("f1"), vk("f12"), vk("f13"), vk("nope")), (Some(0x41), Some(0x37), Some(0x70), Some(0x7b), None, None));
        assert_eq!(tap("cs", "esc"), [(0x11, true), (0x10, true), (0x1b, true), (0x1b, false), (0x10, false), (0x11, false)]);
        assert_eq!(tap("", "win"), [(0x5b, true), (0x5b, false)]);
        assert!(tap("c", "bilinmeyen").is_empty());
    }
}
