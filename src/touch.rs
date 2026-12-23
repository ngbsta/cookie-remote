//! Fingers on the phone become real touches on the PC.
//!
//! Windows has rules that are easy to trip over: every frame must list all fingers that are down, a finger may only lift
//! where it was last seen, it must have moved at least once before it lifts, and a still finger has to be repeated.
//! Whatever goes wrong, no finger may stay pressed on the PC.
use crate::util::Lock;
use std::sync::{Condvar, Mutex, OnceLock};
use std::time::{Duration, Instant};

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Phase {
    Down,
    Move,
    Up,
    Cancel,
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Contact {
    pub id: u32,
    pub x: i32,
    pub y: i32,
    pub phase: Phase,
}

struct Finger {
    owner: u64,
    slot: u8,
    x: i32,
    y: i32,
    /// Where Windows last saw it.
    sent: Option<(i32, i32)>,
    moved: bool,
    heard: Instant,
}

const MAX: usize = 10;
const REPEAT: Duration = Duration::from_millis(60);
const SILENT: Duration = Duration::from_millis(1500);

#[derive(Default)]
struct Hands {
    f: [Option<Finger>; MAX],
    last: Option<Instant>,
    warned: bool,
}

pub struct Touch {
    h: Mutex<Hands>,
    cv: Condvar,
}

pub fn touch() -> &'static Touch {
    static T: OnceLock<Touch> = OnceLock::new();
    T.get_or_init(|| {
        let _ = crate::util::forever("touch", 128, || touch().keep_alive());
        Touch { h: Mutex::default(), cv: Condvar::new() }
    })
}

impl Hands {
    fn any(&self) -> bool {
        self.f.iter().any(Option::is_some)
    }
    fn send(&mut self, phase: impl Fn(usize) -> Phase, inject: &dyn Fn(&[Contact]) -> Result<(), u32>) {
        let mut v = Vec::with_capacity(MAX);
        for (i, f) in self.f.iter().enumerate() {
            if let Some(f) = f {
                let p = phase(i);
                let (x, y) = match p {
                    Phase::Up | Phase::Cancel => f.sent.unwrap_or((f.x, f.y)),
                    _ => (f.x, f.y),
                };
                v.push(Contact { id: i as u32, x, y, phase: p });
            }
        }
        if v.is_empty() {
            return;
        }
        match inject(&v) {
            Ok(()) => {
                self.last = Some(Instant::now());
                for c in &v {
                    let i = c.id as usize;
                    if matches!(c.phase, Phase::Up | Phase::Cancel) {
                        self.f[i] = None;
                    } else if let Some(f) = &mut self.f[i] {
                        f.sent = Some((c.x, c.y));
                        f.moved |= c.phase == Phase::Move;
                    }
                }
            }
            Err(e) => {
                if !std::mem::replace(&mut self.warned, true) {
                    crate::app::app().event("touch-failed", &[&e.to_string()]);
                }
                // Let go of everything Windows may still be holding, at the last place it knows.
                let c: Vec<Contact> = self.f.iter().enumerate().filter_map(|(i, f)| f.as_ref()?.sent.map(|(x, y)| Contact { id: i as u32, x, y, phase: Phase::Cancel })).collect();
                if !c.is_empty() {
                    let _ = inject(&c);
                }
                self.f = Default::default();
            }
        }
    }
    fn apply(&mut self, owner: u64, ev: &[(char, u8, i32, i32)], inject: &dyn Fn(&[Contact]) -> Result<(), u32>) {
        let now = Instant::now();
        let mut ph = [Phase::Move; MAX];
        let mut any = false;
        for &(k, slot, x, y) in ev {
            let at = self.f.iter().position(|f| f.as_ref().is_some_and(|f| f.owner == owner && f.slot == slot));
            match (k, at) {
                ('d', None) => {
                    if let Some(i) = self.f.iter().position(Option::is_none) {
                        self.f[i] = Some(Finger { owner, slot, x, y, sent: None, moved: false, heard: now });
                        ph[i] = Phase::Down;
                        any = true;
                    }
                }
                ('d' | 'm', Some(i)) => {
                    if let Some(f) = &mut self.f[i] {
                        (f.x, f.y, f.heard) = (x, y, now);
                        any = true;
                    }
                }
                ('u' | 'c', Some(i)) => {
                    ph[i] = if k == 'u' { Phase::Up } else { Phase::Cancel };
                    any = true;
                }
                _ => {}
            }
        }
        if !any {
            return;
        }
        // A finger that lifts without having moved first: show it standing still once.
        if (0..MAX).any(|i| matches!(ph[i], Phase::Up | Phase::Cancel) && self.f[i].as_ref().is_some_and(|f| !f.moved)) {
            let fresh: Vec<bool> = self.f.iter().map(|f| f.as_ref().is_some_and(|f| f.sent.is_none())).collect();
            if fresh.iter().any(|x| *x) {
                self.send(|i| if fresh[i] { Phase::Down } else { Phase::Move }, inject);
                self.send(|_| Phase::Move, inject);
                for p in ph.iter_mut().filter(|p| **p == Phase::Down) {
                    *p = Phase::Move;
                }
            } else {
                self.send(|_| Phase::Move, inject);
            }
        }
        self.send(|i| ph[i], inject);
    }
}

