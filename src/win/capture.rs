//! The screen as planes of brightness and colour. The graphics card scales and converts; only the parts that changed are read back.
//! Where Windows does not allow that, the older and slower way (GDI) still gives a picture.
use crate::cpu::Shot;
use crate::geom::{Cursor, CursorImage, Monitor, News};
use crate::jpeg::{Planes, Rect};
use crate::stream::Area;
use std::collections::HashMap;
use std::ffi::c_void;
use std::time::{Duration, Instant};
use windows::core::{s, Interface, PCSTR};
use windows::Win32::Foundation::{HMODULE, RECT};
use windows::Win32::Graphics::Direct3D::Fxc::{D3DCompile, D3DCOMPILE_OPTIMIZATION_LEVEL3};
use windows::Win32::Graphics::Direct3D::*;
use windows::Win32::Graphics::Direct3D11::*;
use windows::Win32::Graphics::Dxgi::Common::*;
use windows::Win32::Graphics::Dxgi::*;
use windows::Win32::Graphics::Gdi::*;
use windows::Win32::System::RemoteDesktop::*;
use windows::Win32::System::StationsAndDesktops::{CloseDesktop, OpenInputDesktop, DESKTOP_CONTROL_FLAGS, DESKTOP_READOBJECTS};
use windows::Win32::UI::WindowsAndMessaging::*;

/// Windows shows its lock screen and its permission prompts on a desktop of their own that no program may look at.
fn shut_out() -> bool {
    unsafe { OpenInputDesktop(DESKTOP_CONTROL_FLAGS(0), false, DESKTOP_READOBJECTS).map(|d| CloseDesktop(d)).is_err() }
}
/// Which of the two it is: "lock", "ask", or nothing at all.
pub fn shut() -> &'static str {
    if !shut_out() {
        return "";
    }
    let mut p = windows::core::PWSTR::null();
    let mut n = 0;
    let locked = unsafe {
        let ok = WTSQuerySessionInformationW(None, WTS_CURRENT_SESSION, WTSSessionInfoEx, &mut p, &mut n).is_ok();
        let i = (p.0 as *const WTSINFOEXW).as_ref().filter(|i| ok && i.Level == 1).map(|i| i.Data.WTSInfoExLevel1.SessionFlags);
        WTSFreeMemory(p.0 as *mut _);
        i == Some(WTS_SESSIONSTATE_LOCK as i32)
    };
    if locked { "lock" } else { "ask" }
}

/// One pass writes a single-channel picture: brightness on top, the two colour planes below it.
/// `n` samples per direction are averaged for every output pixel, so small text stays readable when it is scaled down.
const HLSL: &str = r"
Texture2D t : register(t0); SamplerState s : register(s0);
cbuffer c : register(b0) { float4 uv; float2 size; float2 room; float4 rot; float2 off; float n; float half_; };
float4 vs(uint i : SV_VertexID) : SV_Position { return float4(i == 1 ? 3 : -1, i == 2 ? -3 : 1, 0, 1); }
float3 get(float2 p, float w, int k) {
  float3 a = 0;
  [loop] for (int y = 0; y < k; y++) [loop] for (int x = 0; x < k; x++) {
    float2 q = uv.xy + (p + w * ((float2(x, y) + .5) / k - .5)) / size * uv.zw;
    a += t.SampleLevel(s, float2(dot(q, rot.xy), dot(q, rot.zw)) + off, 0).rgb;
  }
  return a / (k * k);
}
float ps(float4 pos : SV_Position) : SV_Target {
  float2 p = pos.xy;
  if (p.y < room.y) return dot(get(p, 1, (int)n), float3(.299, .587, .114));
  p.y -= room.y; bool v;
  if (half_ > .5) { v = p.x >= room.x * .5; if (v) p.x -= room.x * .5; p *= 2; }
  else { v = p.y >= room.y; if (v) p.y -= room.y; }
  float3 c = get(p, half_ > .5 ? 2 : 1, half_ > .5 ? (int)n * 2 : (int)n);
  return dot(c, v ? float3(.5, -.418688, -.081312) : float3(-.168736, -.331264, .5)) + .50196;
}";

#[repr(C)]
struct Consts {
    uv: [f32; 4],
    size: [f32; 2],
    room: [f32; 2],
    rot: [f32; 4],
    off: [f32; 2],
    n: f32,
    half: f32,
}

struct Target {
    room: (usize, usize),
    half: bool,
    tex: ID3D11Texture2D,
    view: ID3D11RenderTargetView,
    read: ID3D11Texture2D,
}

