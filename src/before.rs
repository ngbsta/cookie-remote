//! Until 3.0 this program was called Cookie Remote. Whatever still has to know that name is kept here, each with its reason.
use serde_json::Value;
use std::io::{self, ErrorKind};
use std::path::Path;

/// Folders, the entry in Windows' list of programs that start with it and the firewall rule had this name.
#[cfg_attr(not(windows), allow(dead_code))]
pub const NAME: &str = "Cookie Remote";
/// By this hidden window versions up to 2.0 and their setup find a running copy, and we find one of theirs.
#[cfg(windows)]
pub const WINDOW: windows::core::PCWSTR = windows::core::w!("CookieRemoteHost");
/// Two copies that start at the same moment take turns with this.
#[cfg(windows)]
pub const TURN: windows::core::PCWSTR = windows::core::w!("Local\\CookieRemoteStart");
/// The icons on the phones' home screens lead to cookie.local.
pub const HOST: &str = "cookie";

/// Takes the settings along from the old folder; true if there was something to take.
///
/// Nothing in the old folder is changed. Should this be cut short, the next start does it again, and whoever goes back to an older
/// version finds everything as it was. The setup may already have made the new folder, with nothing but a language in it.
pub fn settings(old: &Path, new: &Path) -> io::Result<bool> {
    let read = |d: &Path| match crate::config::patient(|| crate::config::read(d)) {
        Err(e) if e.kind() == ErrorKind::NotFound => Ok(None),
        // What is not a settings file at all counts as none, the older versions did the same.
        r => r.map(|b| serde_json::from_slice::<Value>(&b).ok().filter(Value::is_object)),
    };
    let here = read(new)?;
    if here.as_ref().is_some_and(whole) {
        return Ok(false);
    }
    let Some(mut o) = read(old)?.filter(whole) else { return Ok(false) };
    if let Some(l) = here.and_then(|h| h["lang"].as_str().map(str::to_string)).filter(|_| o["lang"].as_str().unwrap_or("").is_empty()) {
        o["lang"] = l.into();
    }
    crate::config::write(new, &serde_json::to_vec_pretty(&o)?)?;
    Ok(true)
}

/// Settings that this program or an older version wrote. The setup's own file has neither a key nor devices.
fn whole(v: &Value) -> bool {
    v["key"].as_str().is_some_and(|k| !k.is_empty()) || v["devices"].is_array()
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;
    fn dirs() -> (std::path::PathBuf, std::path::PathBuf) {
        let d = std::env::temp_dir().join(format!("cookimote-old-{}", crate::util::hex(&crate::util::random::<4>())));
        (d.join("old"), d.join("new"))
    }
    const OLD: &str = "{\"key\":\"abcdefghijkmnpqrstuvwxyz23\",\"lang\":\"\",\"skin\":\"oven\",\"favs\":[{\"name\":\"Ünlü\",\"icon\":\"\",\"url\":\"a.b\"}],\"tray_note\":true}";
    #[test]
    fn everything_comes_along_once() {
        let (o, n) = dirs();
        assert!(!settings(&o, &n).unwrap() && !n.exists());
        fs::create_dir_all(&o).unwrap();
        fs::create_dir_all(&n).unwrap();
        fs::write(o.join("settings.json"), format!("\u{feff}{OLD}")).unwrap();
        // The setup was here first.
        fs::write(n.join("settings.json"), "{\"lang\":\"tr\"}").unwrap();
        assert!(settings(&o, &n).unwrap());
        let v: Value = serde_json::from_slice(&fs::read(n.join("settings.json")).unwrap()).unwrap();
        assert!(v["key"] == "abcdefghijkmnpqrstuvwxyz23" && v["lang"] == "tr" && v["skin"] == "oven" && v["favs"][0]["name"] == "Ünlü" && v["tray_note"] == true, "{v}");
        assert_eq!(fs::read_to_string(o.join("settings.json")).unwrap(), format!("\u{feff}{OLD}"));
        // From here on only the new ones count.
        fs::write(n.join("settings.json"), "{\"devices\":[],\"lang\":\"de\"}").unwrap();
        assert!(!settings(&o, &n).unwrap());
        // A language chosen in the older version stays.
        fs::write(n.join("settings.json"), "{\"lang\":\"tr\"}").unwrap();
        fs::write(o.join("settings.json"), OLD.replace("\"lang\":\"\"", "\"lang\":\"cs\"")).unwrap();
        assert!(settings(&o, &n).unwrap() && fs::read_to_string(n.join("settings.json")).unwrap().contains("\"cs\""));
        fs::remove_dir_all(o.parent().unwrap()).unwrap();
    }
    #[test]
    fn cut_short_it_starts_over() {
        let (o, n) = dirs();
        fs::create_dir_all(&o).unwrap();
        fs::write(o.join("settings.json"), OLD).unwrap();
        // The power went while the new file was being written.
        fs::create_dir_all(&n).unwrap();
        fs::write(n.join("settings.tmp"), &OLD[..40]).unwrap();
        assert!(settings(&o, &n).unwrap());
        // The new one cannot be written, as on a full disk: the old one stays and it says so.
        fs::remove_dir_all(&n).unwrap();
        fs::write(&n, "in the way").unwrap();
        assert!(settings(&o, &n).is_err() && fs::read_to_string(o.join("settings.json")).unwrap() == OLD);
        fs::remove_file(&n).unwrap();
        assert!(settings(&o, &n).unwrap());
        // Neither a broken file nor an empty one is worth anything.
        fs::write(n.join("settings.json"), "{}").unwrap();
        fs::write(o.join("settings.json"), "broken").unwrap();
        assert!(!settings(&o, &n).unwrap());
        fs::remove_dir_all(o.parent().unwrap()).unwrap();
    }
}
