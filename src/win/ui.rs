//! The window, the tray icon and the rule that only one copy runs.
use super::{shell, sys, toast, web::{Page, Web, MISSING}, wide};
use crate::app::{app, NAME};
use crate::before;
use crate::util::Lock;
use std::cell::RefCell;
use std::sync::atomic::{AtomicIsize, AtomicU32, AtomicUsize, Ordering::Relaxed};
use std::sync::Mutex;
use std::time::Duration;
use windows::core::{w, PCSTR, PCWSTR};
use windows::Win32::Foundation::*;
use windows::Win32::Graphics::Dwm::*;
use windows::Win32::Graphics::Gdi::*;
use windows::Win32::System::Com::{CoInitializeEx, COINIT_APARTMENTTHREADED};
use windows::Win32::System::LibraryLoader::*;
use windows::Win32::System::Threading::*;
use windows::Win32::UI::HiDpi::*;
use windows::Win32::UI::Shell::*;
use windows::Win32::UI::WindowsAndMessaging::*;

pub(super) const HOST: PCWSTR = w!("CookimoteHost");
const MAIN: PCWSTR = w!("CookimoteWindow");
/// Size of the page inside the window at 100% scale. Fits a 1080p TV at 150%.
const SIZE: (i32, i32) = (720, 585);
const BUILD: isize = parse(env!("BUILD_ID"));

const M_TRAY: u32 = WM_APP + 1;
const M_BUILD: u32 = WM_APP + 2;
const M_SHOW: u32 = WM_APP + 3;
const M_QUIT: u32 = WM_APP + 4;
const M_STATUS: u32 = WM_APP + 5;
const M_NOTE: u32 = WM_APP + 6;
const M_SKIN: u32 = WM_APP + 7;
const M_ASK: u32 = WM_APP + 8;
const M_PICK: u32 = WM_APP + 9;
const M_CLICK: u32 = WM_APP + 10;
/// The tray icon chosen with the keyboard.
const KEY_SELECT: u32 = NIN_SELECT | 1;
const T_FREE: usize = 1;
const T_AGAIN: usize = 2;
const T_TRAY: usize = 3;

static HOST_WND: AtomicIsize = AtomicIsize::new(0);
static MAIN_WND: AtomicIsize = AtomicIsize::new(0);
static TASKBAR: AtomicU32 = AtomicU32::new(0);
static PHONES: Mutex<String> = Mutex::new(String::new());
/// How often the page in the window had to be started again.
static TRIES: AtomicUsize = AtomicUsize::new(0);

const fn parse(s: &str) -> isize {
    let b = s.as_bytes();
    let (mut i, mut n) = (0, 0isize);
    while i < b.len() {
        n = n * 10 + (b[i] - b'0') as isize;
        i += 1;
    }
    n
}

fn say(k: &str) -> String {
    crate::lang::tray(app().lang(), k, &[])
}

#[derive(Default)]
struct Ui {
    win: Option<HWND>,
    /// It came up by itself, because something has to be answered, and goes away again with the answer.
    asks: bool,
    picks: bool,
    web: Web,
    /// Whether Windows says when somebody clicks on a notification.
    hears: bool,
    /// What a click on the last one leads to that came out of the icon beside the clock.
    note: String,
}
thread_local! { static UI: RefCell<Ui> = RefCell::default(); }