struct Gpu {
    ctx: ID3D11DeviceContext,
    dev: ID3D11Device,
    dup: Option<IDXGIOutputDuplication>,
    out: Option<IDXGIOutput1>,
    desk: ID3D11Texture2D,
    srv: ID3D11ShaderResourceView,
    vs: ID3D11VertexShader,
    ps: ID3D11PixelShader,
    cb: ID3D11Buffer,
    smp: ID3D11SamplerState,
    /// Kept here and not per thread: whatever a thread keeps is let go while Windows holds its loader lock,
    /// and a real graphics driver then waits forever for its own threads, with the whole program behind it.
    raster: ID3D11RasterizerState,
    rot: ([f32; 4], [f32; 2]),
    held: bool,
    full: bool,
    seen: bool,
    /// When a first picture arrived that may be an empty one.
    doubt: Option<Instant>,
    targets: Vec<Target>,
    mapped: Option<ID3D11Texture2D>,
    meta: Vec<u8>,
}

/// More than any monitor: everything changed.
const ALL: Rect = Rect { x: 0, y: 0, w: 1 << 20, h: 1 << 20 };

/// What Windows answers while it changes the picture mode, for example when a film goes full screen: access denied, access lost, not now, mode change, session.
const BUSY: [&str; 5] = ["0x80070005", "0x887A0026", "0x887A0022", "0x887A0025", "0x887A0028"];

fn msg(e: windows::core::Error) -> String {
    format!("0x{:08X}", e.code().0)
}

impl Gpu {
    fn new(m: &Monitor) -> Result<Gpu, String> {
        unsafe {
            let f: IDXGIFactory1 = CreateDXGIFactory1().map_err(msg)?;
            let mut i = 0;
            while let Ok(a) = f.EnumAdapters1(i) {
                i += 1;
                let mut j = 0;
                while let Ok(o) = a.EnumOutputs(j) {
                    j += 1;
                    let r = o.GetDesc().map_err(msg)?.DesktopCoordinates;
                    if (r.left, r.top) == (m.x, m.y) {
                        return Self::open(&a.cast().map_err(msg)?, &o.cast().map_err(msg)?);
                    }
                }
            }
            Err("output".into())
        }
    }
    unsafe fn open(a: &IDXGIAdapter, o: &IDXGIOutput1) -> Result<Gpu, String> {
        unsafe {
            let (mut dev, mut ctx) = (None, None);
            D3D11CreateDevice(a, D3D_DRIVER_TYPE_UNKNOWN, HMODULE::default(), D3D11_CREATE_DEVICE_BGRA_SUPPORT, Some(&[D3D_FEATURE_LEVEL_11_1, D3D_FEATURE_LEVEL_11_0, D3D_FEATURE_LEVEL_10_1, D3D_FEATURE_LEVEL_10_0]), D3D11_SDK_VERSION, Some(&mut dev), None, Some(&mut ctx)).map_err(msg)?;
            let (dev, ctx): (ID3D11Device, ID3D11DeviceContext) = (dev.ok_or("device")?, ctx.ok_or("context")?);
            if let Ok(d) = dev.cast::<IDXGIDevice>() {
                let _ = d.SetGPUThreadPriority(5);
            }
            let (dup, rot, (w, h)) = Self::duplicate(o, &dev)?;
            let mut g = Self::pipeline(dev, ctx, w, h)?;
            (g.dup, g.out, g.rot, g.full) = (Some(dup), Some(o.clone()), rot, rot.0[0] == 1.0);
            Ok(g)
        }
    }

    #[allow(clippy::type_complexity)]
    unsafe fn duplicate(o: &IDXGIOutput1, dev: &ID3D11Device) -> Result<(IDXGIOutputDuplication, ([f32; 4], [f32; 2]), (u32, u32)), String> {
        unsafe {
            let dup = o.DuplicateOutput(dev).map_err(msg)?;
            let d = dup.GetDesc();
            // A turned monitor is delivered unturned; the shader turns it while scaling.
            let rot = match d.Rotation {
                DXGI_MODE_ROTATION_ROTATE90 => ([0.0, 1.0, -1.0, 0.0], [0.0, 1.0]),
                DXGI_MODE_ROTATION_ROTATE180 => ([-1.0, 0.0, 0.0, -1.0], [1.0, 1.0]),
                DXGI_MODE_ROTATION_ROTATE270 => ([0.0, -1.0, 1.0, 0.0], [1.0, 0.0]),
                _ => ([1.0, 0.0, 0.0, 1.0], [0.0, 0.0]),
            };
            let turned = matches!(d.Rotation, DXGI_MODE_ROTATION_ROTATE90 | DXGI_MODE_ROTATION_ROTATE270);
            let (w, h) = if turned { (d.ModeDesc.Height, d.ModeDesc.Width) } else { (d.ModeDesc.Width, d.ModeDesc.Height) };
            Ok((dup, rot, (w, h)))
        }
    }

