//! One connected phone: proves it knows the key, then its messages become input on the PC.
use crate::app::app;
use crate::config::{clean_favs, Fav};
use crate::media::Cmd;
use crate::net::Guard;
use crate::touch::touch;
use crate::util::{clip, cover, hex, hmac, meet, random, same, Lock};
use crate::ws::{Msg, Outbox, Reader};
use crate::{keys, plat, power, stream};
use serde_json::{json, Value};
use std::io;
use std::net::{IpAddr, TcpStream};
use std::sync::atomic::{AtomicU32, AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Duration;

pub struct Session {
    pub id: u64,
    pub out: Arc<Outbox>,
    pub name: String,
    /// Lets this phone fetch covers and send files over plain HTTP requests. Dies with the connection.
    pub token: String,
    pub ms: AtomicU32,
    pub mon: AtomicUsize,
    held: Mutex<Vec<char>>,
    pub view: stream::View,
}

pub fn by_token(t: &str) -> Option<Arc<Session>> {
    app().sessions.get().iter().find(|s| same(&s.token, t)).cloned()
}

struct Leave(Arc<Session>);
impl Drop for Leave {
    fn drop(&mut self) {
        let s = &self.0;
        s.release();
        stream::stop(s);
        s.out.kill();
        app().sessions.get().retain(|x| x.id != s.id);
        app().media.wake();
        app().event("phone-off", &[&s.name]);
    }
}

pub fn run(s: TcpStream, rest: Vec<u8>, ip: IpAddr) -> io::Result<()> {
    s.set_read_timeout(Some(Duration::from_secs(10)))?;
    let out = Outbox::start(s.try_clone()?)?;
    let mut r = Reader::new(s.try_clone()?, rest);
    let Ok(Some((ses, key, proof))) = greet(&mut r, &out, ip) else {
        out.close();
        return Ok(());
    };
    let _leave = Leave(ses.clone());
    if !app().welcome(&ses, &key, &proof) {
        out.json(&json!({"t": "no", "why": "key"}));
        out.close();
        return Ok(());
    }
    {
        let mut c = app().cfg.get();
        if !std::mem::replace(&mut c.paired, true) {
            drop(c);
            app().save();
        }
    }
    app().event("phone-on", &[&ses.name]);
    app().media.hello(&ses);
    // The phone speaks every second. Silence means nothing may stay pressed.
    s.set_read_timeout(Some(Duration::from_millis(3000)))?;
    let mut quiet = 0;
    loop {
        match r.next(&out) {
            Ok(Some(Msg::Text(t))) => {
                quiet = 0;
                ses.handle(&t);
            }
            Ok(Some(_)) => quiet = 0,
            Ok(None) => return Ok(()),
            Err(e) if matches!(e.kind(), io::ErrorKind::WouldBlock | io::ErrorKind::TimedOut) => {
                ses.release();
                quiet += 1;
                if quiet > 7 || out.dead() {
                    return Ok(());
                }
            }
            Err(_) => return Ok(()),
        }
    }
}

/// Lets in only who knows the key. Hands back the phone, the key it knew, and the proof that this PC knows it as well.
fn greet(r: &mut Reader, out: &Arc<Outbox>, ip: IpAddr) -> io::Result<Option<(Arc<Session>, String, String)>> {
    let a = app();
    let g: &Guard = &a.guard;
    if let Some(w) = g.blocked(ip) {
        out.json(&json!({"t": "no", "why": "wait", "s": w.as_secs() + 1}));
        return Ok(None);
    }
    let nonce = hex(&random::<16>());
    out.json(&json!({"t": "hi", "n": nonce}));
    for _ in 0..4 {
        let Some(Msg::Text(t)) = r.next(out)? else { return Ok(None) };
        let v: Value = serde_json::from_str(&t).unwrap_or_default();
        let text = |k: &str| v[k].as_str().unwrap_or("").to_string();
        let right = match v["t"].as_str() {
            Some("auth") => {
                let (key, c) = (a.key(), text("c"));
                if same(&hmac(&key, &format!("phone:{nonce}:{c}")), &text("h")) {
                    g.ok(ip);
                    let s = Arc::new(Session {
                        id: a.id(),
                        out: out.clone(),
                        name: Some(clip(text("name").trim(), 24)).filter(|n| !n.is_empty()).unwrap_or("Phone").to_string(),
                        token: hmac(&key, &format!("http:{nonce}"))[..32].to_string(),
                        ms: AtomicU32::new(0),
                        mon: AtomicUsize::new(0),
                        held: Mutex::default(),
                        view: Default::default(),
                    });
                    // The phone checks this in turn, so nobody else on the network can pose as the PC.
                    let proof = hmac(&key, &format!("pc:{c}:{nonce}"));
                    return Ok(Some((s, key, proof)));
                }
                false
            }
            // The key travels covered: whoever listens in sees two halves of a secret, but not the secret.
            Some("code") => match meet(&text("p")).and_then(|m| Some((m, a.try_code(&text("d"))?))) {
                Some(((mine, secret), k)) => {
                    out.json(&json!({"t": "key", "p": mine, "k": cover(&k, &secret, &format!("{}:{mine}", text("p")))}));
                    a.windows_changed();
                    true
                }
                None => false,
            },
            _ => return Ok(None),
        };
        if !right {
            std::thread::sleep(Duration::from_millis(400));
            let wait = g.fail(ip);
            a.event("wrong-key", &[&ip.to_string()]);
            match wait {
                Some(w) => {
                    out.json(&json!({"t": "no", "why": "wait", "s": w.as_secs()}));
                    return Ok(None);
                }
                None => out.json(&json!({"t": "no", "why": v["t"]})),
            }
        }
    }
    Ok(None)
}

fn nums<const N: usize>(s: &str) -> Option<[f64; N]> {
    let mut o = [0.0; N];
    let mut i = s.split(',');
    for x in o.iter_mut() {
        *x = i.next()?.trim().parse::<f64>().ok().filter(|v| v.is_finite())?;
    }
    Some(o)
}

impl Session {
    /// Number of the monitor this phone looks at and points on: the one it chose, or the main one if that is gone.
    pub fn screen(&self) -> usize {
        Some(self.mon.load(Ordering::Relaxed)).filter(|i| *i < plat::monitors().len()).unwrap_or(0)
    }
    fn monitor(&self) -> Option<plat::Monitor> {
        plat::monitors().get(self.screen()).cloned()
    }
    /// Let go of anything this phone may be holding.
    pub fn release(&self) {
        let held = std::mem::take(&mut *self.held.get());
        for b in held {
            plat::button(b, false);
        }
        touch().release(self.id);
    }
    fn button(&self, b: char, down: bool) {
        let mut h = self.held.get();
        if down == h.contains(&b) {
            return;
        }
        if down {
            h.push(b);
        } else {
            h.retain(|x| *x != b);
        }
        plat::button(b, down);
    }
    fn handle(&self, t: &str) {
        let Some(op) = t.chars().next() else { return };
        let a = &t[op.len_utf8()..];
        match op {
            'm' => {
                if let Some([x, y]) = nums(a) {
                    plat::move_by(x.clamp(-4000.0, 4000.0), y.clamp(-4000.0, 4000.0));
                }
            }
            'a' => {
                if let (Some([x, y]), Some(m)) = (nums(a), self.monitor()) {
                    let p = m.at(x, y);
                    plat::move_to(p.0, p.1);
                }
            }
            'w' => {
                if let Some([y, x]) = nums(a) {
                    plat::wheel(y.clamp(-2400.0, 2400.0) as i32, x.clamp(-2400.0, 2400.0) as i32);
                }
            }
            'c' => {
                if let Some(b) = a.chars().next().filter(|b| "lrm".contains(*b)) {
                    self.button(b, false);
                    plat::button(b, true);
                    plat::button(b, false);
                }
            }
            'b' => {
                let mut c = a.chars();
                if let (Some(b), Some(d)) = (c.next().filter(|b| "lrm".contains(*b)), c.next()) {
                    self.button(b, d == '1');
                }
            }
            'T' => {
                let Some(m) = self.monitor() else { return };
                let ev: Vec<(char, u8, i32, i32)> = a
                    .split(';')
                    .take(10)
                    .filter_map(|e| {
                        let k = e.chars().next()?;
                        let [s, x, y] = nums(&e[k.len_utf8()..])?;
                        let p = m.at(x, y);
                        Some((k, s.clamp(0.0, 9.0) as u8, p.0, p.1))
                    })
                    .collect();
                touch().apply(self.id, &ev);
            }
            'k' => {
                if let Some((m, k)) = a.split_once(',') {
                    plat::keys(&keys::tap(m, k));
                }
            }
            't' => plat::text(a),
            'r' => {
                // An address bar may have completed what was typed; one more character makes it drop its suggestion first.
                if let Some((n, s)) = a.split_once(',') {
                    let n = n.parse::<usize>().unwrap_or(0).min(2000);
                    if n > 0 {
                        plat::text("x");
                        plat::keys(&[(8, true), (8, false)].repeat(n + 1));
                    }
                    plat::text(s);
                }
            }
            'p' => {
                self.out.text(t);
                if let Some(ms) = a.split_once(',').and_then(|x| x.1.parse::<u32>().ok()) {
                    self.ms.store(ms, Ordering::Relaxed);
                }
            }
            'f' => stream::seen(self, a.parse().unwrap_or(0)),
            'V' => match a {
                "m" => app().media.send(Cmd::Mute),
                _ => {
                    if let Some([v]) = nums(a) {
                        app().media.send(Cmd::Volume(v.clamp(0.0, 100.0) as u8));
                    }
                }
            },
            'P' => {
                let (c, x) = a.split_once(',').unwrap_or((a, ""));
                let n = x.parse::<f64>().unwrap_or(0.0);
                app().media.send(match c {
                    "play" => Cmd::Toggle,
                    "next" => Cmd::Next,
                    "prev" => Cmd::Prev,
                    "seek" => Cmd::Seek(n.max(0.0) as i64),
                    "skip" => Cmd::Skip(n as i64),
                    "src" => Cmd::Source(x.to_string()),
                    "outs" => Cmd::Outputs,
                    "out" => Cmd::Output(x.to_string()),
                    "mix" => Cmd::Shuffle(x == "1"),
                    "loop" => Cmd::Repeat(n.clamp(0.0, 2.0) as u8),
                    "rate" => Cmd::Rate(n.clamp(0.25, 4.0)),
                    _ => return,
                });
            }
            '{' => {
                if let Ok(v) = serde_json::from_str::<Value>(t) {
                    self.command(&v);
                }
            }
            _ => {}
        }
    }
    fn command(&self, v: &Value) {
        let text = |k: &str| v[k].as_str().unwrap_or("");
        match text("t") {
            "mon" => {
                self.release();
                self.mon.store(v["i"].as_u64().unwrap_or(0) as usize, Ordering::Relaxed);
                stream::refresh(self);
            }
            "view" => stream::configure(self, v),
            "open" => {
                let f = app().cfg.get().favs.get(v["i"].as_u64().unwrap_or(99) as usize).cloned();
                if let Some(f) = f {
                    let ok = plat::open(&f.url);
                    app().event(if ok { "opened" } else { "open-failed" }, &[&f.name]);
                    self.out.json(&json!({"t": "opened", "ok": ok, "name": f.name}));
                }
            }
            "skin" => app().wear(text("v")),
            "favs" => {
                if let Ok(l) = serde_json::from_value::<Vec<Fav>>(v["l"].clone()) {
                    let l = clean_favs(l);
                    app().cfg.get().favs = l.clone();
                    app().save();
                    app().tell_phones(|| json!({"t": "favs", "l": app().cfg.get().favs}));
                }
            }
            "link" => {
                let u = text("u").trim();
                let web = ["http://", "https://"].iter().any(|p| u.len() > p.len() && u.get(..p.len()).is_some_and(|x| x.eq_ignore_ascii_case(p)));
                let ok = web && u.len() < 4000 && plat::open(u);
                app().event(if ok { "link" } else { "open-failed" }, &[clip(u.split('/').nth(2).unwrap_or(u), 60)]);
                self.out.json(&json!({"t": "opened", "ok": ok, "name": ""}));
            }
            "power" => power::ask(text("do"), v["min"].as_u64().unwrap_or(60)),
            _ => {}
        }
    }
}