pub(super) fn host() -> HWND {
    HWND(HOST_WND.load(Relaxed) as *mut _)
}
fn post(m: u32, w: usize, l: isize) {
    if HOST_WND.load(Relaxed) != 0 {
        let _ = unsafe { PostMessageW(Some(host()), m, WPARAM(w), LPARAM(l)) };
    }
}
/// Who is connected, for whoever holds the mouse over the icon.
pub fn status_changed(names: String) {
    if std::mem::replace(&mut *PHONES.get(), names.clone()) != names {
        post(M_STATUS, 0, 0);
    }
}
pub fn language_changed() {
    post(M_STATUS, 0, 0);
    shell::refresh_row();
}
pub fn skin_changed() {
    post(M_SKIN, 0, 0);
}
/// Brings the window up because it has a question, or puts it away again if it was only there for that.
pub fn show_window(asks: bool) {
    post(M_ASK, asks as usize, 0);
}
/// Whether somebody who looks at the PC can see the window.
pub fn window_seen() -> bool {
    let h = HWND(MAIN_WND.load(Relaxed) as *mut _);
    unsafe { IsWindowVisible(h).as_bool() && !IsIconic(h).as_bool() }
}
pub fn pick_files() {
    post(M_PICK, 0, 0);
}
/// Says something where it is seen without the window. A click on it brings what it is about.
pub fn notify(id: &str, args: &[&str]) {
    note(id, crate::lang::tray(app().lang(), id, args), id.to_string());
}
/// The same for files that have come. `names` are the ones they have in their folder.
pub fn came(says: String, names: &[String]) {
    note("files", says, toast::files(names));
}
fn note(id: &str, says: String, click: String) {
    post(M_NOTE, 0, Box::into_raw(Box::new((id.to_string(), says, click))) as isize);
}
/// Somebody has clicked on one. False if this copy is not the one that runs.
pub(super) fn click(what: &str) -> bool {
    let runs = HOST_WND.load(Relaxed) != 0;
    if runs {
        post(M_CLICK, 0, Box::into_raw(Box::new(what.to_string())) as isize);
    }
    runs
}
fn clicked(what: &str) {
    match what {
        "timer-soon" => app().power.cancel(),
        w if toast::about_files(w) => {}
        _ => show(),
    }
}

/// What is around the page wears the theme too: the title bar, the line around the window and the letters.
pub(super) fn frame() -> [COLORREF; 3] {
    let c = |rgb: u32| COLORREF((rgb & 0xff) << 16 | rgb & 0xff00 | rgb >> 16);
    crate::themes::or_first(&app().skin()).frame().map(c)
}
fn paint_frame(h: HWND) {
    let [bar, line, text] = frame();
    let set = |k: DWMWINDOWATTRIBUTE, v: u32| {
        let _ = unsafe { DwmSetWindowAttribute(h, k, &v as *const u32 as *const _, 4) };
    };
    set(DWMWA_USE_IMMERSIVE_DARK_MODE, 1);
    set(DWMWA_CAPTION_COLOR, bar.0);
    set(DWMWA_BORDER_COLOR, line.0);
    set(DWMWA_TEXT_COLOR, text.0);
}

/// Every size has a drawing of its own, so they are kept apart here. LR_SHARED would do that too, but may hand back the size that was loaded first.
fn icon(px: i32) -> HICON {
    static KEPT: Mutex<Vec<(i32, isize)>> = Mutex::new(Vec::new());
    let mut k = KEPT.get();
    if let Some(i) = k.iter().find(|i| i.0 == px) {
        return HICON(i.1 as *mut _);
    }
    let h = unsafe { LoadImageW(Some(GetModuleHandleW(None).unwrap_or_default().into()), PCWSTR(1 as *const u16), IMAGE_ICON, px, px, LR_DEFAULTCOLOR) }.map(|h| HICON(h.0)).unwrap_or_default();
    k.push((px, h.0 as isize));
    h
}
/// The icons in the title bar and the taskbar, sharp at the scale of the monitor the window is on.
unsafe fn window_icons(h: HWND) {
    unsafe {
        let dpi = GetDpiForWindow(h).max(96);
        for (kind, size) in [(ICON_SMALL, SM_CXSMICON), (ICON_BIG, SM_CXICON)] {
            SendMessageW(h, WM_SETICON, Some(WPARAM(kind as usize)), Some(LPARAM(icon(GetSystemMetricsForDpi(size, dpi)).0 as isize)));
        }
    }
}

