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
            favs: vec![f("YouTube", "https://www.youtube.com"), f("Netflix", "https://www.netflix.com"), f("Steam", "steam://open/main")],
            tray_note: false,
            paired: false,
            version: String::new(),
        }
    }
}

pub const MAX_FAVS: usize = 12;

impl Config {
    pub fn file(dir: &Path) -> PathBuf {
        dir.join("settings.json")
    }
    /// Reads the settings, repairing anything unusable. A new key is made only when there is none.
    pub fn load(dir: &Path) -> Config {
        let mut c: Config = std::fs::read_to_string(Self::file(dir)).ok().and_then(|s| serde_json::from_str(&s).ok()).unwrap_or_default();
        if c.key.len() < 20 {
            c.key = new_key();
        }
        if crate::lang::known(&c.lang).is_none() {
            c.lang.clear();
        }
        c.favs = clean_favs(c.favs);
        c
    }
    pub fn save(&self, dir: &Path) -> std::io::Result<()> {
        std::fs::create_dir_all(dir)?;
        let tmp = dir.join("settings.tmp");
        let mut f = std::fs::File::create(&tmp)?;
        f.write_all(&serde_json::to_vec_pretty(self).unwrap_or_default())?;
        // Really on the disk before it takes the old file's place: a power cut must not cost the key and the favourites.
        f.sync_all()?;
        drop(f);
        std::fs::rename(&tmp, Self::file(dir))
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
        let d = std::env::temp_dir().join(format!("cookie-cfg-{}", crate::util::hex(&crate::util::random::<4>())));
        let a = Config::load(&d);
        assert_eq!(a.key.len(), 26);
        a.save(&d).unwrap();
        assert_eq!(Config::load(&d).key, a.key);
        std::fs::write(Config::file(&d), "{\"key\":\"short\",\"lang\":\"xx\",\"favs\":[{\"name\":\" \",\"url\":\"a\"},{\"name\":\"School\",\"url\":\"example.org\"}]}").unwrap();
        let c = Config::load(&d);
        assert!(c.key.len() == 26 && c.lang.is_empty() && c.favs.len() == 1 && c.favs[0].name == "School");
        std::fs::write(Config::file(&d), "broken").unwrap();
        assert_eq!(Config::load(&d).favs.len(), 3);
        let _ = std::fs::remove_dir_all(&d);
    }
}
