//! The page inside the window. WebView2 comes with Windows 11, so nothing has to be shipped next to the exe:
//! its library is found through the registry, the same way Microsoft's own loader does it.
use super::{wide, Reg};
use std::cell::RefCell;
use std::path::PathBuf;
use std::rc::Rc;
use webview2_com::Microsoft::Web::WebView2::Win32::*;
use webview2_com::{CreateCoreWebView2ControllerCompletedHandler, CreateCoreWebView2EnvironmentCompletedHandler, NavigationCompletedEventHandler, NewWindowRequestedEventHandler, ProcessFailedEventHandler, WebMessageReceivedEventHandler};
use std::os::windows::ffi::OsStringExt;
use windows::core::{s, Interface, HRESULT, HSTRING, PCWSTR, PWSTR};
use windows::Win32::Foundation::{E_FAIL, HWND, RECT};
use windows::Win32::System::Com::CoTaskMemFree;
use windows::Win32::System::LibraryLoader::{GetProcAddress, LoadLibraryExW, LOAD_WITH_ALTERED_SEARCH_PATH};
use windows::Win32::System::Registry::{HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE, KEY_READ, KEY_WOW64_32KEY};
use windows::Win32::UI::WindowsAndMessaging::GetClientRect;

type Create = unsafe extern "system" fn(i32, i32, PCWSTR, *mut core::ffi::c_void, *mut core::ffi::c_void) -> HRESULT;

/// Folder of the installed runtime, for example …\EdgeWebView\Application\143.0.3650.80
fn runtime() -> Option<PathBuf> {
    const K: &str = "SOFTWARE\\Microsoft\\EdgeUpdate\\ClientState\\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}";
    [HKEY_LOCAL_MACHINE, HKEY_CURRENT_USER].into_iter().find_map(|r| {
        let p = PathBuf::from(Reg::open(r, K, KEY_READ | KEY_WOW64_32KEY)?.get("EBWebView")?);
        p.join("EBWebView\\x64\\EmbeddedBrowserWebView.dll").is_file().then_some(p)
    })
}

/// How it went with the page.
pub enum Page {
    Shown,
    /// It could not be started, or what draws it ended on its own.
    Failed(String),
}
/// There is no WebView2 on this PC, so trying again is of no use.
pub const MISSING: &str = "WebView2";

type Cell = Rc<RefCell<Option<ICoreWebView2Controller>>>;
#[derive(Clone, Default)]
pub struct Web(Cell);

impl Web {
    /// Starts loading `url` into the window; `news` hears how it goes.
    pub fn open(h: HWND, url: String, data: PathBuf, news: impl Fn(Page) + 'static) -> Web {
        let w = Web::default();
        let news = Rc::new(news);
        if let Err(e) = w.start(h, url, data, news.clone()) {
            news(Page::Failed(e));
        }
        w
    }
    fn start(&self, h: HWND, url: String, data: PathBuf, news: Rc<dyn Fn(Page)>) -> Result<(), String> {
        let dll = runtime().ok_or(MISSING)?.join("EBWebView\\x64\\EmbeddedBrowserWebView.dll");
        let me = self.0.clone();
        let ready = {
            CreateCoreWebView2EnvironmentCompletedHandler::create(Box::new(move |r, env| {
                let Some(env) = env.filter(|_| r.is_ok()) else {
                    news(Page::Failed(format!("{r:?}")));
                    return Ok(());
                };
                let (news, fail) = (news.clone(), news.clone());
                let done = CreateCoreWebView2ControllerCompletedHandler::create(Box::new(move |r, c| {
                    let why = r.err().unwrap_or(windows::core::Error::from(E_FAIL));
                    if let Err(e) = c.ok_or(why).and_then(|c| unsafe { dress(h, c, &url, &me, news.clone()) }) {
                        news(Page::Failed(e.to_string()));
                    }
                    Ok(())
                }));
                if let Err(e) = unsafe { env.CreateCoreWebView2Controller(h, &done) } {
                    fail(Page::Failed(e.to_string()));
                }
                Ok(())
            }))
        };
        unsafe {
            let lib = LoadLibraryExW(&HSTRING::from(dll.as_os_str()), None, LOAD_WITH_ALTERED_SEARCH_PATH).map_err(|e| e.to_string())?;
            let f = GetProcAddress(lib, s!("CreateWebViewEnvironmentWithOptionsInternal")).ok_or("CreateWebViewEnvironmentWithOptionsInternal")?;
            let f: Create = std::mem::transmute(f);
            let data = wide(&data.to_string_lossy());
            f(1, 0, PCWSTR(data.as_ptr()), std::ptr::null_mut(), ready.as_raw()).ok().map_err(|e| e.to_string())
        }
    }
    pub fn resize(&self, h: HWND) {
        if let Some(c) = &*self.0.borrow() {
            let mut r = RECT::default();
            unsafe {
                let _ = GetClientRect(h, &mut r);
                let _ = c.SetBounds(r);
            }
        }
    }
    /// Keeps tips and other small windows of the page where they belong.
    pub fn moved(&self) {
        if let Some(c) = &*self.0.borrow() {
            let _ = unsafe { c.NotifyParentWindowPositionChanged() };
        }
    }
    pub fn focus(&self) {
        if let Some(c) = &*self.0.borrow() {
            let _ = unsafe { c.MoveFocus(COREWEBVIEW2_MOVE_FOCUS_REASON_PROGRAMMATIC) };
        }
    }
    pub fn visible(&self, on: bool) {
        if let Some(c) = &*self.0.borrow() {
            let _ = unsafe { c.SetIsVisible(on) };
        }
    }
    /// After another theme was chosen.
    pub fn background(&self) {
        if let Some(c) = &*self.0.borrow() {
            behind(c);
        }
    }
    /// Ends the browser processes behind the page and gives their memory back.
    pub fn close(&self) {
        if let Some(c) = self.0.borrow_mut().take() {
            let _ = unsafe { c.Close() };
        }
    }
}

