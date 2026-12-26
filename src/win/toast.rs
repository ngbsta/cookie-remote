//! Notifications as Windows 11 keeps them: seen for a moment, and after that waiting in the notification centre, where a click still works.
//!
//! What comes out of the icon beside the clock (Shell_NotifyIcon) is gone for good as soon as it is out of sight, so it is only the way for when this one does not
//! work. A program without a package says in the registry of its Windows user who it is, and under which number Windows reaches it when somebody clicks. If it does
//! not run any more by then, Windows starts a short copy of it for that, see `helper`.
use super::{sys, ui, Reg};
use crate::app::NAME;
use crate::util::Lock;
use std::path::PathBuf;
use std::sync::Mutex;
use windows::core::{implement, Interface, Ref, Result, BOOL, GUID, HSTRING, PCWSTR};
use windows::Data::Xml::Dom::XmlDocument;
use windows::Foundation::{DateTime, IReference, PropertyValue};
use windows::Win32::Foundation::{CLASS_E_NOAGGREGATION, LPARAM, LRESULT, WPARAM};
use windows::Win32::System::Com::*;
use windows::Win32::System::DataExchange::COPYDATASTRUCT;
use windows::Win32::System::Registry::{RegDeleteTreeW, HKEY_CURRENT_USER};
use windows::Win32::UI::Notifications::{INotificationActivationCallback, INotificationActivationCallback_Impl, NOTIFICATION_USER_INPUT_DATA};
use windows::Win32::UI::Shell::FOLDERID_LocalAppData;
use windows::Win32::UI::WindowsAndMessaging::*;
use windows::UI::Notifications::{ToastNotification, ToastNotificationManager};

/// Who this is, for Windows.
const WHO: &str = "ngbsta.Cookimote";
/// Under this number it finds whoever hears of a click.
const ID: GUID = GUID::from_u128(0x7e0b1c64_5d3f_4b0e_8c52_1f6a9d2e4b07);
const ID_TEXT: &str = "{7E0B1C64-5D3F-4B0E-8C52-1F6A9D2E4B07}";
/// What the short copy is started with.
const HEAR: &str = "--note";
/// Setup has this program take everything away again, so that only one place knows what belongs to it.
const OFF: &str = "--notes-off";
/// So a window knows that a message is about a click, and the sender that it was understood.
const MARK: usize = 0x4b4f4f4e;
/// Windows takes 5 KB for one notification.
const ROOM: usize = 1500;

fn about() -> String {
    format!("Software\\Classes\\AppUserModelId\\{WHO}")
}
fn class() -> String {
    format!("Software\\Classes\\CLSID\\{ID_TEXT}")
}
fn server() -> String {
    format!("{}\\LocalServer32", class())
}
fn exe() -> PathBuf {
    std::env::current_exe().unwrap_or_default()
}
fn line() -> String {
    format!("\"{}\" {HEAR}", exe().display())
}
/// The cookie beside the name. Windows wants it as a file.
fn picture() -> PathBuf {
    sys::folder(&FOLDERID_LocalAppData).join(NAME).join("note.png")
}
fn is(path: &str, name: &str, v: &str) -> bool {
    Reg::user(path).and_then(|r| r.get(name)).is_some_and(|x| x == v)
}

/// Says to Windows who this is. The exe may have been moved since the last time.
fn introduce() -> bool {
    let p = picture();
    if !p.exists() {
        let _ = p.parent().map(std::fs::create_dir_all);
        let _ = std::fs::write(&p, crate::pages::ICON_48);
    }
    let p = p.to_string_lossy();
    if is(&server(), "", &line()) && is(&about(), "CustomActivator", ID_TEXT) && is(&about(), "IconUri", &p) {
        return true;
    }
    let set = |path: &str, l: &[(&str, &str)]| Reg::make(path).is_some_and(|r| l.iter().all(|(n, v)| r.set(n, v)));
    set(&class(), &[("", NAME)]) && set(&server(), &[("", &line())]) && set(&about(), &[("DisplayName", NAME), ("IconUri", &p), ("CustomActivator", ID_TEXT)])
}
/// Takes all of it away, unless it belongs to another copy of this program by now.
fn forget() {
    if !is(&server(), "", &line()) {
        return;
    }
    let _ = ToastNotificationManager::History().and_then(|h| h.ClearWithId(&HSTRING::from(WHO)));
    for p in [about(), class()] {
        let _ = unsafe { RegDeleteTreeW(HKEY_CURRENT_USER, &HSTRING::from(p)) };
    }
    let _ = std::fs::remove_file(picture());
}

