//! How loud the PC is, where its sound goes, and how loud every single program is.
use super::desk;
use crate::media::{Cmd, Program, Volume};
use std::time::{Duration, Instant};
use windows::core::{Interface, IUnknown, IUnknown_Vtbl, GUID, HRESULT, HSTRING, PCWSTR};
use windows::Win32::Devices::FunctionDiscovery::PKEY_Device_FriendlyName;
use windows::Win32::Foundation::S_OK;
use windows::Win32::Media::Audio::Endpoints::IAudioEndpointVolume;
use windows::Win32::Media::Audio::*;
use windows::Win32::System::Com::{CoCreateInstance, CoTaskMemFree, CLSCTX_ALL, STGM_READ};
use windows::Win32::System::Variant::VT_LPWSTR;

/// Windows has no documented way to choose the sound output. This is what its own settings use, unchanged since Windows 7.
#[windows_core::interface("f8679f50-850a-41cf-9c72-430f290290c8")]
unsafe trait IPolicyConfig: IUnknown {
    fn m0(&self) -> HRESULT;
    fn m1(&self) -> HRESULT;
    fn m2(&self) -> HRESULT;
    fn m3(&self) -> HRESULT;
    fn m4(&self) -> HRESULT;
    fn m5(&self) -> HRESULT;
    fn m6(&self) -> HRESULT;
    fn m7(&self) -> HRESULT;
    fn m8(&self) -> HRESULT;
    fn m9(&self) -> HRESULT;
    fn set_default(&self, id: PCWSTR, role: i32) -> HRESULT;
}
const POLICY: GUID = GUID::from_u128(0x870af99c_171d_4f9e_af0d_e63df40c2bc9);

unsafe fn id_of(d: &IMMDevice) -> Option<String> {
    unsafe {
        let p = d.GetId().ok()?;
        let id = p.to_string().unwrap_or_default();
        CoTaskMemFree(Some(p.0 as *const _));
        Some(id)
    }
}
unsafe fn name_of(d: &IMMDevice) -> String {
    unsafe { d.OpenPropertyStore(STGM_READ).and_then(|s| s.GetValue(&PKEY_Device_FriendlyName)).ok().filter(|v| v.Anonymous.Anonymous.vt == VT_LPWSTR).and_then(|v| v.Anonymous.Anonymous.Anonymous.pwszVal.to_string().ok()).unwrap_or_default() }
}

/// One program in Windows' mixer. It can have several voices there, on several outputs.
pub struct Voice {
    pub pid: u32,
    /// The whole path of its program. Empty for the sounds Windows makes itself.
    pub path: String,
    /// It is making a sound at this moment, or at least holds the line open.
    pub on: bool,
    volume: ISimpleAudioVolume,
}

pub struct Sound {
    ends: Option<IMMDeviceEnumerator>,
    out: Option<(String, IAudioEndpointVolume, String)>,
    /// The mixer of every output, and when they were looked up.
    mixers: (Option<Instant>, Vec<IAudioSessionManager2>),
}

impl Sound {
    pub fn new() -> Self {
        Sound { ends: unsafe { CoCreateInstance(&MMDeviceEnumerator, None, CLSCTX_ALL) }.ok(), out: None, mixers: (None, Vec::new()) }
    }

    fn devices(&self) -> Vec<IMMDevice> {
        let list = || unsafe {
            let l = self.ends.as_ref()?.EnumAudioEndpoints(eRender, DEVICE_STATE_ACTIVE).ok()?;
            Some((0..l.GetCount().ok()?).filter_map(|i| l.Item(i).ok()).collect())
        };
        list().unwrap_or_default()
    }
    /// Id and name of every output that is plugged in, and the id of the one in use.
    pub fn outputs(&mut self) -> (Vec<(String, String)>, String) {
        let cur = self.output().map(|o| o.0.clone()).unwrap_or_default();
        (self.devices().iter().filter_map(|d| unsafe { Some((id_of(d)?, name_of(d))) }).collect(), cur)
    }
    fn choose(&mut self, id: &str) -> bool {
        // Only something from the list: whatever else a phone sends never gets as far as Windows' settings.
        if !self.outputs().0.iter().any(|o| o.0 == id) {
            return false;
        }
        let w = HSTRING::from(id);
        unsafe {
            let Ok(p) = CoCreateInstance::<_, IPolicyConfig>(&POLICY, None, CLSCTX_ALL) else { return false };
            for role in [eConsole, eMultimedia] {
                if p.set_default(PCWSTR(w.as_ptr()), role.0).is_err() {
                    return false;
                }
            }
        }
        // Windows may need a moment until it says so itself.
        (0..20).any(|_| self.output().is_some_and(|o| o.0 == id) || { std::thread::sleep(Duration::from_millis(30)); false })
    }

