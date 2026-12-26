//! A pretend PC for the tests on Linux: records everything the phone does and lets a test choose what is "playing".
mod crypt;
mod wire;
pub use crypt::{lock, meet as p256_meet, pair as p256_pair, unlock};
pub use wire::Wire;

use crate::app::app;
use crate::clip::Content;
use crate::media::{Cmd, Pick, Program, Seen, Show, Tracks, Volume};
use crate::local::Request;
use crate::touch::Contact;
use crate::util::Lock;
use serde_json::{json, Value};
use std::net::Ipv4Addr;
use std::path::{Path, PathBuf};
use std::sync::Mutex;
use std::time::Instant;

struct Pc {
    log: Vec<Value>,
    t0: Option<Instant>,
    x: f64,
    y: f64,
    text: String,
    /// Suggestion an address bar shows after the caret, selected.
    rest: String,
    bar: Vec<String>,
    all: bool,
    down: Vec<u16>,
    /// The players that have something loaded, each the way the phone is told about one.
    shows: Vec<Value>,
    at: Option<Instant>,
    /// Programs that make a sound: id, name, how loud, muted.
    apps: Vec<(String, String, u8, bool)>,
    /// Open windows: number, program, title, and "min", "admin" in one text.
    wins: Vec<(u64, String, String, String)>,
    /// "lock" or "ask": Windows shows something that belongs to it alone.
    shut: &'static str,
    /// A browser is in front.
    web: bool,
    /// What keeps the phone from coming back by itself after a restart.
    boot: &'static str,
    vol: (u8, bool, String),
    mons: Vec<Monitor>,
    auto: bool,
    wall: String,
    touch_error: u32,
    held: Vec<char>,
    fingers: Vec<u32>,
    /// What the tray icon says.
    tip: String,
    /// Sleep and shut down are refused.
    tired: bool,
    /// Networks this PC is on: its address there, and the card of the router (empty while that keeps silent).
    nets: Vec<(String, String)>,
    /// The network card every phone seems to have.
    card: Option<String>,
    /// The clipboard: "text", "png" or "files" (one in a line), and whether it is marked as secret.
    clip: (&'static str, Vec<u8>, bool),
    /// Files that another program holds on to, those of which only the name is here, and those that will be chosen in the window for it.
    locked: Vec<String>,
    cloud: Vec<String>,
    picks: Vec<String>,
    /// The right-click menu has a row for this program.
    row: bool,
    /// The window can be seen.
    seen: bool,
}

static PC: Mutex<Pc> = Mutex::new(Pc { log: Vec::new(), t0: None, x: 960.0, y: 540.0, text: String::new(), rest: String::new(), bar: Vec::new(), all: false, down: Vec::new(), shows: Vec::new(), at: None, apps: Vec::new(), wins: Vec::new(), shut: "", web: false, boot: "", vol: (40, false, String::new()), mons: Vec::new(), auto: false, wall: String::new(), touch_error: 0, held: Vec::new(), fingers: Vec::new(), tired: false, nets: Vec::new(), card: None, clip: ("", Vec::new(), false), tip: String::new(), locked: Vec::new(), cloud: Vec::new(), picks: Vec::new(), row: false, seen: false });

impl Pc {
    fn note(&mut self, v: Value) {
        let t = self.t0.get_or_insert_with(Instant::now).elapsed().as_secs_f64() * 1000.0;
        self.log.push(json!([(t * 100.0).round() / 100.0, v]));
    }
    fn put(&mut self, c: char) {
        if std::mem::take(&mut self.all) {
            self.text.clear();
        }
        self.rest.clear();
        self.text.push(c);
        if let Some(b) = self.bar.iter().find(|b| b.starts_with(&self.text) && b.len() > self.text.len()) {
            self.rest = b[self.text.len()..].to_string();
        }
    }
}

pub fn main() {
    let dir = PathBuf::from(std::env::var("COOKIMOTE_HOME").unwrap_or_else(|_| "/tmp/cookimote".into()));
    {
        let mut p = PC.get();
        p.vol.2 = "Speakers (Realtek)".into();
        p.mons = vec![Monitor { x: 0, y: 0, w: 1920, h: 1080, name: "Samsung TV".into(), main: true }];
        p.wall = "ok".into();
    }
    let ports = crate::start(dir, std::env::var_os("COOKIMOTE_OLD").map(PathBuf::from)).expect("start");
    // A phone that has been on the list for long, so that not every test has to pair one first.
    let all = app().cfg.get().devices.clone();
    let key = match all.first() {
        Some(d) => format!("{}.{}", d.keys[0].id, d.keys[0].key.get()),
        None => {
            let j = app().join(&crate::devices::Hello { name: "iPhone".into(), tablet: false, ip: Ipv4Addr::LOCALHOST.into() });
            format!("{}.{}", j.key, j.secret)
        }
    };
    println!("{}", json!({"ports": ports, "pc": app().pc_token, "key": key, "link": crate::pcui::link(false).0}));
    loop {
        std::thread::park();
    }
}

pub fn system_lang() -> &'static str {
    crate::lang::from_windows(crate::util::test_switch("COOKIMOTE_LANGID").and_then(|v| v.parse().ok()).unwrap_or(0x409))
}
/// Its name in the network. Nobody finds this one, so a test may give it one that is there.
static NAME: Mutex<String> = Mutex::new(String::new());
pub fn pc_name() -> String {
    let n = NAME.get();
    if n.is_empty() { "LIVING-ROOM-PC".into() } else { n.clone() }
}
pub fn addresses() -> Vec<Ipv4Addr> {
    std::env::var("COOKIMOTE_IP").ok().map(|v| v.split(',').filter_map(|a| a.parse().ok()).collect()).unwrap_or_else(|| vec![Ipv4Addr::LOCALHOST])
}
pub fn monitors() -> Vec<Monitor> {
    PC.get().mons.clone()
}
/// Windows covers it with something only this user has. Here it only looks different.
pub fn seal(s: &str) -> String {
    format!("test:{}", crate::util::hex(s.as_bytes()))
}
pub fn unseal(s: &str) -> Option<String> {
    String::from_utf8(crate::util::unhex(s.strip_prefix("test:")?)?).ok()
}
pub fn system() -> String {
    "a pretend PC".into()
}
/// The time as people read it, for the log. Here it is that of Greenwich.
pub fn clock() -> String {
    let ms = crate::util::unix_ms();
    let (day, s) = ((ms / 86_400_000) as i64, ms / 1000 % 86_400);
    // Days since 1 March of the year 0, counted in blocks of 400 years.
    let z = day + 719_468;
    let e = z.rem_euclid(146_097);
    let y = (e - e / 1460 + e / 36_524 - e / 146_096) / 365;
    let d = e - (365 * y + y / 4 - y / 100);
    let m = (5 * d + 2) / 153;
    let month = if m < 10 { m + 3 } else { m - 9 };
    format!("{}-{month:02}-{:02} {:02}:{:02}:{:02}.{:03}", y + z.div_euclid(146_097) * 400 + (month < 3) as i64, d - (153 * m + 2) / 5 + 1, s / 3600, s / 60 % 60, s % 60, ms % 1000)
}
pub fn shut() -> &'static str {
    PC.get().shut
}
pub fn networks() -> Vec<(Ipv4Addr, Option<String>)> {
    PC.get().nets.iter().filter_map(|n| Some((n.0.parse().ok()?, Some(n.1.clone()).filter(|m| !m.is_empty())))).collect()
}
pub fn card_of(_: std::net::IpAddr) -> Option<String> {
    PC.get().card.clone()
}
pub fn card_behind(ip: std::net::IpAddr) -> Option<String> {
    card_of(ip)
}
pub fn status_changed(names: String) {
    PC.get().tip = names;
}
pub fn language_changed() {}
pub fn skin_changed() {}
pub fn touch_ready() -> bool {
    PC.get().touch_error != 1
}
pub fn firewall() -> String {
    PC.get().wall.clone()
}
pub fn fix_firewall() {
    PC.get().wall = "ok".into();
}
pub fn autostart() -> bool {
    PC.get().auto
}
pub fn set_autostart(on: bool) -> bool {
    PC.get().auto = on;
    true
}
pub fn copy(s: &str) -> bool {
    PC.get().note(json!({"copy": s}));
    true
}
pub fn clip_read() -> (Content, bool) {
    let p = PC.get();
    let what = match p.clip.0 {
        "text" => Content::Text(String::from_utf8_lossy(&p.clip.1).into()),
        "png" => Content::Picture(p.clip.1.clone()),
        "files" => Content::Files(String::from_utf8_lossy(&p.clip.1).lines().map(PathBuf::from).collect()),
        _ => Content::Nothing,
    };
    (what, p.clip.2)
}
pub fn clip_write(what: &Content) -> bool {
    let mut p = PC.get();
    p.clip = match what {
        Content::Text(t) => ("text", t.clone().into_bytes(), false),
        Content::Picture(b) if b.starts_with(b"\x89PNG") => ("png", b.clone(), false),
        _ => return false,
    };
    p.note(json!("clip"));
    true
}
pub fn notify(id: &str, args: &[&str]) {
    let says = crate::lang::tray(app().lang(), id, args);
    PC.get().note(json!({"notify": id, "says": says}));
}
pub fn came(says: String, names: &[String]) {
    PC.get().note(json!({"notify": "files", "says": says, "files": names}));
}
pub fn show_window(asks: bool) {
    PC.get().note(json!({"window": asks}));
}
pub fn window_seen() -> bool {
    PC.get().seen
}
pub fn pick_files() {
    let l = PC.get().picks.iter().map(PathBuf::from).collect();
    std::thread::spawn(move || crate::send::these(l));
}
pub fn row() -> bool {
    PC.get().row
}
pub fn row_tip() -> &'static str {
    "shift"
}
pub fn set_row(on: bool, lang: &str) -> bool {
    let mut p = PC.get();
    p.row = on;
    p.note(json!({"row": on, "says": crate::lang::tray(lang, "menu", &[])}));
    true
}
pub fn open_shared(p: &Path) -> Result<std::fs::File, &'static str> {
    if PC.get().locked.iter().any(|l| Path::new(l) == p) {
        return Err("locked");
    }
    std::fs::File::open(p).map_err(|_| "gone")
}
pub fn in_cloud(p: &Path) -> bool {
    PC.get().cloud.iter().any(|l| Path::new(l) == p)
}
/// It takes a moment. One that is called so never comes.
pub fn fetch(p: &Path) -> bool {
    std::thread::sleep(Duration::from_millis(900));
    PC.get().cloud.retain(|l| Path::new(l) != p);
    !p.to_string_lossy().contains("never")
}
/// The picture itself, if it is a small one.
pub fn thumb(p: &Path) -> Option<(&'static str, Vec<u8>)> {
    let b = std::fs::read(p).ok().filter(|b| b.len() < 2_000_000)?;
    if b.starts_with(b"\x89PNG") { Some(("image/png", b)) } else { b.starts_with(b"\xff\xd8").then_some(("image/jpeg", b)) }
}
pub fn open(u: &str) -> bool {
    PC.get().note(json!({"open": u}));
    !u.contains("broken")
}
pub fn sleep() -> bool {
    PC.get().note(json!("sleep"));
    !PC.get().tired
}
pub fn shut_down() -> bool {
    PC.get().note(json!("off"));
    !PC.get().tired
}
pub fn restart() -> bool {
    PC.get().note(json!("restart"));
    !PC.get().tired
}
pub fn boot() -> &'static str {
    PC.get().boot
}
pub fn windows() -> Vec<Window> {
    PC.get().wins.iter().enumerate().map(|(i, w)| Window { id: w.0, app: w.1.clone(), title: w.2.clone(), small: w.3.contains("min"), admin: w.3.contains("admin"), front: i == 0 }).collect()
}
/// Notepad stands for a program with unsaved work: it asks first, and stays open.
pub fn window(id: u64, what: &str) -> bool {
    let mut p = PC.get();
    p.note(json!({"win": [id, what]}));
    let Some(i) = p.wins.iter().position(|w| w.0 == id) else { return false };
    if p.wins[i].3.contains("admin") && what != "front" {
        return false;
    }
    let mut w = p.wins.remove(i);
    match what {
        "front" => {
            w.3 = w.3.replace("min", "");
            p.wins.insert(0, w);
        }
        "min" => {
            w.3 += "min";
            p.wins.push(w);
        }
        "close" if w.1 != "Notepad" => {}
        _ => p.wins.insert(i, w),
    }
    true
}
pub fn barred(_: Aim) -> Option<u64> {
    PC.get().wins.first().filter(|w| w.3.contains("admin")).map(|w| w.0)
}
pub fn inbox() -> PathBuf {
    app().dir.join("Downloads").join(crate::app::NAME)
}
pub fn free_space(_: &Path) -> Option<u64> {
    std::env::var("COOKIMOTE_FREE").ok().and_then(|v| v.parse().ok())
}