pub fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.iter().any(|a| a == sys::ALLOW) {
        let _ = sys::allow_phones();
        return;
    }
    if shell::helper(&args) || toast::helper(&args) {
        return;
    }
    let quiet = args.iter().any(|a| a == "--tray");
    unsafe {
        let _ = CoInitializeEx(None, COINIT_APARTMENTTHREADED);
        // Two copies started at the same moment take turns here.
        let turns: Vec<HANDLE> = [w!("Local\\CookimoteStart"), before::TURN].into_iter().filter_map(|n| CreateMutexW(None, false, n).ok()).inspect(|m| { WaitForSingleObject(*m, 5000); }).collect();
        if !replace_running(quiet) {
            return;
        }
        let kept = sys::folder(&FOLDERID_RoamingAppData);
        sys::on_crash();
        let started = crate::start(kept.join(NAME), Some(kept.join(before::NAME)));
        create_host();
        for m in turns {
            let _ = ReleaseMutex(m);
        }
        if started.is_err() {
            let t = wide(&say("port"));
            MessageBoxW(None, PCWSTR(t.as_ptr()), w!("Cookimote"), MB_ICONERROR);
            return;
        }
        after_update();
        sys::take_over();
        sys::refresh_autostart();
        shell::refresh_row();
        dark_menus();
        tray(NIM_ADD, None);
        let hears = toast::listen();
        UI.with(|u| u.borrow_mut().hears = hears);
        if !quiet {
            show();
        }
        let mut m = MSG::default();
        while GetMessageW(&mut m, None, 0, 0).as_bool() {
            let _ = TranslateMessage(&m);
            DispatchMessageW(&m);
        }
        for s in app().phones() {
            s.release();
        }
        tray(NIM_DELETE, None);
    }
    std::process::exit(0);
}

/// True if this copy should run. The same build is simply shown; any other build is asked to leave, and made to if it does not.
unsafe fn replace_running(quiet: bool) -> bool {
    unsafe {
        // A newer one answers to both names, so it is asked under its own name first.
        [HOST, before::WINDOW].into_iter().all(|n| FindWindowW(n, None).map_or(true, |old| replace(old, quiet)))
    }
}
unsafe fn replace(old: HWND, quiet: bool) -> bool {
    unsafe {
        let mut pid = 0;
        GetWindowThreadProcessId(old, Some(&mut pid));
        let mut build = 0usize;
        let ok = SendMessageTimeoutW(old, M_BUILD, WPARAM(0), LPARAM(0), SMTO_ABORTIFHUNG, 1500, Some(&mut build)).0 != 0;
        if ok && build as isize == BUILD {
            if !quiet {
                let _ = AllowSetForegroundWindow(pid);
                let _ = PostMessageW(Some(old), M_SHOW, WPARAM(0), LPARAM(0));
            }
            return false;
        }
        let p = OpenProcess(PROCESS_TERMINATE | PROCESS_SYNCHRONIZE, false, pid);
        let _ = PostMessageW(Some(old), M_QUIT, WPARAM(0), LPARAM(0));
        if let Ok(p) = p {
            if WaitForSingleObject(p, 3000) != WAIT_OBJECT_0 {
                let _ = TerminateProcess(p, 0);
                WaitForSingleObject(p, 2000);
            }
            let _ = CloseHandle(p);
        } else {
            std::thread::sleep(Duration::from_millis(1500));
        }
        true
    }
}

/// Windows remembers icons by file name. After an update, tell it to look again, so an old one does not linger.
fn after_update() {
    let new = {
        let mut c = app().cfg.get();
        let v = env!("BUILD_ID").to_string();
        let new = c.version != v;
        c.version = v;
        new
    };
    if new {
        app().save();
        unsafe { SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, None, None) };
    }
}

