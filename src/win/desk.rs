//! The windows on the desktop: which ones there are, whose they are, and what can be done with them.
use super::{input, sys, talk};
use crate::geom::{Aim, Window};
use crate::util::Lock;
use std::collections::HashMap;
use std::sync::{Mutex, OnceLock};
use std::thread::sleep;
use std::time::Duration;
use windows::core::{Interface, BOOL, HSTRING, PWSTR};
use windows::Win32::Foundation::*;
use windows::Win32::Graphics::Dwm::{DwmGetWindowAttribute, DWMWA_CLOAKED};
use windows::Win32::Graphics::Gdi::{GetMonitorInfoW, MonitorFromWindow, MONITORINFO, MONITOR_DEFAULTTONEAREST};
use windows::Win32::Security::*;
use windows::Win32::Storage::EnhancedStorage::PKEY_AppUserModel_ID;
use windows::Win32::Storage::FileSystem::{GetFileVersionInfoSizeW, GetFileVersionInfoW, VerQueryValueW};
use windows::Win32::System::Threading::*;
use windows::Win32::UI::Input::KeyboardAndMouse::IsWindowEnabled;
use windows::Win32::UI::Shell::PropertiesSystem::{IPropertyStore, SHGetPropertyStoreForWindow};
use windows::Win32::UI::WindowsAndMessaging::*;

/// A window with a frame of its own, as Windows lists them.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Win {
    pub id: isize,
    pub pid: u32,
    /// Its program: the whole path, and the name in small letters without ".exe".
    pub path: String,
    pub exe: String,
    pub class: String,
    pub title: String,
    /// Can be seen, or is only minimised.
    pub seen: bool,
    /// How many windows that can be seen lie on top of it.
    pub depth: usize,
}
impl Win {
    pub fn hwnd(&self) -> HWND {
        HWND(self.id as *mut _)
    }
}

/// The path of a program that is running.
pub fn path_of(pid: u32) -> String {
    unsafe {
        let Ok(p) = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid) else { return String::new() };
        let mut b = [0u16; 1024];
        let mut n = b.len() as u32;
        let ok = QueryFullProcessImageNameW(p, PROCESS_NAME_WIN32, PWSTR(b.as_mut_ptr()), &mut n).is_ok();
        let _ = CloseHandle(p);
        if ok { String::from_utf16_lossy(&b[..n as usize]) } else { String::new() }
    }
}
/// "C:\Program Files\VideoLAN\VLC\vlc.exe" is "vlc".
pub fn stem(path: &str) -> String {
    let f = path.rsplit(['\\', '/']).next().unwrap_or(path).to_lowercase();
    f.strip_suffix(".exe").map(str::to_string).unwrap_or(f)
}

fn title(h: HWND) -> String {
    let mut b = [0u16; 512];
    // Reads what Windows keeps, without asking the program: that one may hang.
    let n = unsafe { InternalGetWindowText(h, &mut b) };
    String::from_utf16_lossy(&b[..n.max(0) as usize]).trim().to_string()
}
fn class(h: HWND) -> String {
    let mut b = [0u16; 256];
    let n = unsafe { GetClassNameW(h, &mut b) };
    String::from_utf16_lossy(&b[..n.max(0) as usize])
}
fn cloaked(h: HWND) -> bool {
    let mut v = 0u32;
    unsafe { DwmGetWindowAttribute(h, DWMWA_CLOAKED, &mut v as *mut _ as *mut _, 4) }.is_ok() && v != 0
}
/// The identity a program from the Store gives its frame, which belongs to a program of Windows.
fn identity(h: HWND) -> Option<String> {
    unsafe {
        let s: IPropertyStore = SHGetPropertyStoreForWindow(h).ok()?;
        let v = s.GetValue(&PKEY_AppUserModel_ID).ok()?;
        Some(v.to_string()).filter(|s| !s.is_empty())
    }
}
fn owner(h: HWND) -> Option<HWND> {
    unsafe { GetWindow(h, GW_OWNER) }.ok().filter(|o| !o.is_invalid())
}

fn handles() -> Vec<HWND> {
    unsafe extern "system" fn each(h: HWND, p: LPARAM) -> BOOL {
        unsafe { &mut *(p.0 as *mut Vec<HWND>) }.push(h);
        BOOL(1)
    }
    let mut v: Vec<HWND> = Vec::new();
    let _ = unsafe { EnumWindows(Some(each), LPARAM(&mut v as *mut _ as isize)) };
    v
}

