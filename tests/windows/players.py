"""Real players on a real Windows: each plays a film made for this, with two languages and two subtitles, and has to do everything that the phone offers for it."""
import ctypes, ctypes.wintypes as W, glob, hashlib, json, os, re, subprocess, time
from PIL import ImageGrab
import pc
from pc import check, until, out, U
FILMS = os.path.join(os.environ.get('RUNNER_TEMP', out), 'films'); ONE, TWO, SONG = (os.path.join(FILMS, n) for n in ('Die.Hard.1988.1080p.BluRay.x264.mkv', 'Big.Buck.Bunny.2008.720p.WEB-DL.mkv', 'song.mp3'))
# The same without any sound: some players refuse to play the others on a PC without a sound card.
SILENT = [os.path.join(FILMS, 'silent', os.path.basename(f)) for f in (ONE, TWO)]
SCREEN = (U.GetSystemMetrics(0), U.GetSystemMetrics(1))
def sh(*a, sec=300):
    try: r = subprocess.run(a, capture_output=True, text=True, timeout=sec, errors='replace'); return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e: return -1, f'took too long: {(e.stdout or b"")[-400:]}'
def shot(n): ImageGrab.grab().save(os.path.join(out, n + '.png'))
def films():
    """Two films of three minutes: the picture says how far it is, one language is a high tone and the other a low one, the subtitles say which they are."""
    if os.path.exists(SONG): return
    os.makedirs(FILMS, exist_ok=True); subs = []
    for l, w in (('eng', 'ENGLISH'), ('tur', 'TÜRKÇE')):
        p = os.path.join(FILMS, l + '.srt'); subs.append(p); open(p, 'w', encoding='utf-8').write(''.join(f'{i + 1}\n00:{i // 60:02}:{i % 60:02},000 --> 00:{i // 60:02}:{i % 60:02},990\n{w} {i}\n\n' for i in range(180)))
    for f, c in ((ONE, 'testsrc2'), (TWO, 'smptebars')):
        r = sh('ffmpeg', '-y', '-f', 'lavfi', '-i', f'{c}=s=640x360:r=25:d=180', '-f', 'lavfi', '-i', 'sine=f=880:d=180', '-f', 'lavfi', '-i', 'sine=f=220:d=180', '-i', subs[0], '-i', subs[1], '-map', '0:v', '-map', '1:a', '-map', '2:a', '-map', '3', '-map', '4', '-c:v', 'libx264', '-preset', 'ultrafast', '-g', '25', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-c:s', 'srt',
               '-metadata:s:a:0', 'language=eng', '-metadata:s:a:1', 'language=tur', '-metadata:s:s:0', 'language=eng', '-metadata:s:s:1', 'language=tur', '-disposition:s:0', 'default', f); assert r[0] == 0, r[1][-800:]
    os.makedirs(os.path.dirname(SILENT[0]), exist_ok=True)
    for a, b in zip((ONE, TWO), SILENT): r = sh('ffmpeg', '-y', '-i', a, '-map', '0', '-map', '-0:a', '-c', 'copy', b); assert r[0] == 0, r[1][-800:]
    r = sh('ffmpeg', '-y', '-f', 'lavfi', '-i', 'sine=f=440:d=180', '-metadata', 'title=Night Train', '-metadata', 'artist=Shore', '-metadata', 'album=Lights', '-id3v2_version', '3', SONG); assert r[0] == 0, r[1][-800:]

# ---- windows of others ----
def windows():
    v = []
    def each(h, _):
        if U.IsWindowVisible(h):
            t, c = ctypes.create_unicode_buffer(300), ctypes.create_unicode_buffer(200); U.InternalGetWindowText(h, t, 300); U.GetClassNameW(h, c, 200); p = W.DWORD(); U.GetWindowThreadProcessId(h, ctypes.byref(p)); r = W.RECT(); U.GetWindowRect(h, ctypes.byref(r)); v.append((h, p.value, c.value, t.value, (r.left, r.top, r.right, r.bottom)))
        return True
    U.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, W.HWND, W.LPARAM)(each), 0); return v
def front():
    h = U.GetForegroundWindow(); return next((w for w in windows() if w[0] == h), (h, 0, '', '', (0, 0, 0, 0)))
