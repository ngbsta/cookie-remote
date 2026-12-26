//! Who is paired: every phone and tablet with a name and keys of its own, and how a new one joins.
use crate::app::App;
use crate::plat;
use crate::remote::Far;
use crate::util::{clip, hmac, new_key, random_text, same, unix_ms, Lock};
use serde::{Deserialize, Deserializer, Serialize, Serializer};
use serde_json::{json, Value};
use std::net::IpAddr;
use std::sync::Mutex;
use std::time::{Duration, Instant};

/// A key that Windows keeps for this user: in the settings it only stands in the covered form.
#[derive(Clone, Default)]
pub struct Secret {
    plain: String,
    covered: String,
}
impl Secret {
    pub fn new(plain: String) -> Self {
        let covered = plat::seal(&plain);
        Secret { plain, covered }
    }
    pub fn get(&self) -> &str {
        &self.plain
    }
}
impl Serialize for Secret {
    fn serialize<S: Serializer>(&self, s: S) -> Result<S::Ok, S::Error> {
        s.serialize_str(&self.covered)
    }
}
impl<'a> Deserialize<'a> for Secret {
    /// Whatever Windows cannot open, because the file comes from another user or another PC, is empty and gets thrown out.
    fn deserialize<D: Deserializer<'a>>(d: D) -> Result<Self, D::Error> {
        let covered = String::deserialize(d)?;
        Ok(Secret { plain: plat::unseal(&covered).unwrap_or_default(), covered })
    }
}

#[derive(Clone, Serialize, Deserialize)]
pub struct Key {
    pub id: String,
    pub key: Secret,
    #[serde(default)]
    pub used: u64,
}

/// The key that all phones shared before 3.0. Those that still come with it get one of their own.
#[derive(Clone, Serialize, Deserialize)]
pub struct Shared {
    pub key: Secret,
    pub until: u64,
}
impl Shared {
    pub fn new(key: String) -> Self {
        Shared { key: Secret::new(key), until: unix_ms() + 60 * 24 * 3600 * 1000 }
    }
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(default)]
#[derive(Default)]
pub struct Device {
    pub id: String,
    pub name: String,
    pub tablet: bool,
    /// One for each place on the phone that keeps its things apart: the browser, the home screen, the old address.
    pub keys: Vec<Key>,
    pub made: u64,
    pub seen: u64,
    /// Its places on the phone that come through the page on the internet, from anywhere: the browser, the icon.
    pub far: Vec<Far>,
    /// Where it was last, to know it again: network card and address together. Behind some repeaters several phones share a card.
    pub mac: String,
    pub ip: String,
}

const MAX_KEYS: usize = 6;
pub const MAX_NAME: usize = 30;

/// How a phone describes itself when it joins.
pub struct Hello {
    pub name: String,
    pub tablet: bool,
    pub ip: IpAddr,
}

/// What it gets then.
pub struct Joined {
    pub device: String,
    pub key: String,
    pub secret: String,
    /// It was not on the list before.
    pub new: bool,
}

/// "iPhone", and "iPhone 2" if that is taken. The others keep their names, whoever comes and goes.
fn free_name(all: &[Device], want: &str, me: &str) -> String {
    let want = clip(want.trim(), MAX_NAME).trim();
    let want = if want.is_empty() { "Phone" } else { want };
    let low = |s: &str| s.to_lowercase();
    let taken = |n: &str| all.iter().any(|d| d.id != me && low(&d.name) == low(n));
    (1..).map(|i| if i == 1 { want.to_string() } else { format!("{} {i}", clip(want, MAX_NAME - 4).trim_end()) }).find(|n| !taken(n)).unwrap_or_default()
}

/// Puts a phone on the list, or a further key to the phone that is there already.
fn join(all: &mut Vec<Device>, h: &Hello, mac: &str) -> Joined {
    let k = Key { id: random_text::<8>(), key: Secret::new(new_key()), used: unix_ms() };
    let (key, secret, ip) = (k.id.clone(), k.key.get().to_string(), h.ip.to_string());
    let at = all.iter().position(|d| !mac.is_empty() && d.mac == mac && d.ip == ip && d.tablet == h.tablet);
    let new = at.is_none();
    let d = match at {
        Some(i) => &mut all[i],
        None => {
            let d = Device { id: random_text::<8>(), name: free_name(all, &h.name, ""), tablet: h.tablet, made: unix_ms(), ..Default::default() };
            all.push(d);
            all.last_mut().expect("just added")
        }
    };
    d.keys.push(k);
    if d.keys.len() > MAX_KEYS {
        d.keys.sort_by_key(|k| k.used);
        d.keys.remove(0);
    }
    (d.seen, d.mac, d.ip) = (unix_ms(), mac.to_string(), ip);
    Joined { device: d.id.clone(), key, secret, new }
}

