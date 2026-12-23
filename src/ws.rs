//! WebSocket: handshake, frame reader and an outbox that never lets a slow picture hold up anything else.
use crate::util::{base64, Lock};
use std::collections::VecDeque;
use std::io::{self, Read, Write};
use std::net::{Shutdown, TcpStream};
use std::sync::{Arc, Condvar, Mutex};
use std::time::Duration;

const MAX_MESSAGE: usize = 1 << 20;

pub fn accept_key(k: &str) -> String {
    base64(&sha1_smol::Sha1::from(format!("{k}258EAFA5-E914-47DA-95CA-C5AB0DC85B11")).digest().bytes())
}

pub enum Msg {
    Text(String),
    Binary(#[allow(dead_code)] Vec<u8>),
}

fn bad(s: &str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, s)
}

pub struct Reader {
    s: TcpStream,
    buf: Vec<u8>,
    pos: usize,
}

impl Reader {
    /// `rest` holds bytes that arrived together with the HTTP request.
    pub fn new(s: TcpStream, rest: Vec<u8>) -> Self {
        Reader { s, buf: rest, pos: 0 }
    }
    fn take(&mut self, n: usize) -> io::Result<Vec<u8>> {
        while self.buf.len() - self.pos < n {
            if self.pos > 0 {
                self.buf.drain(..self.pos);
                self.pos = 0;
            }
            let mut t = [0u8; 16384];
            let r = self.s.read(&mut t)?;
            if r == 0 {
                return Err(io::ErrorKind::UnexpectedEof.into());
            }
            self.buf.extend_from_slice(&t[..r]);
        }
        let v = self.buf[self.pos..self.pos + n].to_vec();
        self.pos += n;
        Ok(v)
    }
    /// Next whole message. Pings are answered here; Ok(None) means the other side closed politely.
    pub fn next(&mut self, out: &Outbox) -> io::Result<Option<Msg>> {
        let mut data: Vec<u8> = Vec::new();
        let mut kind = 0u8;
        loop {
            let h = self.take(2)?;
            let (fin, op) = (h[0] & 0x80 != 0, h[0] & 15);
            if h[0] & 0x70 != 0 || h[1] & 0x80 == 0 {
                return Err(bad("frame"));
            }
            let mut n = (h[1] & 127) as usize;
            if n == 126 {
                let e = self.take(2)?;
                n = u16::from_be_bytes([e[0], e[1]]) as usize;
            } else if n == 127 {
                let e = self.take(8)?;
                n = u64::from_be_bytes(e.try_into().unwrap_or([255; 8])).min(usize::MAX as u64) as usize;
            }
            if n > MAX_MESSAGE || data.len() + n > MAX_MESSAGE || (op >= 8 && (n > 125 || !fin)) {
                return Err(bad("too long"));
            }
            let m = self.take(4)?;
            let mut p = self.take(n)?;
            for (i, b) in p.iter_mut().enumerate() {
                *b ^= m[i & 3];
            }
            match op {
                0 if kind == 0 => return Err(bad("continuation")),
                1 | 2 if kind != 0 => return Err(bad("interleaved")),
                0 => data.extend(p),
                1 | 2 => {
                    kind = op;
                    data = p;
                }
                8 => return Ok(None),
                9 => {
                    out.raw(10, &p);
                    continue;
                }
                10 => continue,
                _ => return Err(bad("opcode")),
            }
            if fin {
                return Ok(Some(if kind == 1 { Msg::Text(String::from_utf8(data).map_err(|_| bad("utf-8"))?) } else { Msg::Binary(data) }));
            }
        }
    }
}

#[derive(Default)]
struct Queue {
    small: VecDeque<Vec<u8>>,
    pictures: VecDeque<Vec<u8>>,
    closing: bool,
    dead: bool,
}

/// Messages wait here for the writer thread. Small ones always go before a picture. The stream itself limits how many pictures wait.
pub struct Outbox {
    q: Mutex<Queue>,
    cv: Condvar,
    s: TcpStream,
}

fn frame(op: u8, p: &[u8]) -> Vec<u8> {
    let mut o = Vec::with_capacity(p.len() + 10);
    o.push(0x80 | op);
    match p.len() {
        n if n < 126 => o.push(n as u8),
        n if n < 65536 => {
            o.push(126);
            o.extend((n as u16).to_be_bytes());
        }
        n => {
            o.push(127);
            o.extend((n as u64).to_be_bytes());
        }
    }
    o.extend_from_slice(p);
    o
}

