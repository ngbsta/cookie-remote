//! The one shared state of the program.
use crate::config::Config;
use crate::events::Events;
use crate::devices::Tickets;
use crate::link::Out;
use crate::local::{ws::Outbox, Guard};
use crate::session::Session;
use crate::util::{hex, random, Lock};
use serde_json::{json, Value};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex, OnceLock};
use std::time::Instant;

pub const VERSION: &str = env!("CARGO_PKG_VERSION");
/// Two builds of the same version can differ, as those of a pre-release do. A phone that kept its page or a picture of it tells them apart by this.
const BUILD: &str = concat!(env!("CARGO_PKG_VERSION"), "-", env!("BUILD_ID"));
/// Which build this is. A page that belongs to another one fetches itself anew.
pub fn build() -> String {
    crate::util::test_switch("COOKIMOTE_BUILD").unwrap_or_else(|| BUILD.into())
}
pub const NAME: &str = "Cookimote";
pub const RELEASES: &str = "https://github.com/ngbsta/cookimote/releases/latest";

pub struct App {
    pub dir: PathBuf,
    pub cfg: Mutex<Config>,
    pub events: Events,
    pub guard: Guard,
    pub sessions: Mutex<Vec<Arc<Session>>>,
    /// Open windows on the PC (the page inside WebView2, or a browser tab when WebView2 is missing).
    pub windows: Mutex<Vec<Arc<Outbox>>>,
    pub ports: Mutex<Vec<u16>>,
    /// Name the phone can use instead of the IP, once it is announced on the network.
    pub host: Mutex<Option<String>>,
    /// New on every start: lets the phone check that an address really is this PC.
    pub run: String,
    pub pc_token: String,
    pub code: Mutex<Option<Code>>,
    pub tickets: Tickets,
    pub power: crate::power::Power,
    pub media: crate::media::Media,
    pub remote: crate::remote::Remote,
    pub nets: crate::nets::Nets,
    pub sends: crate::send::Sends,
    next_id: AtomicU64,
    /// Where an older version kept its settings.
    old: Option<PathBuf>,
    /// The settings could not be read yet. Until that works nothing is written, or everything in them would be lost.
    late: AtomicBool,
}

/// Six digits for typing by hand. Short, so it lives for three minutes and five tries.
pub struct Code {
    pub digits: String,
    pub until: Instant,
    pub tries: u8,
}

static APP: OnceLock<App> = OnceLock::new();
/// Looking and telling is one step. Otherwise an older state could be overtaken on its way, arrive last and stay.
static TELL_PHONES: Mutex<()> = Mutex::new(());
static TELL_WINDOWS: Mutex<()> = Mutex::new(());

pub fn app() -> &'static App {
    APP.get().expect("app state")
}

/// The settings as they are kept, after a look for those of an older version. True if these were taken over just now.
fn settings(dir: &Path, old: Option<&Path>) -> std::io::Result<(Config, bool)> {
    let took = old.map_or(Ok(false), |o| crate::before::settings(o, dir))?;
    Ok((Config::load(dir)?, took))
}

pub fn init(dir: PathBuf, old: Option<PathBuf>) -> &'static App {
    let found = settings(&dir, old.as_deref());
    let late = found.is_err();
    let (cfg, took) = found.unwrap_or_else(|_| (Config::default().repaired(), false));
    let a = App {
        old,
        late: AtomicBool::new(late),
        dir,
        cfg: Mutex::new(cfg),
        events: Events::default(),
        guard: Guard::default(),
        sessions: Mutex::default(),
        windows: Mutex::default(),
        ports: Mutex::default(),
        host: Mutex::default(),
        run: hex(&random::<8>()),
        pc_token: hex(&random::<16>()),
        code: Mutex::default(),
        tickets: Tickets::default(),
        power: Default::default(),
        media: Default::default(),
        remote: Default::default(),
        nets: Default::default(),
        sends: Default::default(),
        next_id: AtomicU64::new(1),
    };
    let _ = APP.set(a);
    if took {
        app().events.add("moved", &[]);
    }
    app().save();
    app()
}