pub fn move_by(x: f64, y: f64) {
    let mut p = PC.get();
    (p.x, p.y) = (p.x + x, p.y + y);
    p.note(json!({"move": [x, y]}));
}
pub fn move_to(x: i32, y: i32) {
    let mut p = PC.get();
    (p.x, p.y) = (x as f64, y as f64);
    p.note(json!({"at": [x, y]}));
}
pub fn wheel(y: i32, x: i32) {
    PC.get().note(json!({"wheel": [y, x]}));
}
pub fn button(b: char, down: bool) {
    let mut p = PC.get();
    if down {
        p.held.push(b);
    } else {
        p.held.retain(|x| *x != b);
    }
    p.note(json!({"button": b.to_string(), "down": down}));
}
pub fn keys(k: &[(u16, bool)]) {
    let mut p = PC.get();
    for &(vk, down) in k {
        if !down {
            p.down.retain(|x| *x != vk);
            continue;
        }
        let (ctrl, bare) = (p.down.contains(&0x11), p.down.is_empty());
        p.down.push(vk);
        match vk {
            8 if std::mem::take(&mut p.all) => {
                p.text.clear();
                p.rest.clear();
            }
            8 if bare => {
                if !p.rest.is_empty() {
                    p.rest.clear();
                } else {
                    // Like a browser: an emoji built from several parts goes in one press.
                    while let Some(c) = p.text.pop() {
                        let joined = matches!(c, '\u{fe0f}' | '\u{1f3fb}'..='\u{1f3ff}' | '\u{200d}');
                        if !joined && !p.text.ends_with('\u{200d}') {
                            break;
                        }
                    }
                }
            }
            13 if bare => {
                let r = std::mem::take(&mut p.rest);
                p.text.push_str(&r);
                p.text.push('\n');
            }
            32 if bare => p.put(' '),
            0x41 if ctrl => p.all = true,
            _ => {}
        }
    }
    p.note(json!({"keys": k.iter().map(|(v, d)| if *d { *v as i32 } else { -(*v as i32) }).collect::<Vec<_>>()}));
}
pub fn text(s: &str) {
    let mut p = PC.get();
    s.chars().for_each(|c| p.put(c));
    p.note(json!({"text": s}));
}
pub fn touch(c: &[Contact]) -> Result<(), u32> {
    let mut p = PC.get();
    if p.touch_error > 1 {
        return Err(p.touch_error);
    }
    use crate::touch::Phase::*;
    // The same strictness as Windows: every finger that is down has to be in the frame.
    for f in p.fingers.clone() {
        if !c.iter().any(|c| c.id == f && c.phase != Down) {
            return Err(87);
        }
    }
    for c in c {
        match c.phase {
            Down => p.fingers.push(c.id),
            Up | Cancel => p.fingers.retain(|f| *f != c.id),
            Move => {}
        }
    }
    p.note(json!({"touch": c.iter().map(|c| json!([c.id, c.x, c.y, format!("{:?}", c.phase)])).collect::<Vec<_>>()}));
    Ok(())
}

