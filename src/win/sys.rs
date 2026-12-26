//! Questions to Windows that are not about input: monitors, network, folders, power, startup, clipboard, firewall.
use super::Reg;
use crate::app::{app, NAME};
use crate::before;
use crate::geom::Monitor;
use crate::util::Lock;
use std::net::Ipv4Addr;
use std::path::{Path, PathBuf};
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, Instant};
use windows::core::{Interface, BOOL, GUID, HSTRING, PCWSTR, PWSTR};
use windows::Win32::Devices::Display::*;
use windows::Win32::Foundation::*;
use windows::Win32::Globalization::GetUserDefaultUILanguage;
use windows::Win32::Graphics::Gdi::*;
use windows::Win32::NetworkManagement::IpHelper::*;
use windows::Win32::NetworkManagement::Ndis::IfOperStatusUp;
use windows::Win32::NetworkManagement::WindowsFirewall::*;
use windows::Win32::Networking::WinSock::{AF_INET, AF_INET6, SOCKADDR, SOCKADDR_IN};
use windows::Win32::Security::Cryptography::*;
use windows::Win32::Security::*;
use windows::Win32::Storage::FileSystem::GetDiskFreeSpaceExW;
use windows::Win32::System::Com::*;
use windows::Win32::System::Diagnostics::Debug::{SetUnhandledExceptionFilter, EXCEPTION_POINTERS};
use windows::Win32::System::LibraryLoader::*;
use windows::Win32::System::Ole::IEnumVARIANT;
use windows::Win32::System::Power::SetSuspendState;
use windows::Win32::System::Registry::{HKEY_LOCAL_MACHINE, KEY_READ};
use windows::Win32::System::Shutdown::*;
use windows::Win32::System::SystemInformation::*;
use windows::Win32::System::Threading::*;
use windows::Win32::System::Variant::VARIANT;
use windows::Win32::UI::Shell::Common::ITEMIDLIST;
use windows::Win32::UI::Shell::*;
use windows::Win32::UI::WindowsAndMessaging::*;

pub fn system_lang() -> &'static str {
    crate::lang::from_windows(unsafe { GetUserDefaultUILanguage() })
}

pub fn pc_name() -> String {
    static N: OnceLock<String> = OnceLock::new();
    N.get_or_init(|| {
        let mut b = [0u16; 256];
        let mut n = b.len() as u32;
        unsafe { GetComputerNameExW(ComputerNamePhysicalDnsHostname, Some(PWSTR(b.as_mut_ptr())), &mut n) }.map(|_| String::from_utf16_lossy(&b[..n as usize])).unwrap_or_default()
    })
    .clone()
}

