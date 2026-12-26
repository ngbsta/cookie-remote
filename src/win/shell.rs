//! Files on their way from the Explorer to here: the row in its right-click menu, dropped files, the window in which some are chosen.
//!
//! Whatever is chosen goes to send.rs, which asks for whom it is.
//!
//! The row belongs to this Windows user alone, so nobody has to be an administrator for it. The Explorer does not start this program once for
//! every file that is selected, but once for all of them, and hands them over like something that is dropped (a "DropTarget"). That short second
//! copy passes the names on to the one that runs and ends. It does so with a window message, which nobody can send from the network.
use super::{ui, Reg};
use crate::app::{app, NAME};
use crate::util::Lock;
use std::ffi::OsString;
use std::fs::File;
use std::os::windows::ffi::{OsStrExt, OsStringExt};
use std::os::windows::fs::OpenOptionsExt;
use std::path::{Path, PathBuf};
use std::sync::Mutex;
use std::time::{Duration, Instant};
use windows::core::{implement, Interface, Ref, Result, BOOL, GUID, HSTRING};
use windows::Win32::Foundation::*;
use windows::Win32::Graphics::Gdi::DeleteObject;
use windows::Win32::Storage::FileSystem::*;
use windows::Win32::System::Com::*;
use windows::Win32::System::DataExchange::COPYDATASTRUCT;
use windows::Win32::System::Ole::*;
use windows::Win32::System::Registry::{RegDeleteKeyW, RegDeleteTreeW, HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE, KEY_READ};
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
    let done = gone(ROW) & gone(&class());
    // What stands around it may have been made for it alone. Windows does not delete a key that has others in it, and one with a value belongs to somebody else.
    for p in [&ROW[..ROW.len() - "\\Cookimote".len()], "Software\\Classes\\*"] {
        if Reg::user(p).is_some_and(|r| r.empty()) {
            let _ = unsafe { RegDeleteKeyW(HKEY_CURRENT_USER, &HSTRING::from(p)) };
        }
    }
    done
}

// ---- the short copy ----

/// What the Explorer has handed over, once it has.
static TAKEN: Mutex<Option<Vec<PathBuf>>> = Mutex::new(None);

#[implement(IClassFactory, Agile = false)]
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
#[implement(IDropTarget, Agile = false)]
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
        *TAKEN.get() = Some(what.as_ref().and_then(|d| files_in(d).ok()).unwrap_or_default());
        // The Explorer waits for this call to return, so the names are passed on after it. A message to quit would get lost here, among those with which
        // the two programs speak to each other. The timer belongs to the thread that sets it, so this call must come on the one that waits in `asked`:
        // that is what "Agile = false" is for. Otherwise Windows calls on a thread of its own, and nobody wakes up.
        unsafe { SetTimer(None, 0, 10, None) };
        copy_only(effect)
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

// ---- the other ways to choose files ----

/// Files that were dropped on the window or copied may be shortcuts. What is meant then is the file they lead to.
fn real(f: PathBuf) -> PathBuf {
    if !f.extension().is_some_and(|e| e.eq_ignore_ascii_case("lnk")) {
        return f;
    }
    let to = || unsafe {
        let _ = CoInitializeEx(None, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE);
        let l: IShellLinkW = CoCreateInstance(&ShellLink, None, CLSCTX_INPROC_SERVER)?;
        l.cast::<IPersistFile>()?.Load(&HSTRING::from(f.as_os_str()), STGM_READ)?;
        let mut b = vec![0u16; 32768];
        l.GetPath(&mut b, std::ptr::null_mut(), 0)?;
        let n = b.iter().position(|c| *c == 0).unwrap_or(0);
        Ok::<PathBuf, windows::core::Error>(PathBuf::from(OsString::from_wide(&b[..n])))
    };
    to().ok().filter(|p| p.exists()).unwrap_or(f)
}
/// Chosen on this PC, by whichever of the ways. The window must not stand still meanwhile.
pub fn chosen(files: Vec<PathBuf>) {
    if !files.is_empty() {
        let _ = std::thread::Builder::new().name("send".into()).spawn(move || crate::send::these(files.into_iter().map(real).collect()));
    }
}
/// The window of Windows in which files are chosen. It belongs to ours, if that is there.
pub unsafe fn pick(owner: Option<HWND>) -> Result<Vec<PathBuf>> {
    unsafe {
        let d: IFileOpenDialog = CoCreateInstance(&FileOpenDialog, None, CLSCTX_INPROC_SERVER)?;
        d.SetOptions(d.GetOptions()? | FOS_ALLOWMULTISELECT | FOS_FORCEFILESYSTEM | FOS_FILEMUSTEXIST)?;
        d.Show(owner)?;
        let l = d.GetResults()?;
        (0..l.GetCount()?)
            .map(|i| {
                let p = l.GetItemAt(i)?.GetDisplayName(SIGDN_FILESYSPATH)?;
                let s = PathBuf::from(OsString::from_wide(p.as_wide()));
                CoTaskMemFree(Some(p.0 as *const _));
                Ok(s)
            })
            .collect()
    }
}