const OUTS: [(&str, &str); 3] = [("tv", "SAMSUNG (NVIDIA High Definition Audio)"), ("desk", "Speakers (Logi Z407)"), ("head", "Headphones (Realtek(R) Audio)")];

pub struct Desk;
impl Desk {
    pub fn new() -> Self {
        PC.get().note(json!("looking"));
        Desk
    }
    /// Id and name of every output, and the id of the one in use.
    pub fn outputs(&mut self) -> (Vec<(String, String)>, String) {
        let d = PC.get().vol.2.clone();
        (OUTS.iter().map(|o| (o.0.into(), o.1.into())).collect(), OUTS.iter().find(|o| o.1 == d).map(|o| o.0).unwrap_or("").into())
    }
    pub fn programs(&mut self) -> Vec<Program> {
        PC.get().apps.iter().map(|a| Program { id: a.0.clone(), name: a.1.clone(), level: a.2, mute: a.3 }).collect()
    }
    pub fn sound(&mut self, c: &Cmd) -> bool {
        let mut p = PC.get();
        p.note(json!({"media": format!("{c:?}")}));
        let n = |p: &mut Pc, id: &str| p.apps.iter().position(|a| a.0 == id);
        match c {
            Cmd::Volume(v) => p.vol.0 = *v,
            Cmd::Mute => p.vol.1 = !p.vol.1,
            Cmd::Output(id) => match OUTS.iter().find(|o| o.0 == id) {
                Some(o) => p.vol.2 = o.1.into(),
                None => return false,
            },
            Cmd::Program(id, v) => match n(&mut p, id) {
                Some(i) => p.apps[i].2 = *v,
                None => return false,
            },
            Cmd::ProgramMute(id) => match n(&mut p, id) {
                Some(i) => p.apps[i].3 = !p.apps[i].3,
                None => return false,
            },
            _ => return false,
        }
        true
    }
    pub fn volume(&mut self) -> Option<Volume> {
        let p = PC.get();
        (!p.vol.2.is_empty()).then(|| Volume { level: p.vol.0, mute: p.vol.1, device: p.vol.2.clone() })
    }