def whole(): return any(w[4][0] <= 0 and w[4][1] <= 0 and w[4][2] >= SCREEN[0] and w[4][3] >= SCREEN[1] and w[2] not in ('Progman', 'WorkerW') for w in windows()[:6])
class Pad:
    """Notepad, to see that nothing is ever typed into it."""
    def __init__(s): s.p = subprocess.Popen(['notepad.exe']); s.h = until(lambda: U.FindWindowW('Notepad', None)); time.sleep(1.5); s.up()
    def up(s): U.keybd_event(0, 0, 2, 0); U.SetForegroundWindow(s.h); time.sleep(.4); return U.GetForegroundWindow() == s.h
    def text(s):
        e = U.FindWindowExW(s.h, None, 'Edit', None) or U.FindWindowExW(U.FindWindowExW(s.h, None, 'NotepadTextBox', None) or s.h, None, 'RichEditD2DPT', None); b = ctypes.create_unicode_buffer(500); U.SendMessageW(e, 13, 500, b); return b.value
    def end(s): s.p.kill()

# ---- what the phone knows ----
def now(f): return f.last('now') or {}
def pos(f):
    n = now(f); return n.get('pos', 0) + ((time.time() - n['_at']) * 1000 * n.get('rate', 1) if n.get('play') else 0)
def near(f, want, by=2500, sec=6): return until(lambda: now(f).get('on') and abs(pos(f) - want) < by, sec)

def find(*names):
    for n in names:
        for r in (os.environ['ProgramFiles'], os.environ['ProgramFiles(x86)'], os.environ['LOCALAPPDATA'], os.environ['ProgramData'] + '\\chocolatey', os.environ['APPDATA'], 'C:\\tools'):
            l = glob.glob(os.path.join(r, n), recursive=True)
            if l: return l[0]
def reg(path, name, value): sh('reg', 'add', path, '/v', name, '/t', 'REG_DWORD', '/d', str(value), '/f')
def inside(h, most=60):
    """What screen readers find in a window: to see why a time could not be read."""
    return pc.ps(f"Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes; $e = [Windows.Automation.AutomationElement]::FromHandle([IntPtr]{h}); $l = $e.FindAll('Descendants', [Windows.Automation.Condition]::TrueCondition); \"$($l.Count) elements\"; $l | Select -First {most} | % {{ $_.Current.ControlType.ProgrammaticName + '|' + $_.Current.Name + '|' + $_.Current.ClassName + '|' + $_.Current.BoundingRectangle }}")
def installed(c):
    """From chocolatey, or from the makers themselves if it has none that works."""
    names, pack = c['exe'], c.get('pack'); e = find(*names); f = os.path.join(FILMS, 'setup.exe'); own = 'get' in c
    for u in c.get('get', []) if not e else []:
        r = sh('curl', '-sSLf', '-A', 'Mozilla/5.0', '-o', f, u); h = hashlib.md5(open(f, 'rb').read()).hexdigest() if r[0] == 0 else ''; print('     ', u, r[0], r[1][-120:].strip(), h, flush=True)
        if r[0] == 0 and c.get('md5', h) == h: print('      setup', sh(f, *c['quiet'], sec=120), flush=True); e = find(*names); break
    if pack and (own or not e):
        for p in pack.split('+'): c, o = sh('choco', 'install', *p.split('='), '-y', '--no-progress', '--ignore-checksums') if '=' not in p else sh('choco', 'install', p.split('=')[0], '--version', p.split('=')[1], '-y', '--no-progress'); print('     ', p, c, [l.strip() for l in o.split('\n') if 'installed' in l.lower() or 'v' in l and 'approved' in l.lower() or 'too long' in l][-3:], flush=True)
        e = find(*names)
    return e

