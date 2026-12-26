// Which keys reach a page in WebView2: in a window, and on the whole screen with navigator.keyboard.lock().
using System.Net; using System.Runtime.InteropServices; using System.Text; using Microsoft.Web.WebView2.Core; using Microsoft.Web.WebView2.WinForms;
static class P {
  [DllImport("user32")] static extern IntPtr GetForegroundWindow(); [DllImport("user32")] static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr h, StringBuilder b, int n); [DllImport("user32", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder b, int n);
  [DllImport("user32")] static extern bool SetCursorPos(int x, int y); [DllImport("user32")] static extern void mouse_event(uint f, int x, int y, uint d, UIntPtr e); [DllImport("user32")] static extern uint SendInput(uint n, INPUT[] i, int size); [DllImport("user32")] static extern uint MapVirtualKey(uint c, uint t);
  [StructLayout(LayoutKind.Sequential)] struct KEYBDINPUT { public ushort vk, scan; public uint flags, time; public UIntPtr extra; public uint a, b; }
  [StructLayout(LayoutKind.Sequential)] struct INPUT { public uint type; public KEYBDINPUT k; }
  static readonly HashSet<int> EXT = new() { 0x5B, 0x25, 0x26, 0x27, 0x28, 0x2C, 0xAF, 0xAE };
  static void Key(int vk, bool down) { var i = new INPUT { type = 1, k = new KEYBDINPUT { vk = (ushort)vk, scan = (ushort)MapVirtualKey((uint)vk, 0), flags = (down ? 0u : 2u) | (EXT.Contains(vk) ? 1u : 0u) } }; SendInput(1, new[] { i }, Marshal.SizeOf<INPUT>()); }
  static string Front() { var h = GetForegroundWindow(); var t = new StringBuilder(200); var c = new StringBuilder(200); GetWindowText(h, t, 200); GetClassName(h, c, 200); return $"{c} \"{t}\""; }
  static readonly List<string> heard = new(); static Form f; static WebView2 v; static bool full;
  const string PAGE = @"<!doctype html><title>Lab</title><body style='margin:0;background:#123;color:#fff;font:20px sans-serif'><button id=b style='position:fixed;left:40px;top:60px;width:300px;height:100px'>Full</button><button id=c style='position:fixed;left:40px;top:260px;width:300px;height:100px'>Lock without the whole screen</button><script>
const say = o => chrome.webview.postMessage(JSON.stringify(o));
for (const k of ['keydown', 'keyup']) addEventListener(k, e => { e.preventDefault(); say({ k, code: e.code, key: e.key, rep: e.repeat }); }, true);
b.onclick = async () => { try { await document.documentElement.requestFullscreen(); say({ full: !!document.fullscreenElement }); } catch (e) { say({ err: 'full ' + e }); } try { await navigator.keyboard.lock(); say({ lock: 'ok' }); } catch (e) { say({ err: 'lock ' + e }); } };
c.onclick = async () => { try { await navigator.keyboard.lock(); say({ lock: 'ok, no whole screen' }); } catch (e) { say({ err: 'lock ' + e }); } };
document.addEventListener('fullscreenchange', () => say({ fs: !!document.fullscreenElement })); addEventListener('blur', () => say({ blur: 1 })); addEventListener('focus', () => say({ focus: 1 }));
say({ ready: 1, ua: navigator.userAgent, kb: !!navigator.keyboard, secure: isSecureContext });
</script>";
  [STAThread] static void Main() {
    Application.SetHighDpiMode(HighDpiMode.PerMonitorV2); var srv = new HttpListener(); srv.Prefixes.Add("http://127.0.0.1:5123/"); srv.Start();
    new Thread(() => { while (true) { var c = srv.GetContext(); var b = Encoding.UTF8.GetBytes(PAGE); c.Response.ContentType = "text/html; charset=utf-8"; c.Response.OutputStream.Write(b); c.Response.Close(); } }) { IsBackground = true }.Start();
    f = new Form { Text = "Lab window", Width = 900, Height = 600, StartPosition = FormStartPosition.Manual, Left = 60, Top = 40 }; v = new WebView2 { Dock = DockStyle.Fill }; f.Controls.Add(v);
    f.Shown += async (_, _) => {
      var env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(Path.GetTempPath(), "lab-wv")); await v.EnsureCoreWebView2Async(env); Console.WriteLine("WebView2 " + env.BrowserVersionString);
      v.CoreWebView2.Settings.AreBrowserAcceleratorKeysEnabled = false; v.CoreWebView2.Settings.AreDevToolsEnabled = false;
      v.CoreWebView2.WebMessageReceived += (_, a) => { lock (heard) heard.Add(a.TryGetWebMessageAsString()); };
      v.CoreWebView2.ContainsFullScreenElementChanged += (_, _) => { full = v.CoreWebView2.ContainsFullScreenElement; lock (heard) heard.Add("host: whole screen " + full); if (full) { f.FormBorderStyle = FormBorderStyle.None; f.Bounds = Screen.FromControl(f).Bounds; } else { f.FormBorderStyle = FormBorderStyle.Sizable; f.Bounds = new Rectangle(60, 40, 900, 600); } };
      v.CoreWebView2.PermissionRequested += (_, a) => { lock (heard) heard.Add("asked for permission: " + a.PermissionKind); };
      v.Source = new Uri("http://127.0.0.1:5123/"); new Thread(Go) { IsBackground = true }.Start();
    };
    Application.Run(f);
  }
  static List<string> Take() { lock (heard) { var l = heard.ToList(); heard.Clear(); return l; } }
  static void Click(int x, int y) { var p = (Point)f.Invoke(() => v.PointToScreen(new Point(x, y))); SetCursorPos(p.X, p.Y); Thread.Sleep(150); mouse_event(2, 0, 0, 0, UIntPtr.Zero); Thread.Sleep(50); mouse_event(4, 0, 0, 0, UIntPtr.Zero); Thread.Sleep(900); }
  static string Short(List<string> l) => string.Join(" ", l.Select(s => { var m = System.Text.RegularExpressions.Regex.Match(s, "\"k\":\"key(down|up)\",\"code\":\"(\\w*)\",\"key\":\"([^\"]*)\""); return m.Success ? (m.Groups[1].Value == "down" ? "+" : "-") + m.Groups[2].Value : "[" + s + "]"; }));
  static void Try(string where) {
    var mine = (string)f.Invoke(() => { f.Activate(); v.Focus(); return ""; }); var keys = new (string, int[], int)[] { ("Alt+Tab", new[] { 0x12, 0x09 }, 60), ("Win", new[] { 0x5B }, 60), ("Win+D", new[] { 0x5B, 0x44 }, 60), ("Alt+Esc", new[] { 0x12, 0x1B }, 60), ("Ctrl+Esc", new[] { 0x11, 0x1B }, 60), ("Esc", new[] { 0x1B }, 60), ("Ctrl+W", new[] { 0x11, 0x57 }, 60), ("F11", new[] { 0x7A }, 60), ("F5", new[] { 0x74 }, 60), ("Ctrl+P", new[] { 0x11, 0x50 }, 60), ("Alt+Space", new[] { 0x12, 0x20 }, 60), ("Alt alone", new[] { 0x12 }, 60), ("F10", new[] { 0x79 }, 60), ("PrtSc", new[] { 0x2C }, 60), ("Win+R", new[] { 0x5B, 0x52 }, 60), ("Volume up", new[] { 0xAF }, 60), ("Alt+F4", new[] { 0x12, 0x73 }, 60), ("Esc held for 2.4 s", new[] { 0x1B }, 2400) };
    foreach (var (n, l, ms) in keys) {
      Take(); var before = Front(); foreach (var k in l) { Key(k, true); Thread.Sleep(40); }
      for (int t = 0; t < ms; t += 40) { Thread.Sleep(40); if (ms > 1000) Key(l[^1], true); } foreach (var k in l.Reverse()) { Key(k, false); Thread.Sleep(40); }
      Thread.Sleep(900); var after = Front(); var got = Take(); bool dead = f.IsDisposed; Console.WriteLine($"{where,-12} {n,-20} front {(before == after ? "stays" : "changes to " + after),-60} page: {Short(got.Count > 14 ? got.Take(6).Append("…" + got.Count).Concat(got.TakeLast(4)).ToList() : got)}"); if (dead) return;
      if (before != after) { Key(0x1B, true); Key(0x1B, false); Thread.Sleep(300); f.Invoke(() => { f.WindowState = FormWindowState.Normal; f.Activate(); SetForegroundWindow(f.Handle); }); Thread.Sleep(300); Click(600, 300); if (Front() != before) { Console.WriteLine("             (front is now " + Front() + ")"); } }
    }
  }
  static void Go() {
    Thread.Sleep(2500); f.Invoke(() => f.FormClosing += (_, a) => { if (a.CloseReason == CloseReason.UserClosing) { a.Cancel = true; lock (heard) heard.Add("host: somebody wants to close the window"); } });
    Click(600, 300); Console.WriteLine("start: " + Short(Take()) + "  front " + Front()); Try("window"); Click(100, 300); Console.WriteLine("lock in a window: " + Short(Take())); Try("window+lock"); Click(100, 100); Thread.Sleep(600); Console.WriteLine("whole screen: " + Short(Take()) + "  front " + Front()); Try("whole+lock");
    Environment.Exit(0);
  }
}