    pub fn look(&mut self) -> Vec<Seen> {
        let s = |v: &Value| v.as_str().unwrap_or("").to_string();
        PC.get().shows.iter().enumerate().map(|(i, v)| Seen { id: s(&v["src"]), app: s(&v["app"]), title: s(&v["title"]), playing: v["play"] == true, depth: v["depth"].as_u64().map_or(i, |d| d as usize), first: v["first"] == true }).collect()
    }
    pub fn show(&mut self, id: &str) -> Option<Show> {
        let p = PC.get();
        let n = p.shows.iter().find(|s| s["src"] == id)?;
        let s = |k: &str| n[k].as_str().unwrap_or("").to_string();
        let b = |k: &str| n[k].as_bool().unwrap_or(false);
        let art = s("art");
        if !art.is_empty() && app().media.art(&art).is_none() {
            if let Ok(d) = std::fs::read(&art) {
                app().media.set_art(art.clone(), if art.ends_with("png") { "image/png" } else { "image/jpeg" }, d);
            }
        }
        // Like a browser, unless the test says something else.
        let tracks = |v: &Value| match v {
            Value::Null => Tracks::None,
            v if v["l"].is_array() => Tracks::List { names: v["l"].as_array().into_iter().flatten().filter_map(|x| Some(x.as_str()?.into())).collect(), at: v["i"].as_u64().map(|i| i as usize), off: v["off"] == true },
            v if v["step"] == true => Tracks::Step { off: v["off"] == true },
            _ => Tracks::Switch,
        };
        Some(Show {
            title: s("title"), artist: s("by"), album: s("album"), playing: b("play"), pos: Self::pos(n, p.at), dur: n["dur"].as_i64().unwrap_or(0), rate: n["rate"].as_f64().unwrap_or(1.0),
            can_seek: b("seek"), can_skip: b("skip"), can_next: b("next"), can_prev: b("prev"), can_rate: b("rates"), shuffle: n["mix"].as_bool(), repeat: n["loop"].as_u64().map(|v| v as u8),
            subs: n.get("subs").map_or(Tracks::Switch, tracks), langs: tracks(&n["langs"]), full: n.get("full").is_none_or(|f| f == true), art, hint: if n["hint"] == "kodi" { "kodi" } else { "" },
        })
    }
    pub fn called(&self, _: &str) -> &'static str {
        "a player of the test"
    }
    pub fn act(&mut self, id: &str, c: &Cmd) -> bool {
        let mut p = PC.get();
        p.note(json!({"media": format!("{c:?}"), "to": id}));
        let at = p.at.replace(Instant::now());
        // Time went on for all of them, not only for this one.
        for s in p.shows.iter_mut() {
            s["pos"] = json!(Self::pos(s, at));
        }
        let Some(s) = p.shows.iter_mut().find(|s| s["src"] == id) else { return false };
        let pos = s["pos"].as_i64().unwrap_or(0);
        let pick = |v: &mut Value, w: Pick| {
            let n = v["l"].as_array().map_or(0, Vec::len) as i64;
            let i = v["i"].as_i64().unwrap_or(-1);
            v["i"] = json!(match w {
                Pick::Switch if i < 0 => 0,
                Pick::Switch | Pick::Off => -1,
                Pick::Next => (i + 1) % n.max(1),
                Pick::At(i) => i as i64,
            });
        };
        match c {
            Cmd::Toggle => s["play"] = json!(s["play"] != true),
            Cmd::Seek(t) => s["pos"] = json!(t),
            Cmd::Skip(d) => s["pos"] = json!((pos + d).clamp(0, s["dur"].as_i64().unwrap_or(0))),
            Cmd::Shuffle(b) => s["mix"] = json!(b),
            Cmd::Repeat(n) => s["loop"] = json!(n),
            Cmd::Rate(r) => s["rate"] = json!(r),
            Cmd::Subs(w) if s["subs"]["l"].is_array() => pick(&mut s["subs"], *w),
            Cmd::Lang(w) if s["langs"]["l"].is_array() => pick(&mut s["langs"], *w),
            _ => {}
        }
        true
    }
    fn pos(s: &Value, at: Option<Instant>) -> i64 {
        let run = if s["play"] == true { at.map(|a| a.elapsed().as_millis() as f64 * s["rate"].as_f64().unwrap_or(1.0)).unwrap_or(0.0) as i64 } else { 0 };
        (s["pos"].as_i64().unwrap_or(0) + run).min(s["dur"].as_i64().unwrap_or(0).max(1))
    }
    /// A browser is in front, and these are its keys.
    pub fn web(&mut self) -> bool {
        PC.get().web
    }
    pub fn web_key(&mut self, c: &Cmd) {
        let mut p = PC.get();
        if p.web {
            p.note(json!({"web": format!("{c:?}")}));
        }
    }
}