// ---- the files themselves ----

/// Opens a file for reading. As long as it is open nobody can write into it, so what goes out is in one piece. If another program has it open for
/// writing already that is not possible, and whoever reads has to look himself whether something changes.
pub fn open_shared(p: &Path) -> std::result::Result<File, &'static str> {
    let open = |share: FILE_SHARE_MODE| std::fs::OpenOptions::new().read(true).share_mode(share.0).open(p);
    open(FILE_SHARE_READ | FILE_SHARE_DELETE).or_else(|_| open(FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE)).map_err(|e| match e.raw_os_error().unwrap_or(0) {
        5 | 32 | 33 => "locked",
        // Everything Windows has to say about files in the cloud.
        358..=404 | 475..=500 => "cloud",
        _ => "gone",
    })
}
/// Whether only its name is on this PC, as OneDrive does it, and the rest comes when somebody reads it.
pub fn in_cloud(p: &Path) -> bool {
    let a = unsafe { GetFileAttributesW(&HSTRING::from(p.as_os_str())) };
    a != INVALID_FILE_ATTRIBUTES && a & (FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS | FILE_ATTRIBUTE_RECALL_ON_OPEN | FILE_ATTRIBUTE_OFFLINE).0 != 0
}
/// Brings it here, by reading it once.
pub fn fetch(p: &Path) -> bool {
    open_shared(p).is_ok_and(|mut f| std::io::copy(&mut f, &mut std::io::sink()).is_ok())
}
/// The small picture that the Explorer shows for it.
pub fn thumb(p: &Path) -> Option<(&'static str, Vec<u8>)> {
    unsafe {
        let _ = CoInitializeEx(None, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE);
        let f: IShellItemImageFactory = SHCreateItemFromParsingName(&HSTRING::from(p.as_os_str()), None).ok()?;
        let b = f.GetImage(SIZE { cx: 160, cy: 160 }, SIIGBF_THUMBNAILONLY).ok()?;
        let r = super::clip::encode(b).ok();
        let _ = DeleteObject(b.into());
        r.map(|p| ("image/png", p))
    }
}

// ---- the tip beside the switch ----

/// Where the row is to be found on this Windows: in the menu that comes at once, or in the one for which Shift has to be held. The short menu of Windows 11 only has
/// programs with a signed package. Since October 2026 there is a new one, which shows the rest only to who has switched "Show more options" on; Shift works there too.
pub fn row_tip() -> &'static str {
    let k = Reg::open(HKEY_LOCAL_MACHINE, "SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion", KEY_READ);
    let (build, patch) = k.map_or((0, 0), |k| (k.get("CurrentBuild").and_then(|b| b.parse::<u32>().ok()).unwrap_or(0), k.number("UBR").unwrap_or(0)));
    let (eleven, new) = (build >= 22000, build > 26300 || (build >= 26200 && patch >= 9818));
    // Some have brought the menu of Windows 10 back this way. The new one no longer minds that.
    let old = !new && Reg::open(HKEY_CURRENT_USER, "Software\\Classes\\CLSID\\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\\InprocServer32", KEY_READ).is_some_and(|k| k.get("").is_none_or(|v| v.is_empty()));
    if eleven && !old { "shift" } else { "plain" }
}

// ---- what this program is started for besides ----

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
        while TAKEN.get().is_none() && GetMessageW(&mut m, None, 0, 0).as_bool() && !(m.message == WM_TIMER && m.wParam.0 == end) {
            let _ = TranslateMessage(&m);
            DispatchMessageW(&m);
        }
        let _ = CoRevokeClassObject(at);
    }
    Ok(TAKEN.get().take().unwrap_or_default())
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
    chosen(files);
    LRESULT(MARK as isize)
}