/// Every window with a title or a name that programs know it by, the one on top first.
#[derive(Default)]
pub struct Windows {
    paths: HashMap<u32, String>,
    frames: HashMap<isize, String>,
}
impl Windows {
    pub fn all(&mut self) -> Vec<Win> {
        let mut depth = 0;
        let mut v = Vec::new();
        let mut frames = HashMap::new();
        for h in handles() {
            let mut pid = 0;
            unsafe { GetWindowThreadProcessId(h, Some(&mut pid)) };
            let path = self.paths.entry(pid).or_insert_with(|| path_of(pid)).clone();
            let seen = unsafe { IsWindowVisible(h) }.as_bool() && !cloaked(h);
            let class = class(h);
            let mut exe = stem(&path);
            if seen && class == "ApplicationFrameWindow" {
                let a = self.frames.remove(&(h.0 as isize)).unwrap_or_else(|| identity(h).unwrap_or_default().to_lowercase());
                exe = a.clone();
                frames.insert(h.0 as isize, a);
            }
            v.push(Win { id: h.0 as isize, pid, exe, path, class, title: title(h), seen, depth });
            depth += seen as usize;
        }
        self.paths.retain(|p, _| v.iter().any(|w| w.pid == *p));
        self.frames = frames;
        v
    }
}

// ---- to the front ----

fn is_front(h: HWND) -> bool {
    unsafe {
        let f = GetForegroundWindow();
        // Or something that belongs to it, a question for example.
        f == h || GetAncestor(f, GA_ROOTOWNER) == h
    }
}
pub fn to_front(h: HWND) -> bool {
    unsafe {
        if IsIconic(h).as_bool() {
            let _ = ShowWindowAsync(h, SW_RESTORE);
            sleep(Duration::from_millis(60));
        }
        for _ in 0..3 {
            if is_front(h) {
                return true;
            }
            // Windows lets the program that sent the last input do this.
            input::nothing();
            let _ = SetForegroundWindow(h);
            for _ in 0..12 {
                if is_front(h) {
                    return true;
                }
                sleep(Duration::from_millis(15));
            }
        }
    }
    false
}
/// Keys for one window and no other: it comes to the front first, and if it does not, they are not pressed.
pub fn keys_for(h: HWND, press: impl FnOnce()) -> bool {
    let ok = to_front(h);
    if ok {
        press();
    }
    ok
}

// ---- the list for the phone ----

/// The same choice that Alt and Tab offer.
fn listed(h: HWND) -> bool {
    unsafe {
        let ex = GetWindowLongPtrW(h, GWL_EXSTYLE) as u32;
        IsWindowVisible(h).as_bool()
            && !cloaked(h)
            && ex & WS_EX_TOOLWINDOW.0 == 0
            && (ex & WS_EX_APPWINDOW.0 != 0 || owner(h).is_none())
            && !title(h).is_empty()
            && !matches!(class(h).as_str(), "Progman" | "WorkerW" | "Shell_TrayWnd" | "Shell_SecondaryTrayWnd" | "Windows.UI.Core.CoreWindow" | "XamlExplorerHostIslandWindow")
    }
}
pub fn windows() -> Vec<Window> {
    let mut v: Vec<Window> = Vec::new();
    for h in handles().into_iter().filter(|h| listed(*h)) {
        let mut pid = 0;
        unsafe { GetWindowThreadProcessId(h, Some(&mut pid)) };
        let title = title(h);
        // The frames of programs from the Store carry their name as title.
        let app = if class(h) == "ApplicationFrameWindow" { title.clone() } else { about(&path_of(pid)) };
        v.push(Window { id: h.0 as usize as u64, app, title, small: unsafe { IsIconic(h) }.as_bool(), admin: higher(pid), front: is_front(h) });
    }
    v
}
/// Gives Windows a moment to do something, so that the next list tells what came of it.
fn soon(done: impl Fn() -> bool) {
    for _ in 0..20 {
        if done() {
            break;
        }
        sleep(Duration::from_millis(20));
    }
}
pub fn window(id: u64, what: &str) -> bool {
    let h = HWND(id as usize as *mut _);
    if !listed(h) {
        return false;
    }
    unsafe {
        match what {
            "front" => to_front(h),
            "min" => {
                let ok = ShowWindowAsync(h, SW_MINIMIZE).as_bool();
                soon(|| IsIconic(h).as_bool());
                ok
            }
            // It is showing a question that has to be answered first.
            "close" if !IsWindowEnabled(h).as_bool() => to_front(h),
            // Like its own X: the program may ask what to do with unsaved work, and may stay.
            "close" => {
                let ok = talk::post(h, WM_SYSCOMMAND, SC_CLOSE as usize, 0);
                soon(|| !ok || !IsWindow(Some(h)).as_bool());
                ok
            }
            "move" => other_monitor(h),
            _ => false,
        }
    }
}
fn screen_of(h: HWND) -> RECT {
    let mut i = MONITORINFO { cbSize: size_of::<MONITORINFO>() as u32, ..Default::default() };
    unsafe {
        let _ = GetMonitorInfoW(MonitorFromWindow(h, MONITOR_DEFAULTTONEAREST), &mut i);
    }
    i.rcMonitor
}
/// Whether a window takes up all of its monitor.
pub fn fills(h: HWND) -> bool {
    let (mut r, s) = (RECT::default(), screen_of(h));
    let _ = unsafe { GetWindowRect(h, &mut r) };
    r.left <= s.left && r.top <= s.top && r.right >= s.right && r.bottom >= s.bottom
}
/// Windows has a shortcut for it that takes care of everything. Only a window that fills the screen without a frame may ignore it.
fn other_monitor(h: HWND) -> bool {
    let all = sys::monitors();
    let from = screen_of(h);
    let Some(i) = all.iter().position(|m| (m.x, m.y) == (from.left, from.top)).filter(|_| all.len() > 1) else { return false };
    if !keys_for(h, || input::keys(&crate::keys::tap("ws", "right"))) {
        return false;
    }
    for _ in 0..20 {
        sleep(Duration::from_millis(20));
        if screen_of(h) != from {
            return true;
        }
    }
    let mut r = RECT::default();
    let to = &all[(i + 1) % all.len()];
    unsafe {
        let _ = GetWindowRect(h, &mut r);
        let (w, k) = if r == from { (to.w, to.h) } else { ((r.right - r.left).min(to.w), (r.bottom - r.top).min(to.h)) };
        let (x, y) = if r == from { (to.x, to.y) } else { (to.x + (to.w - w) / 2, to.y + (to.h - k) / 2) };
        SetWindowPos(h, None, x, y, w, k, SWP_NOZORDER | SWP_NOACTIVATE | SWP_ASYNCWINDOWPOS).is_ok()
    }
}