    /// A film entering or leaving full screen takes the picture away for a moment. Starting over on the graphics card
    /// right then, again and again, gets in the way of the very program that is switching. So: let go, give it time,
    /// and carry on with everything that is already there.
    fn resume(&mut self) -> Result<(), String> {
        self.done();
        if let Some(d) = self.dup.take().filter(|_| std::mem::take(&mut self.held)) {
            let _ = unsafe { d.ReleaseFrame() };
        }
        let o = self.out.clone().ok_or("output")?;
        let mut e = String::new();
        for pause in [150, 150, 250, 400] {
            std::thread::sleep(Duration::from_millis(pause));
            match unsafe { Self::duplicate(&o, &self.dev) } {
                Ok((dup, rot, _)) => {
                    (self.dup, self.rot, self.full, self.seen, self.doubt) = (Some(dup), rot, rot.0[0] == 1.0, false, None);
                    return Ok(());
                }
                Err(x) if BUSY.contains(&x.as_str()) => e = x,
                Err(x) => return Err(x),
            }
        }
        Err(e)
    }

    /// Everything that turns a picture of the desktop into planes.
    unsafe fn pipeline(dev: ID3D11Device, ctx: ID3D11DeviceContext, w: u32, h: u32) -> Result<Gpu, String> {
        unsafe {
            let t = D3D11_TEXTURE2D_DESC { Width: w, Height: h, MipLevels: 1, ArraySize: 1, Format: DXGI_FORMAT_B8G8R8A8_UNORM, SampleDesc: DXGI_SAMPLE_DESC { Count: 1, Quality: 0 }, Usage: D3D11_USAGE_DEFAULT, BindFlags: D3D11_BIND_SHADER_RESOURCE.0 as u32, ..Default::default() };
            let (mut desk, mut srv, mut vs, mut ps, mut cb, mut smp) = (None, None, None, None, None, None);
            dev.CreateTexture2D(&t, None, Some(&mut desk)).map_err(msg)?;
            let desk = desk.ok_or("texture")?;
            dev.CreateShaderResourceView(&desk, None, Some(&mut srv)).map_err(msg)?;
            let code = |entry: PCSTR, kind: PCSTR| -> Result<ID3DBlob, String> {
                let (mut b, mut e) = (None, None);
                D3DCompile(HLSL.as_ptr() as *const c_void, HLSL.len(), None, None, None, entry, kind, D3DCOMPILE_OPTIMIZATION_LEVEL3, 0, &mut b, Some(&mut e)).map_err(|x| match e {
                    Some(e) => String::from_utf8_lossy(std::slice::from_raw_parts(e.GetBufferPointer() as *const u8, e.GetBufferSize())).into_owned(),
                    None => msg(x),
                })?;
                b.ok_or_else(|| "shader".into())
            };
            let bytes = |b: &ID3DBlob| std::slice::from_raw_parts(b.GetBufferPointer() as *const u8, b.GetBufferSize());
            dev.CreateVertexShader(bytes(&code(s!("vs"), s!("vs_4_0"))?), None, Some(&mut vs)).map_err(msg)?;
            dev.CreatePixelShader(bytes(&code(s!("ps"), s!("ps_4_0"))?), None, Some(&mut ps)).map_err(msg)?;
            dev.CreateBuffer(&D3D11_BUFFER_DESC { ByteWidth: size_of::<Consts>() as u32, Usage: D3D11_USAGE_DEFAULT, BindFlags: D3D11_BIND_CONSTANT_BUFFER.0 as u32, ..Default::default() }, None, Some(&mut cb)).map_err(msg)?;
            dev.CreateSamplerState(&D3D11_SAMPLER_DESC { Filter: D3D11_FILTER_MIN_MAG_MIP_LINEAR, AddressU: D3D11_TEXTURE_ADDRESS_CLAMP, AddressV: D3D11_TEXTURE_ADDRESS_CLAMP, AddressW: D3D11_TEXTURE_ADDRESS_CLAMP, MaxLOD: f32::MAX, ..Default::default() }, Some(&mut smp)).map_err(msg)?;
            let mut raster = None;
            dev.CreateRasterizerState(&D3D11_RASTERIZER_DESC { FillMode: D3D11_FILL_SOLID, CullMode: D3D11_CULL_NONE, ScissorEnable: true.into(), DepthClipEnable: true.into(), ..Default::default() }, Some(&mut raster)).map_err(msg)?;
            Ok(Gpu { raster: raster.ok_or("rasterizer")?, ctx, dev, dup: None, out: None, desk, srv: srv.ok_or("view")?, vs: vs.ok_or("vs")?, ps: ps.ok_or("ps")?, cb: cb.ok_or("buffer")?, smp: smp.ok_or("sampler")?, rot: ([1.0, 0.0, 0.0, 1.0], [0.0, 0.0]), held: false, full: false, seen: false, doubt: None, targets: Vec::new(), mapped: None, meta: Vec::new() })
        }
    }