/// The tray menu follows the dark look of the rest. There is no official switch for this; without it the menu is just light.
unsafe fn dark_menus() {
    unsafe {
        if let Ok(l) = LoadLibraryExW(w!("uxtheme.dll"), None, LOAD_LIBRARY_SEARCH_SYSTEM32) {
            if let (Some(set), Some(flush)) = (GetProcAddress(l, PCSTR(135 as *const u8)), GetProcAddress(l, PCSTR(136 as *const u8))) {
                let set: extern "system" fn(i32) -> i32 = std::mem::transmute(set);
                let flush: extern "system" fn() = std::mem::transmute(flush);
                set(2);
                flush();
            }
        }
    }
}

unsafe fn create_host() {
    unsafe {
        let inst = GetModuleHandleW(None).unwrap_or_default();
        for n in [HOST, before::WINDOW] {
            RegisterClassExW(&WNDCLASSEXW { cbSize: size_of::<WNDCLASSEXW>() as u32, lpfnWndProc: Some(host_proc), hInstance: inst.into(), lpszClassName: n, ..Default::default() });
        }
        RegisterClassExW(&WNDCLASSEXW {
            cbSize: size_of::<WNDCLASSEXW>() as u32,
            lpfnWndProc: Some(main_proc),
            hInstance: inst.into(),
            lpszClassName: MAIN,
            hIcon: icon(GetSystemMetrics(SM_CXICON)),
            hIconSm: icon(GetSystemMetrics(SM_CXSMICON)),
            hCursor: LoadCursorW(None, IDC_ARROW).unwrap_or_default(),
            ..Default::default()
        });
        TASKBAR.store(RegisterWindowMessageW(w!("TaskbarCreated")), Relaxed);
        let hidden = |n: PCWSTR| CreateWindowExW(WS_EX_TOOLWINDOW, n, w!("Cookimote"), WS_POPUP, 0, 0, 0, 0, None, None, Some(inst.into()), None);
        // Whoever goes back to an older version, or removes it: that one asks this window to leave.
        for h in [hidden(HOST), hidden(before::WINDOW)].into_iter().flatten() {
            if HOST_WND.load(Relaxed) == 0 {
                HOST_WND.store(h.0 as isize, Relaxed);
            }
            // Also from a copy with fewer rights, or it could not ask one that runs as administrator to come up or to leave.
            for m in [TASKBAR.load(Relaxed), M_BUILD, M_SHOW, M_QUIT, WM_COPYDATA] {
                let _ = ChangeWindowMessageFilterEx(h, m, MSGFLT_ALLOW, None);
            }
        }
    }
}

fn tray(op: NOTIFY_ICON_MESSAGE, note: Option<&str>) {
    let mut d = NOTIFYICONDATAW { cbSize: size_of::<NOTIFYICONDATAW>() as u32, hWnd: host(), uID: 1, uFlags: NIF_ICON | NIF_MESSAGE | NIF_TIP | NIF_SHOWTIP, uCallbackMessage: M_TRAY, ..Default::default() };
    d.hIcon = icon(unsafe {
        let dpi = FindWindowW(w!("Shell_TrayWnd"), None).map(|b| GetDpiForWindow(b)).unwrap_or(0);
        GetSystemMetricsForDpi(SM_CXSMICON, if dpi > 0 { dpi } else { GetDpiForSystem() })
    });
    let put = |to: &mut [u16], s: &str| {
        let n = to.len() - 1;
        for (i, u) in s.encode_utf16().take(n).enumerate() {
            to[i] = u;
        }
    };
    let who = PHONES.get().clone();
    put(&mut d.szTip, &if who.is_empty() { format!("{NAME}, {}", say("off")) } else { format!("{NAME}: {who}") });
    if let Some(t) = note {
        d.uFlags |= NIF_INFO;
        d.dwInfoFlags = NIIF_USER | NIIF_LARGE_ICON | NIIF_RESPECT_QUIET_TIME;
        d.hBalloonIcon = icon(unsafe { GetSystemMetrics(SM_CXICON) });
        put(&mut d.szInfoTitle, NAME);
        put(&mut d.szInfo, t);
    }
    unsafe {
        let ok = Shell_NotifyIconW(op, &d).as_bool();
        if op == NIM_ADD {
            // Right after signing in the taskbar can be too busy to answer.
            if !ok && !Shell_NotifyIconW(NIM_MODIFY, &d).as_bool() {
                SetTimer(Some(host()), T_TRAY, 2000, None);
            }
            d.Anonymous.uVersion = NOTIFYICON_VERSION_4;
            let _ = Shell_NotifyIconW(NIM_SETVERSION, &d);
        }
    }
}

