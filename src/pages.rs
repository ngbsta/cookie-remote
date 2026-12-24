//! The two web pages, built into the exe: fonts, icons, styles and code in one file each.
use crate::config::SKINS;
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
        let live = crate::util::test_switch("COOKIMOTE_WEB").and_then(|d| std::fs::read_to_string(std::path::Path::new(&d).join($n)).ok());
        live.unwrap_or_else(|| include_str!(concat!("../web/", $n)).to_string())
    }};
}

fn build(html: String, css: &[String], js: &[String], part: &str, skin: &str) -> Page {
    let font = |f: &[u8]| crate::util::base64(f);
    // The second file adds Turkish and Central European letters.
    const EXT: &str = "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113";
    let face = |f: &[u8], range: String| format!("@font-face{{font-family:Gabarito;font-weight:400 900;src:url(data:font/woff2;base64,{}) format('woff2'){range}}}", font(f));
    let faces = face(include_bytes!("../web/gabarito.woff2"), String::new()) + &face(include_bytes!("../web/gabarito-ext.woff2"), format!(";unicode-range:{EXT}"));
    // The letters of the themes. A browser only unpacks what the page really shows.
    let more = |n: &str, f: &[u8]| format!("@font-face{{font-family:\"{n}\";src:url(data:font/woff2;base64,{}) format('woff2')}}", font(f));
    let faces = faces + &more("Jersey 10", include_bytes!("../web/skins/fonts/jersey10.woff2")) + &more("Jersey 15", include_bytes!("../web/skins/fonts/jersey15.woff2")) + &more("Jersey 20", include_bytes!("../web/skins/fonts/jersey20.woff2"))
        + &more("Corben", include_bytes!("../web/skins/fonts/corben.woff2")) + &more("Jost", include_bytes!("../web/skins/fonts/jost.woff2")) + &more("Caveat", include_bytes!("../web/skins/fonts/caveat.woff2"));
    let h = html
        .replace("/*CSS*/", &format!("{faces}\n{}", css.concat()))
        .replace("<!--ICONS-->", &web!("icons.svg"))
        .replace("/*JS*/", &js.concat())
        .replace("/*LANGS*/{}", &crate::lang::for_page(part))
        .replace("%SKIN%", skin)
        .replace("%VER%", crate::app::VERSION)
        .replace("%BUILD%", crate::app::BUILD)
        .replace("%PICS%", &PICTURES.iter().map(|p| p.0).collect::<Vec<_>>().join(" "))
        .replace("%WAKE%", &font(include_bytes!("../web/wake.mp4")));
    let gz = gzip(h.as_bytes());
    let etag = format!("\"{}\"", &crate::util::hex(&hmac_sha256::Hash::hash(&gz))[..16]);
    Page { gz, etag }
}

impl Clone for Page {
    fn clone(&self) -> Self {
        Page { gz: self.gz.clone(), etag: self.etag.clone() }
    }
}

macro_rules! pictures {
    ($($n:literal)*) => { &[$(($n, include_bytes!(concat!("../web/skins/oven/", $n, ".webp")))),*] };
}
/// The pictures of the Oven theme. A page asks for them only while it wears that theme.
const PICTURES: &[(&str, &[u8])] = pictures!("oven" "cold" "bake-000" "bake-014" "bake-026" "bake-036" "bake-045" "bake-054" "bake-064" "bake-076" "bake-088" "bake-100" "bake-done"
    "key" "key-dn" "big" "big-dn" "red" "red-dn" "teal" "knob" "knob-dn" "niche" "frame" "handle" "magnet" "jewel" "look-milk" "look-oven" "look-pixel");

pub fn picture(name: &str) -> Option<std::borrow::Cow<'static, [u8]>> {
    let n = name.strip_suffix(".webp")?;
    let p = PICTURES.iter().find(|p| p.0 == n)?;
    Some(match crate::util::test_switch("COOKIMOTE_WEB").and_then(|d| std::fs::read(std::path::Path::new(&d).join("skins/oven").join(name)).ok()) {
        Some(b) => b.into(),
        None => p.1.into(),
    })
}

/// The Pixel theme lives in a scope of its own, so its names cannot get in the way of the page's. The last file says what the page gets to see.
fn pixel(last: &[String]) -> String {
    let art = [web!("skins/pixel-engine.js"), web!("skins/pixel-icons.js"), web!("skins/pixel-cast.js"), web!("skins/pixel-city.js"), web!("skins/pixel-chase.js"), web!("skins/pixel-marks.js")];
    format!("SKINS.pixel = (() => {{\n{}\n{}\n}})();\n", art.join("\n"), last.join("\n"))
}

/// One page for each theme: it comes dressed, so nobody sees another one first.
fn dressed(slots: &'static [OnceLock<Page>; SKINS.len()], f: fn(&'static str) -> Page) -> std::borrow::Cow<'static, Page> {
    let n = crate::app::app().skin();
    #[cfg(not(windows))]
    if crate::util::test_switch("COOKIMOTE_WEB").is_some() {
        return std::borrow::Cow::Owned(f(n));
    }
    std::borrow::Cow::Borrowed(slots[SKINS.iter().position(|s| *s == n).unwrap_or(0)].get_or_init(|| f(n)))
}

pub fn phone() -> std::borrow::Cow<'static, Page> {
    static P: [OnceLock<Page>; SKINS.len()] = [const { OnceLock::new() }; SKINS.len()];
    dressed(&P, |skin| {
        let css = [web!("base.css"), web!("phone.css"), web!("skins/skins.css"), web!("skins/oven.css"), web!("skins/oven-phone.css"), web!("skins/pixel.css"), web!("skins/pixel-phone.css")];
        let js = [web!("shared.js"), web!("words.js"), web!("host.js"), web!("crypto.js"), web!("way.js"), web!("link.js"), web!("pad.js"), web!("typing.js"), web!("player.js"), web!("screen.js"), web!("more.js"), web!("skin.js"), web!("skin-phone.js"), web!("skins/oven-phone.js"), pixel(&[web!("skins/pixel-yard.js"), web!("skins/pixel-phone.js")]), web!("phone.js")];
        build(web!("phone.html"), &css, &js, "phone", skin)
    })
}

pub fn pc() -> std::borrow::Cow<'static, Page> {
    static P: [OnceLock<Page>; SKINS.len()] = [const { OnceLock::new() }; SKINS.len()];
    dressed(&P, |skin| {
        let css = [web!("base.css"), web!("pc.css"), web!("skins/skins.css"), web!("skins/oven.css"), web!("skins/oven-pc.css"), web!("skins/pixel.css"), web!("skins/pixel-pc.css")];
        let js = [web!("shared.js"), web!("words.js"), web!("skin.js"), web!("skins/oven-pc.js"), pixel(&[web!("skins/pixel-pc.js")]), web!("pc.js")];
        build(web!("pc.html"), &css, &js, "window", skin)
    })
}