/// Starts to listen for clicks, on the thread that shows the window. Without that there is no use in showing any.
pub fn listen() -> bool {
    let door: IClassFactory = Door.into();
    introduce() && unsafe { CoRegisterClassObject(&ID, &door, CLSCTX_LOCAL_SERVER, REGCLS_MULTIPLEUSE) }.is_ok()
}

/// What a click on a notification about these files leads to. No name can have a "|" in it. If there are too many for Windows, the first ones have to do.
pub fn files(names: &[String]) -> String {
    let mut s = String::from(FILES);
    for n in names.iter().take_while(|n| n.len() < ROOM) {
        if s.len() + n.len() > ROOM {
            break;
        }
        s.push('|');
        s += n;
    }
    s
}
const FILES: &str = "files";

/// Shows one. `click` comes back when somebody clicks on it. Of those about the same thing there is only the newest; every pile of files is a thing of its own.
pub fn show(id: &str, says: &str, click: &str) -> Result<()> {
    let plain = |s: &str| s.chars().filter(|c| !c.is_control()).map(|c| if "&<>\"'".contains(c) { format!("&#{};", c as u32) } else { c.to_string() }).collect::<String>();
    // What has happened stands in bold letters, and what to do about it below.
    let (head, rest) = says.rsplit_once(". ").filter(|_| id != FILES).map_or((plain(says), String::new()), |(a, b)| (format!("{}.", plain(a)), format!("<text>{}</text>", plain(b))));
    let xml = XmlDocument::new()?;
    xml.LoadXml(&HSTRING::from(format!("<toast launch=\"{}\"><visual><binding template=\"ToastGeneric\"><text>{head}</text>{rest}</binding></visual></toast>", plain(click))))?;
    let t = ToastNotification::CreateToastNotification(&xml)?;
    if id != FILES {
        t.SetTag(&HSTRING::from(id))?;
    }
    // Later it would only be in the way.
    if let Some(minutes) = [("timer-soon", 1), ("far-asks", 5)].iter().find(|k| k.0 == id).map(|k| k.1) {
        let end = PropertyValue::CreateDateTime(DateTime { UniversalTime: in_minutes(minutes) })?.cast::<IReference<DateTime>>()?;
        t.SetExpirationTime(&end)?;
    }
    ToastNotificationManager::CreateToastNotifierWithId(&HSTRING::from(WHO))?.Show(&t)
}
/// Windows counts in steps of 100 nanoseconds since 1601.
fn in_minutes(n: i64) -> i64 {
    let now = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap_or_default().as_secs() as i64;
    (now + 11_644_473_600 + n * 60) * 10_000_000
}

// ---- somebody has clicked ----

#[implement(IClassFactory, Agile = false)]
struct Door;
impl IClassFactory_Impl for Door_Impl {
    fn CreateInstance(&self, outer: Ref<windows::core::IUnknown>, iid: *const GUID, to: *mut *mut core::ffi::c_void) -> Result<()> {
        if outer.is_some() {
            return Err(CLASS_E_NOAGGREGATION.into());
        }
        let h: INotificationActivationCallback = Ear.into();
        unsafe { h.query(iid, to).ok() }
    }
    fn LockServer(&self, _: BOOL) -> Result<()> {
        Ok(())
    }
}
#[implement(INotificationActivationCallback, Agile = false)]
struct Ear;
impl INotificationActivationCallback_Impl for Ear_Impl {
    fn Activate(&self, _: &PCWSTR, what: &PCWSTR, _: *const NOTIFICATION_USER_INPUT_DATA, _: u32) -> Result<()> {
        let what = if what.is_null() { String::new() } else { unsafe { what.to_string() }.unwrap_or_default() };
        // Windows waits for this call to return, so everything else comes after it.
        if !ui::click(&what) {
            *HEARD.get() = Some(what);
            unsafe { SetTimer(None, 0, 10, None) };
        }
        Ok(())
    }
}
/// What the short copy has heard.
static HEARD: Mutex<Option<String>> = Mutex::new(None);

