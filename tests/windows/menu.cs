// What the Explorer does with a right-click, without its window: menu.exe list <file> ...   what stands in the menu of these files
// menu.exe run <text> <folder> <n>   chooses that row for the first n files of a folder.   menu.exe with <.ext> ...   the programs under "Open with" and the one that opens it.
using System; using System.Collections.Generic; using System.IO; using System.Linq; using System.Runtime.InteropServices; using System.Text; using System.Threading; using System.Windows.Forms;
[ComImport, Guid("000214E6-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IShellFolder {
  [PreserveSig] int ParseDisplayName(IntPtr w, IntPtr b, [MarshalAs(UnmanagedType.LPWStr)] string n, IntPtr e, out IntPtr pidl, IntPtr a);
  [PreserveSig] int EnumObjects(IntPtr w, int f, out IntPtr e); [PreserveSig] int BindToObject(IntPtr p, IntPtr b, ref Guid i, out IntPtr v); [PreserveSig] int BindToStorage(IntPtr p, IntPtr b, ref Guid i, out IntPtr v);
  [PreserveSig] int CompareIDs(IntPtr l, IntPtr a, IntPtr b); [PreserveSig] int CreateViewObject(IntPtr w, ref Guid i, out IntPtr v); [PreserveSig] int GetAttributesOf(int n, IntPtr[] p, ref uint a);
  [PreserveSig] int GetUIObjectOf(IntPtr w, int n, [MarshalAs(UnmanagedType.LPArray)] IntPtr[] p, ref Guid i, IntPtr r, [MarshalAs(UnmanagedType.Interface)] out object v); }
[ComImport, Guid("000214E4-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IContextMenu {
  [PreserveSig] int QueryContextMenu(IntPtr m, uint at, uint first, uint last, uint flags); [PreserveSig] int InvokeCommand(ref Invoke i); [PreserveSig] int GetCommandString(IntPtr id, uint t, IntPtr r, IntPtr s, uint n); }
[StructLayout(LayoutKind.Sequential)] struct Invoke { public int size, mask; public IntPtr wnd, verb, args, dir; public int show, hot; public IntPtr icon; }
[ComImport, Guid("973810AE-9599-4B88-9E4D-6EE98C9552DA"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IEnumAssocHandlers { [PreserveSig] int Next(int n, out IAssocHandler h, out int got); }
[ComImport, Guid("F04061AC-1659-4A3F-A954-775AA57FC083"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IAssocHandler { [PreserveSig] int GetName([MarshalAs(UnmanagedType.LPWStr)] out string s); [PreserveSig] int GetUIName([MarshalAs(UnmanagedType.LPWStr)] out string s); [PreserveSig] int GetIconLocation([MarshalAs(UnmanagedType.LPWStr)] out string s, out int i); [PreserveSig] int IsRecommended(); }
static class P {
  [DllImport("shell32", CharSet = CharSet.Unicode)] static extern int SHParseDisplayName(string n, IntPtr b, out IntPtr p, uint i, IntPtr o);
  [DllImport("shell32")] static extern int SHBindToObject(IntPtr f, IntPtr p, IntPtr b, ref Guid i, [MarshalAs(UnmanagedType.Interface)] out object v);
  [DllImport("shell32", CharSet = CharSet.Unicode)] static extern int SHAssocEnumHandlers(string e, int f, out IEnumAssocHandlers l);
  [DllImport("shlwapi", CharSet = CharSet.Unicode)] static extern int AssocQueryStringW(int f, int s, string a, string x, StringBuilder o, ref int n);
  [DllImport("user32")] static extern IntPtr CreatePopupMenu(); [DllImport("user32")] static extern int GetMenuItemCount(IntPtr m); [DllImport("user32")] static extern int GetMenuItemID(IntPtr m, int i);
  [DllImport("user32", CharSet = CharSet.Unicode)] static extern int GetMenuStringW(IntPtr m, int i, StringBuilder s, int n, int f);
  static Guid folder = new Guid("000214E6-0000-0000-C000-000000000046"), menu = new Guid("000214E4-0000-0000-C000-000000000046");
  static IContextMenu Menu(string dir, IEnumerable<string> names, out List<KeyValuePair<int, string>> rows) {
    IntPtr p; Check(SHParseDisplayName(dir, IntPtr.Zero, out p, 0, IntPtr.Zero)); object o; Check(SHBindToObject(IntPtr.Zero, p, IntPtr.Zero, ref folder, out o)); var f = (IShellFolder)o;
    var l = names.Select(n => { IntPtr q; Check(f.ParseDisplayName(IntPtr.Zero, IntPtr.Zero, n, IntPtr.Zero, out q, IntPtr.Zero)); return q; }).ToArray(); Check(f.GetUIObjectOf(IntPtr.Zero, l.Length, l, ref menu, IntPtr.Zero, out o));
    var c = (IContextMenu)o; var m = CreatePopupMenu(); Check(c.QueryContextMenu(m, 0, 1, 0x7fff, 4) < 0 ? -1 : 0); rows = new List<KeyValuePair<int, string>>();
    for (int i = 0; i < GetMenuItemCount(m); i++) { var s = new StringBuilder(300); GetMenuStringW(m, i, s, 300, 0x400); if (s.Length > 0) rows.Add(new KeyValuePair<int, string>(GetMenuItemID(m, i), s.ToString().Replace("&", ""))); } return c; }
  static void Check(int hr) { if (hr < 0) Marshal.ThrowExceptionForHR(hr); }
  static void Wait(int ms) { var t = DateTime.Now; while ((DateTime.Now - t).TotalMilliseconds < ms) { Application.DoEvents(); Thread.Sleep(10); } }
  [STAThread] static int Main(string[] a) {
    Console.OutputEncoding = new UTF8Encoding(false); List<KeyValuePair<int, string>> rows;
    if (a[0] == "list") { Menu(Path.GetDirectoryName(a[1]), a.Skip(1).Select(Path.GetFileName), out rows); foreach (var r in rows) Console.WriteLine(r.Value); }
    if (a[0] == "run") {
      var l = new DirectoryInfo(a[2]).GetFileSystemInfos().Select(f => f.Name).OrderBy(n => n, StringComparer.Ordinal).Take(int.Parse(a[3])); var c = Menu(a[2], l, out rows); var row = rows.Where(r => r.Value == a[1]).ToList(); if (row.Count == 0) { Console.WriteLine("no such row"); return 1; }
      var i = new Invoke { size = Marshal.SizeOf(typeof(Invoke)), verb = (IntPtr)(row[0].Key - 1), show = 1 }; var t = DateTime.Now; int hr = c.InvokeCommand(ref i); Console.WriteLine("0x{0:x} after {1:0} ms", hr, (DateTime.Now - t).TotalMilliseconds); Wait(a.Length > 4 ? int.Parse(a[4]) : 2000); }
    if (a[0] == "with") foreach (var e in a.Skip(1)) {
      var s = new StringBuilder(300); int n = 300; int hr = AssocQueryStringW(0, 2, e, null, s, ref n); Console.WriteLine("{0} opens {1}", e, hr == 0 ? Path.GetFileName(s.ToString()) : "nothing");
      foreach (var f in new[] { 1, 0 }) { IEnumAssocHandlers l; if (SHAssocEnumHandlers(e, f, out l) != 0) continue; IAssocHandler h; int got; while (l.Next(1, out h, out got) == 0 && got == 1) { string x, u; h.GetName(out x); h.GetUIName(out u); Console.WriteLine("{0} {1} {2} | {3}", e, f == 1 ? "recommended" : "all", u, Path.GetFileName(x ?? "")); } } }
    return 0; }
}
