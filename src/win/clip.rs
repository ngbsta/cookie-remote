//! The clipboard of Windows: text and pictures, in and out.
use crate::clip::{Content, PICTURE, TEXT};
use std::ffi::c_void;
use std::sync::Mutex;
use std::time::Duration;
use windows::core::{w, PCWSTR};
use windows::Win32::Foundation::{GlobalFree, HANDLE, HGLOBAL, HWND};
use windows::Win32::Graphics::Gdi::{BITMAPV5HEADER, BI_BITFIELDS, HBITMAP, HPALETTE};
use windows::Win32::Graphics::Imaging::{
    CLSID_WICImagingFactory, GUID_ContainerFormatPng, GUID_WICPixelFormat32bppBGRA, IWICImagingFactory, WICBitmapEncoderNoCache, WICBitmapIgnoreAlpha, WICConvertBitmapSource, WICDecodeMetadataCacheOnDemand,
};
use windows::Win32::System::Com::{CoCreateInstance, CoInitializeEx, CLSCTX_INPROC_SERVER, COINIT_MULTITHREADED, STREAM_SEEK_SET};
use windows::Win32::System::DataExchange::{CloseClipboard, EmptyClipboard, GetClipboardData, IsClipboardFormatAvailable, OpenClipboard, RegisterClipboardFormatW, SetClipboardData};
use windows::Win32::System::Memory::{GlobalAlloc, GlobalLock, GlobalSize, GlobalUnlock, GMEM_MOVEABLE};
use windows::Win32::UI::Shell::{SHCreateMemStream, HDROP};

const TEXT_W: u32 = 13; // CF_UNICODETEXT
const BITMAP: u32 = 2;
const FILES: u32 = 15; // CF_HDROP
const DIB_V5: u32 = 17;

/// What programs mark things with that nobody else should look at or keep. Windows' own history respects the last three.
const LEAVE_ALONE: [PCWSTR; 2] = [w!("Clipboard Viewer Ignore"), w!("ExcludeClipboardContentFromMonitorProcessing")];
const NOT_KEPT: [PCWSTR; 2] = [w!("CanIncludeInClipboardHistory"), w!("CanUploadToCloudClipboard")];
/// Set by us: what a phone put there may go to a phone again without a question.
const OURS: PCWSTR = w!("Cookimote");

/// One at a time: a thread that finds it closed by another one of ours would read nothing.
static TURN: Mutex<()> = Mutex::new(());

struct Open;
impl Open {
    /// Another program may be looking at it right now, so try for a moment.
    fn new(owner: Option<HWND>) -> Option<Open> {
        (0..14).find_map(|i| {
            if i > 0 {
                std::thread::sleep(Duration::from_millis(15));
            }
            unsafe { OpenClipboard(owner) }.is_ok().then_some(Open)
        })
    }
    fn has(&self, f: u32) -> bool {
        f != 0 && unsafe { IsClipboardFormatAvailable(f) }.is_ok()
    }
    /// The first bytes of a format, `most` at the most and one more, so that too much can be told from just enough.
    fn bytes(&self, f: u32, most: usize) -> Option<Vec<u8>> {
        unsafe {
            let h = HGLOBAL(GetClipboardData(f).ok()?.0);
            let n = GlobalSize(h);
            let p = GlobalLock(h) as *const u8;
            if p.is_null() {
                return None;
            }
            let v = std::slice::from_raw_parts(p, n.min(most + 1)).to_vec();
            let _ = GlobalUnlock(h);
            Some(v)
        }
    }
    fn put(&self, f: u32, b: &[u8]) -> bool {
        unsafe {
            let Ok(h) = GlobalAlloc(GMEM_MOVEABLE, b.len().max(1)) else { return false };
            let p = GlobalLock(h) as *mut u8;
            if p.is_null() {
                let _ = GlobalFree(Some(h));
                return false;
            }
            std::ptr::copy_nonoverlapping(b.as_ptr(), p, b.len());
            let _ = GlobalUnlock(h);
            let ok = SetClipboardData(f, Some(HANDLE(h.0))).is_ok();
            if !ok {
                let _ = GlobalFree(Some(h));
            }
            ok
        }
    }
}
impl Drop for Open {
    fn drop(&mut self) {
        let _ = unsafe { CloseClipboard() };
    }
}

fn named(n: PCWSTR) -> u32 {
    unsafe { RegisterClipboardFormatW(n) }
}

/// What is there, and whether the program it comes from marked it as secret.
pub fn read() -> (Content, bool) {
    let _turn = TURN.lock().unwrap_or_else(|e| e.into_inner());
    let Some(c) = Open::new(None) else { return (Content::Nothing, false) };
    let secret = !c.has(named(OURS)) && (LEAVE_ALONE.iter().any(|n| c.has(named(*n))) || NOT_KEPT.iter().any(|n| c.has(named(*n)) && c.bytes(named(*n), 4).is_some_and(|b| b.iter().take(4).all(|x| *x == 0))));
    let what = if let Some(b) = c.has(TEXT_W).then(|| c.bytes(TEXT_W, TEXT * 2 + 2)).flatten().filter(|b| b.len() > 1 && b[..2] != [0, 0]) {
        let u: Vec<u16> = b.chunks_exact(2).map(|x| u16::from_le_bytes([x[0], x[1]])).take_while(|x| *x != 0).collect();
        Content::Text(String::from_utf16_lossy(&u).replace("\r\n", "\n"))
    } else if let Some(p) = picture(&c) {
        Content::Picture(p)
    } else if let Some(l) = c.has(FILES).then(|| unsafe { GetClipboardData(FILES) }.ok()).flatten() {
        Content::Files(super::shell::names(HDROP(l.0)))
    } else {
        Content::Nothing
    };
    (what, secret)
}