# pack: its name at chocolatey; exe: where it may be; a: what it is started with; can: what the phone has to offer for it (seek, step, next, rate, subs, langs, full); one: it has a single window for all films
V = 'seek next subs langs full'
PLAYERS = dict(
    vlc=dict(name='VLC', pack='vlc', exe=['VideoLAN\\VLC\\vlc.exe'], a=['--no-qt-privacy-ask', '--no-qt-updates-notif', ONE, TWO], can='step next subs langs full', slow=45),
    mpchc=dict(name='MPC-HC', one=True, pack='mpc-hc-clsid2', exe=['MPC-HC*\\mpc-hc64.exe'], a=[ONE, TWO], can=V + ' rate', before=lambda: reg('HKCU\\Software\\MPC-HC\\MPC-HC\\Settings', 'UpdaterAutoCheck', 0)),
    mpcbe=dict(name='MPC-BE', one=True, pack='mpc-be', calm=True, exe=['MPC-BE*\\mpc-be64.exe'], a=SILENT, can='seek next subs full rate'),
    bsplayer=dict(name='BS.Player', pack='lavfilters', get=['http://download11.bsplayer.com/download/file/mirror1/bsplayer279.setup.exe'], md5='adcb3be5ad8998bc98ccd7782b960e84', quiet=['/S'], exe=['Webteh\\BSPlayer*\\bsplayer.exe', 'BSPlayer*\\bsplayer.exe', '**\\bsplayer.exe'], a=[ONE], can=V, raw=lambda: bsplayer()),
    gom=dict(name='GOM Player', pack='gom-player', exe=['GOM*\\GOM.exe', '*\\GOM*\\GOM.exe', 'GOM\\**\\GOM*.exe'], a=[ONE], can='step next subs full', falls=True),      # on these machines it ends in one of four tries, a few seconds after the start, also when Cookimote does not run
    potplayer=dict(name='PotPlayer', pack='potplayer', exe=['DAUM\\PotPlayer\\PotPlayerMini64.exe', '**\\PotPlayerMini64.exe'], a=SILENT, can='seek next subs full rate'),
    smplayer=dict(name='SMPlayer', pack='smplayer', exe=['SMPlayer\\smplayer.exe'], a=[ONE, TWO], can=V + ' step', late=1.5),
    kodi=dict(name='Kodi', pack='kodi', exe=['Kodi\\kodi.exe'], a=[], can=V + ' rate', slow=40, open=lambda: kodi('Player.Open', item=dict(file=ONE)), late=3, clock=lambda: kodi_clock()),
    mpv=dict(name='mpv', pack='mpvio', exe=['**\\mpvio*\\tools\\mpv.exe', '**\\mpv.exe'], a=['--force-window=yes', ONE, TWO], can=V),
    winamp=dict(name='Winamp', pack='winamp', exe=['Winamp\\winamp.exe'], a=[SONG], song=True, can='next'),      # without a sound card it stands still at 0:00 and knows no length
    aimp=dict(name='AIMP', get=[f'https://aimp.ru/files/windows/builds/aimp_5.40.{b}_w64.exe' for b in (2732, 2731, 2703, 2683)], quiet=['/SILENT', '/AUTO'], exe=['AIMP*\\AIMP.exe'], a=[SONG], song=True, can='seek next'),
    itunes=dict(name='iTunes', pack='itunes', exe=['iTunes\\iTunes.exe'], a=[SONG], song=True, can='seek next', slow=30),
    foobar=dict(name='foobar2000', pack='foobar2000', calm=True, exe=['foobar2000\\foobar2000.exe'], a=[SONG], song=True, can='seek next'),
    musicbee=dict(name='MusicBee', pack='musicbee', exe=['MusicBee\\MusicBee.exe'], a=[SONG], song=True, can='step'),
    kmplayer=dict(name='KMPlayer', pack='kmplayer', exe=['**\\KMPlayer*\\KMPlayer*.exe', '**\\KMPlayer*.exe'], a=[ONE], can='step'),
)
def run(f, k):
    c = PLAYERS[k]; films(); exe = installed(c); check(f'{k}: is there', exe, c['exe'])
    if not exe: return
    print('     ', exe, flush=True); c.get('before', lambda: 0)(); pad = Pad(); name = os.path.basename(exe)
    for _ in range(8):
        p = subprocess.Popen([exe, *c['a']], cwd=os.path.dirname(exe))
        if not c.get('falls') or until(lambda: p.poll() is not None, 10) is None: break
        print('      fell over by itself', hex(p.poll() & 0xffffffff), flush=True)
    calm(name) if c.get('calm') else None; c.get('open', lambda: 0)()
    c['file'] = name
    try: play(f, k, c, pad)
    finally:
        if 'raw' in c and 'played' not in c: c['raw']()
        shot(k + '-9'); print('     ', now(f)); print('     ', [w[1:4] for w in windows() if w[3]][:14]); sh('taskkill', '/F', '/T', '/IM', name); pad.end()
    if 'played' in c: r = until(lambda: not now(f).get('on') or now(f).get('app') != c['name'], 2.5); check(f'{k}: closed, and gone from the phone at once', r, now(f))
def calm(exe):
    """Closes the boxes a player shows at its first start, or because this PC has no sound."""
    import threading
    def go():
        for _ in range(40):
            for w in windows():
                if w[2] == '#32770' and pc.stem(w[1]) == exe.lower(): print('      closes:', w[3], flush=True); U.PostMessageW(w[0], 0x10, 0, 0)
            time.sleep(.5)
    threading.Thread(target=go, daemon=True).start()