unsafe fn menu(h: HWND) {
    unsafe {
        let Ok(m) = CreatePopupMenu() else { return };
        let add = |id: usize, k: &str| {
            let t = wide(&say(k));
            let _ = AppendMenuW(m, MF_STRING, id, PCWSTR(t.as_ptr()));
        };
        add(1, "open");
        add(2, "copy");
        if !app().power.json().is_null() {
            add(3, "keep-on");
        }
        add(5, "log");
        let _ = AppendMenuW(m, MF_SEPARATOR, 0, None);
        add(4, "quit");
        let _ = SetMenuDefaultItem(m, 1, 0);
        let mut p = POINT::default();
        let _ = GetCursorPos(&mut p);
        let _ = SetForegroundWindow(h);
        let c = TrackPopupMenuEx(m, (TPM_RETURNCMD | TPM_RIGHTBUTTON | TPM_NONOTIFY).0, p.x, p.y, h, None).0;
        let _ = DestroyMenu(m);
        match c {
            1 => show(),
            2 => {
                sys::copy(&crate::pcui::link(true).0);
            }
            3 => app().power.cancel(),
            4 => PostQuitMessage(0),
            5 => sys::show_file(&crate::log::file(&app().dir)),
            _ => {}
        }
    }
}

unsafe extern "system" fn host_proc(h: HWND, m: u32, w: WPARAM, l: LPARAM) -> LRESULT {
    unsafe {
        match m {
            M_BUILD => return LRESULT(BUILD),
            M_SHOW => show(),
            M_QUIT => PostQuitMessage(0),
            WM_COPYDATA => return Some(shell::received(l)).filter(|r| r.0 != 0).unwrap_or_else(|| toast::received(l)),
            _ if h != host() => return DefWindowProcW(h, m, w, l),      // the one with the old name hears nothing else
            M_STATUS => tray(NIM_MODIFY, None),
            M_SKIN => {
                let (win, web) = UI.with(|u| (u.borrow().win, u.borrow().web.clone()));
                if let Some(w) = win {
                    paint_frame(w);
                    web.background();
                }
            }
            M_ASK => {
                let seen = window_seen();
                if w.0 == 1 {
                    UI.with(|u| u.borrow_mut().asks |= !seen);
                    super::input::nothing();
                    show();
                } else if UI.with(|u| std::mem::take(&mut u.borrow_mut().asks)) {
                    put_away();
                }
            }
            M_PICK => {
                if !UI.with(|u| std::mem::replace(&mut u.borrow_mut().picks, true)) {
                    let owner = UI.with(|u| u.borrow().win).filter(|_| window_seen());
                    let l = shell::pick(owner);
                    UI.with(|u| u.borrow_mut().picks = false);
                    shell::chosen(l.unwrap_or_default());
                }
            }
            M_NOTE => {
                let (id, says, click) = *Box::from_raw(l.0 as *mut (String, String, String));
                let shown = UI.with(|u| u.borrow().hears) && toast::show(&id, &says, &click).is_ok();
                if !shown {
                    UI.with(|u| u.borrow_mut().note = click);
                    tray(NIM_MODIFY, Some(&says));
                }
            }
            M_CLICK => clicked(&Box::from_raw(l.0 as *mut String)),
            M_TRAY => match l.0 as u32 & 0xffff {
                WM_CONTEXTMENU => menu(h),
                NIN_SELECT | KEY_SELECT | WM_LBUTTONDBLCLK => show(),
                NIN_BALLOONUSERCLICK => clicked(&UI.with(|u| std::mem::take(&mut u.borrow_mut().note))),
                _ => {}
            },
            WM_TIMER if w.0 == T_FREE => {
                let _ = KillTimer(Some(h), T_FREE);
                close_window();
            }
            WM_TIMER if w.0 == T_AGAIN => {
                let _ = KillTimer(Some(h), T_AGAIN);
                let (win, old) = UI.with(|u| {
                    let mut u = u.borrow_mut();
                    (u.win, std::mem::take(&mut u.web))
                });
                old.close();
                if let Some(w) = win {
                    load(w);
                }
            }
            WM_TIMER if w.0 == T_TRAY => {
                let _ = KillTimer(Some(h), T_TRAY);
                tray(NIM_ADD, None);
            }
            WM_DISPLAYCHANGE => {
                sys::monitors_changed();
                app().monitors_changed();
                tray(NIM_MODIFY, None);
            }
            WM_POWERBROADCAST if w.0 as u32 == PBT_APMSUSPEND => {
                // A timer set before going to sleep must not fire the moment the PC wakes up.
                app().power.cancel();
                for s in app().phones() {
                    s.release();
                }
            }
            _ if m == TASKBAR.load(Relaxed) && m != 0 => tray(NIM_ADD, None),
            _ => return DefWindowProcW(h, m, w, l),
        }
        LRESULT(0)
    }
}

