//! Settings kept in the user's app data folder. Nothing is ever written next to the exe or on the desktop.
use crate::util::{clip, new_key};
use serde::{Deserialize, Serialize};
use std::io::Write;
use std::path::{Path, PathBuf};

#[derive(Clone, Serialize, Deserialize, PartialEq, Debug)]
pub struct Fav {
    pub name: String,
    #[serde(default)]
    pub icon: String,
    pub url: String,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct Config {
    pub key: String,
    /// One of the languages in lang.rs, or empty as long as nobody chose one.
    pub lang: String,
    /// The theme of the pages, one of SKINS. All phones and the window wear the same.
    pub skin: String,
    pub favs: Vec<Fav>,
    /// The "still running in the tray" note is shown only once.
    pub tray_note: bool,
    /// A phone has connected at least once, so the window can open calmer.
    pub paired: bool,
    /// Version that ran last, to refresh the icon cache after an update.
    pub version: String,
}

impl Default for Config {
    fn default() -> Self {
        let f = |name: &str, url: &str| Fav { name: name.into(), icon: String::new(), url: url.into() };
        Config {
            key: String::new(),
            lang: String::new(),
            skin: SKINS[0].into(),
            favs: vec![f("YouTube", "https://www.youtube.com"), f("Netflix", "https://www.netflix.com"), f("Steam", "steam://open/main")],
            tray_note: false,
            paired: false,
            version: String::new(),
        }
    }
}

pub const MAX_FAVS: usize = 12;
/// The first one is the page without a skin.
pub const SKINS: [&str; 3] = ["milk", "oven", "pixel"];

pub fn known_skin(n: &str) -> Option<&'static str> {
    SKINS.into_iter().find(|s| *s == n)
}

/// Another program may hold on to the file for a moment: keep trying for a while. A file that is not there is no reason to wait.
pub fn patient<T>(f: impl Fn() -> std::io::Result<T>) -> std::io::Result<T> {
    for _ in 0..20 {
        match f() {
            Err(e) if e.kind() != std::io::ErrorKind::NotFound => std::thread::sleep(std::time::Duration::from_millis(100)),
            r => return r,
        }
    }
    f()
}

/// The settings as they are on the disk. Windows' own editor may have put its mark at the beginning.
pub fn read(dir: &Path) -> std::io::Result<Vec<u8>> {
    let b = std::fs::read(Config::file(dir))?;
    Ok(b.strip_prefix(b"\xef\xbb\xbf").map(<[u8]>::to_vec).unwrap_or(b))
}
pub fn write(dir: &Path, text: &[u8]) -> std::io::Result<()> {
    std::fs::create_dir_all(dir)?;
    let tmp = dir.join("settings.tmp");
    let mut f = std::fs::File::create(&tmp)?;
    f.write_all(text)?;
    // Really on the disk before it takes the old file's place: a power cut must not cost the key and the favourites.
    f.sync_all()?;
    drop(f);
    patient(|| std::fs::rename(&tmp, Config::file(dir)))
}

impl Config {
    pub fn file(dir: &Path) -> PathBuf {
        dir.join("settings.json")
    }
    /// Reads the settings. An error means that they are there, but cannot be read right now.
    pub fn load(dir: &Path) -> std::io::Result<Config> {
        match patient(|| read(dir)) {
            Err(e) if e.kind() != std::io::ErrorKind::NotFound => Err(e),
            r => Ok(r.ok().and_then(|b| serde_json::from_slice::<Config>(&b).ok()).unwrap_or_default().repaired()),
        }
    }
    /// Without anything unusable. A new key is made only when there is none.
    pub fn repaired(self) -> Config {
        let mut c = self;
        if c.key.len() < 20 {
            c.key = new_key();
        }
        if crate::lang::known(&c.lang).is_none() {
            c.lang.clear();
        }
        if known_skin(&c.skin).is_none() {
            c.skin = SKINS[0].into();
        }
        c.favs = clean_favs(c.favs);
        c
    }
    pub fn save(&self, dir: &Path) -> std::io::Result<()> {
        write(dir, &serde_json::to_vec_pretty(self).unwrap_or_default())
    }
}