def bsplayer():
    """Whether it writes the name of the file into our memory, as its bsp.h says, and when."""
    K = ctypes.windll.kernel32; K.VirtualAlloc.restype = ctypes.c_void_p; K.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, W.DWORD, W.DWORD]; at = next(filter(None, (K.VirtualAlloc(i << 24, 4096, 0x3000, 4) for i in range(1, 127))))
    class Data(ctypes.Structure): _fields_ = [('what', ctypes.c_size_t), ('n', W.DWORD), ('p', ctypes.c_void_p)]
    U.SendMessageTimeoutW.argtypes = [W.HWND, W.UINT, ctypes.c_size_t, ctypes.c_void_p, W.UINT, W.UINT, ctypes.c_void_p]; adr = W.DWORD(at); d = Data(0x1010B, 4, ctypes.addressof(adr)); h = U.FindWindowW('BSPlayer', None); mine = U.FindWindowW('Notepad', None); us = W.HWND(ctypes.windll.kernel32.GetConsoleWindow() or 0)
    own, only = (U.CreateWindowExW(0, 'STATIC', 'me', 0, 0, 0, 9, 9, W.HWND(under), None, None, None) for under in (0, -3))
    for name, w in (('console', us.value or 0), ('one for messages only', only or 0), ('own', own or 0)):
        ctypes.memset(at, 0, 4096); r = ctypes.c_size_t(77); t = time.time(); ok = U.SendMessageTimeoutW(h, 0x4A, w, ctypes.addressof(d), 2, 2000, ctypes.addressof(r)); t1 = time.time(); a = ctypes.string_at(at, 120); time.sleep(1); print('      file name by', name, w, ok, r.value, 'at', hex(at), 'after', round((t1 - t) * 1000), 'ms', a.rstrip(b'\0')[:120], ctypes.string_at(at, 120).rstrip(b'\0')[:120], flush=True)
    for what in (0x10100, 0x10101, 0x10102, 0x10105, 0x10110, 0x10111, 0x10112): r = ctypes.c_size_t(77); U.SendMessageTimeoutW(h, 0x402, what, None, 2, 500, ctypes.addressof(r)); print('      asks', hex(what), r.value, flush=True)
def still(name, on):
    """Stops every thread of a program, as if it hung, or lets it go on."""
    K, N = ctypes.windll.kernel32, ctypes.windll.ntdll; K.OpenProcess.restype = ctypes.c_void_p
    for pid in {w[1] for w in windows() if pc.stem(w[1]) == name.lower()}: h = ctypes.c_void_p(K.OpenProcess(0x800, False, pid)); (N.NtSuspendProcess if on else N.NtResumeProcess)(h); K.CloseHandle(h)
def hangs(f, c, is_):
    """The player does not answer any more: nothing else may wait for it, and afterwards all is as before."""
    def step():
        a, b, t = W.POINT(), W.POINT(), time.time(); U.GetCursorPos(ctypes.byref(a)); f.say('m8,0' if a.x < 500 else 'm-300,0')
        return time.time() - t if until(lambda: U.GetCursorPos(ctypes.byref(b)) and b.x != a.x, 3) else 3
    U.SetCursorPos(300, 300); still(c['file'], True)
    try: time.sleep(.5); f.say('Pplay'); f.say('Pskip,10000'); slow = max((step(), time.sleep(.2))[0] for _ in range(25)); n = now(f)
    finally: still(c['file'], False)
    is_('it hangs: the pointer does not wait for it', slow < .4, slow); is_('  … and it stays where it was', n.get('on') and n['app'] == c['name'], n); time.sleep(3); was = now(f).get('play'); f.say('Pplay'); is_('  … it comes to itself and obeys again', until(lambda: now(f).get('on') and now(f).get('play') is not was, 10))
def kodi(m, **p):
    """Tells Kodi something, as soon as it listens."""
    import socket
    for _ in range(60):
        try: s = socket.create_connection(('127.0.0.1', 9090), 2); break
        except OSError: time.sleep(1)
    time.sleep(3); s.settimeout(5); s.sendall(json.dumps(dict(jsonrpc='2.0', id=7, method=m, params=p)).encode()); print('      says', s.recv(9999).decode()[:300], flush=True)
def kodi_clock():
    """How far Kodi says it is. Without a graphics card it plays slower than time passes."""
    import socket
    with socket.create_connection(('127.0.0.1', 9090), 3) as s:
        s.settimeout(5); s.sendall(json.dumps(dict(jsonrpc='2.0', id=8, method='Player.GetProperties', params=dict(playerid=1, properties=['time']))).encode()); b = ''
        while '"id":8' not in b.replace(' ', ''): b += s.recv(9999).decode()
        t = json.loads(re.search(r'"time":\s*(\{[^}]*\})', b)[1]); return ((t['hours'] * 60 + t['minutes']) * 60 + t['seconds']) * 1000 + t['milliseconds']