/// This copy was only started because somebody has clicked, or to take everything away. True if that is so, and then it is done.
pub fn helper(args: &[String]) -> bool {
    if args.iter().any(|a| a == OFF) {
        forget();
        return true;
    }
    if !args.iter().any(|a| a == HEAR) {
        return false;
    }
    if let Some(w) = unsafe { asked() } {
        // If no program runs any more, there is nothing to answer, and it starts as if somebody had opened it.
        if !about_files(&w) && !pass_on(&w) {
            let _ = std::process::Command::new(exe()).spawn();
        }
    }
    true
}
/// It does run, but Windows did not find it: it has the rights of an administrator, and who clicks has not.
fn pass_on(what: &str) -> bool {
    let text: Vec<u16> = what.encode_utf16().collect();
    unsafe {
        let Ok(h) = FindWindowW(ui::HOST, None) else { return false };
        let mut pid = 0;
        GetWindowThreadProcessId(h, Some(&mut pid));
        let _ = AllowSetForegroundWindow(pid);
        let d = COPYDATASTRUCT { dwData: MARK, cbData: (text.len() * 2) as u32, lpData: text.as_ptr() as *mut _ };
        let mut said = 0usize;
        SendMessageTimeoutW(h, WM_COPYDATA, WPARAM(0), LPARAM(&d as *const _ as isize), SMTO_ABORTIFHUNG, 5000, Some(&mut said)).0 != 0 && said == MARK
    }
}
/// What the short copy has passed on. Zero if it was something else.
pub unsafe fn received(l: LPARAM) -> LRESULT {
    let Some(d) = (unsafe { (l.0 as *const COPYDATASTRUCT).as_ref() }).filter(|d| d.dwData == MARK && !d.lpData.is_null()) else { return LRESULT(0) };
    ui::click(&String::from_utf16_lossy(unsafe { std::slice::from_raw_parts(d.lpData as *const u16, d.cbData as usize / 2) }));
    LRESULT(MARK as isize)
}
unsafe fn asked() -> Option<String> {
    unsafe {
        CoInitializeEx(None, COINIT_APARTMENTTHREADED).ok().ok()?;
        let door: IClassFactory = Door.into();
        let at = CoRegisterClassObject(&ID, &door, CLSCTX_LOCAL_SERVER, REGCLS_SINGLEUSE).ok()?;
        // It comes at once. Should it ever not, nothing stays behind.
        let end = SetTimer(None, 0, 30_000, None);
        let mut m = MSG::default();
        while HEARD.get().is_none() && GetMessageW(&mut m, None, 0, 0).as_bool() && !(m.message == WM_TIMER && m.wParam.0 == end) {
            let _ = TranslateMessage(&m);
            DispatchMessageW(&m);
        }
        let _ = CoRevokeClassObject(at);
    }
    HEARD.get().take()
}
/// Shows the files that a click is about, if it is about files. They are never opened themselves: what came from outside starts nothing here.
pub fn about_files(what: &str) -> bool {
    let mut l = what.split('|');
    if l.next() != Some(FILES) {
        return false;
    }
    // By now this comes from Windows, so only what lies in the folder for received files itself counts.
    let names: Vec<&str> = l.filter(|n| !n.is_empty() && *n != ".." && !n.contains(['/', '\\', ':'])).collect();
    sys::show_files(&sys::inbox(), &names);
    true
}