    /// Right after the start Windows may hand over an empty picture and the real one a moment later.
    /// On a screen where nothing moves no other one follows, so then the first counts.
    fn believe(&mut self) -> News {
        if !self.seen && self.doubt.is_some_and(|t| t.elapsed() > Duration::from_millis(250)) {
            self.seen = true;
            return News::Rects(vec![ALL]);
        }
        News::None
    }

    fn next(&mut self, wait: Duration) -> Result<News, String> {
        let dup = self.dup.clone().ok_or("duplication")?;
        unsafe {
            if std::mem::take(&mut self.held) {
                let _ = dup.ReleaseFrame();
            }
            let (mut i, mut r) = (DXGI_OUTDUPL_FRAME_INFO::default(), None);
            match dup.AcquireNextFrame((wait.as_micros() as u32).div_ceil(1000), &mut i, &mut r) {
                Err(e) if e.code() == DXGI_ERROR_WAIT_TIMEOUT => return Ok(self.believe()),
                Err(e) => return Err(msg(e)),
                Ok(()) => self.held = true,
            }
            if i.LastPresentTime == 0 && self.seen {
                return Ok(News::None); // only the pointer moved
            }
            let t: ID3D11Texture2D = r.ok_or("frame")?.cast().map_err(msg)?;
            self.fit(&t)?;
            self.ctx.CopyResource(&self.desk, &t);
            if i.LastPresentTime == 0 {
                self.doubt.get_or_insert_with(Instant::now);
                return Ok(self.believe());
            }
            if !std::mem::replace(&mut self.seen, true) || !self.full || i.TotalMetadataBufferSize == 0 {
                return Ok(News::Rects(vec![ALL]));
            }
            // Where windows were moved to counts as changed, like everything that was drawn anew.
            let mut v = Vec::new();
            self.meta.resize(i.TotalMetadataBufferSize as usize, 0);
            let mut n = 0;
            let mut put = |r: &RECT| v.push(Rect { x: r.left.max(0) as usize, y: r.top.max(0) as usize, w: (r.right - r.left).max(0) as usize, h: (r.bottom - r.top).max(0) as usize });
            if dup.GetFrameMoveRects(self.meta.len() as u32, self.meta.as_mut_ptr() as *mut _, &mut n).is_err() {
                return Ok(News::Rects(vec![ALL]));
            }
            let moves = std::slice::from_raw_parts(self.meta.as_ptr() as *const DXGI_OUTDUPL_MOVE_RECT, n as usize / size_of::<DXGI_OUTDUPL_MOVE_RECT>());
            moves.iter().for_each(|m| put(&std::ptr::read_unaligned(&m.DestinationRect)));
            if dup.GetFrameDirtyRects(self.meta.len() as u32, self.meta.as_mut_ptr() as *mut _, &mut n).is_err() {
                return Ok(News::Rects(vec![ALL]));
            }
            let dirty = std::slice::from_raw_parts(self.meta.as_ptr() as *const RECT, n as usize / size_of::<RECT>());
            dirty.iter().for_each(&mut put);
            Ok(News::Rects(v))
        }
    }

    /// Our copy has to match what Windows hands over, whatever the monitor is set to.
    unsafe fn fit(&mut self, t: &ID3D11Texture2D) -> Result<(), String> {
        unsafe {
            let (mut a, mut b) = (D3D11_TEXTURE2D_DESC::default(), D3D11_TEXTURE2D_DESC::default());
            t.GetDesc(&mut a);
            self.desk.GetDesc(&mut b);
            if (a.Width, a.Height, a.Format) == (b.Width, b.Height, b.Format) {
                return Ok(());
            }
            (b.Width, b.Height, b.Format) = (a.Width, a.Height, a.Format);
            let (mut desk, mut srv) = (None, None);
            self.dev.CreateTexture2D(&b, None, Some(&mut desk)).map_err(msg)?;
            self.desk = desk.ok_or("texture")?;
            self.dev.CreateShaderResourceView(&self.desk, None, Some(&mut srv)).map_err(msg)?;
            self.srv = srv.ok_or("view")?;
            Ok(())
        }
    }