def leaps(f, own, do, to=0, by=0):
    """Whether its own clock takes the step, however long it needs for it, and the phone says the same."""
    last = own(); do(); end = time.time() + 40
    while time.time() < end:
        time.sleep(.25); x = own()
        if (abs(x - to) < 5000 if to else (x - last) * by > 5000 * abs(by)): return until(lambda: abs(pos(f) - own()) < 2500, 8)
        last = x
def play(f, k, c, pad):
    can = c['can'].split(); want = 'Night Train' if c.get('song') else 'Die Hard (1988)'; say = f.say; is_ = lambda t, ok, i='': check(f'{k}: {t}', ok, i or now(f))
    ok = until(lambda: now(f).get('on') and now(f)['app'] == c['name'] and (want in now(f)['title']), c.get('slow', 15)); shot(k + '-1'); is_('the phone shows it, by its name and with a clean title', ok); n = now(f)
    if not n.get('on'): return
    c['played'] = True; has = dict(seek=n['seek'], step=n['skip'], next=n['next'], rate=n['rates'], subs=bool(n['subs']), langs=bool(n['langs']), full=n['full']); is_('offers what it can', all(has[x] for x in can), has); print('      offers', [x for x in has if has[x]], n['subs'], n['langs'], n['dur'], flush=True)
    if 'seek' in can and not has['seek']: h = next((w[0] for w in windows() if want.split(' (')[0].split()[0] in w[3]), 0); print('      in its window:', inside(h), flush=True)
    if has['seek']: is_('knows how long it takes', abs(n['dur'] - 180000) < 1500)
    is_('plays', until(lambda: now(f).get('play'), 5)); time.sleep(1.5); own = c.get('clock'); own and until(lambda: own() > 1500, 60); a = (pos(f), own and own()); time.sleep(2); b = (pos(f), own and own()); is_('its time runs', not has['seek'] or (b[0] > a[0] and abs(a[0] - a[1]) < 1500 and abs(b[0] - b[1]) < 1500 if own else 1200 < b[0] - a[0] < 3300), (a, b))
    is_('Notepad is in front', pad.up()); say('Pplay'); r = until(lambda: now(f).get('play') is False, 4); time.sleep(1.8); a = pos(f); time.sleep(1.5); is_('pauses, and stays there', r and now(f).get('play') is False and abs(pos(f) - a) < 700, (a, pos(f), now(f)))
    say('kplay' if False else 'k,play'); is_('the media key among the shortcuts plays it again', until(lambda: now(f).get('play'), 4))
    if own:
        for t, do, how in (('goes to a place', 'Pseek,60000', dict(to=61000)), ('ten seconds on', 'Pskip,10000', dict(by=1)), ('ten seconds back', 'Pskip,-10000', dict(by=-1))): is_(t, leaps(f, own, lambda: say(do), **how), (pos(f), own()))
    elif has['seek']: say('Pseek,60000'); time.sleep(.6); is_('goes to a place', near(f, 60000 + 1500, 3500), pos(f)); time.sleep(1)
    if not own and (has['seek'] or has['step']):
        a = pos(f); t = time.time(); say('Pskip,10000'); time.sleep(1.2 + c.get('late', 0)); d = pos(f) - a - (time.time() - t) * 1000; is_('ten seconds on', not has['seek'] or 5000 < d < 13500, d); a = pos(f); t = time.time(); say('Pskip,-10000'); time.sleep(1.2 + c.get('late', 0)); d = pos(f) - a - (time.time() - t) * 1000; is_('ten seconds back', not has['seek'] or -13500 < d < -5000, d)
    is_('until here Notepad stayed in front, and empty', U.GetForegroundWindow() == pad.h and pad.text().strip() == '', (front(), pad.text())) if c['name'] not in ('MusicBee', 'KMPlayer') else None
    if has['rate']: say('Prate,1.5'); time.sleep(2.5); a = pos(f); n = now(f); time.sleep(2); is_('goes faster', abs(now(f)['rate'] - 1.5) < .01, now(f)); say('Prate,1'); time.sleep(1); is_('and as before', abs(now(f)['rate'] - 1) < .01)
    if has['subs'] and 'subs' in can:
        s = now(f).get('subs') or {}; shot(k + '-2subs')
        if s.get('l'):
            is_('subtitles by name', len(s['l']) == 2, s); say('Psub,1'); is_('the second ones', until(lambda: now(f)['subs']['i'] == 1, 3)); shot(k + '-3subs1'); say('Psub,-1'); is_('none', until(lambda: now(f)['subs']['i'] == -1, 3)); shot(k + '-4subsoff'); say('Psub,0'); is_('the first ones', until(lambda: now(f)['subs']['i'] == 0, 3))
        else:
            if s and s.get('step'): say('Psub,n'); time.sleep(1.3); shot(k + '-3subsnext')
            say('Psub,t'); time.sleep(1.3); shot(k + '-4subsoff'); say('Psub,t'); time.sleep(1.3); shot(k + '-5subson')
    if has['langs'] and 'langs' in can:
        l = now(f).get('langs') or {}
        if l.get('l'): is_('languages by name', len(l['l']) == 2, l); say('Plang,1'); is_('the second one', until(lambda: now(f)['langs']['i'] == 1, 3))
        else: say('Plang,n'); time.sleep(1); shot(k + '-6lang')
    if 'raw' in c: c['raw']()
    was = whole()
    if has['full']: pad.up(); say('Pfull'); is_('fills the screen, or does not any more', until(lambda: whole() != was, 5), windows()[:5]); time.sleep(1.5); shot(k + '-7full'); is_('  … and the phone still knows how far it is', not has['seek'] or (now(f).get('seek') and abs(now(f)['dur'] - 180000) < 1500));
    if has['full'] and has['seek']: is_('  … and can go to a place', leaps(f, own, lambda: say('Pseek,120000'), to=121000) if own else (say('Pseek,120000'), time.sleep(.6), near(f, 121500, 5000, 8))[2], (pos(f), own and own()))
    if has['full']: say('Pfull'); is_('  … and back', until(lambda: whole() == was, 5), windows()[:5])
    if has['next'] and len(c['a']) > 1 and not c.get('song') and any(x.endswith(os.path.basename(TWO)) for x in c['a']): say('Pnext'); is_('the next film', until(lambda: 'Big Buck Bunny (2008)' in now(f).get('title', ''), 6)); shot(k + '-8next'); time.sleep(1); say('Pprev'); is_('and the one before', until(lambda: want in now(f).get('title', ''), 6))
    if c.get('one'): subprocess.Popen([find(*c['exe']), c['a'][1]]); is_('another film, opened from outside in the same window', until(lambda: 'Big Buck Bunny (2008)' in now(f).get('title', ''), 10)); time.sleep(1); say('Pplay'); is_('  … and it can still be steered', until(lambda: now(f).get('play') is False, 4))
    is_('nothing was ever typed into Notepad', pad.text().strip() == '', pad.text())
    hangs(f, c, is_)

