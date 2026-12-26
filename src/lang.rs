//! The languages. One file each under web/lang holds everything the phone, the window and the tray say.
use serde_json::{json, Map, Value};

/// Code, Windows' number for the language, texts. In the order of their own names.
const ALL: [(&str, u16, &str); 8] = [
    ("cs", 0x05, include_str!("../web/lang/cs.json")),
    ("de", 0x07, include_str!("../web/lang/de.json")),
    ("en", 0x09, include_str!("../web/lang/en.json")),
    ("es", 0x0a, include_str!("../web/lang/es.json")),
    ("fr", 0x0c, include_str!("../web/lang/fr.json")),
    ("pl", 0x15, include_str!("../web/lang/pl.json")),
    ("sk", 0x1b, include_str!("../web/lang/sk.json")),
    ("tr", 0x1f, include_str!("../web/lang/tr.json")),
];

pub fn known(code: &str) -> Option<&'static str> {
    ALL.iter().find(|l| l.0 == code).map(|l| l.0)
}

/// The language Windows itself is shown in, or English if there are no texts for that one.
pub fn from_windows(id: u16) -> &'static str {
    ALL.iter().find(|l| l.1 == id & 0x3ff).map_or("en", |l| l.0)
}

fn texts(code: &str, built_in: &str) -> Value {
    let live = crate::util::test_switch("COOKIMOTE_WEB").and_then(|d| std::fs::read_to_string(std::path::Path::new(&d).join(format!("lang/{code}.json"))).ok());
    serde_json::from_str(live.as_deref().unwrap_or(built_in)).unwrap_or_default()
}

/// Every language's name and its texts for one of the two pages ("phone" or "window"), as JavaScript.
pub fn for_page(part: &str) -> String {
    let all: Map<String, Value> = ALL
        .iter()
        .map(|l| {
            let mut v = texts(l.0, l.2);
            let mut w = v["both"].take();
            if let (Some(w), Value::Object(p)) = (w.as_object_mut(), v[part].take()) {
                w.extend(p);
            }
            (l.0.to_string(), json!({"name": v["name"], "w": w}))
        })
        .collect();
    Value::from(all).to_string().replace("</", "<\\/")
}

/// What a browser is told that is too old for the page: title and words, by language.
pub fn aged() -> String {
    let all: Map<String, Value> = ALL.iter().map(|l| (l.0.to_string(), json!([texts(l.0, l.2)["phone"]["agedT"], texts(l.0, l.2)["phone"]["agedB"]]))).collect();
    Value::from(all).to_string().replace("</", "<\\/")
}

/// What the tray icon, its menu and the notes say.
#[cfg_attr(not(windows), allow(dead_code))]
pub fn tray(code: &str, key: &str, args: &[&str]) -> String {
    say("tray", code, key, args)
}
/// One text out of a part of a language. "%1" and "%2" are filled in.
pub fn say(part: &str, code: &str, key: &str, args: &[&str]) -> String {
    let l = ALL.iter().find(|l| l.0 == code).unwrap_or(&ALL[2]);
    let t = texts(l.0, l.2);
    // In one go, so that a "%2" inside a name stays what it is.
    let mut out = String::new();
    let mut c = t[part][key].as_str().unwrap_or_default().chars().peekable();
    while let Some(x) = c.next() {
        match c.peek().and_then(|d| d.to_digit(10)).filter(|_| x == '%') {
            Some(n) => {
                c.next();
                out += args.get(n.wrapping_sub(1) as usize).unwrap_or(&"");
            }
            None => out.push(x),
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeSet;

    fn all() -> Vec<(&'static str, Value)> {
        ALL.iter().map(|l| (l.0, serde_json::from_str(l.2).expect(l.0))).collect()
    }
    fn holes(s: &str) -> BTreeSet<char> {
        s.match_indices('%').filter_map(|(i, _)| s[i + 1..].chars().next()).filter(char::is_ascii_digit).collect()
    }

    #[test]
    fn every_language_says_everything() {
        let all = all();
        let en = &all[2].1;
        for (code, l) in &all {
            assert!(l["name"].as_str().is_some_and(|n| !n.is_empty()), "{code}");
            for part in ["both", "phone", "get", "window", "tray"] {
                let (a, b) = (en[part].as_object().unwrap(), l[part].as_object().unwrap());
                assert_eq!(a.keys().collect::<Vec<_>>(), b.keys().collect::<Vec<_>>(), "{code} {part}");
                for (k, v) in b {
                    let (v, e) = (v.as_str().unwrap(), a[k].as_str().unwrap());
                    assert!(!v.is_empty() && v.trim() == v, "{code} {part} {k}");
                    // Around a time of day, %2 is the time together with the word or the ending that goes with it.
                    if ["ends", "at", "shutAt"].contains(&k.as_str()) && part == "phone" {
                        assert_eq!(holes(v).len(), 1, "{code} {k}");
                    } else {
                        assert_eq!(holes(v), holes(e), "{code} {part} {k}");
                    }
                }
            }
        }
    }
    #[test]
    fn windows_numbers() {
        // Turkish, German (Austria), Czech, Spanish (Mexico), French (Canada), Slovak, Polish, English (UK), Italian
        let want = [(0x041f, "tr"), (0x0c07, "de"), (0x0405, "cs"), (0x080a, "es"), (0x0c0c, "fr"), (0x041b, "sk"), (0x0415, "pl"), (0x0809, "en"), (0x0410, "en")];
        for (id, l) in want {
            assert_eq!(from_windows(id), l);
        }
        assert!(known("cs") == Some("cs") && known("it").is_none() && known("").is_none());
    }
    #[test]
    fn notes_fit_into_windows() {
        for l in ALL {
            for k in ["tray", "timer-soon", "open", "copy", "keep-on", "quit", "off", "port", "file", "files"] {
                let s = tray(l.0, k, &["a", "b"]);
                assert!(!s.is_empty() && !s.contains('%') && s.encode_utf16().count() < 255, "{} {k}", l.0);
            }
            assert!(tray(l.0, "off", &[]).encode_utf16().count() + 16 < 127);
            let odd = tray(l.0, "file", &["100%1.txt", "%2%1"]);
            assert!(odd.contains("100%1.txt") && odd.contains("%2%1"), "{odd}");
        }
    }
    #[test]
    fn pages_get_their_part() {
        let v: Value = serde_json::from_str(&for_page("window")).unwrap();
        assert!(v.as_object().unwrap().len() == 8 && v["de"]["name"] == "Deutsch" && v["tr"]["w"]["mins"] == "%1 dk" && v["en"]["w"]["e:off"].is_string() && v["en"]["w"]["pad"].is_null());
    }
}
