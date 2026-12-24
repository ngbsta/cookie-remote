//! What is playing (Windows' own media sessions) and the volume of the output device in use.
use crate::app::app;
use crate::media::{Cmd, Now, Volume};
use std::time::{Duration, Instant};
use windows::core::{GUID, HRESULT, HSTRING, IUnknown, IUnknown_Vtbl, PCWSTR};
use windows::Foundation::TimeSpan;
use windows_future::AsyncStatus;
use windows::Media::Control::{
    GlobalSystemMediaTransportControlsSession as Session, GlobalSystemMediaTransportControlsSessionManager as Manager, GlobalSystemMediaTransportControlsSessionMediaProperties as Props,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status,
};
use windows::Media::MediaPlaybackAutoRepeatMode as Loop;
use windows::Storage::Streams::DataReader;
use windows::Win32::Devices::FunctionDiscovery::PKEY_Device_FriendlyName;
use windows::Win32::Media::Audio::Endpoints::IAudioEndpointVolume;
use windows::Win32::Media::Audio::{eConsole, eMultimedia, eRender, IMMDevice, IMMDeviceEnumerator, MMDeviceEnumerator, DEVICE_STATE_ACTIVE};
use windows::Win32::System::Com::{CoCreateInstance, CoInitializeEx, CoTaskMemFree, CLSCTX_ALL, COINIT_MULTITHREADED, STGM_READ};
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

/// Waits for an answer, but not forever: a hung player must not take the whole remote down with it.
macro_rules! wait {
    ($op:expr, $ms:expr) => {{
        let end = Instant::now() + Duration::from_millis($ms);
        match $op {
            Ok(op) => loop {
                match op.Status() {
                    Ok(AsyncStatus::Started) if Instant::now() < end => std::thread::sleep(Duration::from_millis(2)),
                    Ok(AsyncStatus::Completed) => break op.GetResults().ok(),
                    _ => break None,
                }
            },
            Err(_) => None,
        }
    }};
}

/// Asks a player to do something. One that is slow to answer was asked all the same: only a clear no may lead to
/// the media key being pressed as well, or it would play and pause in one go.
macro_rules! ask {
    ($op:expr) => {{
        let t = Instant::now();
        wait!($op, 900).unwrap_or(t.elapsed() >= Duration::from_millis(900))
    }};
}

pub struct Player {
    man: Option<Manager>,
    tried: Option<Instant>,
    /// Program the person picked, while it is still around.
    pick: String,
    track: String,
    props: (String, String, String),
    art: String,
    art_until: Instant,
    art_at: Instant,
    ends: Option<IMMDeviceEnumerator>,
    out: Option<(String, IAudioEndpointVolume, String)>,
}

impl Player {
    pub fn new() -> Self {
        unsafe {
            let _ = CoInitializeEx(None, COINIT_MULTITHREADED);
        }
        let ends = unsafe { CoCreateInstance(&MMDeviceEnumerator, None, CLSCTX_ALL) }.ok();
        let now = Instant::now();
        Player { man: None, tried: None, pick: String::new(), track: String::new(), props: Default::default(), art: String::new(), art_until: now, art_at: now, ends, out: None }
    }

    fn sessions(&mut self) -> Vec<Session> {
        if self.man.is_none() && self.tried.is_none_or(|t| t.elapsed() > Duration::from_secs(10)) {
            self.tried = Some(Instant::now());
            self.man = wait!(Manager::RequestAsync(), 3000);
        }
        let Some(m) = &self.man else { return Vec::new() };
        match m.GetSessions() {
            Ok(l) => l.into_iter().collect(),
            Err(_) => {
                self.man = None;
                Vec::new()
            }
        }
    }
    fn current(&mut self) -> Option<(Session, Vec<Session>)> {
        let all = self.sessions();
        let id = |s: &Session| s.SourceAppUserModelId().map(|x| x.to_string()).unwrap_or_default();
        if let Some(s) = all.iter().find(|s| !self.pick.is_empty() && id(s) == self.pick) {
            return Some((s.clone(), all));
        }
        self.pick.clear();
        let playing = |s: &Session| s.GetPlaybackInfo().and_then(|i| i.PlaybackStatus()).is_ok_and(|x| x == Status::Playing);
        let own = self.man.as_ref().and_then(|m| m.GetCurrentSession().ok());
        // Windows' own choice, unless that one is paused while another one plays.
        let s = match own {
            Some(s) if playing(&s) || !all.iter().any(playing) => s,
            _ => all.iter().find(|s| playing(s)).or(all.first())?.clone(),
        };
        Some((s, all))
    }