def desk(f):
    """The open windows, and one that belongs to an administrator."""
    pad = Pad(); f.say({'t': 'wins'}); r = until(lambda: f.last('wins')); l = {w['app']: w for w in r['l']}; check('the open windows are listed', 'Notepad' in l and l['Notepad']['front'] and not l['Notepad']['admin'], r)
    me = l['Notepad']['i']; e = subprocess.Popen(['mspaint.exe']); until(lambda: U.FindWindowW('MSPaintApp', None)); time.sleep(2); f.say({'t': 'win', 'i': me, 'do': 'front'}); check('one comes to the front', until(lambda: U.GetForegroundWindow() == pad.h, 3), front()); f.say({'t': 'win', 'i': me, 'do': 'min'}); check('one goes down', until(lambda: U.IsIconic(pad.h), 3)); time.sleep(.5); check('  … and the list says so', next(w for w in f.last('wins')['l'] if w['i'] == me)['min'], f.last('wins'))
    f.say({'t': 'win', 'i': me, 'do': 'front'}); check('  … and up again', until(lambda: U.GetForegroundWindow() == pad.h and not U.IsIconic(pad.h), 3)); f.say('tunsaved'); time.sleep(.8); f.say({'t': 'win', 'i': me, 'do': 'close'}); time.sleep(1.5); shot('desk-close'); check('unsaved work: Notepad asks and stays', U.IsWindow(pad.h) and pad.p.poll() is None); pad.end(); e.kill()
    f.say({'t': 'power', 'do': 'restart'}); r = until(lambda: (f.last('power') or {}).get('p') and f.last('power')['p']['do'] == 'restart'); f.say({'t': 'power', 'do': 'cancel'}); check('restart can be taken back', r and until(lambda: f.last('power')['p'] is None), f.last('power')); check('knows what a restart would mean for the phone', f.info.get('boot') in ('ask', 'hand', ''), f.info.get('boot')); f.say('Pouts'); r = until(lambda: f.last('outs')); check('the mixer answers, even without a sound card', r and isinstance(r['apps'], list), r)

