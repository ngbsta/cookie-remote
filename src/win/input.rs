//! Mouse, keyboard and touch, handed to Windows as if a real device had made them.
use crate::keys;
use crate::touch::{Contact, Phase};
use crate::util::Lock;
use std::mem::size_of;
use std::sync::{Mutex, OnceLock};
use windows::core::{s, w};
use windows::Win32::Foundation::{POINT, RECT};
use windows::Win32::System::LibraryLoader::{GetModuleHandleW, GetProcAddress};
use windows::Win32::UI::Input::KeyboardAndMouse::*;
use windows::Win32::UI::Input::Pointer::*;
use windows::Win32::UI::WindowsAndMessaging::*;

fn send(v: &[INPUT]) {
    if !v.is_empty() {
        unsafe { SendInput(v, size_of::<INPUT>() as i32) };
    }
}

fn mouse(dx: i32, dy: i32, data: i32, flags: MOUSE_EVENT_FLAGS) -> INPUT {
    INPUT { r#type: INPUT_MOUSE, Anonymous: INPUT_0 { mi: MOUSEINPUT { dx, dy, mouseData: data as u32, dwFlags: flags, time: 0, dwExtraInfo: 0 } } }
}

/// An empty event. Windows lets the program that sent the last input bring a window to the front.
pub fn nothing() {
    send(&[mouse(0, 0, 0, MOUSE_EVENT_FLAGS(0))]);
}

fn key(vk: u16, scan: u16, flags: KEYBD_EVENT_FLAGS) -> INPUT {
    INPUT { r#type: INPUT_KEYBOARD, Anonymous: INPUT_0 { ki: KEYBDINPUT { wVk: VIRTUAL_KEY(vk), wScan: scan, dwFlags: flags, time: 0, dwExtraInfo: 0 } } }
}

/// Absolute places are given to Windows in 65536ths of the whole desktop; rounding up lands on exactly the pixel meant.
pub fn move_to(x: i32, y: i32) {
    unsafe {
        let (l, t) = (GetSystemMetrics(SM_XVIRTUALSCREEN), GetSystemMetrics(SM_YVIRTUALSCREEN));
        let (w, h) = (GetSystemMetrics(SM_CXVIRTUALSCREEN).max(1) as i64, GetSystemMetrics(SM_CYVIRTUALSCREEN).max(1) as i64);
        let f = |v: i32, o: i32, n: i64| (((v - o) as i64).clamp(0, n - 1) * 65536 + n - 1).div_euclid(n) as i32;
        send(&[mouse(f(x, l, w), f(y, t, h), 0, MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK)]);
    }
}

pub fn move_by(dx: f64, dy: f64) {
    // Slow movements arrive as fractions of a pixel; they add up here instead of being lost.
    static REST: Mutex<(f64, f64)> = Mutex::new((0.0, 0.0));
    let mut r = REST.get();
    let (x, y) = (r.0 + dx, r.1 + dy);
    let (ix, iy) = (x.trunc(), y.trunc());
    *r = (x - ix, y - iy);
    drop(r);
    if ix != 0.0 || iy != 0.0 {
        let mut p = POINT::default();
        if unsafe { GetCursorPos(&mut p) }.is_ok() {
            move_to(p.x + ix as i32, p.y + iy as i32);
        }
    }
}

pub fn wheel(y: i32, x: i32) {
    let mut v = Vec::with_capacity(2);
    if y != 0 {
        v.push(mouse(0, 0, y, MOUSEEVENTF_WHEEL));
    }
    if x != 0 {
        v.push(mouse(0, 0, x, MOUSEEVENTF_HWHEEL));
    }
    send(&v);
}

pub fn button(b: char, down: bool) {
    // A left-handed mouse setting swaps the buttons once more; undo that, so "left click" stays the main button.
    let swap = unsafe { GetSystemMetrics(SM_SWAPBUTTON) } != 0;
    let f = match (b, swap) {
        ('l', false) | ('r', true) => (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
        ('r', false) | ('l', true) => (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
        _ => (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP),
    };
    send(&[mouse(0, 0, 0, if down { f.0 } else { f.1 })]);
}

pub fn keys(k: &[(u16, bool)]) {
    let v: Vec<INPUT> = k
        .iter()
        .map(|&(vk, down)| {
            let scan = unsafe { MapVirtualKeyW(vk as u32, MAPVK_VK_TO_VSC) } as u16;
            let mut f = KEYBD_EVENT_FLAGS(0);
            if keys::extended(vk) {
                f |= KEYEVENTF_EXTENDEDKEY;
            }
            if !down {
                f |= KEYEVENTF_KEYUP;
            }
            key(vk, scan, f)
        })
        .collect();
    send(&v);
}

pub fn text(s: &str) {
    let mut v = Vec::with_capacity(s.len() * 2);
    for c in s.chars() {
        let (vk, scan) = match c {
            '\n' => (0x0d, 0x1c),
            '\t' => (0x09, 0x0f),
            '\r' => continue,
            _ => (0, 0),
        };
        if vk != 0 {
            v.push(key(vk, scan, KEYBD_EVENT_FLAGS(0)));
            v.push(key(vk, scan, KEYEVENTF_KEYUP));
            continue;
        }
        let mut b = [0u16; 2];
        for u in c.encode_utf16(&mut b) {
            v.push(key(0, *u, KEYEVENTF_UNICODE));
            v.push(key(0, *u, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP));
        }
    }
    // Long pastes go in pieces, so slower programs keep up and other input can come between.
    for c in v.chunks(400) {
        send(c);
        if v.len() > 400 {
            std::thread::sleep(std::time::Duration::from_millis(4));
        }
    }
}

pub fn touch_ready() -> bool {
    static OK: OnceLock<bool> = OnceLock::new();
    *OK.get_or_init(|| unsafe {
        // Wine, used for testing, ends a program that asks for touch.
        let wine = GetModuleHandleW(w!("ntdll.dll")).ok().and_then(|h| GetProcAddress(h, s!("wine_get_version"))).is_some();
        !wine && (InitializeTouchInjection(10, TOUCH_FEEDBACK_DEFAULT).is_ok() || InitializeTouchInjection(10, TOUCH_FEEDBACK_NONE).is_ok())
    })
}

pub fn touch(c: &[Contact]) -> Result<(), u32> {
    if !touch_ready() {
        return Err(1);
    }
    let v: Vec<POINTER_TOUCH_INFO> = c
        .iter()
        .map(|c| {
            let f = match c.phase {
                Phase::Down => POINTER_FLAG_INRANGE | POINTER_FLAG_INCONTACT | POINTER_FLAG_DOWN,
                Phase::Move => POINTER_FLAG_INRANGE | POINTER_FLAG_INCONTACT | POINTER_FLAG_UPDATE,
                Phase::Up => POINTER_FLAG_UP,
                Phase::Cancel => POINTER_FLAG_UP | POINTER_FLAG_CANCELED,
            };
            POINTER_TOUCH_INFO {
                pointerInfo: POINTER_INFO { pointerType: PT_TOUCH, pointerId: c.id, pointerFlags: f, ptPixelLocation: POINT { x: c.x, y: c.y }, ..Default::default() },
                touchFlags: TOUCH_FLAG_NONE,
                touchMask: TOUCH_MASK_CONTACTAREA | TOUCH_MASK_ORIENTATION | TOUCH_MASK_PRESSURE,
                rcContact: RECT { left: c.x - 2, top: c.y - 2, right: c.x + 2, bottom: c.y + 2 },
                orientation: 90,
                pressure: 32000,
                ..Default::default()
            }
        })
        .collect();
    unsafe { InjectTouchInput(&v) }.map_err(|e| (e.code().0 as u32) & 0xffff)
}