/// What the QR code and the copied link carry: good for one phone and a few minutes, and worth nothing afterwards.
struct Ticket {
    id: String,
    secret: String,
    until: Instant,
    shown: Instant,
    /// Who has come with it, and when.
    by: Option<(IpAddr, Instant)>,
}
#[derive(Default)]
pub struct Tickets(Mutex<Vec<Ticket>>);

const TICKET: Duration = Duration::from_secs(600);
/// A code that has been on the screen for this long is replaced. The old one still works for whoever has just scanned it.
const FRESH: Duration = Duration::from_secs(180);
/// The answer may get lost in the air. So for this long the same phone may come with a used one once more.
const AGAIN: Duration = Duration::from_secs(20);

impl Tickets {
    /// The one to show, as "id.secret".
    pub fn current(&self) -> String {
        if self.stale() {
            let now = Instant::now();
            let mut t = self.0.get();
            t.retain(|t| t.until > now);
            t.push(Ticket { id: random_text::<6>(), secret: new_key(), until: now + TICKET, shown: now, by: None });
        }
        self.0.get().last().map(|t| format!("{}.{}", t.id, t.secret)).unwrap_or_default()
    }
    /// True once the one on the screen has to give way to another.
    pub fn stale(&self) -> bool {
        self.0.get().last().is_none_or(|t| t.by.is_some() || t.shown.elapsed() > FRESH)
    }
    /// The secret, if `right` finds that the phone knows it, and whether it has come with it just before. From then on nobody else can use it.
    pub fn take(&self, id: &str, ip: IpAddr, right: impl Fn(&str) -> bool) -> Option<(String, bool)> {
        let mut t = self.0.get();
        let now = Instant::now();
        let t = t.iter_mut().find(|t| t.id == id && t.until > now && t.by.is_none_or(|(who, at)| who == ip && at.elapsed() < AGAIN) && right(&t.secret))?;
        let again = t.by.is_some();
        t.by.get_or_insert((ip, now));
        Some((t.secret.clone(), again))
    }
    pub fn clear(&self) {
        self.0.get().clear();
    }
}