    fn target(&mut self, room: (usize, usize), half: bool) -> Result<usize, String> {
        if let Some(i) = self.targets.iter().position(|t| t.room == room && t.half == half) {
            return Ok(i);
        }
        if self.targets.len() > 5 {
            self.targets.remove(0);
        }
        let mut d = D3D11_TEXTURE2D_DESC { Width: room.0 as u32, Height: (room.1 * if half { 3 } else { 6 } / 2) as u32, MipLevels: 1, ArraySize: 1, Format: DXGI_FORMAT_R8_UNORM, SampleDesc: DXGI_SAMPLE_DESC { Count: 1, Quality: 0 }, Usage: D3D11_USAGE_DEFAULT, BindFlags: D3D11_BIND_RENDER_TARGET.0 as u32, ..Default::default() };
        let (mut tex, mut view, mut read) = (None, None, None);
        unsafe {
            self.dev.CreateTexture2D(&d, None, Some(&mut tex)).map_err(msg)?;
            let tex: ID3D11Texture2D = tex.ok_or("target")?;
            self.dev.CreateRenderTargetView(&tex, None, Some(&mut view)).map_err(msg)?;
            (d.Usage, d.BindFlags, d.CPUAccessFlags) = (D3D11_USAGE_STAGING, 0, D3D11_CPU_ACCESS_READ.0 as u32);
            self.dev.CreateTexture2D(&d, None, Some(&mut read)).map_err(msg)?;
            self.targets.push(Target { room, half, tex, view: view.ok_or("target")?, read: read.ok_or("target")? });
        }
        Ok(self.targets.len() - 1)
    }

    fn planes(&mut self, m: &Monitor, a: &Area, rects: &[Rect], half: bool) -> Result<Planes, String> {
        self.done();
        let room = (a.w.next_multiple_of(16), a.h.next_multiple_of(16));
        let i = self.target(room, half)?;
        let (mw, mh) = (m.w as f32, m.h as f32);
        let c = Consts {
            uv: [a.x as f32 / mw, a.y as f32 / mh, a.sw as f32 / mw, a.sh as f32 / mh],
            size: [a.w as f32, a.h as f32],
            room: [room.0 as f32, room.1 as f32],
            rot: self.rot.0,
            off: self.rot.1,
            n: (a.sw as f32 / a.w as f32 - 0.02).ceil().clamp(1.0, 4.0),
            half: half as u32 as f32,
        };
        let (rw, rh) = (room.0 as u32, room.1 as u32);
        // Pieces of the packed picture that belong to a piece of the screen: its brightness and both colours.
        let pieces: Vec<[u32; 4]> = rects
            .iter()
            .flat_map(|r| {
                let (x, y, e, b) = (r.x as u32, r.y as u32, (r.x + r.w).next_multiple_of(16) as u32, (r.y + r.h).next_multiple_of(16) as u32);
                if half {
                    [[x, y, e, b], [x / 2, rh + y / 2, e / 2, rh + b / 2], [rw / 2 + x / 2, rh + y / 2, rw / 2 + e / 2, rh + b / 2]]
                } else {
                    [[x, y, e, b], [x, rh + y, e, rh + b], [x, 2 * rh + y, e, 2 * rh + b]]
                }
            })
            .collect();
        unsafe {
            let (x, t) = (&self.ctx, &self.targets[i]);
            x.UpdateSubresource(&self.cb, 0, None, &c as *const _ as *const c_void, 0, 0);
            x.OMSetRenderTargets(Some(&[Some(t.view.clone())]), None);
            x.IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
            x.VSSetShader(&self.vs, None);
            x.PSSetShader(&self.ps, None);
            x.PSSetConstantBuffers(0, Some(&[Some(self.cb.clone())]));
            x.PSSetShaderResources(0, Some(&[Some(self.srv.clone())]));
            x.PSSetSamplers(0, Some(&[Some(self.smp.clone())]));
            x.RSSetState(&self.raster);
            // Drawing only where it is needed: a view per piece keeps even a slow graphics card quick.
            for p in &pieces {
                x.RSSetViewports(Some(&[D3D11_VIEWPORT { TopLeftX: 0.0, TopLeftY: 0.0, Width: rw as f32, Height: (rh * if half { 3 } else { 6 } / 2) as f32, MinDepth: 0.0, MaxDepth: 1.0 }]));
                x.RSSetScissorRects(Some(&[RECT { left: p[0] as i32, top: p[1] as i32, right: p[2] as i32, bottom: p[3] as i32 }]));
                x.Draw(3, 0);
            }
            for p in &pieces {
                x.CopySubresourceRegion(&t.read, 0, p[0], p[1], 0, &t.tex, 0, Some(&D3D11_BOX { left: p[0], top: p[1], front: 0, right: p[2], bottom: p[3], back: 1 }));
            }
            let mut map = D3D11_MAPPED_SUBRESOURCE::default();
            x.Map(&t.read, 0, D3D11_MAP_READ, 0, Some(&mut map)).map_err(msg)?;
            self.mapped = Some(t.read.clone());
            let (base, pitch) = (map.pData as *const u8, map.RowPitch as usize);
            let u = base.add(room.1 * pitch);
            Ok(Planes { y: base, u, v: if half { u.add(room.0 / 2) } else { u.add(room.1 * pitch) }, pitch, pitch_c: pitch, half })
        }
    }
    fn done(&mut self) {
        if let Some(t) = self.mapped.take() {
            unsafe { self.ctx.Unmap(&t, 0) };
        }
    }
}