    pub fn now(&mut self) -> Option<Now> {
        let (s, all) = self.current()?;
        let src = s.SourceAppUserModelId().ok()?.to_string();
        let info = s.GetPlaybackInfo().ok()?;
        let c = info.Controls().ok()?;
        let playing = info.PlaybackStatus().is_ok_and(|x| x == Status::Playing);
        if info.PlaybackStatus().is_ok_and(|x| x == Status::Closed) {
            return None;
        }
        let rate = info.PlaybackRate().and_then(|r| r.Value()).unwrap_or(1.0);
        let rate = if rate > 0.0 { rate } else { 1.0 };
        if let Some(p) = wait!(s.TryGetMediaPropertiesAsync(), 700) {
            let g = |x: windows::core::Result<HSTRING>| x.map(|v| v.to_string()).unwrap_or_default();
            let album_artist = g(p.AlbumArtist());
            self.props = (g(p.Title()), Some(g(p.Artist())).filter(|a| !a.is_empty()).unwrap_or(album_artist), g(p.AlbumTitle()));
            self.cover(&src, &p);
        }
        let ms = |t: windows::core::Result<TimeSpan>| t.map(|t| t.Duration / 10_000).unwrap_or(0);
        let (mut pos, mut dur) = (0, 0);
        if let Ok(t) = s.GetTimelineProperties() {
            let start = ms(t.StartTime());
            dur = (ms(t.EndTime()) - start).max(0);
            pos = ms(t.Position()) - start;
            if playing {
                // Players report their place only now and then; add the time that has passed since.
                let since = t.LastUpdatedTime().map(|d| (filetime_now() - d.UniversalTime) / 10_000).unwrap_or(0);
                if (0..6 * 3_600_000).contains(&since) {
                    pos += (since as f64 * rate) as i64;
                }
            }
            pos = pos.clamp(0, dur.max(0));
        }
        let on = |x: windows::core::Result<bool>| x.unwrap_or(false);
        let mut sources: Vec<(String, String)> = Vec::new();
        for x in &all {
            if let Ok(i) = x.SourceAppUserModelId() {
                let i = i.to_string();
                if !sources.iter().any(|s| s.0 == i) {
                    sources.push((i.clone(), readable(&i)));
                }
            }
        }
        Some(Now {
            sources,
            app: readable(&src),
            src,
            title: self.props.0.clone(),
            artist: self.props.1.clone(),
            album: self.props.2.clone(),
            playing,
            pos,
            dur,
            rate,
            can_seek: on(c.IsPlaybackPositionEnabled()) && dur > 0,
            can_next: on(c.IsNextEnabled()),
            can_prev: on(c.IsPreviousEnabled()),
            can_rate: on(c.IsPlaybackRateEnabled()),
            shuffle: on(c.IsShuffleEnabled()).then(|| info.IsShuffleActive().and_then(|b| b.Value()).unwrap_or(false)),
            repeat: on(c.IsRepeatEnabled()).then(|| match info.AutoRepeatMode().and_then(|m| m.Value()) {
                Ok(Loop::Track) => 1,
                Ok(Loop::List) => 2,
                _ => 0,
            }),
            art: self.art.clone(),
        })
    }

    /// Covers often arrive a moment after the title, so a new track is looked at again for a few seconds.
    fn cover(&mut self, src: &str, p: &Props) {
        let track = format!("{src}|{}|{}", self.props.0, self.props.1);
        let now = Instant::now();
        if track != self.track {
            self.track = track;
            self.art_until = now + Duration::from_secs(6);
            self.art_at = now;
        } else if now < self.art_at {
            return;
        }
        self.art_at = now + if now < self.art_until { Duration::from_millis(600) } else { Duration::from_secs(30) };
        let read = || {
            let s = wait!(p.Thumbnail().ok()?.OpenReadAsync(), 1500)?;
            let n = s.Size().ok()?.min(12 << 20) as u32;
            if n < 64 {
                return None;
            }
            let r = DataReader::CreateDataReader(&s.GetInputStreamAt(0).ok()?).ok()?;
            wait!(r.LoadAsync(n), 1500)?;
            let mut b = vec![0u8; r.UnconsumedBufferLength().ok()? as usize];
            r.ReadBytes(&mut b).ok()?;
            Some(b)
        };
        match read() {
            Some(b) => {
                let v = crate::util::hex(&hmac_sha256::Hash::hash(&b)[..8]);
                if v != self.art {
                    let kind = match &b[..4] {
                        [0x89, b'P', b'N', b'G'] => "image/png",
                        [0xff, 0xd8, ..] => "image/jpeg",
                        [b'R', b'I', b'F', b'F'] => "image/webp",
                        [b'G', b'I', b'F', _] => "image/gif",
                        _ => "image/bmp",
                    };
                    app().media.set_art(v.clone(), kind, b);
                    self.art = v;
                }
            }
            // Only believe "no cover" once it had time to arrive, or the old one would flash away between two songs.
            None if now + Duration::from_secs(4) > self.art_until => self.art.clear(),
            None => {}
        }
    }

