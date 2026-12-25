//! Files on their way from the Explorer to here: the row in its right-click menu, dropped files, the window in which some are chosen.
//!
//! The row belongs to this Windows user alone, so nobody has to be an administrator for it. The Explorer does not start this program once for
//! every file that is selected, but once for all of them, and hands them over like something that is dropped (a "DropTarget"). That short second
//! copy passes the names on to the one that runs and ends. It does so with a window message, which nobody can send from the network.
use super::{ui, Reg};
use crate::app::{app, NAME};
use std::ffi::OsString;
use std::os::windows::ffi::{OsStrExt, OsStringExt};
use std::path::PathBuf;
use std::sync::Mutex;
use std::time::{Duration, Instant};
use windows::core::{implement, Interface, Ref, Result, BOOL, GUID, HSTRING};
use windows::Win32::Foundation::*;
use windows::Win32::System::Com::*;
use windows::Win32::System::DataExchange::COPYDATASTRUCT;
use windows::Win32::System::Ole::*;
use windows::Win32::System::Registry::{RegDeleteTreeW, HKEY_CURRENT_USER};
use windows::Win32::System::SystemServices::MODIFIERKEYS_FLAGS;
use windows::Win32::UI::Shell::*;
use windows::Win32::UI::WindowsAndMessaging::*;

/// Under this number Windows finds the short copy.
const ID: GUID = GUID::from_u128(0x4c1d8f57_2b0e_4e0a_9a3d_7d5b1f6e2c90);
const ID_TEXT: &str = "{4C1D8F57-2B0E-4E0A-9A3D-7D5B1F6E2C90}";
const ROW: &str = "Software\\Classes\\*\\shell\\Cookimote";
/// What the short copy is started with.
pub const SEND: &str = "--send";
/// Setup has the row written and taken away by this program, so that only one place knows what belongs to it.
pub const ON: &str = "--menu-on";
pub const OFF: &str = "--menu-off";
/// So a window knows that a message is meant for it, and the sender that it was understood.
const MARK: usize = 0x4b4f4f43;

fn class() -> String {
    format!("Software\\Classes\\CLSID\\{ID_TEXT}")
}
fn exe() -> PathBuf {
    std::env::current_exe().unwrap_or_default()
}
fn line() -> String {
    format!("\"{}\" {SEND}", exe().display())
}
fn changed() {
    unsafe { SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, None, None) };
}

/// Whether the right-click menu has the row.
pub fn row() -> bool {
    Reg::user(ROW).is_some()
}
pub fn set_row(on: bool, lang: &str) -> bool {
    let done = if on { write(lang) } else { remove() };
    changed();
    done && row() == on
}
/// The exe may have been moved since, and the language may be another one.
pub fn refresh_row() {
    let lang = app().lang();
    let same = |path: &str, name: &str, v: &str| Reg::user(path).and_then(|r| r.get(name)).is_some_and(|x| x == v);
    if row() && !(same(ROW, "MUIVerb", &crate::lang::tray(lang, "menu", &[])) && same(&format!("{}\\LocalServer32", class()), "", &line())) {
        write(lang);
        changed();
    }
}
fn write(lang: &str) -> bool {
    let set = |path: &str, l: &[(&str, &str)]| Reg::make(path).is_some_and(|r| l.iter().all(|(n, v)| r.set(n, v)));
    let text = crate::lang::tray(lang, "menu", &[]);
    let icon = format!("\"{}\",0", exe().display());
    set(&class(), &[("", NAME)])
        && set(&format!("{}\\LocalServer32", class()), &[("", &line())])
        // Never what happens on a double click, whatever else there is for a kind of file. A shortcut is not the thing itself, so it has no row.
        && set(ROW, &[("MUIVerb", &text), ("Icon", &icon), ("MultiSelectModel", "Player"), ("NeverDefault", ""), ("AppliesTo", "NOT System.FileExtension:=.lnk NOT System.FileExtension:=.url")])
        && set(&format!("{ROW}\\DropTarget"), &[("CLSID", ID_TEXT)])
}
fn remove() -> bool {
    let gone = |p: &str| {
        let r = unsafe { RegDeleteTreeW(HKEY_CURRENT_USER, &HSTRING::from(p)) };
        r.is_ok() || r == ERROR_FILE_NOT_FOUND
    };
    // Both, even if the first one did not work.
    gone(ROW) & gone(&class())
}

// ---- the short copy ----

static TAKEN: Mutex<Vec<PathBuf>> = Mutex::new(Vec::new());

