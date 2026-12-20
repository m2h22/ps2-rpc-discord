import ctypes, ctypes.wintypes as w, email.utils, hashlib, json, os, re, subprocess, sys, threading, time, urllib.error, urllib.request, winreg
from pypresence import Presence
import pystray
from PIL import Image

APP_VERSION = "1.2.0"
LATEST = "https://api.github.com/repos/m2h22/ps2-rpc-discord/releases/latest"
APP_ID = "1583823719829209131"
SITE = "https://pcsx2.net"
PS2_LOGO = "https://raw.githubusercontent.com/m2h22/ps2-rpc-discord/main/docs/ps2-logo-white.png"
LOGO = "https://raw.githubusercontent.com/PCSX2/pcsx2/master/bin/resources/icons/AppIconLarge.png"
COVER = ("https://wsrv.nl/?url=raw.githubusercontent.com/xlenore/ps2-covers/main/covers/default/{}.jpg"
         "&cx=0&cy=82&cw=512&ch=512&output=jpg")
SERIAL = re.compile(r"\b([A-Z]{4})[-_](\d{5})\b")
VERSION = re.compile(r"\bv?(\d+\.\d+\.\d+(?:-\w+)?)\b")
RUN_KEY, RUN_NAME = r"Software\Microsoft\Windows\CurrentVersion\Run", "PS2Presence"
DATA_DIR = os.path.join(os.environ.get("APPDATA", "."), "PS2Presence")

u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
k32.OpenProcess.restype = w.HANDLE
k32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k32.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD)]
k32.CloseHandle.argtypes = [w.HANDLE]
ENUM = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)


def exe_of(pid):
    h = k32.OpenProcess(0x1000, False, pid)
    if not h:
        return ""
    buf, n = ctypes.create_unicode_buffer(520), w.DWORD(520)
    ok = k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n))
    k32.CloseHandle(h)
    return buf.value if ok else ""


def pcsx2_windows():
    found = []

    def cb(hwnd, _):
        if u32.IsWindowVisible(hwnd):
            n = u32.GetWindowTextLengthW(hwnd)
            if n:
                t = ctypes.create_unicode_buffer(n + 1)
                u32.GetWindowTextW(hwnd, t, n + 1)
                pid = w.DWORD()
                u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                exe = exe_of(pid.value)
                if os.path.basename(exe).lower().startswith("pcsx2"):
                    found.append((t.value, exe))
        return True

    u32.EnumWindows(ENUM(cb), 0)
    return found


def exe_version(exe):
    try:
        v = ctypes.windll.version
        size = v.GetFileVersionInfoSizeW(exe, None)
        buf = ctypes.create_string_buffer(size)
        v.GetFileVersionInfoW(exe, 0, size, buf)
        p, n = ctypes.c_void_p(), w.UINT()
        v.VerQueryValueW(buf, "\\", ctypes.byref(p), ctypes.byref(n))
        d = (ctypes.c_uint32 * 13).from_address(p.value)
        return f"{d[4] >> 16}.{d[4] & 0xFFFF}.{d[5] >> 16}"
    except Exception:
        return ""


def parse_title(title):
    m = SERIAL.search(title)
    serial = f"{m.group(1)}-{m.group(2)}" if m else ""
    ver = (VERSION.search(title) or [None, ""])[1]
    parts = [re.sub(r"\s+[-â€“â€”]\s+PCSX2.*$", "", p, flags=re.I).strip()
             for p in re.split(r"\s+\|\s+|[\[\]]", title)]
    keep = [p for p in parts if p and not SERIAL.search(p) and not VERSION.search(p)
            and "pcsx2" not in p.lower() and not re.fullmatch(r"[\d.\s/%FPSfps]+", p)]
    return (max(keep, key=len) if keep else ""), serial, ver


_index = {}


def serial_by_name(name, exe):
    path = os.path.join(os.path.dirname(exe), "resources", "GameIndex.yaml")
    if path not in _index:
        names, cur = {}, None
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    m = re.match(r"([A-Z]{4}-\d{5}):", line)
                    if m:
                        cur = m.group(1)
                        continue
                    m = re.match(r'\s+name:\s*"?(.*?)"?\s*(#.*)?$', line)
                    if m and cur:
                        rank = 0 if cur.startswith("SLUS") or cur.startswith("SCUS") else 1
                        key = m.group(1).strip('" ').lower()
                        if key not in names or rank < names[key][0]:
                            names[key] = (rank, cur)
                        cur = None
        except OSError:
            pass
        _index[path] = names
    names = _index[path]
    return names.get(name.lower(), (0, ""))[1]


def clock_offset():
    try:
        req = urllib.request.Request("https://discord.com", method="HEAD")
        try:
            headers = urllib.request.urlopen(req, timeout=5).headers
        except urllib.error.HTTPError as e:
            headers = e.headers
        return email.utils.parsedate_to_datetime(headers["Date"]).timestamp() - time.time()
    except Exception:
        return 0