impl App {
    /// The phone and the secret behind a key.
    pub fn key_of(&self, id: &str) -> Option<(String, String)> {
        self.cfg.get().devices.iter().find_map(|d| d.keys.iter().find(|k| k.id == id).map(|k| (d.id.clone(), k.key.get().to_string())))
    }
    /// The key all phones shared before 3.0, as long as it is taken.
    pub fn shared_key(&self) -> Option<String> {
        self.cfg.get().shared.as_ref().filter(|s| s.until > unix_ms()).map(|s| s.key.get().to_string())
    }
    pub fn device(&self, id: &str) -> Option<Device> {
        self.cfg.get().devices.iter().find(|d| d.id == id).cloned()
    }
    pub fn join(&self, h: &Hello) -> Joined {
        let mac = plat::card_of(h.ip).unwrap_or_default();
        let j = join(&mut self.cfg.get().devices, h, &mac);
        self.save();
        j
    }
    /// A phone that came through the page on the internet. `here`: where it is in this house, if it is, and then it may turn out to be one that is on the list already.
    /// Gives its place there, and whether it is new.
    pub fn add(&self, name: &str, tablet: bool, here: Option<IpAddr>) -> (String, bool) {
        let mac = here.and_then(plat::card_of).unwrap_or_default();
        let ip = here.map(|i| i.to_string()).unwrap_or_default();
        let mut c = self.cfg.get();
        if let Some(d) = c.devices.iter().find(|d| !mac.is_empty() && d.mac == mac && d.ip == ip && d.tablet == tablet) {
            return (d.id.clone(), false);
        }
        let (id, name) = (random_text::<8>(), free_name(&c.devices, name, ""));
        c.devices.push(Device { id: id.clone(), name, tablet, made: unix_ms(), seen: unix_ms(), mac, ip, ..Default::default() });
        (id, true)
    }
    /// A phone that was taken off the list is on it again, with this place on it: under its old name, if nobody else has taken that. Gives the name.
    pub fn restore(&self, id: &str, name: &str, tablet: bool, far: Far) -> String {
        let (mut c, now) = (self.cfg.get(), unix_ms());
        if let Some(d) = c.devices.iter_mut().find(|d| !id.is_empty() && d.id == id) {
            d.far.push(far);
            d.seen = now;
            return d.name.clone();
        }
        let (id, name) = (if id.is_empty() { random_text::<8>() } else { id.into() }, free_name(&c.devices, name, ""));
        c.devices.push(Device { id, name: name.clone(), tablet, made: now, seen: now, far: vec![far], ..Default::default() });
        name
    }
    /// A key with which a phone that came from afar gets in at home too: for when something on the internet is missing.
    pub fn home_key(&self, id: &str) -> Option<String> {
        let k = Key { id: random_text::<8>(), key: Secret::new(new_key()), used: unix_ms() };
        let a = format!("{}.{}", k.id, k.key.get());
        {
            let mut c = self.cfg.get();
            let d = c.devices.iter_mut().find(|d| d.id == id)?;
            d.keys.push(k);
            d.keys.sort_by_key(|k| std::cmp::Reverse(k.used));
            d.keys.truncate(MAX_KEYS);
        }
        self.save();
        Some(a)
    }
    /// A phone was there just now, with this key.
    pub fn seen(&self, device: &str, key: &str, ip: Option<IpAddr>) {
        let mac = ip.and_then(plat::card_of);
        if let Some(d) = self.cfg.get().devices.iter_mut().find(|d| d.id == device) {
            d.seen = unix_ms();
            if let Some(ip) = ip {
                (d.mac, d.ip) = (mac.unwrap_or_default(), ip.to_string());
            }
            if let Some(k) = d.keys.iter_mut().find(|k| k.id == key) {
                k.used = d.seen;
            }
        }
        self.save();
    }
    /// Gives it the name, or the nearest one that is free, and tells everybody who shows it.
    pub fn rename(&self, id: &str, want: &str) {
        let name = {
            let mut c = self.cfg.get();
            let n = free_name(&c.devices, want, id);
            let Some(d) = c.devices.iter_mut().find(|d| d.id == id && !want.trim().is_empty()) else { return };
            d.name = n.clone();
            n
        };
        self.save();
        for s in self.phones().iter().filter(|s| s.device == id) {
            s.out.json(&json!({"t": "me", "name": name}));
        }
        self.windows_changed();
    }
    /// The same phone has turned up under two names: a page there has just shown that it holds a key of both.
    pub fn merge(&self, into: &str, key: &str) {
        let mut c = self.cfg.get();
        let Some(from) = c.devices.iter().position(|d| d.id != into && d.keys.iter().any(|k| k.id == key)) else { return };
        if !c.devices.iter().any(|d| d.id == into) {
            return;
        }
        let old = c.devices.remove(from);
        c.remote.hand_on(&old.id, into);
        crate::send::merge(&old.id, into);
        if let Some(d) = c.devices.iter_mut().find(|d| d.id == into) {
            d.keys.extend(old.keys);
            d.far.extend(old.far);
            d.keys.sort_by_key(|k| std::cmp::Reverse(k.used));
            d.keys.truncate(MAX_KEYS);
            d.made = d.made.min(old.made);
        }
        drop(c);
        self.save();
        self.windows_changed();
    }
    /// Takes one phone off the list. It is cut off at once, and nobody gets in with the old shared key any more: this phone may still have it.
    pub fn forget(&self, id: &str) {
        let name = {
            let _turn = self.turn();
            let mut c = self.cfg.get();
            let Some(i) = c.devices.iter().position(|d| d.id == id) else { return };
            let d = c.devices.remove(i);
            c.remote.bury(Some(&d), &d.far);
            c.remote.uninvite(Some(id));
            c.shared = None;
            // A connection may still go by a name that this phone had before, see `merge`.
            let on: Vec<String> = c.devices.iter().map(|d| d.id.clone()).collect();
            drop(c);
            self.remote.shut(Some((id, &d.far)));
            self.cut_off(|s| !on.contains(&s.device));
            d.name
        };
        crate::send::forget(|d| d == id);
        self.save();
        self.event("gone", &[&name]);
    }
    /// Starts over: every phone has to pair again.
    pub fn forget_all(&self) {
        {
            let _turn = self.turn();
            let mut c = self.cfg.get();
            for d in std::mem::take(&mut c.devices) {
                c.remote.bury(Some(&d), &d.far);
            }
            c.remote.uninvite(None);
            c.shared = None;
            drop(c);
            *self.code.get() = None;
            self.tickets.clear();
            self.remote.shut(None);
            self.cut_off(|_| true);
        }
        crate::send::forget(|_| true);
        self.save();
        self.event("new-key", &[]);
    }
    fn cut_off(&self, who: impl Fn(&crate::session::Session) -> bool) {
        self.phones().iter().filter(|s| who(s)).for_each(|s| s.dismiss("gone"));
    }
    /// The list as the window shows it: who is there first, then who was there last.
    pub fn device_list(&self) -> Value {
        let here = self.phones();
        let mut l: Vec<(bool, Device)> = self.cfg.get().devices.iter().map(|d| (here.iter().any(|s| s.device == d.id), d.clone())).collect();
        l.sort_by_key(|(on, d)| (!on, std::cmp::Reverse(d.seen)));
        l.iter().map(|(on, d)| json!({"id": d.id, "name": d.name, "tablet": d.tablet, "on": on, "seen": d.seen})).collect()
    }
    /// Whether phones of an older version may still be on their way, which would have to pair again.
    pub fn late_ones(&self) -> bool {
        self.shared_key().is_some()
    }
}