#[implement(IClassFactory)]
struct Door;
impl IClassFactory_Impl for Door_Impl {
    fn CreateInstance(&self, outer: Ref<windows::core::IUnknown>, iid: *const GUID, to: *mut *mut core::ffi::c_void) -> Result<()> {
        if outer.is_some() {
            return Err(CLASS_E_NOAGGREGATION.into());
        }
        let h: IDropTarget = Hand.into();
        unsafe { h.query(iid, to).ok() }
    }
    fn LockServer(&self, _: BOOL) -> Result<()> {
        Ok(())
    }
}
#[implement(IDropTarget)]
struct Hand;
impl IDropTarget_Impl for Hand_Impl {
    fn DragEnter(&self, _: Ref<IDataObject>, _: MODIFIERKEYS_FLAGS, _: &POINTL, effect: *mut DROPEFFECT) -> Result<()> {
        copy_only(effect)
    }
    fn DragOver(&self, _: MODIFIERKEYS_FLAGS, _: &POINTL, effect: *mut DROPEFFECT) -> Result<()> {
        copy_only(effect)
    }
    fn DragLeave(&self) -> Result<()> {
        Ok(())
    }
    fn Drop(&self, what: Ref<IDataObject>, _: MODIFIERKEYS_FLAGS, _: &POINTL, effect: *mut DROPEFFECT) -> Result<()> {
        if let Some(d) = what.as_ref() {
            *TAKEN.lock().unwrap_or_else(|e| e.into_inner()) = files_in(d).unwrap_or_default();
        }
        copy_only(effect)?;
        // The Explorer waits for this call to return, so the names are passed on after it.
        unsafe { PostQuitMessage(0) };
        Ok(())
    }
}
fn copy_only(effect: *mut DROPEFFECT) -> Result<()> {
    if let Some(e) = unsafe { effect.as_mut() } {
        *e = DROPEFFECT_COPY;
    }
    Ok(())
}
fn files_in(d: &IDataObject) -> Result<Vec<PathBuf>> {
    let f = FORMATETC { cfFormat: CF_HDROP.0, ptd: std::ptr::null_mut(), dwAspect: DVASPECT_CONTENT.0, lindex: -1, tymed: TYMED_HGLOBAL.0 as u32 };
    unsafe {
        let mut m = d.GetData(&f)?;
        let l = names(HDROP(m.u.hGlobal.0));
        ReleaseStgMedium(&mut m);
        Ok(l)
    }
}
/// The files that somebody copied or dropped, as Windows keeps them.
pub fn names(h: HDROP) -> Vec<PathBuf> {
    unsafe {
        (0..DragQueryFileW(h, u32::MAX, None))
            .map(|i| {
                let mut b = vec![0u16; DragQueryFileW(h, i, None) as usize + 1];
                let n = DragQueryFileW(h, i, Some(&mut b)) as usize;
                PathBuf::from(OsString::from_wide(&b[..n]))
            })
            .collect()
    }
}

/// This copy was only started for one of these small things. True if that is so, and then it is done.
pub fn helper(args: &[String]) -> bool {
    if let Some(a) = args.iter().find(|a| *a == ON || *a == OFF) {
        let c = crate::config::Config::load(&super::sys::folder(&FOLDERID_RoamingAppData).join(NAME)).unwrap_or_default();
        set_row(a == ON, crate::lang::known(&c.lang).unwrap_or_else(super::sys::system_lang));
        return true;
    }
    let files: Vec<PathBuf> = args.iter().filter(|a| !a.starts_with('-')).map(PathBuf::from).collect();
    if files.is_empty() && !args.iter().any(|a| a == SEND) {
        return false;
    }
    let files = if files.is_empty() { unsafe { asked() }.unwrap_or_default() } else { files.into_iter().filter_map(|f| std::path::absolute(f).ok()).collect() };
    if !files.is_empty() {
        pass_on(&files);
    }
    true
}
/// Waits for the Explorer, which has started this copy for that.
unsafe fn asked() -> Result<Vec<PathBuf>> {
    unsafe {
        CoInitializeEx(None, COINIT_APARTMENTTHREADED).ok()?;
        let door: IClassFactory = Door.into();
        let at = CoRegisterClassObject(&ID, &door, CLSCTX_LOCAL_SERVER, REGCLS_SINGLEUSE)?;
        // It asks at once. Should it ever not, nothing stays behind.
        let end = SetTimer(None, 0, 30_000, None);
        let mut m = MSG::default();
        while GetMessageW(&mut m, None, 0, 0).as_bool() && !(m.message == WM_TIMER && m.wParam.0 == end) {
            let _ = TranslateMessage(&m);
            DispatchMessageW(&m);
        }
        let _ = CoRevokeClassObject(at);
        CoUninitialize();
    }
    Ok(std::mem::take(&mut *TAKEN.lock().unwrap_or_else(|e| e.into_inner())))
}
/// Gives the names to the copy that runs, or starts one, which stays in the background.
fn pass_on(files: &[PathBuf]) {
    let text: Vec<u16> = files.iter().flat_map(|f| f.as_os_str().encode_wide().chain([0])).collect();
    let give = || unsafe {
        let Ok(h) = FindWindowW(ui::HOST, None) else { return false };
        let mut pid = 0;
        GetWindowThreadProcessId(h, Some(&mut pid));
        let _ = AllowSetForegroundWindow(pid);
        let d = COPYDATASTRUCT { dwData: MARK, cbData: (text.len() * 2) as u32, lpData: text.as_ptr() as *mut _ };
        let mut said = 0usize;
        SendMessageTimeoutW(h, WM_COPYDATA, WPARAM(0), LPARAM(&d as *const _ as isize), SMTO_ABORTIFHUNG, 5000, Some(&mut said)).0 != 0 && said == MARK
    };
    if give() {
        return;
    }
    // None runs, or an older version, which gives way to this one.
    let _ = std::process::Command::new(exe()).arg("--tray").spawn();
    let t0 = Instant::now();
    while t0.elapsed() < Duration::from_secs(20) && !give() {
        std::thread::sleep(Duration::from_millis(60));
    }
}
/// What another copy has passed on. Zero if it was something else.
pub unsafe fn received(l: LPARAM) -> LRESULT {
    let Some(d) = (unsafe { (l.0 as *const COPYDATASTRUCT).as_ref() }).filter(|d| d.dwData == MARK && !d.lpData.is_null()) else { return LRESULT(0) };
    let text = unsafe { std::slice::from_raw_parts(d.lpData as *const u16, d.cbData as usize / 2) };
    let files: Vec<PathBuf> = text.split(|c| *c == 0).filter(|f| !f.is_empty()).map(|f| PathBuf::from(OsString::from_wide(f))).collect();
    // The other copy waits for the answer.
    let _ = std::thread::Builder::new().name("send".into()).spawn(move || crate::send::these(files));
    LRESULT(MARK as isize)
}