/// Brings the window up, making it first if needed. The page inside is loaded only now, so waiting in the tray costs next to nothing.
fn show() {
    unsafe {
        let _ = KillTimer(Some(host()), T_FREE);
        if let Some(h) = UI.with(|u| u.borrow().win) {
            UI.with(|u| u.borrow().web.clone()).visible(true);
            let _ = ShowWindow(h, SW_SHOWNORMAL);
            let _ = SetForegroundWindow(h);
            return;
        }
        let mut p = POINT::default();
        let _ = GetCursorPos(&mut p);
        let mon = MonitorFromPoint(p, MONITOR_DEFAULTTOPRIMARY);
        let (mut dx, mut dy) = (96, 96);
        let _ = GetDpiForMonitor(mon, MDT_EFFECTIVE_DPI, &mut dx, &mut dy);
        let mut i = MONITORINFO { cbSize: size_of::<MONITORINFO>() as u32, ..Default::default() };
        let _ = GetMonitorInfoW(mon, &mut i);
        let style = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX | WS_CLIPCHILDREN;
        let mut r = RECT { left: 0, top: 0, right: SIZE.0 * dx as i32 / 96, bottom: SIZE.1 * dx as i32 / 96 };
        let _ = AdjustWindowRectExForDpi(&mut r, style, false, WINDOW_EX_STYLE(0), dx);
        let a = i.rcWork;
        let (wd, ht) = ((r.right - r.left).min(a.right - a.left), (r.bottom - r.top).min(a.bottom - a.top));
        let inst = GetModuleHandleW(None).unwrap_or_default();
        let Ok(h) = CreateWindowExW(WINDOW_EX_STYLE(0), MAIN, w!("Cookimote"), style, a.left + (a.right - a.left - wd) / 2, a.top + (a.bottom - a.top - ht) / 2, wd, ht, None, None, Some(inst.into()), None) else { return };
        paint_frame(h);
        window_icons(h);
        let _ = ShowWindow(h, SW_SHOWNORMAL);
        let _ = UpdateWindow(h);
        let _ = SetForegroundWindow(h);
        UI.with(|u| u.borrow_mut().win = Some(h));
        MAIN_WND.store(h.0 as isize, Relaxed);
        TRIES.store(0, Relaxed);
        load(h);
    }
}