/// Which Windows this is: "Windows 11 24H2, build 26100.2605".
pub fn system() -> String {
    let k = super::Reg::open(HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", KEY_READ);
    let text = |n: &str| k.as_ref().and_then(|k| k.get(n)).unwrap_or_default();
    let build = text("CurrentBuild");
    // It still calls itself 10 there.
    let name = text("ProductName");
    let name = if build.parse::<u32>().unwrap_or(0) >= 22000 { name.replace("Windows 10", "Windows 11") } else { name };
    format!("{name} {}, build {build}.{}", text("DisplayVersion"), k.and_then(|k| k.number("UBR")).unwrap_or(0))
}
/// The time as people read it, for the log.
pub fn clock() -> String {
    let t = unsafe { GetLocalTime() };
    format!("{}-{:02}-{:02} {:02}:{:02}:{:02}.{:03}", t.wYear, t.wMonth, t.wDay, t.wHour, t.wMinute, t.wSecond, t.wMilliseconds)
}
/// Shows a file in its folder.
pub fn show_file(f: &Path) {
    show_files(f.parent().unwrap_or(f), &[&f.file_name().unwrap_or_default().to_string_lossy()]);
}
/// Opens a folder with these files in it selected. Those that are not there any more are left out, and if none is left it is only the folder.
pub fn show_files(folder: &Path, names: &[&str]) {
    let id = |p: &Path| {
        let mut i: *mut ITEMIDLIST = std::ptr::null_mut();
        unsafe { SHParseDisplayName(&HSTRING::from(p.as_os_str()), None, &mut i, 0, None) }.is_ok().then_some(i)
    };
    unsafe {
        let _ = CoInitializeEx(None, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE);
        super::input::nothing();
        let _ = AllowSetForegroundWindow(ASFW_ANY);
        let whole: Vec<*mut ITEMIDLIST> = names.iter().map(|n| folder.join(n)).filter(|p| p.is_file()).filter_map(|p| id(&p)).collect();
        // The Explorer wants to hear of each one as it is called inside the folder.
        let l: Vec<*const ITEMIDLIST> = whole.iter().map(|i| ILFindLastID(*i) as *const _).collect();
        let at = id(folder).filter(|_| !l.is_empty());
        let done = at.is_some_and(|f| SHOpenFolderAndSelectItems(f, Some(&l), 0).is_ok());
        for i in whole.into_iter().chain(at) {
            ILFree(Some(i));
        }
        if !done {
            open(&folder.to_string_lossy());
        }
    }
}
/// If the program itself breaks and not only one of its threads, the log says where.
pub fn on_crash() {
    unsafe extern "system" fn last(e: *const EXCEPTION_POINTERS) -> i32 {
        unsafe {
            if let Some(r) = e.as_ref().and_then(|e| e.ExceptionRecord.as_ref()) {
                let mut m = HMODULE::default();
                let _ = GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, PCWSTR(r.ExceptionAddress as *const u16), &mut m);
                let mut b = [0u16; 300];
                let n = if m.is_invalid() { 0 } else { GetModuleFileNameW(Some(m), &mut b) as usize };
                let name = if n > 0 { String::from_utf16_lossy(&b[..n]) } else { "nothing".into() };
                crate::log::crash(&format!("{:#x} in {} at {:#x}", r.ExceptionCode.0, name.rsplit('\\').next().unwrap_or(""), (r.ExceptionAddress as usize).wrapping_sub(m.0 as usize)));
            }
        }
        0
    }
    unsafe {
        SetUnhandledExceptionFilter(Some(last));
    }
}

// ---- monitors ----

static MONS: Mutex<Option<(Instant, Vec<Monitor>)>> = Mutex::new(None);

pub fn monitors_changed() {
    *MONS.get() = None;
}

pub fn monitors() -> Vec<Monitor> {
    let mut c = MONS.get();
    if let Some((t, m)) = &*c {
        if t.elapsed() < Duration::from_secs(5) && !m.is_empty() {
            return m.clone();
        }
    }
    let m = list_monitors();
    *c = Some((Instant::now(), m.clone()));
    m
}

fn list_monitors() -> Vec<Monitor> {
    unsafe extern "system" fn each(h: HMONITOR, _: HDC, _: *mut RECT, p: LPARAM) -> BOOL {
        let mut i = MONITORINFOEXW::default();
        i.monitorInfo.cbSize = size_of::<MONITORINFOEXW>() as u32;
        if unsafe { GetMonitorInfoW(h, &mut i as *mut _ as *mut MONITORINFO) }.as_bool() {
            let r = i.monitorInfo.rcMonitor;
            let dev = String::from_utf16_lossy(&i.szDevice[..i.szDevice.iter().position(|c| *c == 0).unwrap_or(0)]);
            let v = unsafe { &mut *(p.0 as *mut Vec<(String, Monitor)>) };
            v.push((dev, Monitor { x: r.left, y: r.top, w: r.right - r.left, h: r.bottom - r.top, name: String::new(), main: i.monitorInfo.dwFlags & 1 != 0 }));
        }
        BOOL(1)
    }
    let mut v: Vec<(String, Monitor)> = Vec::new();
    unsafe {
        let _ = EnumDisplayMonitors(None, None, Some(each), LPARAM(&mut v as *mut _ as isize));
    }
    let names = monitor_names();
    v.sort_by_key(|(_, m)| (!m.main, m.x, m.y));
    v.into_iter()
        .map(|(d, mut m)| {
            m.name = names.iter().find(|n| n.0 == d).map(|n| n.1.clone()).unwrap_or_default();
            m
        })
        .collect()
}

