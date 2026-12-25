//! What the window on the PC shows and what its buttons do.
use crate::app::app;
use crate::plat;
use crate::util::Lock;
use crate::link::{In, Msg, Out};
use crate::local::ws::{Outbox, Reader};
use serde_json::{json, Value};
use std::io;
use std::net::TcpStream;
use std::sync::atomic::Ordering;
use std::sync::Arc;
use std::time::Instant;

/// Address inside the QR code: always a plain IP, because that works on every network. The page then moves to the lasting name.
/// The ticket in it pairs one phone, once.
pub fn link() -> String {
    let a = app();
    let v = a.addresses();
    let base = v.iter().find(|x| !x.contains(".local")).or(v.first()).cloned().unwrap_or_default();
    format!("{base}/#t={}", a.tickets.current())
}

pub fn qr(text: &str) -> Value {
    // The cookie in the middle covers a few points of it. A long one makes do with less, so that its points stay large enough for a camera across the room.
    let spare = if text.len() > 100 { qrcodegen::QrCodeEcc::Medium } else { qrcodegen::QrCodeEcc::Quartile };
    match qrcodegen::QrCode::encode_text(text, spare) {
        Ok(q) => {
            let n = q.size();
            json!({"n": n, "m": (0..n * n).map(|i| if q.get_module(i % n, i / n) { '1' } else { '0' }).collect::<String>()})
        }
        Err(_) => Value::Null,
    }
}

pub fn state() -> Value {
    let a = app();
    let (seq, log) = a.events.list();
    let l = link();
    let code = a.code.get().as_ref().filter(|c| c.until > Instant::now() && c.tries > 0).map(|c| json!({"d": c.digits, "left": c.until.duration_since(Instant::now()).as_secs()}));
    json!({
        "t": "state", "lang": a.lang(), "skin": a.skin(), "seq": seq, "log": log,
        "phones": a.phones().iter().map(|s| json!({"id": s.device, "name": s.name(), "road": s.road().name(), "ms": s.ms.load(Ordering::Relaxed), "live": s.view.live()})).collect::<Vec<_>>(), "devices": a.device_list(), "late": a.late_ones(),
        "paired": a.cfg.get().paired, "host": *a.host.get(), "ports": *a.ports.get(), "addr": a.addresses(), "qr": qr(&l), "code": code, "power": a.power.json(),
        "auto": plat::autostart(), "wall": plat::firewall(), "remote": a.remote.state(), "net": a.nets.state(),
        "sends": crate::send::window(), "ask": crate::send::question(), "row": plat::row(), "tip": plat::row_tip(),
    })
}

pub fn run(s: TcpStream, rest: Vec<u8>) -> io::Result<()> {
    s.set_read_timeout(None)?;
    let out = Outbox::start(s.try_clone()?)?;
    app().windows.get().push(out.clone());
    struct Leave(Arc<Outbox>);
    impl Drop for Leave {
        fn drop(&mut self) {
            app().windows.get().retain(|x| !Arc::ptr_eq(x, &self.0));
            self.0.kill();
        }
    }
    let _leave = Leave(out.clone());
    app().windows_changed();
    let mut r = Reader::new(s, out.clone(), rest);
    while let Some(m) = r.next()? {
        if let Msg::Text(t) = m {
            command(&serde_json::from_str(&t).unwrap_or_default(), &out);
        }
    }
    Ok(())
}

fn command(v: &Value, out: &Outbox) {
    let a = app();
    match v["t"].as_str().unwrap_or("") {
        "lang" => return a.speak(v["v"].as_str().unwrap_or_default()),
        "skin" => return a.wear(v["v"].as_str().unwrap_or_default()),
        "auto" => {
            if !plat::set_autostart(v["v"].as_bool().unwrap_or(false)) {
                a.events.add("auto-failed", &[]);
            }
            a.tell_phones(|| json!({"t": "boot", "v": plat::boot()}));
        }
        // Asked for every other second while the window can be seen.
        "ms" => {
            out.json(&json!({"t": "ms", "l": a.phones().iter().map(|s| s.ms.load(Ordering::Relaxed)).collect::<Vec<_>>()}));
            // The QR code on the screen has had its time.
            if !a.tickets.stale() {
                return;
            }
        }
        "copy" => {
            let l = link();
            out.json(&json!({"t": "copied", "ok": plat::copy(&l)}));
            return;
        }
        "code" => {
            a.new_code();
        }
        "remote" => return a.remote.switch(v["v"] == true),
        "invite" => return a.remote.invite(v["id"].as_str().unwrap_or_default()),
        "uninvite" => return a.remote.uninvite(),
        "net" => return a.nets.answer(v["v"] == true),
        "allow" => return a.remote.allow(v["v"] == true),
        // The address is ours: whoever says that this version is no longer safe does not get to say where the next one is.
        "get" => {
            plat::open(crate::app::RELEASES);
        }
        "unfar" => return a.remote.take_back(v["id"].as_str().unwrap_or_default()),
        "forget" => a.forget_all(),
        "remove" => return a.forget(v["id"].as_str().unwrap_or_default()),
        "rename" => return a.rename(v["id"].as_str().unwrap_or_default(), v["v"].as_str().unwrap_or_default()),
        "inbox" => {
            let d = plat::inbox();
            let _ = std::fs::create_dir_all(&d);
            plat::open(&d.to_string_lossy());
        }
        // Files for a phone: choose some, say for which device, take one back.
        "pick" => return plat::pick_files(),
        "to" => return crate::send::choose(v["id"].as_str()),
        "unsend" => return crate::send::cancel(v["id"].as_str().unwrap_or_default()),
        "row" => {
            if !plat::set_row(v["v"] == true, a.lang()) {
                a.events.add("row-failed", &[]);
            }
        }
        "cancel" => a.power.cancel(),
        "wall" => plat::fix_firewall(),
        _ => return,
    }
    a.windows_changed();
}
