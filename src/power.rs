//! Sleep, shut down, restart and "shut down later". Every action waits a moment first, so it can always be taken back.
use crate::app::app;
use crate::plat;
use crate::util::Lock;
use serde_json::{json, Value};
use std::sync::{Condvar, Mutex};
use std::time::{Duration, Instant};

const GRACE: Duration = Duration::from_secs(8);

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum What {
    Sleep,
    Off,
    Restart,
}
impl What {
    /// Its name on the way to the phone and in the list of events.
    fn name(self) -> &'static str {
        match self {
            What::Sleep => "sleep",
            What::Off => "off",
            What::Restart => "restart",
        }
    }
}

struct Plan {
    what: What,
    at: Instant,
    timer: bool,
    warned: bool,
}

#[derive(Default)]
pub struct Power {
    p: Mutex<Option<Plan>>,
    cv: Condvar,
}

pub fn ask(what: &str, min: u64) {
    let p = &app().power;
    let now = Instant::now();
    let plan = match what {
        "sleep" => Plan { what: What::Sleep, at: now + GRACE, timer: false, warned: true },
        "off" => Plan { what: What::Off, at: now + GRACE, timer: false, warned: true },
        "restart" => Plan { what: What::Restart, at: now + GRACE, timer: false, warned: true },
        "timer" => {
            let min = min.clamp(1, 24 * 60 - 1);
            app().event("timer-on", &[&min.to_string()]);
            Plan { what: What::Off, at: now + Duration::from_secs(min * 60), timer: true, warned: min < 2 }
        }
        "cancel" => return p.cancel(),
        _ => return,
    };
    *p.p.get() = Some(plan);
    p.cv.notify_one();
    p.tell();
}

impl Power {
    pub fn json(&self) -> Value {
        match &*self.p.get() {
            Some(p) => json!({
                "do": p.what.name(), "timer": p.timer,
                "left": p.at.saturating_duration_since(Instant::now()).as_millis() as u64,
            }),
            None => Value::Null,
        }
    }
    fn tell(&self) {
        app().tell_phones(|| json!({"t": "power", "p": self.json()}));
        app().windows_changed();
    }
    pub fn cancel(&self) {
        // Its own statement, so the lock is gone before the event makes the window read the plan again.
        let old = self.p.get().take();
        if old.is_some_and(|p| p.timer) {
            app().event("timer-off", &[]);
        }
        self.cv.notify_one();
        self.tell();
    }
    pub fn run(&self) {
        let mut g = self.p.get();
        loop {
            let now = Instant::now();
            let Some(p) = g.as_mut() else {
                g = self.cv.wait(g).unwrap_or_else(|e| e.into_inner());
                continue;
            };
            let warn = p.at - Duration::from_secs(60).min(p.at.duration_since(now.min(p.at)));
            if now >= p.at {
                let late = now.duration_since(p.at) > Duration::from_secs(60);
                let what = p.what;
                *g = None;
                drop(g);
                // The PC slept through its own deadline: shutting down the moment it wakes would be a nasty surprise.
                if !late {
                    self.act(what);
                }
                self.tell();
                g = self.p.get();
                continue;
            }
            if !p.warned && now >= warn {
                p.warned = true;
                drop(g);
                app().event("timer-soon", &[]);
                plat::notify("timer-soon", &[]);
                g = self.p.get();
                continue;
            }
            let until = if p.warned { p.at } else { warn };
            g = self.cv.wait_timeout(g, until.duration_since(now)).unwrap_or_else(|e| e.into_inner()).0;
        }
    }
    fn act(&self, what: What) {
        let w = what.name();
        app().event(w, &[]);
        app().phones_json(&json!({"t": "bye", "why": w}));
        for s in app().phones() {
            s.release();
        }
        std::thread::sleep(Duration::from_millis(350));
        let done = match what {
            What::Sleep => plat::sleep(),
            What::Off => plat::shut_down(),
            What::Restart => plat::restart(),
        };
        if !done {
            app().event("power-failed", &[]);
            app().phones_json(&json!({"t": "bye", "why": "failed"}));
        }
    }
}
