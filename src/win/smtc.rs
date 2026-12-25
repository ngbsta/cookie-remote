//! The list that Windows itself keeps of what is playing (the one its volume panel shows). Many players put themselves on it.
use crate::app::app;
use crate::media::{Cmd, Show};
use std::time::{Duration, Instant};
use windows::core::HSTRING;
use windows::Foundation::TimeSpan;
use windows::Media::Control::{
    GlobalSystemMediaTransportControlsSession as Session, GlobalSystemMediaTransportControlsSessionManager as Manager, GlobalSystemMediaTransportControlsSessionMediaProperties as Props,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status,
};
use windows::Media::MediaPlaybackAutoRepeatMode as Loop;
use windows::Storage::Streams::DataReader;
use windows_future::AsyncStatus;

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

/// One player on the list.
pub struct Entry {
    /// What it is called there, for example "Chrome" or "SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify".
    pub id: String,
    pub title: String,
    pub playing: bool,
    pub paused: bool,
    /// Windows would send a media key to this one.
    pub first: bool,
    session: Session,
}

pub struct Smtc {
    man: Option<Manager>,
    tried: Option<Instant>,
    track: String,
    props: (String, String, String),
    art: String,
    art_until: Instant,
    art_at: Instant,
}

fn text(x: windows::core::Result<HSTRING>) -> String {
    x.map(|v| v.to_string()).unwrap_or_default()
}
fn ms(t: windows::core::Result<TimeSpan>) -> i64 {
    t.map(|t| t.Duration / 10_000).unwrap_or(0)
}

impl Smtc {
    pub fn new() -> Self {
        let now = Instant::now();
        Smtc { man: None, tried: None, track: String::new(), props: Default::default(), art: String::new(), art_until: now, art_at: now }
    }
    pub fn all(&mut self) -> Vec<Entry> {
        if self.man.is_none() && self.tried.is_none_or(|t| t.elapsed() > Duration::from_secs(10)) {
            self.tried = Some(Instant::now());
            self.man = wait!(Manager::RequestAsync(), 3000);
        }
        let Some(m) = &self.man else { return Vec::new() };
        let Ok(l) = m.GetSessions() else {
            self.man = None;
            return Vec::new();
        };
        let first = m.GetCurrentSession().and_then(|s| s.SourceAppUserModelId()).map(|s| s.to_string()).unwrap_or_default();
        let mut v: Vec<Entry> = Vec::new();
        for session in l {
            let Ok(id) = session.SourceAppUserModelId().map(|x| x.to_string()) else { continue };
            let status = session.GetPlaybackInfo().and_then(|i| i.PlaybackStatus()).unwrap_or(Status::Closed);
            let title = wait!(session.TryGetMediaPropertiesAsync(), 400).map(|p| text(p.Title())).unwrap_or_default();
            let e = Entry { first: id == first, playing: status == Status::Playing, paused: matches!(status, Status::Paused | Status::Changing), id, title, session };
            match v.iter_mut().find(|x| x.id == e.id) {
                Some(x) if e.playing && !x.playing => *x = e,
                Some(_) => {}
                None => v.push(e),
            }
        }
        v
    }

    pub fn show(&mut self, e: &Entry) -> Option<Show> {
        let s = &e.session;
        let info = s.GetPlaybackInfo().ok()?;
        let c = info.Controls().ok()?;
        let rate = info.PlaybackRate().and_then(|r| r.Value()).unwrap_or(1.0);
        let rate = if rate > 0.0 { rate } else { 1.0 };
        if let Some(p) = wait!(s.TryGetMediaPropertiesAsync(), 700) {
            let by = text(p.Artist());
            self.props = (text(p.Title()), if by.is_empty() { text(p.AlbumArtist()) } else { by }, text(p.AlbumTitle()));
            self.cover(&e.id, &p);
        }
        let (mut pos, mut dur) = (0, 0);
        if let Ok(t) = s.GetTimelineProperties() {
            let start = ms(t.StartTime());
            dur = (ms(t.EndTime()) - start).max(0);
            pos = ms(t.Position()) - start;
            if e.playing {
                // Players report their place only now and then; add the time that has passed since.
                let since = t.LastUpdatedTime().map(|d| (filetime_now() - d.UniversalTime) / 10_000).unwrap_or(0);
                if (0..6 * 3_600_000).contains(&since) {
                    pos += (since as f64 * rate) as i64;
                }
            }
            pos = pos.clamp(0, dur.max(0));
        }
        let on = |x: windows::core::Result<bool>| x.unwrap_or(false);
        Some(Show {
            title: self.props.0.clone(),
            artist: self.props.1.clone(),
            album: self.props.2.clone(),
            playing: e.playing,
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
            ..Default::default()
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

    pub fn act(&mut self, e: &Entry, c: &Cmd) -> bool {
        let s = &e.session;
        let start = || s.GetTimelineProperties().map(|t| ms(t.StartTime())).unwrap_or(0);
        let place = |to: i64| wait!(s.TryChangePlaybackPositionAsync((to.max(0) + start()) * 10_000), 900).unwrap_or(false);
        match c {
            Cmd::Toggle => wait!(s.TryTogglePlayPauseAsync(), 900),
            Cmd::Next => wait!(s.TrySkipNextAsync(), 900),
            Cmd::Prev => wait!(s.TrySkipPreviousAsync(), 900),
            Cmd::Seek(to) => Some(place(*to)),
            Cmd::Skip(d) => self.show(e).filter(|n| n.can_seek).map(|n| place((n.pos + d).clamp(0, n.dur))),
            Cmd::Shuffle(b) => wait!(s.TryChangeShuffleActiveAsync(*b), 900),
            Cmd::Repeat(n) => wait!(s.TryChangeAutoRepeatModeAsync(match n { 1 => Loop::Track, 2 => Loop::List, _ => Loop::None }), 900),
            Cmd::Rate(r) => wait!(s.TryChangePlaybackRateAsync(*r), 900),
            _ => None,
        }
        .unwrap_or(false)
    }
}

fn filetime_now() -> i64 {
    let t = unsafe { windows::Win32::System::SystemInformation::GetSystemTimeAsFileTime() };
    (t.dwHighDateTime as i64) << 32 | t.dwLowDateTime as i64
}

/// "MSEdge.exe" and "SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify" are not names anyone uses.
pub fn readable(id: &str) -> String {
    let s = id.rsplit(['\\', '/']).next().unwrap_or(id);
    let s = s.split('!').next_back().unwrap_or(s).split('_').next().unwrap_or(s);
    let s = s.trim_end_matches(".exe").trim_end_matches(".EXE").rsplit('.').next().unwrap_or(s);
    let mut c = s.chars();
    c.next().map(|f| f.to_uppercase().collect::<String>() + c.as_str()).unwrap_or_default()
}