def small(name, title, films):
    """A little program with a window that writes down the keys it gets. With films it says to Windows that it opens them."""
    d = os.path.join(FILMS, name); os.makedirs(d, exist_ok=True); e = os.path.join(d, name + '.exe'); log = os.path.join(d, 'keys.txt'); open(log, 'w').close()
    code = 'using System; using System.IO; using System.Windows.Forms; using System.Reflection; [assembly: AssemblyTitle("' + name.title() + '")] public class P : Form { [STAThread] static void Main() { Application.Run(new P()); } public P() { Text = "' + title + '"; Width = 420; Height = 260; KeyDown += (s, a) => File.AppendAllText(@"' + log + '", a.KeyCode + " "); } }'
    print('     ', pc.ps(f"Add-Type -TypeDefinition '{code}' -ReferencedAssemblies System.Windows.Forms -OutputAssembly '{e}' -OutputType WindowsApplication"), flush=True)
    if films:
        k = f'HKCU\\Software\\Classes\\Applications\\{name}.exe'; sh('reg', 'add', k + '\\SupportedTypes', '/v', '.mkv', '/d', '', '/f'); sh('reg', 'add', k + '\\shell\\open\\command', '/ve', '/d', f'"{e}" "%1"', '/f')
    return e, log
def unknown(f):
    """A player that nobody knows, and something that is none."""
    os.makedirs(FILMS, exist_ok=True); e, log = small('smallplayer', 'holiday film.mkv - Small Player', True); g, glog = small('somegame', 'Level 3', False); pad = Pad(); a, b = subprocess.Popen([g]), subprocess.Popen([e]); ok = until(lambda: now(f).get('on'), 8); n = now(f); shot('unknown')
    check('a player nobody knows is found, by what it calls itself', ok and n['app'] == 'Smallplayer' and n['title'] == 'holiday film.mkv', n); check('a game is none', len(n.get('list', [])) == 1, n.get('list')); check('it is offered what every player can do, and no more', n.get('skip') and not n.get('seek') and not n.get('full') and not n.get('subs'), n)
    pad.up(); f.say('Pplay'); time.sleep(1); f.say('Pskip,10000'); time.sleep(.6); f.say('Pskip,-10000'); time.sleep(.6); k = open(log).read(); check('it gets the keys, in front', k.split() == ['Space', 'Right', 'Left'], (k, front())); check('  … and nobody else does', pad.text().strip() == '' and open(glog).read() == '', (pad.text(), open(glog).read())); b.kill(); check('closed, and gone', until(lambda: not now(f).get('on'), 2.5), now(f)); f.say('Pskip,10000'); f.say('Psub,t'); f.say('Pfull'); pad.up(); time.sleep(.6); check('with nobody there no key goes anywhere', pad.text().strip() == '' and open(glog).read() == '', pad.text()); a.kill(); pad.end()

BROWSERS = dict(chrome=('Chrome', 'Google\\Chrome\\Application\\chrome.exe'), edge=('Edge', 'Microsoft\\Edge\\Application\\msedge.exe'), firefox=('Firefox', 'Mozilla Firefox\\firefox.exe'))
def browser(f, which):
    """A film in a browser: found, put on and off, subtitles and full screen by the keys of the page. Gives the pad, the way to close it all, and whether it was found."""
    films(); mp4, page = os.path.join(FILMS, 'web.mp4'), os.path.join(FILMS, 'page.html'); sh('ffmpeg', '-y', '-i', ONE, '-map', '0:v', '-map', '0:a:0', '-c', 'copy', mp4); name, exe = BROWSERS[which]; exe = find(exe); home = os.path.join(FILMS, which); os.makedirs(home, exist_ok=True)
    open(page, 'w', encoding='utf-8').write('<!doctype html><title>Web film</title><video src="web.mp4" autoplay controls width=500></video><script>let k="";onkeydown=e=>{k+=e.key+" ";document.title="Web film, keys "+k};navigator.mediaSession.metadata=new MediaMetadata({title:"Web film",artist:"Somebody"})</script>')
    if which == 'firefox': open(os.path.join(home, 'user.js'), 'w').write('user_pref("media.autoplay.default", 0); user_pref("browser.shell.checkDefaultBrowser", false); user_pref("browser.aboutwelcome.enabled", false); user_pref("datareporting.policy.dataSubmissionEnabled", false); user_pref("termsofuse.bypassNotification", true); user_pref("browser.startup.homepage_override.mstone", "ignore");')
    pad = Pad(); at = 'file:///' + page.replace('\\', '/'); c = subprocess.Popen([exe, '-no-remote', '-profile', home, '-width', '700', '-height', '600', at] if which == 'firefox' else [exe, '--no-first-run', '--no-default-browser-check', '--autoplay-policy=no-user-gesture-required', '--user-data-dir=' + home, '--window-size=700,600', '--window-position=300,60', at]); title = lambda: next((w[3] for w in windows() if w[3].startswith('Web film')), '')
    ok = until(lambda: now(f).get('on') and name in now(f)['app'], 60); shot(which + '-1'); ok or print('     ', [w[1:5] for w in windows() if w[3]][:12], flush=True); n = now(f); check(f'a film in {name}', ok and n['title'] == 'Web film' and n['play'], n)
    if ok:
        check('it can be put on and off, and seen in full', n['subs'] == {'off': True} and n['full'], n); f.say('Pplay'); check('pauses', until(lambda: now(f).get('play') is False, 5), now(f)); pad.up(); f.say('Psub,t'); time.sleep(1.2); f.say('Pfull'); time.sleep(1.2); check('C and F arrive there, and nowhere else', title().split('keys ')[-1].split(' - ')[0].split(' — ')[0].split() == ['c', 'f'] and pad.text().strip() == '', (title(), pad.text())); shot(which + '-2')
    return pad, lambda: (c.kill(), sh('taskkill', '/F', '/IM', os.path.basename(exe)), pad.end()), ok
