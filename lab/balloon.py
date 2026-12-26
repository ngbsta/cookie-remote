"""What a program hears of a click on a notification that comes out of its icon beside the clock, as 3.2.1 made them: balloon.py <folder for pictures>"""
import ctypes, os, subprocess, sys, threading, time
from ctypes import wintypes as w
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tests', 'windows')); out = sys.argv[1]; sys.argv = [sys.argv[0], sys.executable, out]
import note
from note import *
U, S, K = ctypes.windll.user32, ctypes.windll.shell32, ctypes.windll.kernel32
class NID(ctypes.Structure): _fields_ = [('cbSize', w.DWORD), ('hWnd', w.HWND), ('uID', w.UINT), ('uFlags', w.UINT), ('uCallbackMessage', w.UINT), ('hIcon', w.HICON), ('szTip', w.WCHAR * 128), ('dwState', w.DWORD), ('dwStateMask', w.DWORD), ('szInfo', w.WCHAR * 256), ('uVersion', w.UINT), ('szInfoTitle', w.WCHAR * 64), ('dwInfoFlags', w.DWORD), ('guid', ctypes.c_byte * 16), ('hBalloonIcon', w.HICON)]
PROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM); U.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]; U.DefWindowProcW.restype = ctypes.c_ssize_t; heard = []
NAMES = {0x402: 'BALLOONSHOW', 0x403: 'BALLOONHIDE', 0x404: 'BALLOONTIMEOUT', 0x405: 'BALLOONUSERCLICK', 0x406: 'POPUPOPEN', 0x407: 'POPUPCLOSE', 0x400: 'SELECT', 0x401: 'KEYSELECT', 0x200: 'MOVE', 0x201: 'LDOWN', 0x202: 'LUP', 0x7b: 'CONTEXTMENU'}
@PROC
def proc(h, m, wp, lp):
    if m == 0x8001: heard.append((round(time.time() - t0, 1), NAMES.get(lp & 0xffff, hex(lp & 0xffff)))); return 0
    return U.DefWindowProcW(h, m, wp, lp)
class WC(ctypes.Structure): _fields_ = [('style', w.UINT), ('proc', PROC), ('a', ctypes.c_int), ('b', ctypes.c_int), ('inst', w.HINSTANCE), ('icon', w.HICON), ('cur', w.HANDLE), ('br', w.HBRUSH), ('menu', w.LPCWSTR), ('name', w.LPCWSTR)]
t0 = time.time(); H = None
def loop():
    global H
    c = WC(); c.proc = proc; c.name = 'LabHost'; c.inst = K.GetModuleHandleW(None); U.RegisterClassW(ctypes.byref(c)); U.CreateWindowExW.restype = w.HWND
    H = U.CreateWindowExW(0x80, 'LabHost', 'Lab', 0x80000000, 0, 0, 0, 0, None, None, None, None); m = w.MSG()
    while U.GetMessageW(ctypes.byref(m), None, 0, 0) > 0: U.TranslateMessage(ctypes.byref(m)); U.DispatchMessageW(ctypes.byref(m))
threading.Thread(target=loop, daemon=True).start(); time.sleep(1); tidy(); U.LoadIconW.restype = w.HICON; icon = U.LoadIconW(None, ctypes.c_void_p(32512))
def tray(op, text=None, flags=0x04 | 0x20):
    d = NID(); d.cbSize = ctypes.sizeof(NID); d.hWnd = H; d.uID = 1; d.uFlags = 0x2 | 0x1 | 0x4 | 0x80; d.uCallbackMessage = 0x8001; d.hIcon = icon; d.szTip = 'Lab'
    if text: d.uFlags |= 0x10; d.dwInfoFlags = flags; d.hBalloonIcon = icon; d.szInfoTitle = 'Lab'; d.szInfo = text
    r = S.Shell_NotifyIconW(op, ctypes.byref(d))
    if op == 0: d.uVersion = 4; S.Shell_NotifyIconW(4, ctypes.byref(d))
    return r
print('added', tray(0)); time.sleep(1)
for turn in range(3):
    heard.clear(); print(f'-- {turn}: shown', tray(1, f'From iPhone: photo {turn}.jpg')); t = toast(8); print('   on the screen:', t); shot(f'balloon-{turn}')
    if turn == 2: tray(1); print('   the icon changes meanwhile')      # as when somebody connects
    if t: press(t[0]); time.sleep(3)
    print('   heard:', heard)
h = centre(); print('in the notification centre:', [x[1] for x in things(h) if x[0] == 'Text'][:20] if h else None); shot('balloon-centre'); away(); tray(2)