impl App {
    pub fn id(&self) -> u64 {
        self.next_id.fetch_add(1, Ordering::Relaxed)
    }
    pub fn save(&self) {
        // One at a time, and the settings are read only when it is this one's turn: the newest state has to win.
        static TURN: Mutex<()> = Mutex::new(());
        let _turn = TURN.get();
        if self.late.load(Ordering::Relaxed) {
            match settings(&self.dir, self.old.as_deref()) {
                Ok((mut c, _)) => {
                    let mut now = self.cfg.get();
                    c.devices.append(&mut now.devices);
                    *now = c;
                }
                Err(e) => return self.events.add("late", &[&e.to_string()]),
            }
            self.late.store(false, Ordering::Relaxed);
        }
        let c = self.cfg.get().clone();
        if let Err(e) = c.save(&self.dir) {
            self.events.add("save-failed", &[&e.to_string()]);
        }
    }
    pub fn lang(&self) -> &'static str {
        crate::lang::known(&self.cfg.get().lang).unwrap_or_else(crate::plat::system_lang)
    }
    pub fn skin(&self) -> String {
        crate::themes::or_first(&self.cfg.get().skin).id.clone()
    }
    /// Another language, chosen on a phone or in the window: from now on everything speaks it.
    pub fn speak(&self, l: &str) {
        let Some(l) = crate::lang::known(l) else { return };
        if std::mem::replace(&mut self.cfg.get().lang, l.into()) == l {
            return;
        }
        self.save();
        self.tell_phones(|| json!({"t": "lang", "v": self.cfg.get().lang}));
        self.windows_changed();
        crate::plat::language_changed();
    }
    /// Another theme, chosen on a phone or in the window: from now on everyone wears it.
    pub fn wear(&self, n: &str) {
        if !crate::themes::known(n) || std::mem::replace(&mut self.cfg.get().skin, n.into()) == n {
            return;
        }
        self.save();
        self.tell_phones(|| json!({"t": "skin", "v": self.skin()}));
        self.windows_changed();
        crate::plat::skin_changed();
    }
    pub fn event(&self, id: &str, args: &[&str]) {
        self.events.add(id, args);
        self.windows_changed();
    }
    pub fn phones(&self) -> Vec<Arc<Session>> {
        self.sessions.get().clone()
    }
    /// A phone that proved itself learns how things are, and from then on hears of every change. False if its key was taken back meanwhile.
    pub fn welcome(&self, s: &Arc<Session>, last: impl FnOnce() -> bool, ok: Value) -> bool {
        let _turn = self.turn();
        if !last() {
            return false;
        }
        self.sessions.get().push(s.clone());
        let mut i = self.info();
        i["t"] = json!("ok");
        if let (Some(i), Value::Object(ok)) = (i.as_object_mut(), ok) {
            i.extend(ok);
        }
        i["me"] = self.device(&s.device).map(|d| json!({"id": d.id, "name": d.name})).into();
        i["files"] = crate::send::list(s).into();
        s.out.json(&i);
        true
    }
    /// While this is held nobody is told anything new, nobody comes in, and no key is taken back.
    pub fn turn(&self) -> std::sync::MutexGuard<'static, ()> {
        TELL_PHONES.get()
    }
    /// Tell every phone about something that may be changing at this very moment.
    pub fn tell_phones(&self, look: impl FnOnce() -> Value) {
        let _turn = self.turn();
        let t = look().to_string();
        for s in self.phones() {
            s.out.text(&t);
        }
    }
    /// Send to every connected phone.
    pub fn phones_json(&self, v: &Value) {
        self.tell_phones(|| v.clone());
    }
    /// Refresh whatever the window on the PC shows, if one is open.
    pub fn windows_changed(&self) {
        let _turn = TELL_WINDOWS.get();
        let w = self.windows.get().clone();
        if !w.is_empty() {
            let v = crate::pcui::state().to_string();
            w.iter().for_each(|o| o.text(&v));
        }
        let names: Vec<String> = self.phones().iter().map(|s| s.name()).collect();
        crate::plat::status_changed(names.join(", "));
    }
    /// Something small for the window that comes often.
    pub fn windows_text(&self, t: &str) {
        self.windows.get().iter().for_each(|o| o.text(t));
    }
    /// Addresses a phone can use, best first: the lasting names, then plain IPs.
    pub fn addresses(&self) -> Vec<String> {
        let ports = self.ports.get().clone();
        let port = *ports.first().unwrap_or(&80);
        let at = |h: &str, p: u16| if p == 80 { format!("http://{h}") } else { format!("http://{h}:{p}") };
        let mut v = Vec::new();
        if let Some(h) = self.host.get().as_deref() {
            v.push(at(h, port));
        }
        let pc = crate::plat::pc_name();
        if !pc.is_empty() {
            v.push(at(&format!("{}.local", pc.to_lowercase()), port));
        }
        v.extend(crate::plat::addresses().iter().map(|ip| at(&ip.to_string(), port)));
        v
    }
    fn monitors(&self) -> Value {
        crate::plat::monitors().iter().map(|m| json!({"w": m.w, "h": m.h, "name": m.name, "main": m.main})).collect()
    }
    /// A monitor came, went or changed its size.
    pub fn monitors_changed(&self) {
        self.tell_phones(|| json!({"t": "mons", "l": self.monitors()}));
        self.phones().iter().for_each(|s| crate::stream::follow(s));
        self.windows_changed();
    }
    pub fn info(&self) -> Value {
        json!({
            "id": self.run, "pc": crate::plat::pc_name(), "ver": VERSION, "build": build(), "addr": self.addresses(), "ports": *self.ports.get(), "mons": self.monitors(),
            "touch": crate::plat::touch_ready(), "favs": self.cfg.get().favs, "power": self.power.json(), "boot": crate::plat::boot(),
            // Empty until somebody chose one. As long as that is so, every device speaks its own.
            "lang": self.cfg.get().lang, "skin": self.skin(), "wide": self.remote.up(),
        })
    }
    pub fn new_code(&self) {
        self.code_until(Instant::now() + std::time::Duration::from_secs(180), 0);
    }
    fn code_until(&self, until: Instant, moves: u8) {
        let digits = format!("{:06}", u32::from_le_bytes(random::<4>()) % 1_000_000);
        *self.code.get() = Some(Code { digits: digits.clone(), until, tries: 5 });
        crate::remote::show_code(digits, moves);
    }
    /// Another one in the place of this one, for the rest of its time.
    pub fn other_code(&self, old: &str, moves: u8) {
        let until = self.code.get().as_ref().filter(|c| c.digits == old && c.until > Instant::now()).map(|c| c.until);
        if let Some(until) = until {
            self.code_until(until, moves);
            self.windows_changed();
        }
    }
    /// Whether this is the one that the window shows.
    pub fn code_is(&self, d: &str) -> bool {
        self.code.get().as_ref().is_some_and(|c| c.digits == d && c.until > Instant::now() && c.tries > 0)
    }
    /// Uses it up. False if somebody else was faster.
    pub fn use_code(&self, d: &str) -> bool {
        let right = self.code_is(d);
        if right {
            *self.code.get() = None;
            self.windows_changed();
        }
        right
    }
    /// Whether the typed code is right. Then it is used up.
    pub fn try_code(&self, d: &str) -> bool {
        let mut c = self.code.get();
        let Some(k) = c.as_mut() else { return false };
        if k.until < Instant::now() || k.tries == 0 {
            *c = None;
            return false;
        }
        k.tries -= 1;
        let right = crate::util::same(&k.digits, d);
        if right {
            *c = None;
        }
        right
    }
}
