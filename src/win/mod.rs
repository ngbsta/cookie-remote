//! Everything that needs Windows.
mod capture;
mod clip;
mod crypt;
mod desk;
mod input;
mod media;
mod players;
mod shell;
mod smtc;
mod sound;
mod sys;
mod talk;
mod toast;
mod ui;
mod uia;
mod web;
mod wire;

pub use crate::geom::{Cursor, Monitor, News};
pub use capture::{cursor, cursor_image, shut, Capture};
pub use clip::{read as clip_read, write as clip_write};
pub use crypt::{lock, meet as p256_meet, pair as p256_pair, unlock};
pub use input::{button, keys, move_by, move_to, text, touch, touch_ready, wheel};
pub use desk::{barred, window, windows};
pub use media::Desk;
pub use shell::{fetch, in_cloud, open_shared, row, row_tip, set_row, thumb};
pub use sys::{addresses, autostart, boot, card_behind, card_of, clock, copy, firewall, fix_firewall, free_space, inbox, monitors, networks, open, pc_name, restart, seal, set_autostart, shut_down, sleep, system, system_lang, unseal};
pub use wire::Wire;
pub use ui::{came, language_changed, main, notify, pick_files, show_window, skin_changed, status_changed, window_seen};

use windows::core::{HSTRING, PCWSTR};
use windows::Win32::System::Registry::*;

/// Text for Windows: UTF-16 with a zero at the end.
pub fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain([0]).collect()
}

/// A registry key holding text values.
pub struct Reg(HKEY);
impl Reg {
    pub fn user(path: &str) -> Option<Reg> {
        Self::open(HKEY_CURRENT_USER, path, KEY_READ | KEY_WRITE)
    }
    /// The same, and made first if it is not there.
    pub fn make(path: &str) -> Option<Reg> {
        let mut k = HKEY::default();
        unsafe { RegCreateKeyW(HKEY_CURRENT_USER, &HSTRING::from(path), &mut k) }.is_ok().then_some(Reg(k))
    }
    pub fn open(root: HKEY, path: &str, sam: REG_SAM_FLAGS) -> Option<Reg> {
        let mut k = HKEY::default();
        unsafe { RegOpenKeyExW(root, &HSTRING::from(path), None, sam, &mut k) }.is_ok().then_some(Reg(k))
    }
    pub fn get(&self, name: &str) -> Option<String> {
        let mut b = [0u16; 2048];
        let mut n = size_of_val(&b) as u32;
        let r = unsafe { RegGetValueW(self.0, PCWSTR::null(), &HSTRING::from(name), RRF_RT_REG_SZ, None, Some(b.as_mut_ptr() as *mut _), Some(&mut n)) };
        r.is_ok().then(|| String::from_utf16_lossy(&b[..(n as usize / 2).saturating_sub(1)]))
    }
    pub fn number(&self, name: &str) -> Option<u32> {
        let (mut v, mut n) = (0u32, 4u32);
        unsafe { RegGetValueW(self.0, PCWSTR::null(), &HSTRING::from(name), RRF_RT_REG_DWORD, None, Some(&mut v as *mut _ as *mut _), Some(&mut n)) }.is_ok().then_some(v)
    }
    pub fn bytes(&self, name: &str) -> Option<Vec<u8>> {
        let mut b = [0u8; 64];
        let mut n = b.len() as u32;
        unsafe { RegGetValueW(self.0, PCWSTR::null(), &HSTRING::from(name), RRF_RT_REG_BINARY, None, Some(b.as_mut_ptr() as *mut _), Some(&mut n)) }.is_ok().then(|| b[..n as usize].to_vec())
    }
    pub fn set(&self, name: &str, v: &str) -> bool {
        let w = wide(v);
        self.put(name, REG_SZ, unsafe { std::slice::from_raw_parts(w.as_ptr() as *const u8, w.len() * 2) })
    }
    pub fn set_bytes(&self, name: &str, b: &[u8]) -> bool {
        self.put(name, REG_BINARY, b)
    }
    fn put(&self, name: &str, kind: REG_VALUE_TYPE, b: &[u8]) -> bool {
        unsafe { RegSetValueExW(self.0, &HSTRING::from(name), None, kind, Some(b)) }.is_ok()
    }
    /// Whether there is nothing in it, neither values nor other keys.
    pub fn empty(&self) -> bool {
        let (mut keys, mut values) = (0u32, 0u32);
        unsafe { RegQueryInfoKeyW(self.0, None, None, None, Some(&mut keys), None, None, Some(&mut values), None, None, None, None) }.is_ok() && keys + values == 0
    }
    pub fn delete(&self, name: &str) -> bool {
        unsafe { RegDeleteValueW(self.0, &HSTRING::from(name)) }.is_ok()
    }
}
impl Drop for Reg {
    fn drop(&mut self) {
        let _ = unsafe { RegCloseKey(self.0) };
    }
}