impl Drop for Gpu {
    fn drop(&mut self) {
        self.done();
        if let Some(d) = self.dup.as_ref().filter(|_| self.held) {
            let _ = unsafe { d.ReleaseFrame() };
        }
    }
}

struct Gdi {
    shots: HashMap<u64, (Area, Shot)>,
    next: Instant,
    looked: Instant,
}

impl Gdi {
    fn grab(&mut self, m: &Monitor, a: &Area) -> Result<bool, String> {
        let e = self.shots.entry(a.key).or_insert_with(|| (*a, Shot::default()));
        let new = e.1.next(a.w, a.h) || e.0 != *a;
        e.0 = *a;
        unsafe {
            let screen = GetDC(None);
            let dc = CreateCompatibleDC(Some(screen));
            let i = BITMAPINFO { bmiHeader: BITMAPINFOHEADER { biSize: size_of::<BITMAPINFOHEADER>() as u32, biWidth: a.w as i32, biHeight: -(a.h as i32), biPlanes: 1, biBitCount: 32, ..Default::default() }, ..Default::default() };
            let mut bits: *mut c_void = std::ptr::null_mut();
            let r = CreateDIBSection(Some(screen), &i, DIB_RGB_COLORS, &mut bits, None, 0).map_err(msg).and_then(|b| {
                let old = SelectObject(dc, b.into());
                SetStretchBltMode(dc, HALFTONE);
                let _ = SetBrushOrgEx(dc, 0, 0, None);
                let ok = StretchBlt(dc, 0, 0, a.w as i32, a.h as i32, Some(screen), m.x + a.x as i32, m.y + a.y as i32, a.sw as i32, a.sh as i32, SRCCOPY | CAPTUREBLT).as_bool();
                let _ = GdiFlush();
                if ok {
                    e.1.px.copy_from_slice(std::slice::from_raw_parts(bits as *const u8, a.w * a.h * 4));
                }
                SelectObject(dc, old);
                let _ = DeleteObject(b.into());
                if ok { Ok(()) } else { Err("StretchBlt".into()) }
            });
            let _ = DeleteDC(dc);
            ReleaseDC(None, screen);
            r.map(|_| new)
        }
    }
}

enum How {
    Gpu(Box<Gpu>),
    Gdi(Gdi, String, Instant),
}

pub struct Capture {
    m: Monitor,
    how: How,
}