/// Whether somebody knows a key: the answer to a number that is used only once.
pub fn knows(key: &str, nonce: &str, c: &str, h: &str) -> bool {
    same(&hmac(key, &format!("phone:{nonce}:{c}")), h)
}

/// Without anything that cannot be used any more, for example because the settings come from another PC.
pub fn repaired(l: Vec<Device>) -> Vec<Device> {
    let mut l = l;
    for d in &mut l {
        d.keys.retain(|k| k.key.get().len() >= 20);
    }
    l.retain(|d| !(d.keys.is_empty() && d.far.is_empty()) && !d.id.is_empty() && !d.name.is_empty());
    l
}

#[cfg(test)]
mod tests {
    use super::*;
    fn hello(name: &str, ip: &str, tablet: bool) -> Hello {
        Hello { name: name.into(), tablet, ip: ip.parse().unwrap() }
    }
    #[test]
    fn names_are_never_shared() {
        let mut l = Vec::new();
        for _ in 0..3 {
            join(&mut l, &hello("iPhone", "192.168.0.5", false), "");
        }
        let names = |l: &[Device]| l.iter().map(|d| d.name.clone()).collect::<Vec<_>>();
        assert_eq!(names(&l), ["iPhone", "iPhone 2", "iPhone 3"]);
        // Nobody else's name moves when one leaves, and the gap is filled by the next.
        l.remove(1);
        assert_eq!(names(&l), ["iPhone", "iPhone 3"]);
        join(&mut l, &hello(" IPHONE ", "192.168.0.5", false), "");
        assert_eq!(names(&l), ["iPhone", "iPhone 3", "IPHONE 2"]);
        let me = l[0].id.clone();
        assert_eq!((free_name(&l, "iPhone", &me).as_str(), free_name(&l, "", "").as_str(), free_name(&l, "iphone 3", &me).as_str()), ("iPhone", "Phone", "iphone 3 2"));
        let long = "ş".repeat(50);
        let first = free_name(&l, &long, "");
        l[0].name = first.clone();
        assert!(first.chars().count() == MAX_NAME && free_name(&l, &long, "").ends_with(" 2") && free_name(&l, &long, "").chars().count() <= MAX_NAME);
    }
    #[test]
    fn a_phone_that_is_there_already_gets_another_key() {
        let mut l = Vec::new();
        let a = join(&mut l, &hello("iPhone", "192.168.0.5", false), "aa:bb");
        // The icon on the same phone. Another phone behind the same repeater, a tablet, a phone whose card is not known.
        let b = join(&mut l, &hello("iPhone", "192.168.0.5", false), "aa:bb");
        assert!(a.new && !b.new && a.device == b.device && a.key != b.key && l.len() == 1 && l[0].keys.len() == 2);
        for h in [hello("iPhone", "192.168.0.6", false), hello("iPad", "192.168.0.5", true)] {
            assert!(join(&mut l, &h, "aa:bb").new);
        }
        assert!(join(&mut l, &hello("iPhone", "192.168.0.5", false), "").new && l.len() == 4);
        // The key that was not used for the longest time goes.
        let mut l = Vec::new();
        for i in 0..9 {
            join(&mut l, &hello("iPhone", "192.168.0.5", false), "aa:bb");
            l[0].keys.last_mut().unwrap().used = i;
        }
        assert!(l[0].keys.len() == MAX_KEYS && l[0].keys.iter().all(|k| k.used >= 3));
    }
    #[test]
    fn a_ticket_is_good_once() {
        let t = Tickets::default();
        let (id, secret) = { let s = t.current(); let (a, b) = s.split_once('.').unwrap(); (a.to_string(), b.to_string()) };
        assert_eq!(t.current(), format!("{id}.{secret}"));
        let (me, other) = ("192.168.0.5".parse().unwrap(), "192.168.0.6".parse().unwrap());
        assert!(t.take(&id, me, |_| false).is_none() && t.take("other", me, |_| true).is_none());
        assert_eq!(t.take(&id, me, |s| s == secret), Some((secret.clone(), false)));
        assert!(t.take(&id, other, |_| true).is_none() && !t.current().starts_with(&id));
        // The answer did not get through, and the same phone comes once more.
        assert_eq!(t.take(&id, me, |s| s == secret), Some((secret, true)));
        t.0.get()[0].by = Some((me, Instant::now().checked_sub(AGAIN).unwrap()));
        assert!(t.take(&id, me, |_| true).is_none());
    }
}