def edge(f): browser(f, 'edge')[1]()
def firefox(f):
    """Tells Windows of a film only where it can be heard, so this needs a machine with sound."""
    browser(f, 'firefox')[1]()
def web(f):
    """A film in a browser, and one in a player beside it."""
    pad, close, ok = browser(f, 'chrome')
    if ok:
        v = installed(PLAYERS['vlc']); calmly = subprocess.Popen([v, '--no-qt-privacy-ask', '--no-qt-updates-notif', TWO]); ok = until(lambda: now(f).get('app') == 'VLC', 40); check('a player that is opened takes over from the paused page', ok and len(now(f)['list']) == 2, now(f)); time.sleep(2); f.say('Pplay'); time.sleep(1.5); f.say('Pplay'); time.sleep(1.5); f.say('Pnext'); time.sleep(1.5); shot('web-3')
        f.say('Psrc,' + next(x[0] for x in now(f)['list'] if x[1] == 'Chrome')); check('the page did not start by itself', until(lambda: now(f).get('app') == 'Chrome', 4) and now(f)['play'] is False, now(f)); calmly.kill(); sh('taskkill', '/F', '/IM', 'vlc.exe')
    close()

def rpc(m, **p):
    import socket
    with socket.create_connection(('127.0.0.1', 9090), 3) as s:
        s.settimeout(8); t = time.time(); s.sendall(json.dumps(dict(jsonrpc='2.0', id=9, method=m, params=p)).encode()); b = ''
        while '"id":9' not in b.replace(' ', ''): b += s.recv(9999).decode()
        return round((time.time() - t) * 1000), b[:300]
def kodilook(f):
    c = PLAYERS['kodi']; films(); exe = installed(c); p = subprocess.Popen([exe], cwd=os.path.dirname(exe)); c['open'](); until(lambda: kodi_clock() > 1500, 60); own = kodi_clock; t0 = time.time()
    def watch(what, sec=14):
        l = []; e = time.time() + sec
        while time.time() < e:
            try: t = time.time(); x = own(); l.append(f'{x / 1000:.1f}({(time.time() - t) * 1000:.0f})')
            except Exception as err: l.append(repr(err)[:40])
            time.sleep(.6)
        print(f'{time.time() - t0:6.1f}', what, ' '.join(l), '| phone', round(pos(f)), now(f).get('play'), flush=True)
    watch('plays', 5)
    for l in (('Pseek,60000', 1, 'Pskip,10000'), ('Pskip,10000', .4, 'Pskip,10000'), ('Pseek,30000', .1, 'Pskip,-10000'), ('Psub,1', 1, 'Pseek,100000'), ('Plang,1', 1, 'Pseek,50000'), ('Pfull', 2, 'Pseek,120000'), ('Pfull', 2, 'Pseek,20000')): f.say(l[0]); time.sleep(l[1]); f.say(l[2]); watch(' then '.join(map(str, l)), 16)
    import pathlib
    for q in pathlib.Path(os.environ['APPDATA'], 'Cookimote').rglob('*.txt'): print(q, open(q, encoding='utf-8', errors='replace').read()[-6000:], flush=True)
    for q in pathlib.Path(os.environ['APPDATA'], 'Cookimote').rglob('*.log'): print(q, open(q, encoding='utf-8', errors='replace').read()[-6000:], flush=True)
    print(open(os.path.join(os.environ['APPDATA'], 'Kodi', 'kodi.log'), encoding='utf-8', errors='replace').read()[-7000:], flush=True)
    shot('kodilook'); sh('taskkill', '/F', '/T', '/IM', 'kodi.exe')