impl Touch {
    pub fn apply(&self, owner: u64, ev: &[(char, u8, i32, i32)]) {
        let mut h = self.h.get();
        h.apply(owner, ev, &crate::plat::touch);
        if h.any() {
            self.cv.notify_one();
        }
    }
    /// Lift every finger of a phone that is gone.
    pub fn release(&self, owner: u64) {
        let mut h = self.h.get();
        let ev: Vec<_> = h.f.iter().flatten().filter(|f| f.owner == owner).map(|f| ('c', f.slot, 0, 0)).collect();
        if !ev.is_empty() {
            h.apply(owner, &ev, &crate::plat::touch);
        }
    }
    fn keep_alive(&self) {
        let mut h = self.h.get();
        loop {
            if !h.any() {
                h = self.cv.wait(h).unwrap_or_else(|e| e.into_inner());
                continue;
            }
            h = self.cv.wait_timeout(h, Duration::from_millis(25)).unwrap_or_else(|e| e.into_inner()).0;
            let now = Instant::now();
            let gone: Vec<bool> = h.f.iter().map(|f| f.as_ref().is_some_and(|f| now.duration_since(f.heard) > SILENT)).collect();
            if gone.iter().any(|x| *x) || h.last.is_none_or(|l| now.duration_since(l) > REPEAT) {
                h.send(|i| if gone[i] { Phase::Cancel } else { Phase::Move }, &crate::plat::touch);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;
    use Phase::*;
    fn run(steps: &[&[(char, u8, i32, i32)]]) -> Vec<Vec<(u32, i32, Phase)>> {
        let log = RefCell::new(Vec::new());
        let mut h = Hands::default();
        for s in steps {
            h.apply(1, s, &|c| {
                log.borrow_mut().push(c.iter().map(|c| (c.id, c.x, c.phase)).collect());
                Ok(())
            });
        }
        assert!(!h.any());
        log.into_inner()
    }
    #[test]
    fn tap_gets_one_move_before_it_lifts() {
        assert_eq!(run(&[&[('d', 0, 5, 5)], &[('u', 0, 9, 9)]]), [vec![(0, 5, Down)], vec![(0, 5, Move)], vec![(0, 5, Up)]]);
    }
    #[test]
    fn down_and_up_in_one_message() {
        assert_eq!(run(&[&[('d', 0, 5, 5), ('u', 0, 5, 5)]]), [vec![(0, 5, Down)], vec![(0, 5, Move)], vec![(0, 5, Up)]]);
    }
    #[test]
    fn second_finger_always_listed() {
        let l = run(&[&[('d', 0, 1, 1)], &[('m', 0, 2, 2)], &[('d', 1, 50, 50)], &[('u', 0, 0, 0)], &[('m', 1, 60, 60)], &[('u', 1, 0, 0)]]);
        assert_eq!(l[2], [(0, 2, Move), (1, 50, Down)]);
        assert_eq!(l[3], [(0, 2, Up), (1, 50, Move)]);
        assert_eq!(l.last().unwrap(), &[(1, 60, Up)]);
    }
    #[test]
    fn failure_lets_go_of_everything() {
        let log = RefCell::new(Vec::new());
        let mut h = Hands { warned: true, ..Default::default() };
        let inj = |c: &[Contact]| {
            log.borrow_mut().push(c.to_vec());
            if log.borrow().len() == 2 { Err(87) } else { Ok(()) }
        };
        h.apply(1, &[('d', 0, 5, 5)], &inj);
        h.apply(1, &[('m', 0, 8, 8)], &inj);
        assert!(!h.any());
        assert_eq!(log.borrow()[2], [Contact { id: 0, x: 5, y: 5, phase: Cancel }]);
    }
}
