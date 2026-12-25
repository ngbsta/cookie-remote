//! The line to the introduction service, without encryption: in the tests it runs on this machine or in a pretend network.
use crate::remote::Tell;
use crate::util::{base64, random, Lock};
use std::io::{self, Read, Write};
use std::net::{Shutdown, TcpStream};
use std::sync::{mpsc, Mutex};
use std::time::Duration;

pub struct Wire(Mutex<TcpStream>);

/// One whole frame: what it is and what is in it. The other end sends short ones only.
fn frame(r: &mut impl Read) -> io::Result<(u8, Vec<u8>)> {
    let mut h = [0u8; 2];
    r.read_exact(&mut h)?;
    let mut n = (h[1] & 127) as usize;
    if n == 126 {
        let mut e = [0u8; 2];
        r.read_exact(&mut e)?;
        n = u16::from_be_bytes(e) as usize;
    }
    let mut b = vec![0u8; n];
    r.read_exact(&mut b)?;
    Ok((h[0] & 15, b))
}
impl Wire {
    pub fn open(host: &str, path: &str, key: &str, heard: mpsc::Sender<Tell>) -> io::Result<Wire> {
        let mut s = TcpStream::connect_timeout(&std::net::ToSocketAddrs::to_socket_addrs(host)?.next().ok_or(io::ErrorKind::NotFound)?, Duration::from_secs(8))?;
        write!(s, "GET {path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: {}\r\nX-Cookimote-Key: {key}\r\n\r\n", base64(&random::<16>()))?;
        let mut r = io::BufReader::new(s.try_clone()?);
        let mut head = String::new();
        while !head.ends_with("\r\n\r\n") {
            if io::BufRead::read_line(&mut r, &mut head)? == 0 {
                return Err(io::ErrorKind::UnexpectedEof.into());
            }
        }
        if !head.starts_with("HTTP/1.1 101") {
            return Err(io::Error::other(head.lines().next().unwrap_or("").to_string()));
        }
        std::thread::spawn(move || {
            while let Ok((kind, b)) = frame(&mut r) {
                if kind == 8 || (kind == 1 && heard.send(Tell::Heard(Some(String::from_utf8_lossy(&b).into_owned()))).is_err()) {
                    break;
                }
            }
            let _ = heard.send(Tell::Heard(None));
        });
        Ok(Wire(Mutex::new(s)))
    }
    pub fn send(&self, text: &str) -> bool {
        let (n, m) = (text.len(), random::<4>());
        let mut f = vec![0x81];
        if n < 126 { f.push(0x80 | n as u8) } else { f.push(0xfe); f.extend((n as u16).to_be_bytes()) }
        f.extend(m);
        f.extend(text.bytes().enumerate().map(|(i, b)| b ^ m[i & 3]));
        self.0.get().write_all(&f).is_ok()
    }
}
impl Drop for Wire {
    fn drop(&mut self) {
        let _ = self.0.get().shutdown(Shutdown::Both);
    }
}
