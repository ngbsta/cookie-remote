//! The themes. Each one is a folder under web/themes that holds everything it needs, and build.rs puts all of them into the exe:
//! nothing in here, or anywhere else, knows one of them by name. What a folder can hold is written in web/themes/README.md.
use serde_json::{json, Value};
use std::borrow::Cow;
use std::sync::{Arc, OnceLock};

/// Makes a rule count for more than one with four names (#a) in it, and says nothing else.
const ABOVE: &str = ":not(#a#a#a#a#a)";

type Files = &'static [(&'static str, &'static [u8])];
static BUILT: &[(&str, Files)] = include!(concat!(env!("OUT_DIR"), "/themes.rs"));

pub struct Theme {
    pub id: String,
    about: Value,
    files: Vec<(String, Cow<'static, [u8]>)>,
}

/// All of them, in their order. The first one is the page as it is without a theme.
pub fn all() -> Vec<Arc<Theme>> {
    if let Some(d) = crate::util::test_switch("COOKIMOTE_WEB") {
        return sorted(live(&std::path::Path::new(&d).join("themes")));
    }
    static ALL: OnceLock<Vec<Arc<Theme>>> = OnceLock::new();
    ALL.get_or_init(|| sorted(BUILT.iter().map(|(id, f)| Theme::new(id, f.iter().map(|(n, b)| (n.to_string(), Cow::Borrowed(*b))).collect())).collect())).clone()
}
fn sorted(mut l: Vec<Theme>) -> Vec<Arc<Theme>> {
    l.sort_by_key(|t| (t.about["place"].as_i64().unwrap_or(1000), t.id.clone()));
    l.into_iter().map(Arc::new).collect()
}
/// For the tests: straight from the folder, so that a new theme is there without building anything.
fn live(dir: &std::path::Path) -> Vec<Theme> {
    let names = |d: &std::path::Path| std::fs::read_dir(d).into_iter().flatten().flatten().map(|e| e.path()).collect::<Vec<_>>();
    let mut l = Vec::new();
    for d in names(dir).into_iter().filter(|d| d.is_dir()) {
        let mut f = Vec::new();
        for p in names(&d).into_iter().flat_map(|p| if p.is_dir() { names(&p) } else { vec![p] }) {
            if let (Ok(b), Ok(n)) = (std::fs::read(&p), p.strip_prefix(&d)) {
                f.push((n.to_string_lossy().replace('\\', "/"), Cow::Owned(b)));
            }
        }
        l.push(Theme::new(&d.file_name().unwrap_or_default().to_string_lossy(), f));
    }
    l
}

/// The one with this name, or the first one.
pub fn or_first(id: &str) -> Arc<Theme> {
    let l = all();
    l.iter().find(|t| t.id == id).or(l.first()).cloned().expect("at least one theme")
}
pub fn known(id: &str) -> bool {
    all().iter().any(|t| t.id == id)
}

/// What the pages know of themes they do not wear: name, colour and a small picture. As JavaScript.
pub fn list() -> String {
    let first = or_first("");
    let l: Vec<Value> = all()
        .iter()
        .map(|t| {
            let look = t.file("look.webp").or(first.file("look.webp")).map(crate::util::base64).unwrap_or_default();
            json!({"id": t.id, "name": t.about["name"], "bar": t.about["bar"].as_str().or(first.about["bar"].as_str()), "look": format!("data:image/webp;base64,{look}")})
        })
        .collect();
    Value::from(l).to_string().replace("</", "<\\/")
}

impl Theme {
    fn new(id: &str, files: Vec<(String, Cow<'static, [u8]>)>) -> Theme {
        let about = files.iter().find(|f| f.0 == "theme.json").and_then(|f| serde_json::from_slice(&f.1).ok()).unwrap_or(Value::Null);
        Theme { id: id.into(), about, files }
    }
    fn file(&self, name: &str) -> Option<&[u8]> {
        self.files.iter().find(|f| f.0 == name).map(|f| f.1.as_ref())
    }
    /// The files for one of the two pages ("phone" or "window"): those that theme.json lists, else the usual ones that are there.
    fn text(&self, part: &str, end: &str) -> String {
        let usual = json!(["both.css", format!("{part}.css"), format!("{part}.js")]);
        let l = Some(&self.about[part]).filter(|l| l.is_array()).unwrap_or(&usual).clone();
        let l: Vec<&str> = l.as_array().into_iter().flatten().filter_map(Value::as_str).filter(|n| n.ends_with(end)).filter_map(|n| std::str::from_utf8(self.file(n)?).ok()).collect();
        l.join("\n")
    }
    fn css(&self, part: &str) -> String {
        let letters = self.about["letters"].as_object().into_iter().flatten().filter_map(|(n, f)| {
            let b = self.file(&format!("fonts/{}", f.as_str()?))?;
            Some(format!("@font-face{{font-family:\"{n}\";src:url(data:font/woff2;base64,{}) format('woff2')}}", crate::util::base64(b)))
        });
        let text = self.text(part, ".css");
        // A theme with a layout of its own stands above the rules of the page, whatever those say: so its name counts for more than anything in them.
        let own = self.about["layout"] == true;
        letters.collect::<String>() + &if own { text.replace(&format!("html.{}", self.id), &format!("html.{}{ABOVE}", self.id)) } else { text }
    }
    /// A theme's code has a scope of its own, so its names cannot get in the way of the page's. `picture("x")` is the address of pics/x.webp, `say("x")`
    /// one of its own words in the language of the page.
    fn js(&self, part: &str) -> String {
        let js = self.text(part, ".js");
        if js.is_empty() { js } else { format!("SKINS[{}] = ((picture, say) => {{\n{js}\n}})(n => PICTURES[{0}][n + '.webp'], sayer({}));\n", json!(self.id), self.about["words"]) }
    }
    fn pictures(&self) -> Vec<&str> {
        self.files.iter().filter_map(|f| f.0.strip_prefix("pics/")).collect()
    }
    /// Styles and code to stand in the page from the beginning, for the theme that is worn. The pictures come from this server, unless the page
    /// travels `alone` to a phone that has no way to it: then they are in it as well.
    pub fn inside(&self, part: &str, alone: bool) -> (String, String) {
        let mut css = self.css(part);
        let mut at = serde_json::Map::new();
        for n in self.pictures() {
            let a = match self.picture(n).filter(|_| alone) {
                Some(b) => format!("data:image/webp;base64,{}", crate::util::base64(b)),
                None => format!("/theme/{}/pics/{n}?v={}", self.id, crate::app::build()),
            };
            css = css.replace(&format!("url(pics/{n})"), &format!("url({a})"));
            at.insert(n.into(), a.into());
        }
        (css, format!("PICTURES[{}] = {};\n{}", json!(self.id), Value::from(at), self.js(part)))
    }
    /// The same for a page that puts the theme on later. It finds out by itself where the pictures are.
    pub fn pack(&self, part: &str) -> Vec<u8> {
        json!({"css": self.css(part), "js": self.js(part), "pics": self.pictures()}).to_string().into_bytes()
    }
    pub fn picture(&self, name: &str) -> Option<&[u8]> {
        self.file(&format!("pics/{name}"))
    }
    /// The colours around the page in the window: title bar, line around the window, letters.
    #[cfg_attr(not(windows), allow(dead_code))]
    pub fn frame(&self) -> [u32; 3] {
        let get = |t: &Theme, i: usize| u32::from_str_radix(t.about["frame"][i].as_str()?.strip_prefix('#')?, 16).ok();
        [0, 1, 2].map(|i| get(self, i).or_else(|| get(&or_first(""), i)).unwrap_or(0x15_2151))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn whole() {
        let l = all();
        // The first one is the page as it is. What others there are is nobody's business here: a new folder has to be enough for a new theme.
        assert_eq!((l[0].id.as_str(), l[0].frame()), ("milk", [0x15_2151, 0x2a_3a72, 0xaa_b8de]));
        for t in &l {
            assert!(t.about["name"]["en"].is_string() && known(&t.id) && t.picture("").is_none() && t.picture("../theme.json").is_none(), "{}", t.id);
            assert!(t.pictures().iter().all(|n| t.picture(n).is_some()), "{}", t.id);
            assert!(t.about["words"].as_object().into_iter().flatten().all(|w| w.1["en"].is_string()), "{}: a word without English", t.id);
            for part in ["phone", "window"] {
                let (css, js) = t.inside(part, false);
                assert!(!css.contains("url(pics/"), "{}: a picture that is not there", t.id);
                assert!(t.text(part, ".js").is_empty() || js.contains("return {"), "{} {part}: code that tells nothing", t.id);
                let (css, js) = t.inside(part, true);
                assert!(!(css + &js).contains("/theme/"), "{}: a picture that would not travel along", t.id);
                for n in t.about[part].as_array().into_iter().flatten() {
                    assert!(t.file(n.as_str().unwrap()).is_some(), "{} {n}", t.id);
                }
            }
        }
        assert!(!known("velvet") && or_first("velvet").id == "milk");
    }
    /// Whatever a folder does not have is taken from the first one, so a theme can be as small as a name.
    #[test]
    fn nearly_empty() {
        let t = Theme::new("bare", vec![("theme.json".into(), Cow::Borrowed(br##"{"frame":["#010203"]}"##))]);
        assert_eq!((t.frame(), t.inside("phone", false).0.as_str(), t.js("window").as_str()), ([0x01_0203, 0x2a_3a72, 0xaa_b8de], "", ""));
    }
}