fn picture(c: &Open) -> Option<Vec<u8>> {
    let png = named(w!("PNG"));
    if let Some(p) = c.has(png).then(|| c.bytes(png, PICTURE)).flatten().filter(|p| p.starts_with(b"\x89PNG")) {
        return Some(p);
    }
    if !c.has(BITMAP) {
        return None;
    }
    unsafe {
        let b = HBITMAP(GetClipboardData(BITMAP).ok()?.0);
        encode(b).ok()
    }
}

fn factory() -> windows::core::Result<IWICImagingFactory> {
    unsafe {
        let _ = CoInitializeEx(None, COINIT_MULTITHREADED);
        CoCreateInstance(&CLSID_WICImagingFactory, None, CLSCTX_INPROC_SERVER)
    }
}

pub(super) unsafe fn encode(b: HBITMAP) -> windows::core::Result<Vec<u8>> {
    unsafe {
        let f = factory()?;
        let src = f.CreateBitmapFromHBITMAP(b, HPALETTE::default(), WICBitmapIgnoreAlpha)?;
        let to = SHCreateMemStream(None).ok_or_else(windows::core::Error::empty)?;
        let enc = f.CreateEncoder(&GUID_ContainerFormatPng, std::ptr::null())?;
        enc.Initialize(&to, WICBitmapEncoderNoCache)?;
        let mut frame = None;
        enc.CreateNewFrame(&mut frame, std::ptr::null_mut())?;
        let frame = frame.ok_or_else(windows::core::Error::empty)?;
        frame.Initialize(None)?;
        frame.WriteSource(&src, std::ptr::null())?;
        frame.Commit()?;
        enc.Commit()?;
        to.Seek(0, STREAM_SEEK_SET, None)?;
        let mut out = Vec::new();
        let mut part = vec![0u8; 256 << 10];
        while out.len() <= PICTURE {
            let mut n = 0u32;
            to.Read(part.as_mut_ptr() as *mut c_void, part.len() as u32, Some(&mut n)).ok()?;
            if n == 0 {
                break;
            }
            out.extend_from_slice(&part[..n as usize]);
        }
        Ok(out)
    }
}

/// Header and pixels as every program understands them, from the bottom line up.
fn decode(png: &[u8]) -> windows::core::Result<Vec<u8>> {
    unsafe {
        let f = factory()?;
        let from = SHCreateMemStream(Some(png)).ok_or_else(windows::core::Error::empty)?;
        let d = f.CreateDecoderFromStream(&from, std::ptr::null(), WICDecodeMetadataCacheOnDemand)?;
        let s = WICConvertBitmapSource(&GUID_WICPixelFormat32bppBGRA, &d.GetFrame(0)?)?;
        let (mut w, mut h) = (0, 0);
        s.GetSize(&mut w, &mut h)?;
        // A small file can hold a picture that would fill the memory.
        if w == 0 || h == 0 || w as u64 * h as u64 > 50_000_000 {
            return Err(windows::core::Error::empty());
        }
        let line = w as usize * 4;
        let mut px = vec![0u8; line * h as usize];
        s.CopyPixels(std::ptr::null(), line as u32, &mut px)?;
        let head = BITMAPV5HEADER {
            bV5Size: size_of::<BITMAPV5HEADER>() as u32,
            bV5Width: w as i32,
            bV5Height: h as i32,
            bV5Planes: 1,
            bV5BitCount: 32,
            bV5Compression: BI_BITFIELDS,
            bV5SizeImage: px.len() as u32,
            bV5RedMask: 0xff0000,
            bV5GreenMask: 0xff00,
            bV5BlueMask: 0xff,
            bV5AlphaMask: 0xff000000,
            bV5CSType: 0x73524742, // sRGB
            bV5Intent: 4,
            ..Default::default()
        };
        let mut out = std::slice::from_raw_parts(&head as *const _ as *const u8, size_of::<BITMAPV5HEADER>()).to_vec();
        for l in px.chunks_exact(line).rev() {
            out.extend_from_slice(l);
        }
        Ok(out)
    }
}

pub fn write(what: &Content) -> bool {
    let mut l: Vec<(u32, Vec<u8>)> = match what {
        Content::Text(t) => vec![(TEXT_W, t.replace("\r\n", "\n").replace('\n', "\r\n").encode_utf16().chain([0]).flat_map(u16::to_le_bytes).collect())],
        Content::Picture(p) => match decode(p) {
            Ok(d) => vec![(DIB_V5, d), (named(w!("PNG")), p.clone())],
            Err(_) => return false,
        },
        _ => return false,
    };
    l.push((named(OURS), vec![1]));
    // It is meant to be pasted, not to be kept: Windows leaves it out of its history and does not send it to other PCs.
    l.extend(NOT_KEPT.iter().map(|n| (named(*n), vec![0; 4])));
    let _turn = TURN.lock().unwrap_or_else(|e| e.into_inner());
    let Some(c) = Open::new(Some(super::ui::host())) else { return false };
    if unsafe { EmptyClipboard() }.is_err() {
        return false;
    }
    let main = c.put(l[0].0, &l[0].1);
    for (f, b) in &l[1..] {
        c.put(*f, b);
    }
    main
}