pub fn test(path: &str, q: &Request) -> String {
    if path == "/test/code" {
        // What a camera would read off the window.
        return json!({"u": if q.q("home") == "1" { crate::pcui::home_link() } else { crate::pcui::link(false).0 }}).to_string();
    }
    if path == "/test/icon" {
        // The link for an icon of the first phone on the list, as it stands in Safari's address. `h`: all of them get that much older before.
        app().remote.age(q.q("h").parse().unwrap_or(0));
        let d = app().cfg.get().devices.first().map(|d| d.id.clone()).unwrap_or_default();
        let door = crate::remote::places().map(|p| p.door.clone()).unwrap_or_default();
        return json!({"u": format!("{door}#{}", app().remote.moving(&d, false).unwrap_or_default().replacen("i=", "m=", 1))}).to_string();
    }
    if path == "/test/send" {
        // Chosen in the Explorer.
        let l: Vec<String> = serde_json::from_str(q.q("j")).unwrap_or_default();
        crate::send::these(l.into_iter().map(PathBuf::from).collect());
    }
    if path == "/test/set" {
        let v: Value = serde_json::from_str(q.q("j")).unwrap_or_default();
        let moved = v["nets"].is_array();
        let mut p = PC.get();
        let turned = p.mons.clone();
        for (k, x) in v.as_object().into_iter().flatten() {
            match k.as_str() {
                // One player, and others on its list that are only there.
                "now" => {
                    p.at = Some(Instant::now());
                    p.shows = if x.is_null() { Vec::new() } else { vec![x.clone()] };
                    for o in x["list"].as_array().into_iter().flatten().filter(|o| o[0] != x["src"]) {
                        p.shows.push(json!({"src": o[0], "app": o[1], "title": o[2]}));
                    }
                }
                "shows" => (p.shows, p.at) = (x.as_array().cloned().unwrap_or_default(), Some(Instant::now())),
                "apps" => p.apps = x.as_array().into_iter().flatten().map(|a| (a[0].as_str().unwrap_or("").into(), a[1].as_str().unwrap_or("").into(), a[2].as_u64().unwrap_or(0) as u8, a[3] == true)).collect(),
                "wins" => p.wins = x.as_array().into_iter().flatten().map(|w| (w[0].as_u64().unwrap_or(0), w[1].as_str().unwrap_or("").into(), w[2].as_str().unwrap_or("").into(), w[3].as_str().unwrap_or("").into())).collect(),
                "web" => p.web = x == true,
                "nets" => p.nets = x.as_array().into_iter().flatten().map(|n| (n[0].as_str().unwrap_or("").into(), n[1].as_str().unwrap_or("").into())).collect(),
                "shut" => p.shut = ["lock", "ask"].into_iter().find(|b| x == b).unwrap_or(""),
                "boot" => p.boot = ["ask", "hand"].into_iter().find(|b| x == b).unwrap_or(""),
                "vol" => p.vol = (x[0].as_u64().unwrap_or(0) as u8, x[1].as_bool().unwrap_or(false), x[2].as_str().unwrap_or("").into()),
                "text" => (p.text, p.rest, p.all) = (x.as_str().unwrap_or("").into(), String::new(), false),
                "bar" => p.bar = x.as_array().into_iter().flatten().filter_map(|s| Some(s.as_str()?.to_string())).collect(),
                "wall" => p.wall = x.as_str().unwrap_or("").into(),
                "touch_error" => p.touch_error = x.as_u64().unwrap_or(0) as u32,
                "tired" => p.tired = x.as_bool().unwrap_or(false),
                "card" => p.card = x.as_str().map(str::to_string),
                "clip" => {
                    let secret = x["secret"].as_bool().unwrap_or(false);
                    p.clip = if let Some(t) = x["text"].as_str() {
                        ("text", t.repeat(x["times"].as_u64().unwrap_or(1) as usize).into_bytes(), secret)
                    } else if let Some(f) = x["png"].as_str() {
                        ("png", std::fs::read(f).unwrap_or_default(), secret)
                    } else if let Some(l) = x["files"].as_array() {
                        ("files", l.iter().filter_map(Value::as_str).collect::<Vec<_>>().join("\n").into_bytes(), secret)
                    } else {
                        ("", Vec::new(), secret)
                    };
                }
                "mons" => p.mons = x.as_array().into_iter().flatten().enumerate().map(|(i, m)| Monitor { x: m[0].as_i64().unwrap_or(0) as i32, y: m[1].as_i64().unwrap_or(0) as i32, w: m[2].as_i64().unwrap_or(1920) as i32, h: m[3].as_i64().unwrap_or(1080) as i32, name: m[4].as_str().unwrap_or("").into(), main: i == 0 }).collect(),
                "locked" | "cloud" | "picks" => {
                    let l = x.as_array().into_iter().flatten().filter_map(|f| Some(f.as_str()?.to_string())).collect();
                    *(match k.as_str() { "locked" => &mut p.locked, "cloud" => &mut p.cloud, _ => &mut p.picks }) = l;
                }
                "row" => p.row = x == true,
                "name" => *NAME.get() = x.as_str().unwrap_or("").into(),
                "seen" => p.seen = x == true,
                "anim" | "shape" => set_screen(k, x.as_u64().unwrap_or(0) as u32),
                "clear" => p.log.clear(),
                "events" => {
                    for e in x.as_array().into_iter().flatten() {
                        let a: Vec<&str> = e[1].as_array().into_iter().flatten().filter_map(Value::as_str).collect();
                        app().events.add(e[0].as_str().unwrap_or(""), &a);
                    }
                }
                "guard" => app().guard.ok(q.ip),
                _ => {}
            }
        }
        let turned = turned != p.mons;
        drop(p);
        if moved {
            app().nets.look();
        }
        // Otherwise it finds out by itself, a little later.
        if v["quiet"] != true {
            app().media.wake();
        }
        if turned { app().monitors_changed() } else { app().windows_changed() }
    }
    let p = PC.get();
    json!({"log": p.log, "text": p.text, "rest": p.rest, "x": p.x, "y": p.y, "held": p.held.iter().collect::<String>(), "down": p.down, "fingers": p.fingers, "vol": [p.vol.0, p.vol.1], "apps": p.apps, "wins": p.wins, "shows": p.shows, "tip": p.tip, "clip": [p.clip.0, if p.clip.0 == "png" { json!(p.clip.1.len()) } else { json!(String::from_utf8_lossy(&p.clip.1)) }], "phones": app().sessions.get().len()}).to_string()
}