def is_newer(tag, current=APP_VERSION):
    return tuple(map(int, tag.lstrip("v").split("."))) > tuple(map(int, current.split(".")))


def update(icon, release):
    asset = next((a for a in release["assets"] if a["name"] == "PS2Presence.exe"), None)
    if not (asset and getattr(sys, "frozen", False)):
        os.startfile(release["html_url"])
        return False
    exe = sys.executable
    try:
        icon.notify(f"Baixando a versÃ£o {release['tag_name']}...", "PS2 RPC Discord")
        data = urllib.request.urlopen(asset["browser_download_url"], timeout=60).read()
        digest = asset.get("digest") or ""
        if data[:2] != b"MZ" or (digest.startswith("sha256:") and hashlib.sha256(data).hexdigest() != digest[7:]):
            raise ValueError("download invÃ¡lido")
        with open(exe + ".new", "wb") as f:
            f.write(data)
        os.replace(exe, exe + ".old")
        os.replace(exe + ".new", exe)
    except Exception:
        os.startfile(release["html_url"])
        return False
    icon.notify("Atualizado. Reiniciando...", "PS2 RPC Discord")
    subprocess.Popen(f'cmd /c ping -n 4 127.0.0.1 >nul & start "" "{exe}"', creationflags=0x08000208,
                     env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}, close_fds=True)
    return True


def check_update(icon, stop):
    try:
        req = urllib.request.Request(LATEST, headers={"User-Agent": "ps2-rpc-discord"})
        release = json.load(urllib.request.urlopen(req, timeout=5))
        if is_newer(release["tag_name"]) and u32.MessageBoxW(
                0, f"HÃ¡ uma nova versÃ£o do PS2 RPC Discord ({release['tag_name']}).\n\nAtualizar agora?",
                "PS2 RPC Discord", 0x24) == 6 and update(icon, release):
            time.sleep(2)
            stop.set()
            icon.stop()
    except Exception:
        pass

def set_autostart(on):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            cmd = f'"{sys.executable}"' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{os.path.abspath(__file__)}"'
            winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(k, RUN_NAME)
            except FileNotFoundError:
                pass


def autostart_on():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, RUN_NAME)
            return True
    except FileNotFoundError:
        return False


def loop(stop):
    rpc, current, started = None, None, 0
    while not stop.is_set():
        game = None
        wins = pcsx2_windows()
        for title, exe in wins:
            name, serial, ver = parse_title(title)
            if name and (serial or "pcsx2" not in title.lower().split("|")[0]):
                game = (name, serial or serial_by_name(name, exe), ver or exe_version(exe))
                break
        try:
            if game and game != current:
                if rpc is None:
                    rpc = Presence(APP_ID)
                    rpc.connect()
                if not current or current[0] != game[0]:
                    offset = clock_offset()
                    started = int(time.time() + offset)
                name, serial, ver = game
                rpc.update(
                    name="PlayStation 2",
                    details=name,
                    state=" Â· ".join(x for x in (f"PCSX2 {ver}".strip(), serial) if x),
                    large_image=COVER.format(serial) if serial else LOGO, large_text=name,
                    small_image=PS2_LOGO, small_text="PlayStation 2",
                    start=started, buttons=[{"label": "PCSX2 Site", "url": SITE}])
                current = game
            elif not game and rpc:
                rpc.close()
                rpc, current = None, None
        except Exception:
            rpc, current = None, None
        stop.wait(5)
    if rpc:
        rpc.close()


def main():
    mutex = k32.CreateMutexW(None, False, "PS2PresenceSingleInstance")
    if k32.GetLastError() == 183:
        return
    if getattr(sys, "frozen", False) and os.path.exists(sys.executable + ".old"):
        try:
            os.remove(sys.executable + ".old")
        except OSError:
            pass
    first_run = os.path.join(DATA_DIR, "primeira-execucao")
    if not os.path.exists(first_run):
        os.makedirs(DATA_DIR, exist_ok=True)
        set_autostart(u32.MessageBoxW(0, "Iniciar o PS2 RPC Discord junto com o Windows?\n\n"
                                      "VocÃª pode mudar isso depois no Ã­cone da bandeja.", "PS2 RPC Discord", 0x24) == 6)
        open(first_run, "w").close()
    stop = threading.Event()
    threading.Thread(target=loop, args=(stop,), daemon=True).start()
    icon = pystray.Icon("ps2presence", Image.open(os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "icon.ico")), "PS2 RPC Discord", pystray.Menu(
        pystray.MenuItem("Iniciar com o Windows", lambda i, it: set_autostart(not autostart_on()),
                         checked=lambda it: autostart_on()),
        pystray.MenuItem("Sair", lambda i, it: (stop.set(), i.stop()))))
    icon.run(setup=lambda i: (setattr(i, "visible", True), check_update(i, stop)))


if __name__ == "__main__":
    main()