/// Names people know ("SAMSUNG"), keyed by the device name Windows uses inside.
fn monitor_names() -> Vec<(String, String)> {
    let text = |b: &[u16]| String::from_utf16_lossy(&b[..b.iter().position(|c| *c == 0).unwrap_or(b.len())]);
    unsafe {
        let (mut np, mut nm) = (0, 0);
        if GetDisplayConfigBufferSizes(QDC_ONLY_ACTIVE_PATHS, &mut np, &mut nm).is_err() {
            return Vec::new();
        }
        let mut p = vec![DISPLAYCONFIG_PATH_INFO::default(); np as usize];
        let mut m = vec![DISPLAYCONFIG_MODE_INFO::default(); nm as usize];
        if QueryDisplayConfig(QDC_ONLY_ACTIVE_PATHS, &mut np, p.as_mut_ptr(), &mut nm, m.as_mut_ptr(), None).is_err() {
            return Vec::new();
        }
        p[..np as usize]
            .iter()
            .filter_map(|p| {
                let mut s = DISPLAYCONFIG_SOURCE_DEVICE_NAME::default();
                s.header = DISPLAYCONFIG_DEVICE_INFO_HEADER { r#type: DISPLAYCONFIG_DEVICE_INFO_GET_SOURCE_NAME, size: size_of_val(&s) as u32, adapterId: p.sourceInfo.adapterId, id: p.sourceInfo.id };
                let mut t = DISPLAYCONFIG_TARGET_DEVICE_NAME::default();
                t.header = DISPLAYCONFIG_DEVICE_INFO_HEADER { r#type: DISPLAYCONFIG_DEVICE_INFO_GET_TARGET_NAME, size: size_of_val(&t) as u32, adapterId: p.targetInfo.adapterId, id: p.targetInfo.id };
                (DisplayConfigGetDeviceInfo(&mut s.header) == 0 && DisplayConfigGetDeviceInfo(&mut t.header) == 0).then(|| (text(&s.viewGdiDeviceName), text(&t.monitorFriendlyDeviceName).trim().to_string()))
            })
            .collect()
    }
}

// ---- network ----

/// One of our addresses, and what it belongs to.
struct Adapter {
    ip: Ipv4Addr,
    gateway: Option<Ipv4Addr>,
    /// A VPN, or a network that only exists inside this PC.
    fake: bool,
    metric: u32,
}
fn four(s: *const SOCKADDR) -> Option<Ipv4Addr> {
    let s = unsafe { (s as *const SOCKADDR_IN).as_ref() }.filter(|s| s.sin_family == AF_INET)?;
    Some(Ipv4Addr::from(u32::from_be(unsafe { s.sin_addr.S_un.S_addr })))
}
fn adapters() -> Vec<Adapter> {
    let mut size = 32 << 10;
    for _ in 0..3 {
        let mut b = vec![0u64; size as usize / 8 + 1];
        let r = unsafe { GetAdaptersAddresses(AF_INET.0 as u32, GAA_FLAG_INCLUDE_GATEWAYS | GAA_FLAG_SKIP_ANYCAST | GAA_FLAG_SKIP_MULTICAST | GAA_FLAG_SKIP_DNS_SERVER, None, Some(b.as_mut_ptr() as *mut _), &mut size) };
        if r == ERROR_BUFFER_OVERFLOW.0 {
            continue;
        }
        if r != 0 {
            break;
        }
        let mut v = Vec::new();
        let mut a = b.as_ptr() as *const IP_ADAPTER_ADDRESSES_LH;
        while let Some(x) = unsafe { a.as_ref() } {
            a = x.Next;
            if x.OperStatus != IfOperStatusUp || matches!(x.IfType, 24 | 131) {
                continue;
            }
            let d = unsafe { x.Description.to_string() }.unwrap_or_default().to_lowercase();
            let fake = ["virtual", "hyper-v", "vmware", "vpn", "tap-", "wsl", "wireguard", "tailscale", "bluetooth"].iter().any(|w| d.contains(w));
            let gateway = unsafe { x.FirstGatewayAddress.as_ref() }.and_then(|g| four(g.Address.lpSockaddr));
            let mut u = x.FirstUnicastAddress;
            while let Some(y) = unsafe { u.as_ref() } {
                u = y.Next;
                if let Some(ip) = four(y.Address.lpSockaddr).filter(|ip| ip.is_private() || ip.is_link_local()) {
                    v.push(Adapter { ip, gateway, fake, metric: x.Ipv4Metric });
                }
            }
        }
        return v;
    }
    Vec::new()
}
/// Addresses other devices at home can reach, the real network card first and virtual ones last.
pub fn addresses() -> Vec<Ipv4Addr> {
    let mut v = adapters();
    v.sort_by_key(|a| (a.ip.is_link_local() || a.gateway.is_none(), a.fake, a.metric, a.ip));
    let mut l: Vec<Ipv4Addr> = v.into_iter().map(|a| a.ip).collect();
    l.dedup();
    l
}
/// The real networks we are on: our address there, and the network card of the router if it answers.
pub fn networks() -> Vec<(Ipv4Addr, Option<String>)> {
    adapters().into_iter().filter(|a| !a.fake).filter_map(|a| Some((a.ip, card_of(a.gateway?.into())))).collect()
}

/// The network card a phone answers with, as a name for it that lasts longer than its address. None if it is not on the same network.
pub fn card_of(ip: std::net::IpAddr) -> Option<String> {
    let std::net::IpAddr::V4(ip) = ip else { return None };
    if ip.is_loopback() {
        return None;
    }
    let mut b = [0u8; 8];
    let mut n = b.len() as u32;
    let r = unsafe { SendARP(u32::from_ne_bytes(ip.octets()), 0, b.as_mut_ptr() as *mut _, &mut n) };
    (r == 0 && n >= 6 && b[..6] != [0; 6]).then(|| crate::util::hex(&b[..6]))
}
/// The same for an address of either kind. Those of the long kind are only looked up: whoever is speaking with us is known already.
pub fn card_behind(ip: std::net::IpAddr) -> Option<String> {
    let std::net::IpAddr::V6(ip) = ip else { return card_of(ip) };
    unsafe {
        let mut t: *mut MIB_IPNET_TABLE2 = std::ptr::null_mut();
        GetIpNetTable2(AF_INET6, &mut t).ok().ok()?;
        let l = std::slice::from_raw_parts((*t).Table.as_ptr(), (*t).NumEntries as usize);
        let card = l.iter().find(|r| r.Address.Ipv6.sin6_addr.u.Byte == ip.octets() && r.PhysicalAddressLength >= 6 && r.PhysicalAddress[..6] != [0; 6]).map(|r| crate::util::hex(&r.PhysicalAddress[..6]));
        FreeMibTable(t as *const _);
        card
    }
}

// ---- keys ----

/// Covers a text so that only this user can read it again, on this PC. Empty if Windows refuses: then it is kept for as long as we run.
pub fn seal(s: &str) -> String {
    let i = CRYPT_INTEGER_BLOB { cbData: s.len() as u32, pbData: s.as_ptr() as *mut u8 };
    let mut o = CRYPT_INTEGER_BLOB::default();
    unsafe { CryptProtectData(&i, windows::core::w!("Cookimote"), None, None, None, CRYPTPROTECT_UI_FORBIDDEN, &mut o) }.map(|_| crate::util::hex(&taken(o))).unwrap_or_default()
}
pub fn unseal(s: &str) -> Option<String> {
    let b = crate::util::unhex(s).filter(|b| !b.is_empty())?;
    let i = CRYPT_INTEGER_BLOB { cbData: b.len() as u32, pbData: b.as_ptr() as *mut u8 };
    let mut o = CRYPT_INTEGER_BLOB::default();
    unsafe { CryptUnprotectData(&i, None, None, None, None, CRYPTPROTECT_UI_FORBIDDEN, &mut o) }.ok()?;
    String::from_utf8(taken(o)).ok()
}
fn taken(o: CRYPT_INTEGER_BLOB) -> Vec<u8> {
    unsafe {
        let v = std::slice::from_raw_parts(o.pbData, o.cbData as usize).to_vec();
        let _ = LocalFree(Some(HLOCAL(o.pbData as *mut _)));
        v
    }
}

// ---- folders, files, programs ----

pub fn folder(id: &GUID) -> PathBuf {
    unsafe {
        SHGetKnownFolderPath(id, KF_FLAG_DEFAULT, None)
            .map(|p| {
                let s = p.to_string().unwrap_or_default();
                CoTaskMemFree(Some(p.0 as *const _));
                PathBuf::from(s)
            })
            .unwrap_or_else(|_| std::env::temp_dir())
    }
}
pub fn inbox() -> PathBuf {
    folder(&FOLDERID_Downloads).join(NAME)
}
pub fn free_space(p: &Path) -> Option<u64> {
    let p = p.ancestors().find(|p| p.is_dir())?;
    let mut n = 0u64;
    unsafe { GetDiskFreeSpaceExW(&HSTRING::from(p.as_os_str()), Some(&mut n), None, None) }.ok().map(|_| n)
}

/// Opens a web address, a program, a folder or something like steam://open/main, the way a double click would.
pub fn open(target: &str) -> bool {
    let t = crate::util::address(target);
    super::input::nothing();
    unsafe {
        // Some of the programs Windows may hand this to need it.
        let _ = CoInitializeEx(None, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE);
        let _ = AllowSetForegroundWindow(ASFW_ANY);
        ShellExecuteW(None, windows::core::w!("open"), &HSTRING::from(t), None, None, SW_SHOWNORMAL).0 as isize > 32
    }
}

pub fn copy(s: &str) -> bool {
    super::clip::write(&crate::clip::Content::Text(s.into()))
}

// ---- power ----

fn may_shut_down() {
    unsafe {
        let mut t = HANDLE::default();
        if OpenProcessToken(GetCurrentProcess(), TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, &mut t).is_ok() {
            let mut p = TOKEN_PRIVILEGES { PrivilegeCount: 1, ..Default::default() };
            p.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED;
            if LookupPrivilegeValueW(None, SE_SHUTDOWN_NAME, &mut p.Privileges[0].Luid).is_ok() {
                let _ = AdjustTokenPrivileges(t, false, Some(&p), 0, None, None);
            }
            let _ = CloseHandle(t);
        }
    }
}
pub fn sleep() -> bool {
    may_shut_down();
    unsafe { SetSuspendState(false, false, false) }
}
/// Never forces programs to close: with unsaved work Windows asks first and the PC stays on.
fn leave_windows(how: EXIT_WINDOWS_FLAGS) -> bool {
    may_shut_down();
    unsafe { ExitWindowsEx(how, SHTDN_REASON_MAJOR_OTHER | SHTDN_REASON_MINOR_OTHER | SHTDN_REASON_FLAG_PLANNED) }.is_ok()
}
pub fn shut_down() -> bool {
    leave_windows(EWX_SHUTDOWN | EWX_POWEROFF | EXIT_WINDOWS_FLAGS(0x0040_0000))
}
pub fn restart() -> bool {
    leave_windows(EWX_REBOOT)
}
/// What would keep phones out after a restart until somebody comes to the PC: "hand" if this program is not started with Windows,
/// "ask" if Windows may want a password first. Only one that signs in by itself is sure not to.
pub fn boot() -> &'static str {
    const LOGON: &str = "SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Winlogon";
    let alone = Reg::open(windows::Win32::System::Registry::HKEY_LOCAL_MACHINE, LOGON, windows::Win32::System::Registry::KEY_READ).and_then(|r| r.get("AutoAdminLogon")).is_some_and(|v| v.trim() == "1");
    if !autostart() { "hand" } else if alone { "" } else { "ask" }
}

// ---- start with Windows ----

const RUN: &str = "Software\\Microsoft\\Windows\\CurrentVersion\\Run";
fn run_line() -> String {
    format!("\"{}\" --tray", std::env::current_exe().unwrap_or_default().display())
}
/// Task Manager has a switch of its own for every program that starts with Windows. An odd first byte means it is off there.
const SWITCH: &str = "Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\StartupApproved\\Run";
pub fn autostart() -> bool {
    Reg::user(RUN).and_then(|r| r.get(NAME)).is_some() && !Reg::user(SWITCH).and_then(|r| r.bytes(NAME)).is_some_and(|b| b.first().is_some_and(|b| b & 1 == 1))
}
pub fn set_autostart(on: bool) -> bool {
    if let Some(r) = Reg::user(SWITCH) {
        r.delete(NAME);
    }
    if on { Reg::make(RUN).is_some_and(|r| r.set(NAME, &run_line())) } else { Reg::user(RUN).is_none_or(|r| r.delete(NAME)) || !autostart() }
}
/// What Windows keeps under the name that this program had before 3.0.
pub fn take_over() {
    let switch = Reg::user(SWITCH);
    if let Some(run) = Reg::user(RUN).filter(|r| r.get(before::NAME).is_some()) {
        if run.get(NAME).is_none() {
            // Whoever has switched it off in Task Manager does not find it switched on again.
            if let Some((s, b)) = switch.as_ref().and_then(|s| Some((s, s.bytes(before::NAME)?))) {
                s.set_bytes(NAME, &b);
            }
            run.set(NAME, &run_line());
        }
        run.delete(before::NAME);
    }
    if let Some(s) = switch {
        s.delete(before::NAME);
    }
    // Only what the browser in the window kept there. It may still hold on to it for a moment.
    let old = folder(&FOLDERID_LocalAppData).join(before::NAME);
    if old.is_dir() {
        let _ = std::thread::Builder::new().name("old-cache".into()).spawn(move || {
            std::thread::sleep(Duration::from_secs(8));
            let _ = std::fs::remove_dir_all(old.join("WebView"));
            let _ = std::fs::remove_dir(old);
        });
    }
}
/// The exe may have been moved since: point the entry at where it is now.
pub fn refresh_autostart() {
    if let Some(r) = Reg::user(RUN) {
        if r.get(NAME).is_some_and(|v| v != run_line()) {
            r.set(NAME, &run_line());
        }
    }
}

// ---- firewall ----

static WALL: Mutex<Option<(Instant, String)>> = Mutex::new(None);

/// "ok", "blocked" (Windows was told to keep phones out), "closed" (nobody has told it anything yet, which keeps them out as well)
/// or "unknown". Slow, so it is looked up in the background, and as long as something is wrong again and again: it may be allowed at any moment.
pub fn firewall() -> String {
    let mut w = WALL.get();
    let fresh = w.as_ref().is_some_and(|x| x.0.elapsed() < Duration::from_secs(20));
    let now = w.as_ref().map(|x| x.1.clone()).unwrap_or_else(|| "unknown".into());
    if !fresh && app().sessions.get().is_empty() {
        *w = Some((Instant::now(), now.clone()));
        let _ = std::thread::Builder::new().name("firewall".into()).spawn(|| loop {
            let s = unsafe { look_at_firewall() }.unwrap_or("unknown");
            let old = WALL.get().replace((Instant::now(), s.into()));
            if old.is_none_or(|o| o.1 != s) {
                app().windows_changed();
            }
            if matches!(s, "ok" | "unknown") || app().windows.get().is_empty() || !app().sessions.get().is_empty() {
                break;
            }
            std::thread::sleep(Duration::from_secs(3));
        });
    }
    now
}

unsafe fn look_at_firewall() -> windows::core::Result<&'static str> {
    unsafe {
        let _ = CoInitializeEx(None, COINIT_MULTITHREADED);
        let p: INetFwPolicy2 = CoCreateInstance(&NetFwPolicy2, None, CLSCTX_ALL)?;
        let profiles = p.CurrentProfileTypes()?;
        if !p.get_FirewallEnabled(NET_FW_PROFILE_TYPE2(profiles & -profiles))?.as_bool() {
            return Ok("ok");
        }
        let (mut allow, mut block) = (false, false);
        for r in rules_of(&p.Rules()?, &std::env::current_exe().unwrap_or_default())? {
            if r.Enabled()?.as_bool() && r.Profiles()? & profiles != 0 {
                if r.Action()? == NET_FW_ACTION_BLOCK { block = true } else { allow = true }
            }
        }
        // Without a rule nobody gets in. Windows asks about that by itself, but only once for every exe, and some have switched that off.
        let shut = p.get_DefaultInboundAction(NET_FW_PROFILE_TYPE2(profiles & -profiles))? == NET_FW_ACTION_BLOCK;
        Ok(if block { "blocked" } else if allow || !shut { "ok" } else { "closed" })
    }
}

