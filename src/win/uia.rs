//! Reading what stands in the window of another program, the way screen readers do. Slow, so what was found once is remembered.
use super::talk;
use crate::title::clocks;
use std::time::{Duration, Instant};
use windows::core::Interface;
use windows::Win32::Foundation::{HWND, POINT, RECT};
use windows::Win32::Graphics::Gdi::ScreenToClient;
use windows::Win32::System::Com::{CoCreateInstance, CLSCTX_INPROC_SERVER};
use windows::Win32::System::Variant::VARIANT;
use windows::Win32::UI::Accessibility::*;
use windows::Win32::UI::WindowsAndMessaging::*;

/// The times in the window of one player: how far it is, how long it takes, and the bar that shows it.
pub struct Clock {
    ui: Option<IUIAutomation>,
    texts: Vec<IUIAutomationElement>,
    bar: Option<IUIAutomationElement>,
    looked: Option<Instant>,
}

impl Clock {
    pub fn new() -> Self {
        let ui: Option<IUIAutomation2> = unsafe { CoCreateInstance(&CUIAutomation8, None, CLSCTX_INPROC_SERVER) }.ok();
        if let Some(u) = &ui {
            unsafe {
                let _ = u.SetConnectionTimeout(300);
                let _ = u.SetTransactionTimeout(300);
            }
        }
        Clock { ui: ui.and_then(|u| u.cast().ok()), texts: Vec::new(), bar: None, looked: None }
    }
    /// Position and length in milliseconds. A player that shows the time left instead of the length is understood too.
    pub fn read(&mut self, h: HWND) -> Option<(i64, i64)> {
        if let Some(t) = self.times() {
            return Some(t);
        }
        if self.looked.is_none_or(|t| t.elapsed() > Duration::from_secs(3)) {
            self.looked = Some(Instant::now());
            self.find(h);
            return self.times();
        }
        None
    }
    fn times(&self) -> Option<(i64, i64)> {
        let mut l = Vec::new();
        for e in &self.texts {
            l.extend(clocks(&unsafe { e.CurrentName() }.ok()?.to_string()));
        }
        match l[..] {
            [(false, a), (false, b), ..] => Some((a.min(b), a.max(b))),
            // The time left has a minus in front.
            [(false, a), (true, b), ..] | [(true, b), (false, a), ..] => Some((a, a + b)),
            _ => None,
        }
    }
    fn find(&mut self, h: HWND) {
        self.texts.clear();
        self.bar = None;
        let look = |kind: UIA_CONTROLTYPE_ID| unsafe {
            let ui = self.ui.as_ref()?;
            let c = ui.CreatePropertyCondition(UIA_ControlTypePropertyId, &VARIANT::from(kind.0)).ok()?;
            let l = ui.ElementFromHandle(h).ok()?.FindAll(TreeScope_Descendants, &c).ok()?;
            Some((0..l.Length().unwrap_or(0)).filter_map(|i| l.GetElement(i).ok()).collect::<Vec<_>>())
        };
        for kind in [UIA_TextControlTypeId, UIA_EditControlTypeId] {
            let l = look(kind).unwrap_or_default();
            self.texts.extend(l.into_iter().filter(|e| unsafe { e.CurrentName() }.is_ok_and(|n| !clocks(&n.to_string()).is_empty())).take(3));
        }
        // The longest bar of all is the one for the time.
        let wide = |e: &IUIAutomationElement| unsafe { e.CurrentBoundingRectangle() }.map(|r| r.right - r.left).unwrap_or(0);
        self.bar = look(UIA_SliderControlTypeId).unwrap_or_default().into_iter().max_by_key(wide).filter(|e| wide(e) > 100);
    }
    /// Where the bar is right now. None if it cannot be seen, as in full screen.
    fn bar(&self) -> Option<RECT> {
        let b = self.bar.as_ref()?;
        unsafe { b.CurrentBoundingRectangle().ok().filter(|r| r.right - r.left > 100 && !b.CurrentIsOffscreen().is_ok_and(|o| o.as_bool())) }
    }
    /// Takes the bar to a place: sets it close by and lets one notch of the wheel do the last step, because only that moves the film.
    pub fn seek(&mut self, h: HWND, to: i64, dur: i64, notch: i64) -> bool {
        let Some(r) = self.bar().filter(|_| dur > notch * 2) else { return false };
        let set = |v: f64| unsafe {
            let p: IUIAutomationRangeValuePattern = self.bar.as_ref()?.GetCurrentPatternAs(UIA_RangeValuePatternId).ok()?;
            let (a, b) = (p.CurrentMinimum().ok()?, p.CurrentMaximum().ok()?);
            p.SetValue(a + (b - a) * v.clamp(0.0, 1.0)).ok()
        };
        let up = to >= notch;
        if set((if up { to - notch } else { to + notch }) as f64 / dur as f64).is_none() {
            return false;
        }
        wheel(h, WM_MOUSEWHEEL, if up { 1 } else { -1 }, (r.left + r.right) / 2, (r.top + r.bottom) / 2)
    }
}

/// One notch of the mouse wheel at a place of the screen, for this window only and without moving the pointer.
pub fn wheel(h: HWND, msg: u32, notches: i32, x: i32, y: i32) -> bool {
    talk::post(h, msg, ((notches * 120) as u16 as usize) << 16, ((y as u16 as u32) << 16 | x as u16 as u32) as i32 as isize)
}
/// The middle of a window on the screen.
pub fn middle(h: HWND) -> (i32, i32) {
    let mut r = RECT::default();
    let _ = unsafe { GetWindowRect(h, &mut r) };
    ((r.left + r.right) / 2, (r.top + r.bottom) / 2)
}
#[allow(dead_code)]
pub fn inside(h: HWND, x: i32, y: i32) -> (i32, i32) {
    let mut p = POINT { x, y };
    let _ = unsafe { ScreenToClient(h, &mut p) };
    (p.x, p.y)
}
