//! The two web pages, built into the exe: fonts, icons, styles and code in one file each.
use crate::util::gzip;
use std::sync::OnceLock;

pub const ICON_48: &[u8] = include_bytes!("../assets/icons/cookie-48.png");
pub const TILE_180: &[u8] = include_bytes!("../assets/icons/phone-180.png");
pub const TILE_512: &[u8] = include_bytes!("../assets/icons/phone-512.png");

pub struct Page {
    pub gz: Vec<u8>,
    pub etag: String,
}

macro_rules! web {
    ($n:literal) => {{
        let live = crate::util::test_switch("COOKIE_WEB").and_then(|d| std::fs::read_to_string(std::path::Path::new(&d).join($n)).ok());
        live.unwrap_or_else(|| include_str!(concat!("../web/", $n)).to_string())
    }};
}

fn build(html: String, css: &[String], js: &[String], part: &str) -> Page {
    let font = |f: &[u8]| crate::util::base64(f);
    // The second file adds Turkish and Central European letters.
    const EXT: &str = "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113";
    let face = |f: &[u8], range: String| format!("@font-face{{font-family:Gabarito;font-weight:400 900;src:url(data:font/woff2;base64,{}) format('woff2'){range}}}", font(f));
    let faces = face(include_bytes!("../web/gabarito.woff2"), String::new()) + &face(include_bytes!("../web/gabarito-ext.woff2"), format!(";unicode-range:{EXT}"));
    let h = html
        .replace("/*CSS*/", &format!("{faces}\n{}", css.concat()))
        .replace("<!--ICONS-->", &web!("icons.svg"))
        .replace("/*JS*/", &js.concat())
        .replace("/*LANGS*/{}", &crate::lang::for_page(part))
        .replace("%VER%", crate::app::VERSION)
        .replace("%WAKE%", &font(include_bytes!("../web/wake.mp4")));
    let gz = gzip(h.as_bytes());
    let etag = format!("\"{}\"", &crate::util::hex(&hmac_sha256::Hash::hash(&gz))[..16]);
    Page { gz, etag }
}

fn cached(slot: &'static OnceLock<Page>, f: fn() -> Page) -> std::borrow::Cow<'static, Page> {
    #[cfg(not(windows))]
    if crate::util::test_switch("COOKIE_WEB").is_some() {
        return std::borrow::Cow::Owned(f());
    }
    std::borrow::Cow::Borrowed(slot.get_or_init(f))
}

impl Clone for Page {
    fn clone(&self) -> Self {
        Page { gz: self.gz.clone(), etag: self.etag.clone() }
    }
}

pub fn phone() -> std::borrow::Cow<'static, Page> {
    static P: OnceLock<Page> = OnceLock::new();
    cached(&P, || build(web!("phone.html"), &[web!("base.css"), web!("phone.css")], &[web!("shared.js"), web!("words.js"), web!("link.js"), web!("pad.js"), web!("typing.js"), web!("player.js"), web!("screen.js"), web!("more.js"), web!("phone.js")], "phone"))
}

pub fn pc() -> std::borrow::Cow<'static, Page> {
    static P: OnceLock<Page> = OnceLock::new();
    cached(&P, || build(web!("pc.html"), &[web!("base.css"), web!("pc.css")], &[web!("shared.js"), web!("words.js"), web!("pc.js")], "window"))
}