// ---- the pretend screen ----

pub use crate::geom::{Aim, Cursor, CursorImage, Monitor, News, Window};
use crate::cpu::Shot;
use crate::jpeg::{Planes, Rect};
use crate::stream::Area;
use std::collections::HashMap;
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::time::Duration;

/// 0: still, 1: a small box moves, 2: everything moves like a film, 3: capturing fails, 4: the desktop scrolls
static ANIM: AtomicU32 = AtomicU32::new(0);
static SHAPE: AtomicU32 = AtomicU32::new(1);

pub fn cursor(m: &Monitor) -> Option<Cursor> {
    let p = PC.get();
    let s = SHAPE.load(Relaxed);
    let (x, y) = ((p.x - m.x as f64) / m.w as f64, (p.y - m.y as f64) / m.h as f64);
    (s != 0 && (0.0..1.0).contains(&x) && (0.0..1.0).contains(&y)).then(|| Cursor { x: (x * 10000.0) as i32, y: (y * 10000.0) as i32, shape: s as u64 })
}
pub fn cursor_image(id: u64) -> Option<CursorImage> {
    let mut rgba = vec![0u8; 32 * 32 * 4];
    for y in 0..20 {
        for x in 0..=y.min(13) {
            let edge = x == 0 || x == y.min(13) || y == 19;
            let v = if edge { 0 } else if id == 2 { 90 } else { 255 };
            rgba[(y * 32 + x) * 4..][..4].copy_from_slice(&[v, v, v, 255]);
        }
    }
    Some(CursorImage { w: 32, h: 32, x: 0, y: 0, rgba })
}