    pub fn command(&mut self, c: &Cmd) -> bool {
        match c {
            Cmd::Volume(v) => {
                if let Some((_, o, _)) = self.output() {
                    unsafe {
                        let _ = o.SetMasterVolumeLevelScalar(*v as f32 / 100.0, std::ptr::null());
                        if *v > 0 && o.GetMute().is_ok_and(|m| m.as_bool()) {
                            let _ = o.SetMute(false, std::ptr::null());
                        }
                    }
                }
                return true;
            }
            Cmd::Mute => {
                return match self.output() {
                    Some((_, o, _)) => unsafe { o.GetMute().and_then(|m| o.SetMute(!m.as_bool(), std::ptr::null())).is_ok() },
                    None => false,
                }
            }
            Cmd::Output(id) => return self.choose(id),
            Cmd::Source(s) => {
                self.pick = s.clone();
                return true;
            }
            _ => {}
        }
        let Some((s, _)) = self.current() else { return false };
        let place = |ms: i64| ask!(s.TryChangePlaybackPositionAsync(ms.max(0) * 10_000));
        match c {
            Cmd::Toggle => ask!(s.TryTogglePlayPauseAsync()),
            Cmd::Next => ask!(s.TrySkipNextAsync()),
            Cmd::Prev => ask!(s.TrySkipPreviousAsync()),
            Cmd::Seek(ms) => {
                let start = s.GetTimelineProperties().and_then(|t| t.StartTime()).map(|t| t.Duration / 10_000).unwrap_or(0);
                place(ms + start);
                true
            }
            Cmd::Skip(d) => {
                let Some(n) = self.now() else { return false };
                if !n.can_seek {
                    return false;
                }
                let start = s.GetTimelineProperties().and_then(|t| t.StartTime()).map(|t| t.Duration / 10_000).unwrap_or(0);
                place((n.pos + d).clamp(0, n.dur) + start)
            }
            Cmd::Shuffle(b) => wait!(s.TryChangeShuffleActiveAsync(*b), 900).is_some(),
            Cmd::Repeat(n) => wait!(s.TryChangeAutoRepeatModeAsync(match n { 1 => Loop::Track, 2 => Loop::List, _ => Loop::None }), 900).is_some(),
            Cmd::Rate(r) => wait!(s.TryChangePlaybackRateAsync(*r), 900).is_some(),
            _ => true,
        }
    }

    /// Id and name of every output that is plugged in, and the id of the one in use.
    pub fn outputs(&mut self) -> (Vec<(String, String)>, String) {
        let cur = self.output().map(|o| o.0.clone()).unwrap_or_default();
        let list = || unsafe {
            let l = self.ends.as_ref()?.EnumAudioEndpoints(eRender, DEVICE_STATE_ACTIVE).ok()?;
            Some((0..l.GetCount().ok()?).filter_map(|i| l.Item(i).ok()).filter_map(|d| Some((id_of(&d)?, name_of(&d)))).collect())
        };
        (list().unwrap_or_default(), cur)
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
}

fn filetime_now() -> i64 {
    let t = unsafe { windows::Win32::System::SystemInformation::GetSystemTimeAsFileTime() };
    (t.dwHighDateTime as i64) << 32 | t.dwLowDateTime as i64
}

/// "MSEdge.exe" and "SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify" are not names anyone uses.
fn readable(id: &str) -> String {
    let l = id.to_lowercase();
    const KNOWN: [(&str, &str); 16] = [
        ("chrome", "Chrome"), ("msedge", "Edge"), ("microsoftedge", "Edge"), ("firefox", "Firefox"), ("308046b0af4a39cb", "Firefox"), ("brave", "Brave"), ("opera", "Opera"), ("vivaldi", "Vivaldi"),
        ("spotify", "Spotify"), ("vlc", "VLC"), ("zunemusic", "Media Player"), ("zunevideo", "Films & TV"), ("netflix", "Netflix"), ("primevideo", "Prime Video"), ("disney", "Disney+"), ("steam", "Steam"),
    ];
    if let Some(k) = KNOWN.iter().find(|k| l.contains(k.0)) {
        return k.1.into();
    }
    let s = id.rsplit(['\\', '/']).next().unwrap_or(id);
    let s = s.split('!').next_back().unwrap_or(s).split('_').next().unwrap_or(s);
    let s = s.trim_end_matches(".exe").trim_end_matches(".EXE").rsplit('.').next().unwrap_or(s);
    let mut c = s.chars();
    c.next().map(|f| f.to_uppercase().collect::<String>() + c.as_str()).unwrap_or_default()
}