/// What a program calls itself, from the exe: "Google Chrome" for chrome.exe.
pub fn about(path: &str) -> String {
    static KNOWN: Mutex<Option<HashMap<String, String>>> = Mutex::new(None);
    if let Some(n) = KNOWN.get().get_or_insert_with(HashMap::new).get(path) {
        return n.clone();
    }
    let name = described(path).unwrap_or_else(|| {
        let f = path.rsplit(['\\', '/']).next().unwrap_or(path);
        f.strip_suffix(".exe").or(f.strip_suffix(".EXE")).unwrap_or(f).to_string()
    });
    KNOWN.get().get_or_insert_with(HashMap::new).insert(path.into(), name.clone());
    name
}
fn described(path: &str) -> Option<String> {
    unsafe {
        let p = HSTRING::from(path);
        let n = GetFileVersionInfoSizeW(&p, None);
        let mut b = vec![0u8; n as usize];
        GetFileVersionInfoW(&p, None, n, b.as_mut_ptr() as *mut _).ok()?;
        let look = |k: &str| {
            let (mut at, mut len) = (std::ptr::null_mut(), 0u32);
            (VerQueryValueW(b.as_ptr() as *const _, &HSTRING::from(k), &mut at, &mut len).as_bool() && len > 0 && !at.is_null()).then_some((at as *const u16, len as usize))
        };
        let (t, _) = look("\\VarFileInfo\\Translation").filter(|t| t.1 >= 4)?;
        let (s, n) = look(&format!("\\StringFileInfo\\{:04x}{:04x}\\FileDescription", *t, *t.add(1)))?;
        let s = String::from_utf16_lossy(std::slice::from_raw_parts(s, n)).trim_end_matches('\0').trim().to_string();
        Some(s).filter(|s| !s.is_empty() && s.chars().count() < 60)
    }
}

// ---- windows of administrators ----

/// How much Windows trusts a program. None if it does not tell us, which it only does about those it trusts more.
fn trust(pid: u32) -> Option<u32> {
    unsafe {
        let p = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid).ok()?;
        let mut t = HANDLE::default();
        let open = OpenProcessToken(p, TOKEN_QUERY, &mut t).is_ok();
        let _ = CloseHandle(p);
        if !open {
            return None;
        }
        let mut b = [0u64; 16];
        let mut n = 0;
        let ok = GetTokenInformation(t, TokenIntegrityLevel, Some(b.as_mut_ptr() as *mut _), size_of_val(&b) as u32, &mut n).is_ok();
        let _ = CloseHandle(t);
        let sid = (*(b.as_ptr() as *const TOKEN_MANDATORY_LABEL)).Label.Sid;
        ok.then(|| *GetSidSubAuthority(sid, *GetSidSubAuthorityCount(sid) as u32 - 1))
    }
}
fn higher(pid: u32) -> bool {
    static OWN: OnceLock<u32> = OnceLock::new();
    let own = *OWN.get_or_init(|| trust(std::process::id()).unwrap_or(0x2000));
    pid != 0 && trust(pid).map_or(own < 0x3000, |t| t > own)
}
/// The window that this would end up in, if Windows keeps it from getting there.
pub fn barred(aim: Aim) -> Option<u64> {
    static LAST: Mutex<(isize, bool)> = Mutex::new((0, false));
    unsafe {
        let at = |x, y| WindowFromPoint(POINT { x, y });
        let h = match aim {
            Aim::Keys => GetForegroundWindow(),
            Aim::At(x, y) => at(x, y),
            Aim::Pointer => {
                let mut p = POINT::default();
                GetCursorPos(&mut p).ok()?;
                at(p.x, p.y)
            }
        };
        let h = GetAncestor(h, GA_ROOT);
        let id = h.0 as isize;
        let mut l = LAST.get();
        if l.0 != id {
            let mut pid = 0;
            GetWindowThreadProcessId(h, Some(&mut pid));
            *l = (id, higher(pid));
        }
        (id != 0 && l.1).then_some(id as usize as u64)
    }
}
