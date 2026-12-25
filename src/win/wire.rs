//! The line to the introduction service, through Windows' own web client: it brings the encryption, the list of trusted certificates and the
//! proxy settings of this PC along.
use crate::remote::Tell;
use std::ffi::c_void;
use std::io;
use std::sync::atomic::{AtomicPtr, Ordering::SeqCst};
use std::sync::{mpsc, Arc};
use std::time::Duration;
use windows::core::{w, HSTRING, PCWSTR};
use windows::Win32::Networking::WinHttp::*;

/// Closing one makes everything that waits for it return.
struct Handle(*mut c_void);
unsafe impl Send for Handle {}
unsafe impl Sync for Handle {}
impl Handle {
    fn new(h: *mut c_void) -> io::Result<Handle> {
        if h.is_null() { Err(io::Error::last_os_error()) } else { Ok(Handle(h)) }
    }
}
impl Drop for Handle {
    fn drop(&mut self) {
        let _ = unsafe { WinHttpCloseHandle(self.0) };
    }
}

pub struct Wire(Arc<Line>);
/// The connection and what it hangs on, in the order in which it has to go.
struct Line {
    socket: AtomicPtr<c_void>,
    _connect: Handle,
    _session: Handle,
}
impl Line {
    fn close(&self) {
        let s = self.socket.swap(std::ptr::null_mut(), SeqCst);
        if !s.is_null() {
            let _ = unsafe { WinHttpCloseHandle(s) };
        }
    }
}
impl Drop for Line {
    fn drop(&mut self) {
        self.close();
    }
}

impl Wire {
    pub fn open(host: &str, path: &str, key: &str, heard: mpsc::Sender<Tell>) -> io::Result<Wire> {
        let yes = |r: windows::core::Result<()>| r.map_err(io::Error::from);
        let line = unsafe {
            let session = Handle::new(WinHttpOpen(w!("Cookimote"), WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY, PCWSTR::null(), PCWSTR::null(), 0))?;
            yes(WinHttpSetTimeouts(session.0, 8000, 8000, 8000, 8000))?;
            let connect = Handle::new(WinHttpConnect(session.0, &HSTRING::from(host), INTERNET_DEFAULT_HTTPS_PORT, 0))?;
            let request = Handle::new(WinHttpOpenRequest(connect.0, w!("GET"), &HSTRING::from(path), PCWSTR::null(), PCWSTR::null(), std::ptr::null(), WINHTTP_FLAG_SECURE))?;
            yes(WinHttpSetOption(Some(request.0), WINHTTP_OPTION_UPGRADE_TO_WEB_SOCKET, None))?;
            let head: Vec<u16> = format!("X-Cookimote-Key: {key}\r\n").encode_utf16().collect();
            yes(WinHttpSendRequest(request.0, Some(&head), None, 0, 0, 0))?;
            yes(WinHttpReceiveResponse(request.0, std::ptr::null_mut()))?;
            // Anything but "switching protocols" is a refusal, and its number says which: too many calls, used up for today.
            let (mut status, mut n) = (0u32, 4u32);
            let _ = WinHttpQueryHeaders(request.0, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER, PCWSTR::null(), Some(&mut status as *mut _ as *mut _), &mut n, std::ptr::null_mut());
            if status != 101 {
                return Err(io::Error::other(format!("it answers with {status}")));
            }
            // Whoever listens waits for as long as it takes, and the line takes this over from the request it comes from. One that died is found out by asking, see remote/hub.rs.
            yes(WinHttpSetOption(Some(request.0), WINHTTP_OPTION_RECEIVE_TIMEOUT, Some(&0u32.to_le_bytes())))?;
            let socket = WinHttpWebSocketCompleteUpgrade(request.0, None);
            if socket.is_null() {
                return Err(io::Error::last_os_error());
            }
            let line = Line { socket: AtomicPtr::new(socket), _connect: connect, _session: session };
            Arc::new(line)
        };
        let me = line.clone();
        std::thread::Builder::new().name("wire".into()).stack_size(256 << 10).spawn(move || {
            let (socket, mut b, mut text) = (me.socket.load(SeqCst), vec![0u8; 8192], Vec::new());
            loop {
                let (mut n, mut kind) = (0u32, WINHTTP_WEB_SOCKET_BUFFER_TYPE::default());
                let r = unsafe { WinHttpWebSocketReceive(socket, b.as_mut_ptr() as *mut _, b.len() as u32, &mut n, &mut kind) };
                if r != 0 || kind == WINHTTP_WEB_SOCKET_CLOSE_BUFFER_TYPE || text.len() > 1 << 20 {
                    break;
                }
                text.extend_from_slice(&b[..n as usize]);
                if kind == WINHTTP_WEB_SOCKET_UTF8_MESSAGE_BUFFER_TYPE && heard.send(Tell::Heard(Some(String::from_utf8_lossy(&std::mem::take(&mut text)).into_owned()))).is_err() {
                    break;
                }
            }
            let _ = heard.send(Tell::Heard(None));
        })?;
        Ok(Wire(line))
    }
    pub fn send(&self, text: &str) -> bool {
        unsafe { WinHttpWebSocketSend(self.0.socket.load(SeqCst), WINHTTP_WEB_SOCKET_UTF8_MESSAGE_BUFFER_TYPE, Some(text.as_bytes())) == 0 }
    }
}
impl Drop for Wire {
    /// Says goodbye, and gives the other end a moment to say it too. Then the line is cut, which also ends the waiting of the thread that listens.
    fn drop(&mut self) {
        let line = self.0.clone();
        let _ = std::thread::Builder::new().name("wire-end".into()).stack_size(128 << 10).spawn(move || {
            unsafe { WinHttpWebSocketShutdown(line.socket.load(SeqCst), 1000, None, 0) };
            std::thread::sleep(Duration::from_secs(2));
            line.close();
        });
    }
}
