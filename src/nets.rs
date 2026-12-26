//! Whether the network this PC is on belongs to its owner. In a café, a school or a hotel strangers are on the same Wi-Fi, so on a network that is new
//! nobody is let in before the window has asked once. A network is known by its router, whichever way this PC is connected to it: a cable and
//! Wi-Fi at home are the same, and neither a VPN nor a pretend network is one at all.
use crate::app::app;
use crate::plat;
use crate::util::Lock;
use serde::{Deserialize, Serialize};
use std::net::{IpAddr, Ipv4Addr};
use std::sync::Mutex;
use std::time::{Duration, Instant};

/// One that somebody was asked about.
#[derive(Clone, Serialize, Deserialize, PartialEq, Debug)]
pub struct Known {
    /// The network card of the router.
    pub id: String,
    pub ok: bool,
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Verdict {
    Yes,
    /// The window has to be asked first.
    Ask,
    No,
    /// The router has not answered yet, as right after waking up. Whoever knocks tries again in a moment.
    Later,
}

/// Right now: our address there, and the router once it has said who it is.
type Here = Vec<(Ipv4Addr, Option<String>)>;
#[derive(Default)]
struct State {
    here: Here,
    /// Since when a router keeps silent.
    mute: Option<Instant>,
    /// The one that somebody knocked on already, so that it is told only once.
    told: Vec<String>,
}
#[derive(Default)]
pub struct Nets(Mutex<State>);

fn judge(known: &[Known], id: &str) -> Verdict {
    known.iter().find(|k| k.id == id).map_or(Verdict::Ask, |k| if k.ok { Verdict::Yes } else { Verdict::No })
}

impl Nets {
    /// Looks where we are. What is there at the first look of all is trusted: whoever sets this up at home, or updates it there, has already decided.
    pub fn look(&self) {
        let mut here = plat::networks();
        let mut s = self.0.get();
        if here.iter().any(|h| h.1.is_none()) {
            // Some never answer. Then their address has to do, and they are asked about like any other.
            if s.mute.get_or_insert_with(Instant::now).elapsed() > Duration::from_secs(15) {
                for h in here.iter_mut().filter(|h| h.1.is_none()) {
                    h.1 = Some(format!("at {}", h.0));
                }
            }
        } else {
            s.mute = None;
        }
        let new = s.here != here;
        s.here = here.clone();
        drop(s);
        let ids: Vec<String> = here.into_iter().filter_map(|h| h.1).collect();
        let first = {
            let mut c = app().cfg.get();
            let first = c.networks.is_none() && !ids.is_empty();
            if first {
                c.networks = Some(ids.into_iter().map(|id| Known { id, ok: true }).collect());
            }
            first
        };
        if first {
            app().save();
        }
        if new {
            self.note();
            app().windows_changed();
        }
    }
    /// For the log: which kinds of networks there are, and whether phones may come from them.
    fn note(&self) {
        let l: Vec<String> = plat::addresses().iter().map(|a| {
            let o = a.octets();
            let kind = if a.is_private() || a.is_link_local() { format!("{}.{}.*", o[0], o[1]) } else { "one that is not for homes".into() };
            let says = match self.verdict(IpAddr::V4(*a)) {
                Verdict::Yes => "trusted",
                Verdict::Ask => "not asked about yet",
                Verdict::No => "not trusted",
                Verdict::Later => "not known yet",
            };
            format!("{kind} {says}")
        }).collect();
        crate::log::line("network", &if l.is_empty() { "none".into() } else { l.join(", ") });
    }
    pub fn run(&self) {
        let (mut old, mut at) = (Vec::new(), Instant::now());
        loop {
            let now = plat::addresses();
            if now != old || at.elapsed() > Duration::from_secs(60) || self.0.get().mute.is_some() {
                self.look();
                (old, at) = (now, Instant::now());
            }
            std::thread::sleep(Duration::from_secs(4));
        }
    }
    fn at(&self, ours: IpAddr) -> Option<Option<String>> {
        self.0.get().here.iter().find(|h| IpAddr::V4(h.0) == ours).map(|h| h.1.clone())
    }
    /// About whoever came to this address of ours.
    pub fn verdict(&self, ours: IpAddr) -> Verdict {
        let ours = match ours {
            IpAddr::V6(v) => v.to_ipv4_mapped().map_or(ours, IpAddr::V4),
            v4 => v4,
        };
        let mut found = self.at(ours);
        if found.is_none() && !ours.is_loopback() {
            // We got this address a moment ago.
            self.look();
            found = self.at(ours);
        }
        match found {
            // Not behind a router: another PC on a cable, a pretend network.
            None => Verdict::Yes,
            Some(None) => Verdict::Later,
            Some(Some(id)) => app().cfg.get().networks.as_ref().map_or(Verdict::Yes, |k| judge(k, &id)),
        }
    }
    /// Whether somebody really is in this house: in a network that was said to be one's own, on the same cable or Wi-Fi as this PC (or on it), and not behind the router, which speaks for all
    /// the world outside. Whatever is not certain counts as no.
    pub fn house(&self, ours: IpAddr, who: IpAddr) -> bool {
        let (IpAddr::V4(o), IpAddr::V4(w)) = (ours, who) else { return false };
        // A router that never says who it is cannot be told from the others.
        let Some(Some(router)) = self.at(ours).filter(|_| w.is_private()) else { return false };
        if router.starts_with("at ") {
            return false;
        }
        let ours = app().cfg.get().networks.as_ref().is_some_and(|k| judge(k, &router) == Verdict::Yes);
        ours && (o == w || plat::card_of(who).is_some_and(|c| c != router))
    }
    /// A phone stands at the door and nobody has answered yet. The notice comes once for every network.
    pub fn knock(&self, ours: IpAddr) {
        let Some(Some(id)) = self.at(ours) else { return };
        let mut s = self.0.get();
        if !s.told.contains(&id) {
            s.told.push(id);
            drop(s);
            app().event("net-new", &[]);
            plat::notify("net-new", &[]);
        }
    }
    /// The answer from the window: for the networks we are on now, if it is still open there or was a no.
    pub fn answer(&self, ok: bool) {
        let here: Vec<String> = self.0.get().here.iter().filter_map(|h| h.1.clone()).collect();
        {
            let mut c = app().cfg.get();
            let l = c.networks.get_or_insert_with(Vec::new);
            for id in here {
                if judge(l, &id) != Verdict::Yes {
                    l.retain(|k| k.id != id);
                    l.push(Known { id, ok });
                }
            }
            // Whoever travels a lot does not need every hotel of the last years.
            let n = l.len().saturating_sub(60);
            l.drain(..n);
        }
        app().save();
        app().windows_changed();
    }
    /// For the window: "ask" while one waits for an answer, "no" if phones are kept out of all there are.
    pub fn state(&self) -> &'static str {
        let v: Vec<Verdict> = {
            let here = self.0.get().here.clone();
            let c = app().cfg.get();
            here.iter().filter_map(|h| h.1.as_ref()).map(|id| c.networks.as_ref().map_or(Verdict::Yes, |k| judge(k, id))).collect()
        };
        if v.contains(&Verdict::Ask) { "ask" } else if !v.is_empty() && v.iter().all(|v| *v == Verdict::No) { "no" } else { "ok" }
    }
}
