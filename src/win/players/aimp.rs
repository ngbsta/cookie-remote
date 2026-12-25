//! AIMP: a window made for remote controls, and a piece of shared memory that says which song it is.
use super::*;
use crate::plat::talk::{ask, number};
use windows::core::w;
use windows::Win32::Foundation::CloseHandle;
use windows::Win32::System::Memory::{MapViewOfFile, OpenFileMappingW, UnmapViewOfFile, FILE_MAP_READ};
use windows::Win32::UI::WindowsAndMessaging::WM_USER;

pub static CARDS: &[Card] = &[Card { name: "AIMP", exes: &["aimp"], listed: &["aimp"], meet: Some(|| Box::new(Aimp)), window: |w| w.class == "AIMP2_RemoteInfo", ..CARD }];

const COMMAND: u32 = WM_USER + 0x75;
const PROPERTY: u32 = WM_USER + 0x77;
/// Properties; one more sets instead of asking.
const PLACE: usize = 0x20;
const LENGTH: usize = 0x30;
const STATE: usize = 0x40;
const REPEAT: usize = 0x70;
const SHUFFLE: usize = 0x80;
const TOGGLE: usize = 14;
const NEXT: usize = 17;
const PREV: usize = 18;

struct Aimp;
/// Title, artist and album. In front stand sizes and lengths, behind them the texts, one straight after the other.
fn song() -> Option<(String, String, String)> {
    unsafe {
        let m = OpenFileMappingW(FILE_MAP_READ.0, false, w!("AIMP2_RemoteInfo")).ok()?;
        let v = MapViewOfFile(m, FILE_MAP_READ, 0, 0, SIZE);
        let b = (!v.Value.is_null()).then(|| std::slice::from_raw_parts(v.Value as *const u8, SIZE).to_vec());
        let _ = UnmapViewOfFile(v);
        let _ = CloseHandle(m);
        read(&b?)
    }
}
const SIZE: usize = 2048;
/// Where the six lengths stand has changed between versions. The right place is the one that leads to the path of a file.
fn read(b: &[u8]) -> Option<(String, String, String)> {
    [(60, 88usize), (60, 84), (40, 88)].into_iter().find_map(|(lens, mut at)| {
        let mut t = Vec::new();
        for i in 0..6 {
            let n = u32::from_le_bytes(b.get(lens + i * 4..lens + i * 4 + 4)?.try_into().ok()?) as usize;
            let s: Vec<u16> = b.get(at..at.checked_add(n.checked_mul(2)?)?)?.chunks_exact(2).map(|c| u16::from_le_bytes([c[0], c[1]])).collect();
            at += n * 2;
            t.push(String::from_utf16_lossy(&s));
        }
        // Album, artist, date, file, genre, title.
        let path = t[3].get(1..3) == Some(":\\") || t[3].starts_with("\\\\") || t[3].contains("://");
        path.then(|| (t[5].clone(), t[1].clone(), t[0].clone()))
    })
}
impl Talk for Aimp {
    fn look(&mut self, w: &Win) -> Look {
        let h = w.hwnd();
        let get = |p| number(h, PROPERTY, p, 0);
        let Some(state) = get(STATE) else { return Look::Quiet };
        if state <= 0 {
            return Look::Nothing;
        }
        let (title, artist, album) = song().unwrap_or_else(|| (before_name(&w.title).into(), String::new(), String::new()));
        let dur = get(LENGTH).unwrap_or(0).max(0);
        Look::On(Show {
            title, artist, album, playing: state == 2, pos: get(PLACE).unwrap_or(0).max(0), dur, rate: 1.0, can_seek: dur > 0, can_next: true, can_prev: true,
            shuffle: get(SHUFFLE).map(|s| s != 0), ..Default::default()
        })
    }
    fn act(&mut self, w: &Win, c: &Cmd) -> bool {
        let h = w.hwnd();
        let tell = |id| ask(h, COMMAND, id, 0).is_some();
        let set = |p: usize, v: i64| ask(h, PROPERTY, p + 1, v.max(0) as isize).is_some();
        match c {
            Cmd::Toggle => tell(TOGGLE),
            Cmd::Next => tell(NEXT),
            Cmd::Prev => tell(PREV),
            Cmd::Seek(to) => set(PLACE, *to),
            Cmd::Skip(d) => number(h, PROPERTY, PLACE, 0).is_some_and(|p| set(PLACE, p + d)),
            Cmd::Shuffle(on) => set(SHUFFLE, *on as i64),
            Cmd::Repeat(n) => set(REPEAT, (*n > 0) as i64),
            _ => false,
        }
    }
}
