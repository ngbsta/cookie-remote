//! What a session needs from a way to the phone. Nothing beyond this knows how the way works, or whether a browser or an app is at the other end.
//! Only which road it is can be asked, for the few things that depend on it: how much of the screen goes out, and who may switch remote access off.
use serde_json::Value;
use std::io;
use std::time::Duration;

/// The language both ends speak, see docs/protocol.md, and the oldest one that is still understood.
pub const SPOKEN: u64 = 3;
pub const OLDEST: u64 = 2;
/// Which of the two has to be updated before they understand each other. `v` is what the phone speaks and `min` the oldest it still understands;
/// we speak and understand from `oldest` to `spoken`.
pub fn too_old(v: u64, min: u64, (oldest, spoken): (u64, u64)) -> Option<&'static str> {
    if v < oldest { Some("phone") } else if min > spoken { Some("pc") } else { None }
}

/// Which way a phone came: over the home network by itself, or through the page on the internet, and then from home or from elsewhere.
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Road {
    Home,
    Near,
    Far,
}
impl Road {
    pub fn name(self) -> &'static str {
        ["home", "near", "far"][self as usize]
    }
}

pub enum Msg {
    Text(String),
    Binary(#[allow(dead_code)] Vec<u8>),
}

/// Towards the phone. Nothing here waits: what cannot leave yet stands in a line, and pictures stand behind everything else.
pub trait Out: Send + Sync {
    fn text(&self, s: &str);
    fn json(&self, v: &Value) {
        self.text(&v.to_string());
    }
    fn picture(&self, p: &[u8]);
    /// Pictures that never left are out of date by now. Only right when a whole new one follows.
    fn forget_pictures(&self);
    /// Send what is in the line, then close.
    fn close(&self);
    /// Drop the connection at once. Whoever reads from it wakes with an error and cleans up.
    fn kill(&self);
    fn dead(&self) -> bool;
}

/// From the phone.
pub trait In {
    /// The next whole message. None means the other side said goodbye. An error of the kind `quiet` only means that nothing came in time.
    fn next(&mut self) -> io::Result<Option<Msg>>;
    fn patience(&mut self, d: Duration) -> io::Result<()>;
}

pub fn quiet(e: &io::Error) -> bool {
    matches!(e.kind(), io::ErrorKind::WouldBlock | io::ErrorKind::TimedOut)
}
