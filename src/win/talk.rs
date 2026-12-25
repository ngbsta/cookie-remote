//! Speaking with other programs through their windows. None of it waits longer than a moment: a program that hangs must not take ours along.
use crate::util::Lock;
use std::collections::HashMap;
use std::sync::{mpsc, Mutex};
use std::time::Duration;
use windows::core::w;
use windows::Win32::Foundation::*;
use windows::Win32::System::DataExchange::COPYDATASTRUCT;
use windows::Win32::System::LibraryLoader::GetModuleHandleW;
use windows::Win32::UI::WindowsAndMessaging::*;

/// Sends a message and waits for its answer. None if nobody gave one within a quarter of a second.
pub fn ask(h: HWND, msg: u32, w: usize, l: isize) -> Option<isize> {
    let mut r = 0usize;
    let ok = unsafe { SendMessageTimeoutW(h, msg, WPARAM(w), LPARAM(l), SMTO_ABORTIFHUNG | SMTO_ERRORONEXIT, 250, Some(&mut r)) };
    (ok.0 != 0).then_some(r as isize)
}
/// The same for an answer that is a number. A 32-bit program gives a negative one in half the length.
pub fn number(h: HWND, msg: u32, w: usize, l: isize) -> Option<i64> {
    ask(h, msg, w, l).map(|r| r as i32 as i64)
}
/// Leaves a message there and goes on.
pub fn post(h: HWND, msg: u32, w: usize, l: isize) -> bool {
    unsafe { PostMessageW(Some(h), msg, WPARAM(w), LPARAM(l)) }.is_ok()
}
/// Presses one of its menu items or buttons by number.
pub fn press(h: HWND, id: usize) -> bool {
    post(h, WM_COMMAND, id, 0)
}
/// Hands over some bytes.
pub fn hand(h: HWND, what: usize, data: &[u8]) -> Option<isize> {
    let c = COPYDATASTRUCT { dwData: what, cbData: data.len() as u32, lpData: data.as_ptr() as *mut _ };
    ask(h, WM_COPYDATA, ear().map_or(0, |e| e.0 as usize), &c as *const _ as isize)
}
/// Text the way Windows programs hand it over: two bytes for each letter, and a zero at the end.
pub fn wide_bytes(s: &str) -> Vec<u8> {
    super::wide(s).into_iter().flat_map(u16::to_le_bytes).collect()
}

// ---- answers that come later ----
// A window of ours that nobody sees, on a thread that does nothing else: some players tell every news by a message and stand still until it is taken.

type Said = HashMap<(isize, usize), Vec<u8>>;
static SAID: Mutex<Option<Said>> = Mutex::new(None);
static EAR: Mutex<Option<isize>> = Mutex::new(None);
const ENOUGH: u32 = WM_APP + 1;

unsafe extern "system" fn hear(h: HWND, m: u32, w: WPARAM, l: LPARAM) -> LRESULT {
    unsafe {
        match m {
            WM_COPYDATA => {
                if let Some(c) = (l.0 as *const COPYDATASTRUCT).as_ref().filter(|c| c.cbData < 1 << 16) {
                    let b = if c.lpData.is_null() { &[] } else { std::slice::from_raw_parts(c.lpData as *const u8, c.cbData as usize) };
                    if let Some(s) = SAID.get().as_mut().filter(|s| s.len() < 400) {
                        s.insert((w.0 as isize, c.dwData), b.to_vec());
                    }
                }
                LRESULT(1)
            }
            ENOUGH => {
                let _ = DestroyWindow(h);
                LRESULT(0)
            }
            // Somebody closes all windows of the app. This one goes when nobody needs it.
            WM_CLOSE => LRESULT(0),
            WM_DESTROY => {
                PostQuitMessage(0);
                LRESULT(0)
            }
            _ => DefWindowProcW(h, m, w, l),
        }
    }
}

/// The window that answers come to. It is there from the first question on. An ordinary one that is never shown: BS.Player does not answer to one that is for messages only.
pub fn ear() -> Option<HWND> {
    let mut e = EAR.get();
    if e.is_none() {
        let (tx, rx) = mpsc::channel();
        *SAID.get() = Some(HashMap::new());
        let _ = std::thread::Builder::new().name("ear".into()).stack_size(256 << 10).spawn(move || unsafe {
            let me = GetModuleHandleW(None).map(|m| HINSTANCE(m.0)).unwrap_or_default();
            let c = WNDCLASSW { lpfnWndProc: Some(hear), hInstance: me, lpszClassName: w!("CookimoteEar"), ..Default::default() };
            RegisterClassW(&c);
            let h = CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE, w!("CookimoteEar"), w!(""), WS_POPUP, 0, 0, 0, 0, None, None, Some(me), None).unwrap_or_default();
            let _ = tx.send(h.0 as isize);
            let mut m = MSG::default();
            while !h.is_invalid() && GetMessageW(&mut m, None, 0, 0).0 > 0 {
                DispatchMessageW(&m);
            }
        });
        *e = rx.recv_timeout(Duration::from_secs(2)).ok().filter(|h| *h != 0);
    }
    e.map(|h| HWND(h as *mut _))
}
/// No phone is there any more, so nobody has to listen.
pub fn deaf() {
    if let Some(h) = EAR.get().take() {
        post(HWND(h as *mut _), ENOUGH, 0, 0);
    }
    *SAID.get() = None;
}
/// What this window said last about something.
pub fn said(from: HWND, what: usize) -> Option<Vec<u8>> {
    SAID.get().as_ref()?.get(&(from.0 as isize, what)).cloned()
}
pub fn said_text(from: HWND, what: usize) -> Option<String> {
    let b = said(from, what)?;
    let w: Vec<u16> = b.chunks_exact(2).map(|c| u16::from_le_bytes([c[0], c[1]])).take_while(|c| *c != 0).collect();
    Some(String::from_utf16_lossy(&w))
}
pub fn forget(from: HWND, what: usize) {
    if let Some(s) = SAID.get().as_mut() {
        s.remove(&(from.0 as isize, what));
    }
}