/// Asks Windows (with its own permission window) to let the phone in, from this network only. Changing the firewall needs
/// an administrator, so this program is started once more for just that, see `allow_phones`.
pub fn fix_firewall() {
    let exe = std::env::current_exe().unwrap_or_default();
    unsafe {
        ShellExecuteW(None, windows::core::w!("runas"), &HSTRING::from(exe.as_os_str()), &HSTRING::from(ALLOW), None, SW_SHOWNORMAL);
    }
    let _ = std::thread::Builder::new().spawn(|| {
        for _ in 0..4 {
            std::thread::sleep(Duration::from_secs(2));
            *WALL.get() = None;
            app().windows_changed();
        }
    });
}
pub const ALLOW: &str = "--allow-phones";

/// Runs with an administrator's rights and ends at once: rules that keep this program from being reached are switched off
/// (Windows makes one when its first question is answered with no), and one rule lets devices of the same network in.
pub fn allow_phones() -> windows::core::Result<()> {
    unsafe {
        let _ = CoInitializeEx(None, COINIT_MULTITHREADED);
        let p: INetFwPolicy2 = CoCreateInstance(&NetFwPolicy2, None, CLSCTX_ALL)?;
        let rules = p.Rules()?;
        let exe = std::env::current_exe().unwrap_or_default();
        let mut have = false;
        // The rules of a version with the old name, once its exe is gone.
        for (r, a) in all_rules(&rules)? {
            if r.Name()? == before::NAME && a.ends_with("cookie remote.exe") && !Path::new(&a).exists() {
                rules.Remove(&before::NAME.into())?;
            }
        }
        for r in rules_of(&rules, &exe)? {
            if r.Action()? == NET_FW_ACTION_BLOCK {
                r.SetEnabled(VARIANT_FALSE)?;
            } else if r.Name()? == NAME {
                r.SetEnabled(VARIANT_TRUE)?;
                have = true;
            }
        }
        if have {
            return Ok(());
        }
        let r: INetFwRule = CoCreateInstance(&NetFwRule, None, CLSCTX_ALL)?;
        r.SetName(&NAME.into())?;
        r.SetDescription(&"Lets phones on the same network reach Cookimote.".into())?;
        r.SetApplicationName(&exe.to_string_lossy().as_ref().into())?;
        r.SetDirection(NET_FW_RULE_DIR_IN)?;
        r.SetAction(NET_FW_ACTION_ALLOW)?;
        r.SetRemoteAddresses(&"LocalSubnet".into())?;
        r.SetProfiles(NET_FW_PROFILE2_ALL.0)?;
        r.SetEnabled(VARIANT_TRUE)?;
        rules.Add(&r)
    }
}
/// The incoming rules that are about this exe.
unsafe fn rules_of(rules: &INetFwRules, exe: &Path) -> windows::core::Result<Vec<INetFwRule>> {
    let me = exe.to_string_lossy().to_lowercase();
    Ok(unsafe { all_rules(rules) }?.into_iter().filter(|r| r.1 == me).map(|r| r.0).collect())
}
/// Every incoming rule about a program, and that program.
unsafe fn all_rules(rules: &INetFwRules) -> windows::core::Result<Vec<(INetFwRule, String)>> {
    let mut l = Vec::new();
    unsafe {
        let e: IEnumVARIANT = rules._NewEnum()?.cast()?;
        loop {
            let mut v = [VARIANT::default()];
            let mut n = 0;
            if e.Next(&mut v, &mut n).is_err() || n == 0 {
                return Ok(l);
            }
            let Ok(r) = windows::Win32::System::Com::IDispatch::try_from(&v[0]).and_then(|d| d.cast::<INetFwRule>()) else { continue };
            if let Ok(a) = r.ApplicationName().map(|a| a.to_string().to_lowercase()).and_then(|a| Ok((a, r.Direction()? == NET_FW_RULE_DIR_IN))) {
                if a.1 && !a.0.is_empty() {
                    l.push((r, a.0));
                }
            }
        }
    }
}