impl Capture {
    /// An empty error text means: nothing is wrong, the PC is only locked.
    pub fn new(m: &Monitor) -> Result<Capture, String> {
        if shut_out() {
            return Err(String::new());
        }
        let mut tries = 0;
        let quick = loop {
            match Gpu::new(m) {
                Err(e) if tries < 6 && BUSY.contains(&e.as_str()) => {
                    tries += 1;
                    std::thread::sleep(Duration::from_millis(80));
                }
                r => break r,
            }
        };
        let how = match quick {
            Ok(g) => How::Gpu(Box::new(g)),
            Err(why) => {
                let mut g = Gdi { shots: HashMap::new(), next: Instant::now(), looked: Instant::now() };
                g.grab(m, &Area { key: 0, x: 0, y: 0, sw: 64, sh: 64, w: 64, h: 64 }).map_err(|e| format!("{why}, {e}"))?;
                How::Gdi(g, why, Instant::now())
            }
        };
        Ok(Capture { m: m.clone(), how })
    }
    pub fn slow_way(&self) -> Option<String> {
        match &self.how {
            How::Gdi(_, why, _) => Some(why.clone()),
            _ => None,
        }
    }
    pub fn next(&mut self, wait: Duration) -> Result<News, String> {
        match &mut self.how {
            How::Gpu(g) => match g.next(wait) {
                Err(e) if BUSY.contains(&e.as_str()) && !shut_out() => g.resume().map(|_| News::None),
                r => r,
            },
            How::Gdi(g, why, since) => {
                // The quick way may only have been busy for a moment (a lock screen, a game changing the resolution): try it again now and then.
                if since.elapsed() > Duration::from_secs(if BUSY.contains(&why.as_str()) { 3 } else { 20 }) {
                    *since = Instant::now();
                    if Gpu::new(&self.m).is_ok() {
                        return Err("again".into());
                    }
                }
                let now = Instant::now();
                // This way there is no error when the PC gets locked, the picture just stops.
                if now.duration_since(g.looked) > Duration::from_millis(700) {
                    g.looked = now;
                    if shut_out() {
                        return Err("locked".into());
                    }
                }
                if now + wait < g.next {
                    std::thread::sleep(wait);
                    return Ok(News::None);
                }
                std::thread::sleep(g.next.saturating_duration_since(now));
                g.next = Instant::now() + Duration::from_millis(15);
                Ok(News::Look)
            }
        }
    }
    pub fn compare(&mut self, a: &Area) -> Vec<Rect> {
        match &mut self.how {
            How::Gdi(g, ..) => match g.grab(&self.m, a) {
                Ok(true) => vec![Rect { x: 0, y: 0, w: a.w, h: a.h }],
                Ok(false) => g.shots.get(&a.key).map(|s| s.1.changes()).unwrap_or_default(),
                Err(_) => Vec::new(),
            },
            _ => Vec::new(),
        }
    }
    /// False until the first picture is there.
    pub fn ready(&self) -> bool {
        match &self.how {
            How::Gpu(g) => g.seen,
            _ => true,
        }
    }
    pub fn planes(&mut self, a: &Area, rects: &[Rect], half: bool) -> Result<Planes, String> {
        match &mut self.how {
            How::Gpu(g) => g.planes(&self.m, a, rects, half),
            How::Gdi(g, ..) => {
                if g.shots.get(&a.key).is_none_or(|s| s.0 != *a) {
                    g.grab(&self.m, a)?;
                }
                g.shots.get_mut(&a.key).map(|s| s.1.planes(rects, half)).ok_or_else(|| "shot".into())
            }
        }
    }
    pub fn done(&mut self) {
        if let How::Gpu(g) = &mut self.how {
            g.done();
        }
    }
}

// ---- the pointer ----

pub fn cursor(m: &Monitor) -> Option<Cursor> {
    let mut i = CURSORINFO { cbSize: size_of::<CURSORINFO>() as u32, ..Default::default() };
    unsafe { GetCursorInfo(&mut i) }.ok()?;
    // Windows hides it while a finger touches the screen, and films hide it too.
    if i.flags != CURSOR_SHOWING || i.hCursor.is_invalid() {
        return None;
    }
    let (x, y) = (i.ptScreenPos.x - m.x, i.ptScreenPos.y - m.y);
    ((0..m.w).contains(&x) && (0..m.h).contains(&y)).then(|| Cursor { x: x * 10000 / m.w, y: y * 10000 / m.h, shape: i.hCursor.0 as usize as u64 })
}