/// Puts the page into the window.
fn load(h: HWND) {
    let url = format!("http://127.0.0.1:{}/pc?t={}", app().ports.get().last().copied().unwrap_or(80), app().pc_token);
    let tab = url.clone();
    let web = Web::open(h, url, sys::folder(&FOLDERID_LocalAppData).join(NAME).join("WebView"), move |p| unsafe {
        match p {
            Page::Shown => {
                let _ = InvalidateRect(Some(h), None, true);
            }
            // The last one may still be closing, or Windows has just updated it: a moment later it works.
            Page::Failed(why) if why != MISSING && TRIES.fetch_add(1, Relaxed) < 3 => {
                SetTimer(Some(host()), T_AGAIN, 700, None);
            }
            // The same page works in the browser. The empty window goes away, so the next click tries both again.
            Page::Failed(why) => {
                app().event("no-webview", &[&why]);
                let _ = ShowWindow(h, SW_HIDE);
                sys::open(&tab);
                SetTimer(Some(host()), T_FREE, 10, None);
            }
        }
    });
    UI.with(|u| u.borrow_mut().web = web);
}

/// Out of sight, but kept for a minute in case it is wanted again. Then its memory goes back to the PC.
fn put_away() {
    let (win, web) = UI.with(|u| (u.borrow().win, u.borrow().web.clone()));
    let Some(h) = win else { return };
    unsafe {
        let _ = ShowWindow(h, SW_HIDE);
        web.visible(false);
        SetTimer(Some(host()), T_FREE, 60_000, None);
    }
}

fn close_window() {
    MAIN_WND.store(0, Relaxed);
    let (h, web) = UI.with(|u| {
        let mut u = u.borrow_mut();
        (u.win.take(), std::mem::take(&mut u.web))
    });
    web.close();
    if let Some(h) = h {
        let _ = unsafe { DestroyWindow(h) };
    }
}

unsafe extern "system" fn main_proc(h: HWND, m: u32, w: WPARAM, l: LPARAM) -> LRESULT {
    let web = || UI.with(|u| u.try_borrow().map(|u| u.web.clone()).unwrap_or_default());
    unsafe {
        match m {
            WM_ERASEBKGND => return LRESULT(1),
            WM_PAINT => {
                // Seen for a moment, until the page is there: the colour of the theme and the cookie.
                let mut p = PAINTSTRUCT::default();
                let dc = BeginPaint(h, &mut p);
                let mut r = RECT::default();
                let _ = GetClientRect(h, &mut r);
                let b = CreateSolidBrush(frame()[0]);
                FillRect(dc, &r, b);
                let _ = DeleteObject(b.into());
                let z = 128 * GetDpiForWindow(h).max(96) as i32 / 96;
                let _ = DrawIconEx(dc, (r.right - z) / 2, (r.bottom - z) / 2, icon(256), z, z, 0, None, DI_NORMAL);
                let _ = EndPaint(h, &p);
            }
            // Nothing to draw while it is only a button on the taskbar.
            WM_SIZE if w.0 == SIZE_MINIMIZED as usize => web().visible(false),
            WM_SIZE => {
                web().resize(h);
                web().visible(true);
            }
            WM_MOVE => web().moved(),
            WM_SETFOCUS => web().focus(),
            WM_DPICHANGED => {
                let r = &*(l.0 as *const RECT);
                let _ = SetWindowPos(h, None, r.left, r.top, r.right - r.left, r.bottom - r.top, SWP_NOZORDER | SWP_NOACTIVATE);
                window_icons(h);
            }
            WM_CLOSE => {
                put_away();
                // A question that is not answered is answered with no.
                UI.with(|u| u.borrow_mut().asks = false);
                if !crate::send::question().is_null() {
                    crate::send::choose(None);
                }
                let first = !std::mem::replace(&mut app().cfg.get().tray_note, true);
                if first {
                    app().save();
                    tray(NIM_MODIFY, Some(&say("tray")));
                }
            }
            _ => return DefWindowProcW(h, m, w, l),
        }
    }
    LRESULT(0)
}