    /// The output in use right now. It can change at any time, for example when the TV is plugged in.
    fn output(&mut self) -> Option<&(String, IAudioEndpointVolume, String)> {
        unsafe {
            let d: IMMDevice = self.ends.as_ref()?.GetDefaultAudioEndpoint(eRender, eMultimedia).ok()?;
            let id = id_of(&d)?;
            if self.out.as_ref().is_none_or(|o| o.0 != id) {
                let v: IAudioEndpointVolume = d.Activate(CLSCTX_ALL, None).ok()?;
                self.out = Some((id, v, name_of(&d)));
            }
        }
        self.out.as_ref()
    }
    pub fn volume(&mut self) -> Option<Volume> {
        let (_, o, name) = self.output()?;
        unsafe { Some(Volume { level: (o.GetMasterVolumeLevelScalar().ok()? * 100.0).round() as u8, mute: o.GetMute().is_ok_and(|m| m.as_bool()), device: name.clone() }) }
    }

    /// Everything that has a line in the mixer of any output.
    pub fn voices(&mut self) -> Vec<Voice> {
        if self.mixers.0.is_none_or(|t| t.elapsed() > Duration::from_secs(5)) {
            self.mixers = (Some(Instant::now()), self.devices().iter().filter_map(|d| unsafe { d.Activate(CLSCTX_ALL, None) }.ok()).collect());
        }
        let mut v = Vec::new();
        for m in &self.mixers.1 {
            let mut read = || unsafe {
                let e = m.GetSessionEnumerator().ok()?;
                for i in 0..e.GetCount().ok()? {
                    let Ok(c) = e.GetSession(i).and_then(|s| s.cast::<IAudioSessionControl2>()) else { continue };
                    let Ok(volume) = c.cast::<ISimpleAudioVolume>() else { continue };
                    let state = c.GetState().unwrap_or(AudioSessionStateExpired);
                    let windows = c.IsSystemSoundsSession() == S_OK;
                    let pid = c.GetProcessId().unwrap_or(0);
                    let path = if windows { String::new() } else { desk::path_of(pid) };
                    if state != AudioSessionStateExpired && (windows || !path.is_empty()) {
                        v.push(Voice { pid, path, on: state == AudioSessionStateActive, volume });
                    }
                }
                Some(())
            };
            read();
        }
        v
    }
    /// The same as a list for people: every program once.
    pub fn programs(&mut self) -> Vec<Program> {
        let mut l: Vec<Program> = Vec::new();
        for v in self.voices() {
            let id = desk::stem(&v.path);
            let (level, mute) = unsafe { ((v.volume.GetMasterVolume().unwrap_or(1.0) * 100.0).round() as u8, v.volume.GetMute().is_ok_and(|m| m.as_bool())) };
            match l.iter_mut().find(|p| p.id == id) {
                Some(p) => (p.level, p.mute) = (p.level.max(level), p.mute && mute),
                None => l.push(Program { name: if id.is_empty() { String::new() } else { desk::about(&v.path) }, id, level, mute }),
            }
        }
        l.sort_by_key(|p| (p.id.is_empty(), p.name.to_lowercase()));
        l
    }

    pub fn command(&mut self, c: &Cmd) -> bool {
        match c {
            Cmd::Volume(v) => match self.output() {
                Some((_, o, _)) => unsafe {
                    if *v > 0 && o.GetMute().is_ok_and(|m| m.as_bool()) {
                        let _ = o.SetMute(false, std::ptr::null());
                    }
                    o.SetMasterVolumeLevelScalar(*v as f32 / 100.0, std::ptr::null()).is_ok()
                },
                None => false,
            },
            Cmd::Mute => match self.output() {
                Some((_, o, _)) => unsafe { o.GetMute().and_then(|m| o.SetMute(!m.as_bool(), std::ptr::null())).is_ok() },
                None => false,
            },
            Cmd::Output(id) => self.choose(id),
            Cmd::Program(id, v) => {
                let l = self.voices();
                l.iter().filter(|x| desk::stem(&x.path) == *id).fold(false, |ok, x| unsafe {
                    if *v > 0 {
                        let _ = x.volume.SetMute(false, std::ptr::null());
                    }
                    x.volume.SetMasterVolume(*v as f32 / 100.0, std::ptr::null()).is_ok() || ok
                })
            }
            Cmd::ProgramMute(id) => {
                let l = self.voices();
                let mine: Vec<&Voice> = l.iter().filter(|x| desk::stem(&x.path) == *id).collect();
                let on = mine.iter().any(|x| unsafe { x.volume.GetMute() }.is_ok_and(|m| !m.as_bool()));
                mine.iter().fold(false, |ok, x| unsafe { x.volume.SetMute(on, std::ptr::null()) }.is_ok() || ok)
            }
            _ => false,
        }
    }
}