/// Draws the pointer once on black and once on white; the difference tells how see-through every pixel is.
pub fn cursor_image(shape: u64) -> Option<CursorImage> {
    unsafe {
        let h = HICON(shape as usize as *mut c_void);
        let mut i = ICONINFO::default();
        GetIconInfo(h, &mut i).ok()?;
        let mut b = BITMAP::default();
        let mono = i.hbmColor.is_invalid();
        GetObjectW(if mono { i.hbmMask } else { i.hbmColor }.into(), size_of::<BITMAP>() as i32, Some(&mut b as *mut _ as *mut c_void));
        let _ = DeleteObject(i.hbmMask.into());
        if !mono {
            let _ = DeleteObject(i.hbmColor.into());
        }
        let (w, hh) = (b.bmWidth as usize, if mono { b.bmHeight / 2 } else { b.bmHeight } as usize);
        if w == 0 || hh == 0 || w > 256 || hh > 256 {
            return None;
        }
        let draw = |fill: u8| -> Option<Vec<u8>> {
            let screen = GetDC(None);
            let dc = CreateCompatibleDC(Some(screen));
            let info = BITMAPINFO { bmiHeader: BITMAPINFOHEADER { biSize: size_of::<BITMAPINFOHEADER>() as u32, biWidth: w as i32, biHeight: -(hh as i32), biPlanes: 1, biBitCount: 32, ..Default::default() }, ..Default::default() };
            let mut bits: *mut c_void = std::ptr::null_mut();
            let r = CreateDIBSection(Some(screen), &info, DIB_RGB_COLORS, &mut bits, None, 0).ok().map(|bmp| {
                let old = SelectObject(dc, bmp.into());
                let px = std::slice::from_raw_parts_mut(bits as *mut u8, w * hh * 4);
                px.fill(fill);
                let _ = DrawIconEx(dc, 0, 0, h, w as i32, hh as i32, 0, None, DI_NORMAL);
                let _ = GdiFlush();
                let v = px.to_vec();
                SelectObject(dc, old);
                let _ = DeleteObject(bmp.into());
                v
            });
            let _ = DeleteDC(dc);
            ReleaseDC(None, screen);
            r
        };
        let (black, white) = (draw(0)?, draw(255)?);
        let mut rgba = Vec::with_capacity(w * hh * 4);
        for (k, l) in black.chunks_exact(4).zip(white.chunks_exact(4)) {
            let gap = l[1] as i32 - k[1] as i32;
            if gap < -40 {
                // Inverts what is under it, like the text pointer: dark reads well on most pages, and it gets a light edge on the phone.
                rgba.extend([20, 24, 40, 255]);
                continue;
            }
            let a = (255 - gap).clamp(0, 255);
            let c = |v: u8| if a == 0 { 0 } else { (v as i32 * 255 / a).min(255) as u8 };
            rgba.extend([c(k[2]), c(k[1]), c(k[0]), a as u8]);
        }
        Some(CursorImage { w, h: hh, x: i.xHotspot as usize, y: i.yHotspot as usize, rgba })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    /// The graphics card and the processor have to agree about the same picture. Runs in Wine too, which has no screen duplication.
    #[test]
    fn gpu_matches_cpu() {
        unsafe {
            let (mut dev, mut ctx) = (None, None);
            D3D11CreateDevice(None, D3D_DRIVER_TYPE_HARDWARE, HMODULE::default(), D3D11_CREATE_DEVICE_BGRA_SUPPORT, None, D3D11_SDK_VERSION, Some(&mut dev), None, Some(&mut ctx)).unwrap();
            let (w, h) = (640usize, 360usize);
            let px: Vec<u8> = (0..w * h).flat_map(|i| { let (x, y) = (i % w, i / w); [(x * 255 / w) as u8, (y * 255 / h) as u8, (((x / 40 + y / 40) % 2) * 200 + 20) as u8, 255] }).collect();
            let mut p = Gpu::pipeline(dev.unwrap(), ctx.unwrap(), w as u32, h as u32).unwrap();
            let m = Monitor { x: 0, y: 0, w: w as i32, h: h as i32, name: String::new(), main: true };
            p.ctx.UpdateSubresource(&p.desk, 0, None, px.as_ptr() as *const c_void, w as u32 * 4, 0);
            for (a, rects) in [
                (Area { key: 1, x: 0, y: 0, sw: w, sh: h, w, h }, vec![Rect { x: 0, y: 0, w, h }]),
                (Area { key: 1, x: 0, y: 0, sw: w, sh: h, w: 401, h: 226 }, vec![Rect { x: 0, y: 0, w: 401, h: 226 }]),
                (Area { key: 1, x: 100, y: 60, sw: 200, sh: 112, w: 200, h: 112 }, vec![Rect { x: 32, y: 32, w: 64, h: 32 }, Rect { x: 128, y: 64, w: 72, h: 48 }]),
            ] {
                for half in [true, false] {
                    let mut s = Shot::default();
                    s.next(a.w, a.h);
                    crate::cpu::scale(&px, w, &a, Rect { x: 0, y: 0, w: a.w, h: a.h }, &mut s.px);
                    let want = s.planes(&rects, half);
                    let got = p.planes(&m, &a, &rects, half).unwrap();
                    let (mut worst, mut sum, mut n) = (0, 0u64, 0u64);
                    for r in &rects {
                        for y in r.y..r.y + r.h {
                            for x in r.x..r.x + r.w {
                                let k = if half { 2 } else { 1 };
                                let d = |a: *const u8, b: *const u8, i: usize, j: usize| (*a.add(i) as i32 - *b.add(j) as i32).unsigned_abs();
                                let (i, j) = (y / k * got.pitch_c + x / k, y / k * want.pitch_c + x / k);
                                for e in [d(got.y, want.y, y * got.pitch + x, y * want.pitch + x), d(got.u, want.u, i, j), d(got.v, want.v, i, j)] {
                                    worst = worst.max(e);
                                    sum += e as u64;
                                    n += 1;
                                }
                            }
                        }
                    }
                    let mean = sum as f64 / n as f64;
                    println!("{}x{} half {half}: mean {mean:.2} worst {worst}", a.w, a.h);
                    assert!(mean < 2.0, "{a:?} {half} {mean} {worst}");
                    p.done();
                }
            }
        }
    }
}