pub struct Capture {
    m: Monitor,
    base: Vec<u8>,
    px: Vec<u8>,
    tick: Instant,
    n: u32,
    old: Option<Rect>,
    shots: HashMap<u64, (Area, Shot)>,
    look: bool,
    #[allow(clippy::type_complexity)]
    gpu: Option<((Area, bool), [Vec<u8>; 3], [Vec<u8>; 3])>,
}

impl Capture {
    pub fn new(m: &Monitor) -> Result<Self, String> {
        if ANIM.load(Relaxed) == 3 {
            return Err("test".into());
        }
        let (w, h) = (m.w as usize, m.h as usize);
        let base = std::env::var("COOKIMOTE_DESK").ok().and_then(|p| std::fs::read(p).ok()).filter(|b| b.len() == w * h * 4).unwrap_or_else(|| {
            let mut b = vec![0u8; w * h * 4];
            for y in 0..h {
                for x in 0..w {
                    let line = (y / 12) % 2 == 0 && (x * 7 + y / 12 * 31) % 23 < 14 && x % 640 > 40;
                    let v = if line { 40 } else { 235 - (x / 640 * 20) as u8 };
                    b[(y * w + x) * 4..][..4].copy_from_slice(&[v, v.saturating_sub(4), v.saturating_sub(10), 255]);
                }
            }
            b
        });
        Ok(Capture { m: m.clone(), px: base.clone(), base, tick: Instant::now(), n: 0, old: None, shots: HashMap::new(), gpu: None, look: std::env::var("COOKIMOTE_CAP").as_deref() == Ok("look") })
    }
    pub fn slow_way(&self) -> Option<String> {
        None
    }
    fn put(&mut self, r: Rect, f: impl Fn(usize, usize) -> [u8; 4]) {
        let w = self.m.w as usize;
        for y in r.y..r.y + r.h {
            for x in r.x..r.x + r.w {
                self.px[(y * w + x) * 4..][..4].copy_from_slice(&f(x, y));
            }
        }
    }
    pub fn next(&mut self, wait: Duration) -> Result<News, String> {
        let a = ANIM.load(Relaxed);
        if a == 3 {
            return Err("test".into());
        }
        let due = self.tick + Duration::from_micros(16_667);
        let now = Instant::now();
        if a == 0 {
            std::thread::sleep(wait.min(Duration::from_millis(16)));
            if let Some(o) = self.old.take() {
                let (w, base) = (self.m.w as usize, std::mem::take(&mut self.base));
                self.put(o, |x, y| base[(y * w + x) * 4..][..4].try_into().unwrap_or_default());
                self.base = base;
                return Ok(if self.look { News::Look } else { News::Rects(vec![o]) });
            }
            return Ok(if self.look { News::Look } else { News::None });
        }
        if now + wait < due {
            std::thread::sleep(wait);
            return Ok(News::None);
        }
        std::thread::sleep(due.saturating_duration_since(now));
        self.tick = if Instant::now() > due + Duration::from_millis(50) { Instant::now() } else { due };
        self.n += 1;
        let (w, h, n) = (self.m.w as usize, self.m.h as usize, self.n as usize);
        let r = if a == 2 || a == 4 { Rect { x: 0, y: 0, w, h } } else { Rect { x: 200 + n * 8 % 1200, y: 300, w: 240, h: 160 } };
        if a == 2 {
            // Cheap to draw, but every pixel changes: a soft picture that slides by.
            let row: Vec<[u8; 4]> = (0..w + h).map(|x| { let v = ((x + n * 6) as f32 / 90.0).sin(); [(128.0 + 90.0 * v) as u8, (110.0 + 60.0 * v) as u8, ((x + n * 3) / 7 % 256) as u8, 255] }).collect();
            for y in 0..h {
                let s = &row[y / 2..y / 2 + w];
                self.px[y * w * 4..(y + 1) * w * 4].copy_from_slice(unsafe { std::slice::from_raw_parts(s.as_ptr() as *const u8, w * 4) });
            }
        } else if a == 4 && !self.look {
            // The pretend graphics card does this one.
        } else if a == 4 {
            let k = n * 6 % h * w * 4;
            let (top, rest) = self.px.split_at_mut(w * h * 4 - k);
            top.copy_from_slice(&self.base[k..]);
            rest.copy_from_slice(&self.base[..k]);
        } else {
            if let Some(o) = self.old {
                let base = std::mem::take(&mut self.base);
                self.put(o, |x, y| base[(y * w + x) * 4..][..4].try_into().unwrap_or_default());
                self.base = base;
            }
            self.put(r, |x, y| [(x * 3) as u8, (y * 5) as u8, 200, 255]);
        }
        let mut v = vec![r];
        v.extend(self.old.replace(r));
        // For measuring: the time itself, as 24 black or white squares in the corner.
        if std::env::var_os("COOKIMOTE_STAMP").is_some() {
            let t = crate::util::unix_ms();
            let s = Rect { x: 0, y: 0, w: 768, h: 32 };
            self.put(s, |x, _| [if t >> (x / 32) & 1 == 1 { 255 } else { 0 }; 4]);
            v.push(s);
        }
        Ok(if self.look { News::Look } else { News::Rects(v) })
    }
    fn grab(&mut self, a: &Area) -> bool {
        let e = self.shots.entry(a.key).or_insert_with(|| (*a, Shot::default()));
        let new = e.1.next(a.w, a.h) || e.0 != *a;
        e.0 = *a;
        crate::cpu::scale(&self.px, self.m.w as usize, a, Rect { x: 0, y: 0, w: a.w, h: a.h }, &mut e.1.px);
        new
    }
    pub fn compare(&mut self, a: &Area) -> Vec<Rect> {
        if self.grab(a) { vec![Rect { x: 0, y: 0, w: a.w, h: a.h }] } else { self.shots.get(&a.key).map(|s| s.1.changes()).unwrap_or_default() }
    }
    pub fn ready(&self) -> bool {
        true
    }
    pub fn planes(&mut self, a: &Area, rects: &[Rect], half: bool) -> Result<Planes, String> {
        if ANIM.load(Relaxed) == 4 && !self.look {
            return Ok(self.scrolled(a, half));
        }
        if self.shots.get(&a.key).is_none_or(|s| s.0 != *a) {
            self.grab(a);
        } else if !self.look {
            // Like a graphics card: only the pieces that are asked for.
            let s = self.shots.get_mut(&a.key).ok_or("shot")?;
            rects.iter().for_each(|r| crate::cpu::scale(&self.px, self.m.w as usize, a, *r, &mut s.1.px));
        }
        self.shots.get_mut(&a.key).map(|s| s.1.planes(rects, half)).ok_or_else(|| "shot".into())
    }
    /// For measuring: a real graphics card scales in about a millisecond, this one must not take longer or it would be measured too.
    fn scrolled(&mut self, a: &Area, half: bool) -> Planes {
        let (pw, ph) = (a.w.next_multiple_of(16), a.h.next_multiple_of(16));
        let (k, n) = (if half { 2 } else { 1 }, self.n as usize);
        let (cw, ch) = (pw / k, ph / k);
        if self.gpu.as_ref().is_none_or(|g| g.0 != (*a, half)) {
            let mut s = Shot::default();
            s.next(a.w, a.h);
            crate::cpu::scale(&self.base, self.m.w as usize, a, Rect { x: 0, y: 0, w: a.w, h: a.h }, &mut s.px);
            let p = s.planes(&[Rect { x: 0, y: 0, w: a.w, h: a.h }], half);
            let get = |p: *const u8, n: usize| unsafe { std::slice::from_raw_parts(p, n) }.to_vec();
            self.gpu = Some(((*a, half), [get(p.y, pw * ph), get(p.u, cw * ch), get(p.v, cw * ch)], [vec![0; pw * ph], vec![0; cw * ch], vec![0; cw * ch]]));
        }
        let (_, from, to) = self.gpu.as_mut().expect("gpu");
        let by = (n * 6 % self.m.h as usize * a.h / a.sh) / 2 * 2;
        for (i, (f, t)) in from.iter().zip(to.iter_mut()).enumerate() {
            let cut = if i == 0 { by * pw } else { by / k * cw };
            let (x, y) = t.split_at_mut(f.len() - cut);
            x.copy_from_slice(&f[cut..]);
            y.copy_from_slice(&f[..cut]);
        }
        if std::env::var_os("COOKIMOTE_STAMP").is_some() {
            let t = crate::util::unix_ms();
            for y in 0..32 * a.h / a.sh {
                for x in 0..768 * a.w / a.sw {
                    to[0][y * pw + x] = if t >> (x * a.sw / a.w / 32) & 1 == 1 { 255 } else { 0 };
                    (to[1][y / k * cw + x / k], to[2][y / k * cw + x / k]) = (128, 128);
                }
            }
        }
        std::thread::sleep(Duration::from_millis(1));
        Planes { y: to[0].as_ptr(), u: to[1].as_ptr(), v: to[2].as_ptr(), pitch: pw, pitch_c: cw, half }
    }
    pub fn done(&mut self) {}
}

pub fn set_screen(k: &str, v: u32) {
    match k {
        "anim" => ANIM.store(v, Relaxed),
        "shape" => SHAPE.store(v, Relaxed),
        _ => {}
    }
}