/// What is seen before the page is: the colour of the theme from the first frame on, no white flash.
fn behind(c: &ICoreWebView2Controller) {
    let [r, g, b, _] = super::ui::frame()[0].0.to_le_bytes();
    if let Ok(c) = c.cast::<ICoreWebView2Controller2>() {
        let _ = unsafe { c.SetDefaultBackgroundColor(COREWEBVIEW2_COLOR { A: 255, R: r, G: g, B: b }) };
    }
}

unsafe fn dropped(a: &ICoreWebView2WebMessageReceivedEventArgs) -> windows::core::Result<Vec<PathBuf>> {
    unsafe {
        let l = a.cast::<ICoreWebView2WebMessageReceivedEventArgs2>()?.AdditionalObjects()?;
        let mut n = 0;
        l.Count(&mut n)?;
        (0..n)
            .map(|i| {
                let mut p = PWSTR::null();
                l.GetValueAtIndex(i)?.cast::<ICoreWebView2File>()?.Path(&mut p)?;
                let f = PathBuf::from(std::ffi::OsString::from_wide(p.as_wide()));
                CoTaskMemFree(Some(p.0 as *const _));
                Ok(f)
            })
            .collect()
    }
}

unsafe fn dress(h: HWND, c: ICoreWebView2Controller, url: &str, me: &Cell, news: Rc<dyn Fn(Page)>) -> windows::core::Result<()> {
    unsafe {
        let mut r = RECT::default();
        GetClientRect(h, &mut r)?;
        c.SetBounds(r)?;
        behind(&c);
        c.SetIsVisible(false)?;
        let v = c.CoreWebView2()?;
        let s = v.Settings()?;
        let _ = s.SetAreDevToolsEnabled(false);
        let _ = s.SetAreDefaultContextMenusEnabled(false);
        let _ = s.SetIsZoomControlEnabled(false);
        let _ = s.SetIsStatusBarEnabled(false);
        if let Ok(s) = s.cast::<ICoreWebView2Settings3>() {
            let _ = s.SetAreBrowserAcceleratorKeysEnabled(false);
        }
        if let Ok(s) = s.cast::<ICoreWebView2Settings5>() {
            let _ = s.SetIsPinchZoomEnabled(false);
        }
        // The page comes from this very program: no need to ask Microsoft about its address first.
        if let Ok(s) = s.cast::<ICoreWebView2Settings8>() {
            let _ = s.SetIsReputationCheckingRequired(false);
        }
        let mut t = 0;
        v.add_NewWindowRequested(&NewWindowRequestedEventHandler::create(Box::new(|_, a| a.map(|a| a.SetHandled(true)).unwrap_or(Ok(())))), &mut t)?;
        // Files that are dropped on the window. The page itself never learns where they are, it can only pass them on.
        v.add_WebMessageReceived(
            &WebMessageReceivedEventHandler::create(Box::new(|_, a| {
                if let Some(l) = a.and_then(|a| dropped(&a).ok()) {
                    super::shell::chosen(l);
                }
                Ok(())
            })),
            &mut t,
        )?;
        let (cell, tell) = (me.clone(), news.clone());
        v.add_NavigationCompleted(
            &NavigationCompletedEventHandler::create(Box::new(move |_, _| {
                let c = cell.borrow().clone();
                if let Some(c) = c {
                    let _ = c.SetIsVisible(true);
                }
                tell(Page::Shown);
                Ok(())
            })),
            &mut t,
        )?;
        v.add_ProcessFailed(
            &ProcessFailedEventHandler::create(Box::new(move |_, a| {
                let mut k = COREWEBVIEW2_PROCESS_FAILED_KIND_UNKNOWN_PROCESS_EXITED;
                a.ok_or(windows::core::Error::from(E_FAIL)).and_then(|a| a.ProcessFailedKind(&mut k))?;
                if k == COREWEBVIEW2_PROCESS_FAILED_KIND_BROWSER_PROCESS_EXITED || k == COREWEBVIEW2_PROCESS_FAILED_KIND_RENDER_PROCESS_EXITED {
                    news(Page::Failed(format!("process {}", k.0)));
                }
                Ok(())
            })),
            &mut t,
        )?;
        v.Navigate(&HSTRING::from(url))?;
        *me.borrow_mut() = Some(c);
        Ok(())
    }
}