pub fn clean_favs(v: Vec<Fav>) -> Vec<Fav> {
    v.into_iter()
        .map(|f| Fav {
            name: clip(f.name.trim(), 24).to_string(),
            icon: clip(f.icon.trim(), 8).to_string(),
            url: clip(f.url.trim(), 500).to_string(),
        })
        .filter(|f| !f.name.is_empty() && !f.url.is_empty())
        .take(MAX_FAVS)
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn load_save_repair() {
        let d = std::env::temp_dir().join(format!("cookimote-cfg-{}", crate::util::hex(&crate::util::random::<4>())));
        let a = Config::load(&d).unwrap();
        assert_eq!(a.key.len(), 26);
        a.save(&d).unwrap();
        assert_eq!(Config::load(&d).unwrap().key, a.key);
        std::fs::write(Config::file(&d), "{\"key\":\"short\",\"lang\":\"xx\",\"skin\":\"velvet\",\"favs\":[{\"name\":\" \",\"url\":\"a\"},{\"name\":\"School\",\"url\":\"example.org\"}]}").unwrap();
        let c = Config::load(&d).unwrap();
        assert!(c.key.len() == 26 && c.lang.is_empty() && c.skin == "milk" && c.favs.len() == 1 && c.favs[0].name == "School");
        std::fs::write(Config::file(&d), "broken").unwrap();
        assert_eq!(Config::load(&d).unwrap().favs.len(), 3);
        let _ = std::fs::remove_dir_all(&d);
    }
    /// Does something while another program holds on to the file for a moment.
    #[cfg(windows)]
    fn held<T>(f: &Path, text: &str, act: impl FnOnce() -> T) -> T {
        use std::os::windows::fs::OpenOptionsExt;
        std::fs::write(f, text).unwrap();
        let hold = std::fs::OpenOptions::new().read(true).share_mode(0).open(f).unwrap();
        let t = std::thread::spawn(move || {
            std::thread::sleep(std::time::Duration::from_millis(350));
            drop(hold);
        });
        let r = act();
        t.join().unwrap();
        r
    }
    /// Files cannot be held like that here. A folder in the file's place can neither be read nor replaced either.
    #[cfg(not(windows))]
    fn held<T>(f: &Path, text: &str, act: impl FnOnce() -> T) -> T {
        let _ = std::fs::remove_file(f);
        std::fs::create_dir_all(f.join("x")).unwrap();
        let (f, new, gone) = (f.to_path_buf(), f.with_extension("new"), f.with_extension("gone"));
        std::fs::write(&new, text).unwrap();
        let t = std::thread::spawn(move || {
            std::thread::sleep(std::time::Duration::from_millis(350));
            std::fs::rename(&f, &gone).unwrap();
            std::fs::rename(&new, &f).unwrap();
            std::fs::remove_dir_all(&gone).unwrap();
        });
        let r = act();
        t.join().unwrap();
        r
    }
    /// A scanner or a backup may hold on to the file right when Windows starts. That must not cost the key and the favourites.
    #[test]
    fn a_file_that_is_busy_for_a_moment() {
        let d = std::env::temp_dir().join(format!("cookimote-busy-{}", crate::util::hex(&crate::util::random::<4>())));
        std::fs::create_dir_all(&d).unwrap();
        let f = Config::file(&d);
        let c = held(&f, "\u{feff}{\"key\":\"abcdefghijkmnpqrstuvwxyz23\"}", || Config::load(&d)).unwrap();
        assert_eq!(c.key, "abcdefghijkmnpqrstuvwxyz23");
        let old = "{\"key\":\"an older one, to be replaced\"}";
        let saved = held(&f, old, || c.save(&d));
        assert!(saved.is_ok() && Config::load(&d).unwrap().key == c.key, "{saved:?}");
        let _ = std::fs::remove_dir_all(&d);
    }
}
