//! BS.Player: numbered messages to its window, as described in the bsp.h that comes with it.
use super::*;
use crate::media::{Pick, Tracks};
use crate::title;
use crate::plat::talk::{ask, hand, number};
use windows::Win32::Foundation::HWND;
use windows::Win32::System::Memory::*;
use windows::Win32::UI::WindowsAndMessaging::WM_USER;

pub static CARDS: &[Card] = &[Card { name: "BS.Player", exes: &["bsplayer"], meet: Some(|| Box::new(BsPlayer::new())), window: |w| w.class == "BSPlayer", ..CARD }];

const TELL: u32 = WM_USER + 2;
const FULL: usize = 10;
const SUBS: usize = 11;
const PLAY: usize = 20;
const PAUSE: usize = 21;
const PREV: usize = 25;
const NEXT: usize = 28;
const NEXT_LANG: usize = 71;
const NEXT_SUBS: usize = 72;
const LENGTH: usize = 0x10100;
const PLACE: usize = 0x10101;
const SEEK: usize = 0x10103;
const FILE: usize = 0x1010B;

/// The name of the file is not in an answer: BS.Player writes it to an address in our memory. It is a 32-bit program, so that has to be a low one.
struct Low(*mut u8);
const SIZE: usize = 4096;
impl Low {
    fn new() -> Option<Low> {
        map(); for at in [0x8000_0000usize, 0x9000_0000, 0xC000_0000, 0xF000_0000, 0x1_0000_0000, 0x2_0000_0000] { let p = unsafe { VirtualAlloc(Some(at as *const _), SIZE, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE) }; note(format!("try {at:x} gives {p:?} {:?}\n", unsafe { windows::Win32::Foundation::GetLastError() })); }
        (1..0x7f).map(|i| i << 24).find_map(|at: usize| {
            let p = unsafe { VirtualAlloc(Some(at as *const _), SIZE, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE) };
            (!p.is_null()).then_some(Low(p as *mut u8))
        })
    }
}
impl Drop for Low {
    fn drop(&mut self) {
        let _ = unsafe { VirtualFree(self.0 as *mut _, 0, MEM_RELEASE) };
    }
}

fn note(t: String) { let _ = std::fs::OpenOptions::new().create(true).append(true).open("C:\\bs.txt").map(|mut f| std::io::Write::write_all(&mut f, t.as_bytes())); }
fn map() { let mut a = 0usize; for _ in 0..60 { let mut i = MEMORY_BASIC_INFORMATION::default(); if unsafe { VirtualQuery(Some(a as *const _), &mut i, size_of::<MEMORY_BASIC_INFORMATION>()) } == 0 { break; } note(format!("at {a:x} base {:?} size {:x} state {:?} protect {:?} type {:?}\n", i.AllocationBase, i.RegionSize, i.State, i.Protect, i.Type)); a = i.BaseAddress as usize + i.RegionSize; if a > 5 << 32 { break; } } }
struct BsPlayer {
    low: Option<Low>,
    motion: Motion,
}
impl BsPlayer {
    fn new() -> Self {
        BsPlayer { low: Low::new(), motion: Motion::new() }
    }
    fn file(&self, h: HWND) -> Option<String> {
        let at = self.low.as_ref()?.0;
        let b = unsafe {
            std::ptr::write_bytes(at, 0, SIZE);
            hand(h, FILE, &(at as usize as u32).to_le_bytes());
            // It takes its time over this, and may have said that it is done before or after.
            for _ in 0..12 {
                if at.read_volatile() != 0 {
                    break;
                }
                std::thread::sleep(Duration::from_millis(25));
            }
            std::slice::from_raw_parts(at, SIZE)
        };
        let n = b.iter().position(|c| *c == 0).filter(|n| *n > 0)?;
        // It writes in the letters of the system, where not every name fits.
        let mut w = vec![0u16; n];
        let k = unsafe { windows::Win32::Globalization::MultiByteToWideChar(0, Default::default(), &b[..n], Some(&mut w)) };
        let s = String::from_utf16_lossy(&w[..k.max(0) as usize]);
        (k > 0 && !s.contains(['?', '\u{fffd}'])).then_some(s)
    }
}
impl Talk for BsPlayer {
    fn look(&mut self, w: &Win) -> Look {
        let h = w.hwnd();
        let Some(dur) = number(h, TELL, LENGTH, 0) else { return Look::Quiet };
        let pos = number(h, TELL, PLACE, 0).unwrap_or(0);
        if dur <= 0 && pos <= 0 {
            return Look::Nothing;
        }
        // Its window is called the same whatever is on, only some skins put the name there.
        let from_title = || Some(before_name(&w.title)).filter(|t| !t.to_lowercase().replace('.', "").starts_with("bsplayer")).map(String::from);
        Look::On(Show {
            title: self.file(h).or_else(from_title).map(|t| title::shown(&t)).unwrap_or_default(), playing: self.motion.plays(pos, 100), pos: pos.max(0), dur, rate: 1.0, can_seek: dur > 0, can_next: true, can_prev: true,
            subs: Tracks::Step { off: true }, langs: Tracks::Step { off: false }, full: true, ..Default::default()
        })
    }
    fn act(&mut self, w: &Win, c: &Cmd) -> bool {
        let id = match c {
            Cmd::Toggle => {
                let on = !self.motion.on();
                self.motion.told(on);
                if on { PLAY } else { PAUSE }
            }
            Cmd::Seek(to) => return ask(w.hwnd(), TELL, SEEK, *to as isize).is_some(),
            Cmd::Skip(d) => {
                let Some(pos) = number(w.hwnd(), TELL, PLACE, 0) else { return false };
                return ask(w.hwnd(), TELL, SEEK, (pos + d).max(0) as isize).is_some();
            }
            Cmd::Next => NEXT,
            Cmd::Prev => PREV,
            Cmd::Subs(Pick::Next) => NEXT_SUBS,
            Cmd::Subs(_) => SUBS,
            Cmd::Lang(_) => NEXT_LANG,
            Cmd::Full => FULL,
            _ => return false,
        };
        ask(w.hwnd(), TELL, id, 0).is_some()
    }
}