impl Outbox {
    pub fn start(s: TcpStream) -> io::Result<Arc<Outbox>> {
        let w = s.try_clone()?;
        w.set_write_timeout(Some(Duration::from_secs(10)))?;
        let o = Arc::new(Outbox { q: Mutex::new(Queue::default()), cv: Condvar::new(), s });
        let me = o.clone();
        std::thread::Builder::new().name("ws-write".into()).stack_size(256 << 10).spawn(move || me.pump(w))?;
        Ok(o)
    }
    fn pump(&self, mut w: TcpStream) {
        loop {
            let b = {
                let mut q = self.q.get();
                loop {
                    if q.dead {
                        return;
                    }
                    if let Some(b) = q.small.pop_front().or_else(|| q.pictures.pop_front()) {
                        break b;
                    }
                    if q.closing {
                        q.dead = true;
                        drop(q);
                        let _ = self.s.shutdown(Shutdown::Both);
                        return;
                    }
                    q = self.cv.wait(q).unwrap_or_else(|e| e.into_inner());
                }
            };
            if w.write_all(&b).is_err() {
                self.kill();
                return;
            }
        }
    }
    pub fn raw(&self, op: u8, p: &[u8]) {
        let mut q = self.q.get();
        // A phone that stopped reading would otherwise make this grow for as long as it stays half-connected.
        if q.dead || q.closing || q.small.len() > 4000 {
            return;
        }
        q.small.push_back(frame(op, p));
        self.cv.notify_one();
    }
    pub fn text(&self, s: &str) {
        self.raw(1, s.as_bytes());
    }
    pub fn json(&self, v: &serde_json::Value) {
        self.text(&v.to_string());
    }
    pub fn picture(&self, p: &[u8]) {
        let mut q = self.q.get();
        if !q.dead && !q.closing {
            q.pictures.push_back(frame(2, p));
            self.cv.notify_one();
        }
    }
    /// Pictures that never left are out of date by now. Only right when a whole new one follows.
    pub fn forget_pictures(&self) {
        self.q.get().pictures.clear();
    }
    /// Send what is queued, then close.
    pub fn close(&self) {
        let mut q = self.q.get();
        if !q.closing {
            q.small.push_back(frame(8, &[3, 232]));
            q.closing = true;
        }
        self.cv.notify_one();
    }
    /// Drop the connection at once. The reader thread wakes with an error and cleans up.
    pub fn kill(&self) {
        self.q.get().dead = true;
        self.cv.notify_all();
        let _ = self.s.shutdown(Shutdown::Both);
    }
    pub fn dead(&self) -> bool {
        let q = self.q.get();
        q.dead || q.closing
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::net::TcpListener;
    fn pair() -> (TcpStream, TcpStream) {
        let l = TcpListener::bind("127.0.0.1:0").unwrap();
        let a = TcpStream::connect(l.local_addr().unwrap()).unwrap();
        (a, l.accept().unwrap().0)
    }
    fn masked(b0: u8, p: &[u8]) -> Vec<u8> {
        let mut f = frame(0, p);
        f[0] = b0;
        let head = f.len() - p.len();
        f[1] |= 0x80;
        let mut o = f[..head].to_vec();
        o.extend([1, 2, 3, 4]);
        o.extend(p.iter().enumerate().map(|(i, x)| x ^ [1, 2, 3, 4][i & 3]));
        o
    }
    #[test]
    fn rfc_example() {
        assert_eq!(accept_key("dGhlIHNhbXBsZSBub25jZQ=="), "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=");
    }
    #[test]
    fn read_fragments_ping_and_limits() {
        let (mut a, b) = pair();
        let out = Outbox::start(b.try_clone().unwrap()).unwrap();
        let mut rest = masked(0x01, "caf".as_bytes());
        rest.extend(masked(0x89, b"yo"));
        let mut r = Reader::new(b, rest);
        a.write_all(&masked(0x80, "é au lait".as_bytes())).unwrap();
        a.write_all(&masked(0x81, &vec![b'x'; 70000])).unwrap();
        assert!(matches!(r.next(&out).unwrap(), Some(Msg::Text(t)) if t == "café au lait"));
        let mut p = [0u8; 4];
        a.read_exact(&mut p).unwrap();
        assert_eq!(&p, &[0x8a, 2, b'y', b'o']);
        assert!(matches!(r.next(&out).unwrap(), Some(Msg::Text(t)) if t.len() == 70000));
        a.write_all(&masked(0x88, &[])).unwrap();
        assert!(r.next(&out).unwrap().is_none());
        a.write_all(&[0x81, 1, b'x']).unwrap();
        assert!(r.next(&out).is_err());
    }
    #[test]
    fn close_sends_what_is_queued() {
        let (mut a, b) = pair();
        let out = Outbox::start(b).unwrap();
        out.text("last");
        out.close();
        out.text("too late");
        let mut v = Vec::new();
        a.read_to_end(&mut v).unwrap();
        assert_eq!(v, [&[0x81, 4, b'l', b'a', b's', b't'][..], &[0x88, 2, 3, 232][..]].concat());
    }
}
