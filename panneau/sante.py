"""sante.py - widget "Sante du PC" : lit l'etat de chaque composant, le teste une quarantaine de secondes et propose des reglages sans danger.

Trois etages bien separes :
  - la lecture : ce que Windows, nvidia-smi et LibreHardwareMonitor savent deja (rien n'est modifie) ;
  - le test : calculs verifies sur le processeur, la memoire, les disques et la carte graphique, arretes des que ca chauffe trop ;
  - le jugement (`composer`) : des fonctions sans effet de bord, qui transforment ces chiffres en phrases et en conseils.
Le telephone ne peut demander que les actions de ce fichier, jamais une commande a lui."""
import ctypes
import datetime
import hashlib
import json
import logging
import os
import re
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import zlib

import psutil

WINDOWS = os.name == "nt"
SANS_FENETRE = 0x08000000 if WINDOWS else 0
Mo, Go = 1 << 20, 1 << 30
log = logging.getLogger("panneau")

ETAPES = ("processeur", "memoire", "disques", "carte graphique")
TROP_CHAUD = {"proc": 97, "gpu": 90}                                       # le test s'arrete la
PAGES = {"demarrage": "ms-settings:startupapps", "stockage": "ms-settings:storagesense", "maj": "ms-settings:windowsupdate",
         "pilote_nvidia": "https://www.nvidia.com/fr-fr/drivers/", "pilote_amd": "https://www.amd.com/fr/support", "pilote_intel": "https://www.intel.fr/content/www/fr/fr/support/detect.html"}


# ------------------------------------------------------------------ lecture
LIRE = r"""
$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); $r=@{}
function lis($n,$b){ try { $r[$n]=@(& $b) } catch { $r[$n]=$null } }
lis 'disques' { Get-PhysicalDisk | ForEach-Object { @{ id="$($_.DeviceId)"; nom="$($_.FriendlyName)".Trim(); type="$($_.MediaType)"; bus="$($_.BusType)"; etat="$($_.HealthStatus)"; taille=[double]$_.Size } } }
lis 'lettres' { Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | ForEach-Object { $l=$_; Get-CimAssociatedInstance -InputObject $l -ResultClassName Win32_DiskPartition | ForEach-Object { @{ lettre=$l.DeviceID; disque="$($_.DiskIndex)" } } } }
lis 'memoire' { Get-CimInstance Win32_PhysicalMemory | ForEach-Object { @{ taille=[double]$_.Capacity; max=[int]$_.Speed; vitesse=[int]$_.ConfiguredClockSpeed; type=[int]$_.SMBIOSMemoryType; ref="$($_.PartNumber)".Trim() } } }
lis 'carte' { Get-CimInstance Win32_BaseBoard | ForEach-Object { @{ marque="$($_.Manufacturer)".Trim(); nom="$($_.Product)".Trim() } } }
lis 'bios' { Get-CimInstance Win32_BIOS | ForEach-Object { @{ version="$($_.SMBIOSBIOSVersion)"; date=$_.ReleaseDate.ToString('yyyy-MM-dd') } } }
lis 'proc' { Get-CimInstance Win32_Processor | ForEach-Object { @{ nom="$($_.Name)".Trim(); coeurs=[int]$_.NumberOfCores } } }
lis 'video' { Get-CimInstance Win32_VideoController | Where-Object { $_.DriverDate } | ForEach-Object { @{ nom="$($_.Name)"; date=$_.DriverDate.ToString('yyyy-MM-dd') } } }
lis 'evenements' { Get-WinEvent -FilterHashtable @{ LogName='System'; Id=7,11,18,19,20,41,51,52,153,4101; StartTime=(Get-Date).AddDays(-30) } -MaxEvents 3000 -ErrorAction SilentlyContinue |
  ForEach-Object { $m=''; if ($_.ProviderName -match '^(disk|Disk)$' -and "$($_.Message)" -match 'Harddisk(\d+)') { $m=$Matches[1] } elseif ($_.Id -eq 153 -and "$($_.Message)" -match '(?:disk|disque)\D{0,12}(\d+)') { $m=$Matches[1] }; "$($_.ProviderName)|$($_.Id)|$m" } | Group-Object | ForEach-Object { @{ quoi=$_.Name; n=$_.Count } } }
lis 'batterie' { $p=@(Get-CimInstance -Namespace root/wmi BatteryFullChargedCapacity); $d=@(Get-CimInstance -Namespace root/wmi BatteryStaticData); for ($i=0;$i -lt $p.Count;$i++) { @{ plein=[double]$p[$i].FullChargedCapacity; neuf=[double]$d[$i].DesignedCapacity } } }
$r | ConvertTo-Json -Depth 4 -Compress
"""


def lire_windows():
    p = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", LIRE], capture_output=True, timeout=60, creationflags=SANS_FENETRE)
    d = json.loads(p.stdout.decode("utf-8", "replace") or "{}")
    return {k: v if isinstance(v, list) or v is None else [v] for k, v in d.items()}


def espaces():
    out = []
    vus = set()
    for p in psutil.disk_partitions(all=False):
        if WINDOWS and "fixed" not in p.opts or not WINDOWS and (p.fstype in ("squashfs", "vfat", "") or p.mountpoint.startswith(("/boot", "/snap", "/System/Volumes/"))):
            continue
        try:
            u = psutil.disk_usage(p.mountpoint)
        except OSError:
            continue
        if not WINDOWS and (p.device in vus or u.total < 20e9 or not os.path.isdir(p.mountpoint)):
            continue
        vus.add(p.device)
        out.append({"lettre": p.mountpoint.rstrip("\\") if WINDOWS else p.mountpoint, "racine": p.mountpoint, "total": u.total, "libre": u.free})
    return out


def lire_nvidia():
    """Lecture instantanee de la carte NVIDIA ; None pour les autres marques."""
    def demander(champs):
        r = subprocess.run(["nvidia-smi", "--query-gpu=" + champs, "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5, creationflags=SANS_FENETRE)
        l = r.stdout.strip().splitlines()
        return [x.strip() for x in l[0].split(",")] if r.returncode == 0 and l else None
    try:
        a = demander("name,temperature.gpu,utilization.gpu,driver_version,memory.total")
        if not a:
            return None
        d = {"nom": a[0].replace("NVIDIA", "").replace("GeForce", "").strip(), "temp": int(a[1]), "charge": int(a[2]) if a[2].isdigit() else None, "pilote": a[3]}
        b = demander("clocks_throttle_reasons.hw_thermal_slowdown,clocks_throttle_reasons.sw_thermal_slowdown")
        d["bride"] = bool(b) and "Active" in b
        c = demander("pcie.link.width.current,pcie.link.width.max")
        if c and all(x.isdigit() for x in c):
            d["voies"] = [int(x) for x in c]
        return d
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


def lire_lhm(racine):
    """Range les capteurs de LibreHardwareMonitor : disques (temperature, vie restante), etages d'alimentation, pile de la carte mere."""
    d = {"disques": {}, "carte": {}, "proc": {}, "pile": None}
    pile = [racine]
    while pile:
        n = pile.pop()
        pile += n.get("Children") or []
        m = re.match(r"\s*(-?\d+(?:[.,]\d+)?)", str(n.get("Value") or ""))
        id_, nom, genre = str(n.get("SensorId") or "").lower(), str(n.get("Text") or "").strip().lower(), n.get("Type")
        if not m or not id_:
            continue
        v = float(m[1].replace(",", "."))
        if genre == "Temperature" and re.search(r"°?\s*F\s*$", str(n["Value"])):
            v = (v - 32) / 1.8
        x = re.match(r"/(nvme|ssd|hdd|ata|scsi|storage)/(\d+)/", id_)
        if x:
            q = d["disques"].setdefault(x[2], {})
            if genre == "Temperature" and 5 < v < 110 and not re.search(r"warning|critical|limit", nom):
                q["temp"] = v if "composite" in nom or nom == "temperature" else q.get("temp", v)
            elif nom in ("life", "remaining life", "life remaining") and 0 <= v <= 100:
                q["vie"] = v
            elif nom == "percentage used" and v >= 0:
                q["vie"] = max(0, 100 - v)
            elif nom == "available spare" and 0 <= v <= 100:
                q["reserve"] = v
        elif genre == "Temperature" and 5 < v < 120:
            if id_.startswith(("/amdcpu", "/intelcpu")):
                d["proc"][nom] = v
            elif id_.startswith(("/lpc", "/motherboard", "/ec")):
                d["carte"][nom] = v
        elif genre == "Voltage" and re.search(r"battery|vbat", nom) and 1 < v < 4:
            d["pile"] = v
    return d


def dossier_temp():
    """Le dossier temporaire de Windows, et rien d'autre : toute adresse inattendue est refusee."""
    if not WINDOWS or not os.environ.get("LOCALAPPDATA"):
        return None
    d = os.path.realpath(tempfile.gettempdir())
    return d if os.path.normcase(d) == os.path.normcase(os.path.realpath(os.path.join(os.environ["LOCALAPPDATA"], "Temp"))) else None


def vieux_fichiers(dossier, jours=7):
    """Fichiers temporaires que personne n'a touches depuis une semaine. On ne suit aucun lien."""
    limite, pile = time.time() - jours * 86400, [dossier]
    while pile:
        try:
            with os.scandir(pile.pop()) as it:
                for e in it:
                    try:
                        s = e.stat(follow_symlinks=False)
                        if e.is_symlink() or getattr(s, "st_file_attributes", 0) & 0x400:
                            continue
                        if e.is_dir(follow_symlinks=False):
                            pile.append(e.path)
                        elif max(s.st_mtime, s.st_atime, s.st_ctime) < limite:
                            yield e.path, s.st_size
                    except OSError:
                        continue
        except OSError:
            continue


# ------------------------------------------------------------------ tests
class Stop(Exception):
    """Test arrete : par la personne, ou parce qu'un composant chauffe trop."""


def essai_processeur(continuer, duree=12):
    """Tous les coeurs refont le meme calcul, et chaque resultat est compare au premier : un processeur sain ne se trompe jamais."""
    bloc = (hashlib.sha512(b"panneau").digest() * 8192)[:Mo // 2] + bytes(range(256)) * 2048
    def calcul():
        return hashlib.sha512(bloc).digest() + hashlib.sha512(zlib.compress(bloc, 6)).digest()
    bon, fini, tours, erreurs, debut = calcul(), threading.Event(), {}, [], time.monotonic()

    def coeur(i):
        if WINDOWS:                                                        # la souris et le panneau restent fluides
            ctypes.windll.kernel32.SetThreadPriority(ctypes.windll.kernel32.GetCurrentThread(), -1)
        while not fini.is_set():
            if calcul() != bon:
                erreurs.append(i)
            s = int(time.monotonic() - debut)
            tours[i, s] = tours.get((i, s), 0) + 1
    fils = [threading.Thread(target=coeur, args=(i,), daemon=True) for i in range(psutil.cpu_count() or 1)]
    for f in fils:
        f.start()
    try:
        while time.monotonic() - debut < duree:
            continuer((time.monotonic() - debut) / duree)
            time.sleep(0.5)
    finally:
        fini.set()
        for f in fils:
            f.join(5)
    par_s = [sum(n for (_, s), n in tours.items() if s == k) for k in range(duree)]
    d, f = sum(par_s[1:4]) / 3, sum(par_s[-4:-1]) / 3
    return {"erreurs": len(erreurs), "calculs": sum(par_s), "baisse": max(0, round((1 - f / d) * 100)) if d else 0}


def essai_memoire(continuer):
    """Ecrit des motifs dans une partie de la memoire libre, puis les relit."""
    total = max(64 * Mo, min(Go, psutil.virtual_memory().available // 4)) // (16 * Mo) * (16 * Mo)
    n, erreurs, t = total // (16 * Mo), 0, time.monotonic()
    blocs, motifs = [], [b"\x55" * (16 * Mo), b"\xaa" * (16 * Mo), secrets.token_bytes(16 * Mo)]
    try:
        blocs = [bytearray(16 * Mo) for _ in range(n)]
        for k, m in enumerate(motifs):
            for i, b in enumerate(blocs):
                b[:] = m
                if not i % 8:
                    continuer((k + i / n / 2) / len(motifs))
            for i, b in enumerate(blocs):
                erreurs += b != m
                if not i % 8:
                    continuer((k + 0.5 + i / n / 2) / len(motifs))
    except MemoryError:
        return None
    return {"erreurs": erreurs, "teste": total, "duree": round(time.monotonic() - t, 1)}


def _lire_sans_cache(chemin, taille, motif, continuer):
    """Vraie lecture du disque : sans cela, Windows rendrait la copie gardee en memoire. Rend (secondes, erreurs)."""
    t0, faux, lu = 0.0, 0, 0
    if WINDOWS:
        from ctypes import wintypes as w
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateFileW.restype, k.VirtualAlloc.restype = w.HANDLE, ctypes.c_void_p
        k.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
        k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, w.DWORD, w.DWORD]
        k.VirtualFree.argtypes = [ctypes.c_void_p, ctypes.c_size_t, w.DWORD]
        k.ReadFile.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD), ctypes.c_void_p]
        k.CloseHandle.argtypes = [w.HANDLE]
        h = k.CreateFileW(chemin, 0x80000000, 1, None, 3, 0x20000000 | 0x08000000, None)     # sans cache, lecture a la suite
        if h == w.HANDLE(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        tampon, n = k.VirtualAlloc(None, len(motif), 0x3000, 4), w.DWORD()
        try:
            while lu < taille:
                t = time.perf_counter()
                if not k.ReadFile(h, tampon, len(motif), ctypes.byref(n), None):
                    raise ctypes.WinError(ctypes.get_last_error())
                t0 += time.perf_counter() - t
                if not n.value:
                    break
                faux += ctypes.string_at(tampon, n.value) != motif[:n.value]
                lu += n.value
                continuer(0.5 + lu / taille / 2)
        finally:
            k.VirtualFree(tampon, 0, 0x8000)
            k.CloseHandle(h)
        return t0, faux
    f = os.open(chemin, os.O_RDONLY)
    try:
        if sys.platform == "darwin":
            import fcntl
            fcntl.fcntl(f, 48, 1)
        else:
            os.posix_fadvise(f, 0, 0, os.POSIX_FADV_DONTNEED)
        while lu < taille:
            t = time.perf_counter()
            b = os.read(f, len(motif))
            t0 += time.perf_counter() - t
            if not b:
                break
            faux += b != motif[:len(b)]
            lu += len(b)
            continuer(0.5 + lu / taille / 2)
    finally:
        os.close(f)
    return t0, faux


def essai_disque(dossier, continuer, taille=384 * Mo, limite=6):
    """Ecrit un fichier d'essai, le relit, compare, puis l'efface dans tous les cas."""
    motif, chemin = secrets.token_bytes(8 * Mo), os.path.join(dossier, "PanneauPC-essai-%s.tmp" % secrets.token_hex(4))
    try:
        f = os.open(chemin, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0))
        try:
            ecrit, t = 0, time.perf_counter()
            while ecrit < taille and time.perf_counter() - t < limite:
                m = memoryview(motif)
                while m:
                    m = m[os.write(f, m):]
                ecrit += len(motif)
                continuer(ecrit / taille / 2)
            os.fsync(f)
            te = time.perf_counter() - t
        finally:
            os.close(f)
        tl, faux = _lire_sans_cache(chemin, ecrit, motif, continuer)
        return {"ecriture": round(ecrit / Mo / te), "lecture": round(ecrit / Mo / max(tl, 1e-6)), "erreurs": faux}
    finally:
        try:
            os.unlink(chemin)
        except FileNotFoundError:
            pass


def essai_carte(sortie, duree=10):
    """Lance dans un programme a part : la carte graphique refait la meme image, qui doit rester identique au pixel pres."""
    from ctypes import wintypes as w
    u, g, o = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32"), ctypes.WinDLL("opengl32")

    class PFD(ctypes.Structure):
        _fields_ = [("taille", w.WORD), ("version", w.WORD), ("options", w.DWORD), ("genre", ctypes.c_ubyte), ("bits", ctypes.c_ubyte), ("reste", ctypes.c_ubyte * 30)]
    u.CreateWindowExW.restype, u.GetDC.restype, o.wglCreateContext.restype, o.wglGetProcAddress.restype, o.glGetString.restype = w.HWND, w.HDC, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p
    u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [ctypes.c_int] * 4 + [ctypes.c_void_p] * 4
    u.GetDC.argtypes, o.wglCreateContext.argtypes, o.wglMakeCurrent.argtypes = [w.HWND], [w.HDC], [w.HDC, ctypes.c_void_p]
    g.ChoosePixelFormat.argtypes, g.SetPixelFormat.argtypes = [w.HDC, ctypes.c_void_p], [w.HDC, ctypes.c_int, ctypes.c_void_p]
    o.wglGetProcAddress.argtypes = [ctypes.c_char_p]
    dc, p = u.GetDC(u.CreateWindowExW(0, "STATIC", "essai", 0x80000000, 0, 0, 16, 16, None, None, None, None)), PFD(ctypes.sizeof(PFD), 1, 0x25, 0, 32)
    if not g.SetPixelFormat(dc, g.ChoosePixelFormat(dc, ctypes.byref(p)), ctypes.byref(p)):
        raise OSError("OpenGL absent")
    if not o.wglMakeCurrent(dc, o.wglCreateContext(dc)):
        raise OSError("OpenGL absent")
    nom = (o.glGetString(0x1F01) or b"").decode("latin-1")
    if "GDI Generic" in nom:
        raise OSError("pilote graphique de base")
    U, I, P = ctypes.c_uint, ctypes.c_int, ctypes.c_void_p

    def fn(n, res, *args):
        a = o.wglGetProcAddress(n.encode())
        if not a:
            raise OSError("fonction %s absente" % n)
        return ctypes.WINFUNCTYPE(res, *args)(a)
    pr, sh = fn("glCreateProgram", U)(), fn("glCreateShader", U, U)(0x8B30)
    code = ctypes.c_char_p(b"""#version 120
uniform int tours;
void main(){ vec3 p=vec3(gl_FragCoord.xy*0.0137,0.5); float s=0.0;
 for(int i=0;i<tours;i++){ p=fract(p*1.713+p.yzx*0.391+0.117); s=fract(s*1.31+dot(p,p.zxy)+sqrt(p.x+0.25)); }
 gl_FragColor=vec4(p.xy,s,1.0); }""")
    fn("glShaderSource", None, U, I, P, P)(sh, 1, ctypes.byref(code), None)
    fn("glCompileShader", None, U)(sh)
    fn("glAttachShader", None, U, U)(pr, sh)
    fn("glLinkProgram", None, U)(pr)
    ok = I()
    fn("glGetProgramiv", None, U, U, P)(pr, 0x8B82, ctypes.byref(ok))
    if not ok.value:
        raise OSError("programme graphique refuse")
    fn("glUseProgram", None, U)(pr)
    place, regler = fn("glGetUniformLocation", I, U, ctypes.c_char_p)(pr, b"tours"), fn("glUniform1i", None, I, I)
    N, tex, fb = 1024, U(), U()
    o.glGenTextures(1, ctypes.byref(tex))
    o.glBindTexture(0x0DE1, tex)
    o.glTexParameteri(0x0DE1, 0x2801, 0x2600)
    o.glTexParameteri(0x0DE1, 0x2800, 0x2600)
    o.glTexImage2D(0x0DE1, 0, 0x8058, N, N, 0, 0x1908, 0x1401, None)
    fn("glGenFramebuffers", None, I, P)(1, ctypes.byref(fb))
    fn("glBindFramebuffer", None, U, U)(0x8D40, fb)
    fn("glFramebufferTexture2D", None, U, U, U, U, I)(0x8D40, 0x8CE0, 0x0DE1, tex, 0)
    if fn("glCheckFramebufferStatus", U, U)(0x8D40) != 0x8CD5:
        raise OSError("image hors ecran refusee")
    o.glViewport(0, 0, N, N)
    o.glVertex2f.argtypes = [ctypes.c_float] * 2
    pixels = ctypes.create_string_buffer(N * N * 4)

    def image(n):
        t = time.perf_counter()
        regler(place, n)
        o.glBegin(7)
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            o.glVertex2f(x, y)
        o.glEnd()
        o.glFinish()
        return time.perf_counter() - t

    def lire():
        o.glReadPixels(0, 0, N, N, 0x1908, 0x1401, pixels)
        return hashlib.blake2b(pixels.raw).digest()
    tours = 64
    image(tours)
    while tours < 60000 and min(image(tours), image(tours)) < 0.012:        # des images courtes : Windows garde la main, et l'ecran ne se fige pas
        tours *= 2
    image(tours)
    bon, erreurs, n, t = lire(), 0, 0, time.perf_counter()
    while time.perf_counter() - t < duree:
        image(tours)
        n += 1
        if not n % 20:
            erreurs += lire() != bon
    dt = time.perf_counter() - t
    erreurs += lire() != bon
    with open(sortie + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"nom": nom, "erreurs": erreurs, "images": n, "force": round(n * tours * N * N / dt / 1e9, 1), "gl": o.glGetError()}, f)
    os.replace(sortie + ".tmp", sortie)


# ------------------------------------------------------------------ jugement
RANG = {"bon": 0, "inconnu": 0.5, "moyen": 1, "mauvais": 2}


class Fiche:
    """Un composant : un etat, une phrase, des mesures et des conseils. L'etat ne peut que s'aggraver."""

    def __init__(self, id_, titre, nom=""):
        self.d = {"id": id_, "titre": titre, "nom": nom, "etat": "bon", "phrase": "", "mesures": [], "conseils": []}

    def note(self, etat, phrase):
        if not self.d["phrase"] or RANG[etat] > RANG[self.d["etat"]]:
            self.d["phrase"] = phrase
        if RANG[etat] >= RANG[self.d["etat"]]:
            self.d["etat"] = etat

    def mesure(self, nom, valeur):
        if valeur not in (None, ""):
            self.d["mesures"].append([nom, str(valeur)])

    def conseil(self, texte, action=None, bouton=None):
        self.d["conseils"].append({"texte": texte, "action": action, "bouton": bouton})


def taille(o):
    return ("%.1f To" % (o / 1e12)).replace(".", ",").replace(",0", "") if o >= 1e12 else "%d Go" % round(o / 1e9)


def nombre_evenements(f, source, *ids, disque=None):
    n = 0
    for e in f.get("evenements") or []:
        s, i, d = (str(e.get("quoi")) + "||").split("|")[:3]
        if source in s.lower() and i.isdigit() and int(i) in ids and (disque is None or d == disque):
            n += int(e.get("n") or 0)
    return n


def fois(n):
    return "1 fois" if n == 1 else "%d fois" % n


def degres(t):
    return None if t is None else "%d °C" % round(t)


def fiche_carte_graphique(f, m, t):
    g, x = m.get("gpu") or {}, t.get("carte graphique")
    c = Fiche("gpu", "Carte graphique", g.get("nom", ""))
    if not g and not x:
        c.note("inconnu", "Température illisible sur ce PC")
    if x and x.get("erreurs"):
        c.note("mauvais", "Erreurs de calcul pendant le test")
        c.conseil("Si la carte est overclockée, remets ses réglages d'origine. Installe le dernier pilote, puis relance le test. Si les erreurs reviennent, fais vérifier la carte.")
    haut = x and x.get("temp")
    if haut and haut >= 90 or (x or {}).get("bride"):
        c.note("mauvais", "Trop chaude pendant le test" + (" : %s" % degres(haut) if haut else ""))
        c.conseil("Dépoussière les ventilateurs de la carte et vérifie que l'air circule dans le boîtier.")
    elif haut and haut >= 83:
        c.note("moyen", "Chaude pendant le test : %s" % degres(haut))
        c.conseil("Dépoussière les ventilateurs de la carte et vérifie que l'air circule dans le boîtier.")
    n = nombre_evenements(f, "display", 4101)
    if n >= 3:
        c.note("moyen", "Le pilote s'est arrêté %s en 30 jours" % fois(n))
    v = x and x.get("voies")
    if v and v[0] < v[1]:
        c.conseil("La carte utilise %d voies sur %d. Vérifie qu'elle est bien enfoncée, dans l'emplacement le plus proche du processeur." % tuple(v))
    cartes = [d for d in f.get("video") or [] if not str(d.get("nom")).startswith("Microsoft")]      # pilote de base ou bureau a distance
    fiche = next((d for d in cartes if g.get("nom") and g["nom"].lower() in str(d.get("nom")).lower()), None) or next(iter(cartes), None)
    marque = str((fiche or {}).get("nom", "")).lower()
    age = jours_depuis(fiche and fiche.get("date"))
    if age is not None:
        c.mesure("Âge du pilote", "%d mois" % (age // 30) if age >= 60 else "%d jours" % age)
        if age > 240 or n >= 3:
            cle = "nvidia" if "nvidia" in marque else "amd" if "amd" in marque or "radeon" in marque else "intel" if "intel" in marque else None
            c.conseil("Un pilote récent corrige des bugs et améliore souvent les jeux.", "pilote_" + cle if cle else None, "Ouvrir le site du pilote sur le PC" if cle else None)
    c.mesure("Température", degres(g.get("temp")))
    if x:
        c.mesure("Au plus chaud du test", degres(haut))
        c.mesure("Images identiques", "oui" if not x.get("erreurs") else "non")
    c.note("bon", "Aucune erreur, %s au plus chaud" % degres(haut) if haut else "Test réussi" if x else "Température normale" if g.get("temp", 0) < 80 else "Chaude en ce moment")
    return c.d


def fiche_processeur(f, m, t):
    p, x = next(iter(f.get("proc") or []), {}), t.get("processeur")
    c = Fiche("cpu", "Processeur", re.sub(r"\((R|TM)\)|\bCPU\b|\d+-Core Processor|@.*", "", p.get("nom", "")).replace("  ", " ").strip())
    haut = x and x.get("temp")
    fatal, corrige = nombre_evenements(f, "whea", 18, 20), nombre_evenements(f, "whea", 19)
    if x and x.get("erreurs"):
        c.note("mauvais", "Erreurs de calcul pendant le test")
        c.conseil("Si le processeur ou la mémoire sont overclockés, remets les réglages d'origine dans le BIOS, puis relance le test.")
    if fatal:
        c.note("mauvais", "Windows a noté %d erreur%s grave%s en 30 jours" % (fatal, "s" * (fatal > 1), "s" * (fatal > 1)))
        c.conseil("Ces erreurs viennent souvent d'un overclocking, de la mémoire ou de l'alimentation. Remets d'abord les réglages d'origine du BIOS.")
    elif corrige >= 5:
        c.note("moyen", "Windows a corrigé %d erreurs en 30 jours" % corrige)
    if haut and haut >= 90:
        c.note("moyen", "Très chaud pendant le test : %s" % degres(haut))
        c.conseil("Certains processeurs récents montent à 95 °C sans danger. Si le PC est bruyant ou ralentit, dépoussière le ventilateur et vérifie la pâte thermique.")
    elif x and x.get("baisse", 0) >= 20:
        c.note("moyen", "Il ralentit de %d %% quand il travaille longtemps" % x["baisse"])
        c.conseil("Ferme les jeux et les applis lourdes, puis relance le test. Si ça continue, vérifie le refroidissement.")
    c.mesure("Température", degres(m.get("proc")))
    if x:
        c.mesure("Au plus chaud du test", degres(haut))
        c.mesure("Calculs vérifiés", "{:,}".format(x["calculs"]).replace(",", " "))
        c.mesure("Vitesse tenue", "oui" if x.get("baisse", 0) < 20 else "non, -%d %%" % x["baisse"])
    c.note("bon", "Aucune erreur, %s au plus chaud" % degres(haut) if haut else "Test réussi, aucune erreur" if x else "Rien d'anormal")
    if f.get("disques"):                                                   # Windows : la page des applis au demarrage existe
        c.conseil("Moins d'applis au démarrage, c'est un PC prêt plus vite.", "demarrage", "Choisir les applis sur le PC")
    return c.d


DDR = {20: "DDR", 21: "DDR2", 24: "DDR3", 26: "DDR4", 34: "DDR5", 27: "LPDDR", 28: "LPDDR2", 29: "LPDDR3", 30: "LPDDR4", 35: "LPDDR5"}
VITESSES = {26: (2666, 2800, 2933, 3000, 3200, 3333, 3466, 3600, 3733, 3800, 4000, 4133, 4266, 4400), 34: (5200, 5600, 6000, 6200, 6400, 6600, 6800, 7000, 7200, 7600, 8000, 8200, 8400)}


def vitesse_possible(b):
    """Vitesse annoncee par la barrette : celle de Windows, ou celle ecrite dans sa reference (F5-6000J3038F16G : 6000)."""
    v = [b.get("max") or 0]
    ref = str(b.get("ref") or "")
    for x in VITESSES.get(b.get("type"), ()):
        if re.search(r"(?<!\d)%d(?!\d)" % x, ref) or re.match(r"KF[45]%dC|CP\d+G%dC" % (x // 100, x // 100), ref):       # Kingston KF560C36, Crucial CP16G60C36
            v.append(x)
    return max(v)


def fiche_memoire(f, m, t):
    b, x = [k for k in f.get("memoire") or [] if k.get("taille")], t.get("memoire")
    total = sum(k["taille"] for k in b) or psutil.virtual_memory().total
    c = Fiche("ram", "Mémoire", "%d Go%s" % (round(total / Go), " " + DDR[b[0]["type"]] if b and b[0].get("type") in DDR else ""))
    if x and x.get("erreurs"):
        c.note("mauvais", "Des données relues sont fausses")
        c.conseil("Remets la mémoire à sa vitesse d'origine dans le BIOS, puis fais le contrôle complet de Windows.", "memoire", "Ouvrir le contrôle sur le PC")
    actuelle, possible = min((k.get("vitesse") or 0 for k in b), default=0), min((vitesse_possible(k) for k in b), default=0)
    if actuelle and possible >= actuelle * 1.08:
        c.note("moyen", "Elle tourne à %d MT/s au lieu de %d" % (actuelle, possible))
        c.conseil("Active le profil XMP ou EXPO dans le BIOS : la mémoire ira plus vite, et les jeux aussi. Note les réglages avant de changer, et reviens en arrière si le PC devient instable.")
    if len(b) == 1 and not str(DDR.get(b[0].get("type"), "")).startswith("LP") and f.get("batterie") in (None, []):
        c.conseil("Une seule barrette est installée. Deux barrettes identiques font travailler le processeur plus vite.")
    if m.get("ram", 0) >= 90:
        c.note("moyen", "Presque pleine : %d %% utilisés" % m["ram"])
        c.conseil("Ferme les applis lourdes. Le widget Tâches en cours montre lesquelles.")
    c.mesure("Utilisée", "%d %%" % m["ram"] if "ram" in m else None)
    c.mesure("Barrettes", len(b) or None)
    c.mesure("Vitesse", "%d MT/s" % actuelle if actuelle else None)
    if x:
        c.mesure("Testé", ("%.1f Go, sans erreur" % (x["teste"] / Go)).replace(".", ",").replace(",0", "") if not x["erreurs"] else "erreurs")
    c.note("bon", "Aucune erreur" if x else "Rien d'anormal")
    return c.d


NVME, SSD, HDD = "SSD NVMe", "SSD", "Disque dur"
LENT = {NVME: 700, SSD: 200, HDD: 50}


def genre_disque(d):
    if "nvme" in str(d.get("bus")).lower() or d.get("bus") == "17":
        return NVME
    return {"SSD": SSD, "4": SSD, "HDD": HDD, "3": HDD}.get(str(d.get("type")), "Disque")


def fiches_disques(f, m, t):
    """Un disque par fiche. Sans la liste de Windows (Mac, Linux), une fiche par volume."""
    out, essais, esp = [], t.get("disques") or {}, f.get("espaces") or []
    disques = [d for d in f.get("disques") or [] if "usb" not in str(d.get("bus")).lower()]
    systeme = os.environ.get("SystemDrive", "C:").upper()
    disques.sort(key=lambda d: min([l["lettre"] for l in f.get("lettres") or [] if l.get("disque") == d["id"]], default="~"))
    if not disques:
        disques = [{"id": e["lettre"], "nom": e["lettre"], "taille": e["total"], "lettres": [e["lettre"]]} for e in esp]
    for d in disques:
        lettres = d.get("lettres") or [l["lettre"] for l in f.get("lettres") or [] if l.get("disque") == d["id"]]
        g, k = genre_disque(d), (m.get("disques") or {}).get(d["id"], {})
        c = Fiche("disque" + re.sub(r"\W", "", d["id"]), g + (" (%s)" % ", ".join(lettres) if lettres and f.get("disques") else ""), "%s, %s" % (d["nom"], taille(d["taille"])) if d.get("taille") else d["nom"])
        etat, x = str(d.get("etat") or ""), next((essais[l] for l in lettres if l in essais), None)
        casse, alerte = nombre_evenements(f, "disk", 7, 52, disque=d["id"]), nombre_evenements(f, "disk", 11, 51, 153, disque=d["id"])
        copie = "Copie tes fichiers importants ailleurs dès maintenant, puis prévois de changer ce disque."
        if etat.lower() in ("unhealthy", "2") or casse or x and x.get("erreurs"):
            c.note("mauvais", "Windows signale une panne" if etat.lower() in ("unhealthy", "2") else "Des données relues sont fausses" if x and x.get("erreurs") else "Zones illisibles notées %s en 30 jours" % fois(casse))
            c.conseil(copie)
        elif etat.lower() in ("warning", "1") or alerte >= 3:
            c.note("moyen", "Windows demande de le surveiller" if alerte < 3 else "Erreurs notées %s en 30 jours" % fois(alerte))
            c.conseil("Copie tes fichiers importants ailleurs. Vérifie aussi que le câble du disque est bien branché.")
        vie = None if g == HDD else k.get("vie")
        if vie is not None and vie <= 5:
            c.note("mauvais", "Usé : il reste %d %% de sa durée de vie" % vie)
            c.conseil(copie)
        elif vie is not None and vie <= 20:
            c.note("moyen", "Il reste %d %% de sa durée de vie" % vie)
            c.conseil("Il marche encore. Garde une copie de tes fichiers et prévois son remplacement.")
        if k.get("temp", 0) >= (75 if g != HDD else 55):
            c.note("moyen", "Chaud : %s" % degres(k["temp"]))
            c.conseil("Vérifie que l'air circule autour. Un petit radiateur aide les SSD NVMe.")
        if x and not x.get("erreurs") and x["lecture"] < LENT.get(g, 0):
            c.note("moyen", "Lecture lente : %d Mo/s" % x["lecture"])
            c.conseil("Relance le test quand rien ne se télécharge ni ne s'installe. Si le disque reste lent, surveille-le.")
        for e in (e for e in esp if e["lettre"] in lettres and e["total"] > 20e9):
            part = e["libre"] / e["total"] * 100
            c.mesure("Libre sur " + e["lettre"], "%s, %d %%" % (taille(e["libre"]), part))
            if part < 10:
                c.note("moyen", "Presque plein : %s libres sur %s" % (taille(e["libre"]), e["lettre"]))
                if e["lettre"].upper() == systeme:
                    c.conseil("Un disque trop plein ralentit Windows. Garde au moins 10 % de libre.", "stockage", "Voir ce qui prend de la place")
                else:
                    c.conseil("Déplace ou supprime des gros fichiers pour garder au moins 10 % de libre.")
        c.mesure("Santé selon Windows", {"healthy": "bonne", "0": "bonne", "warning": "à surveiller", "1": "à surveiller", "unhealthy": "mauvaise", "2": "mauvaise"}.get(etat.lower()))
        c.mesure("Durée de vie restante", "%d %%" % vie if vie is not None else None)
        c.mesure("Température", degres(k.get("temp")))
        if x:
            c.mesure("Lecture", "%d Mo/s" % x["lecture"])
            c.mesure("Écriture", "%d Mo/s" % x["ecriture"])
        c.note("bon", "En bonne santé" + (", %d %% de vie restante" % vie if vie is not None else ", %d Mo/s" % x["lecture"] if x else "")
               if etat or x else "Rien d'anormal")
        out.append(c.d)
    return out


def jours_depuis(date):
    try:
        return max(0, (datetime.date.today() - datetime.date.fromisoformat(date)).days)
    except (TypeError, ValueError):
        return None


def fiche_carte_mere(f, m, t):
    b, bios, x = next(iter(f.get("carte") or []), {}), next(iter(f.get("bios") or []), {}), t.get("processeur") or {}
    c = Fiche("mere", "Carte mère", b.get("nom", ""))
    if not b and not m.get("carte"):
        c.note("inconnu", "Pas lisible sur ce PC")
    pile, etages, coupures = m.get("pile"), x.get("etages"), nombre_evenements(f, "kernel-power", 41)
    if pile and pile < 2.7:
        c.note("moyen", "La petite pile est faible : %s V" % ("%.1f" % pile).replace(".", ","))
        c.conseil("Change la pile ronde CR2032 de la carte mère, PC débranché. Sinon le PC peut oublier l'heure et les réglages du BIOS.")
    if m.get("carte", 0) >= 70 or etages and etages >= 105:
        c.note("moyen", "Chaude : %s" % degres(max(m.get("carte", 0), etages or 0)))
        c.conseil("Vérifie que les ventilateurs du boîtier tournent et que l'air circule.")
    if coupures >= 3:
        c.note("moyen", "Le PC s'est éteint brutalement %s en 30 jours" % fois(coupures))
        c.conseil("Si tu n'as pas coupé le courant toi-même, vérifie les branchements et la multiprise. L'alimentation du PC peut aussi fatiguer.")
    age = jours_depuis(bios.get("date"))
    if age is not None and age > 730:
        c.conseil("Le BIOS a plus de deux ans. Mets-le à jour seulement si tu as un problème, avec le fichier du site de la marque, et ne coupe jamais le courant pendant l'opération.")
    c.mesure("Température", degres(m.get("carte")))
    c.mesure("Étages d'alimentation pendant le test", degres(etages))
    c.mesure("Pile", ("%.2f V" % pile).replace(".", ",") if pile else None)
    c.mesure("BIOS", "%s, %s" % (bios["version"], "/".join(reversed(bios["date"].split("-")))) if bios.get("version") and bios.get("date") else None)
    c.mesure("Arrêts brutaux en 30 jours", coupures if f.get("evenements") is not None else None)
    c.note("bon", "Température normale" if m.get("carte") else "Rien d'anormal")
    return c.d


def fiche_batterie(f):
    b = next((b for b in f.get("batterie") or [] if b.get("neuf") and b.get("plein")), None)
    if not b:
        return []
    r = min(100, round(b["plein"] / b["neuf"] * 100))
    c = Fiche("batterie", "Batterie")
    if r < 60:
        c.note("mauvais" if r < 40 else "moyen", "Usée : elle garde %d %% de sa capacité" % r)
        c.conseil("Elle peut être remplacée. En attendant, évite de la laisser à 100 % en permanence.")
    c.mesure("Capacité restante", "%d %%" % r)
    c.note("bon", "Elle garde %d %% de sa capacité" % r)
    return [c.d]


def composer(faits, mesures, test):
    return [fiche_carte_graphique(faits, mesures, test), fiche_processeur(faits, mesures, test), fiche_memoire(faits, mesures, test),
            *fiches_disques(faits, mesures, test), fiche_carte_mere(faits, mesures, test), *fiche_batterie(faits)]


# ------------------------------------------------------------------ exemple pour les images et les essais
FAITS_DEMO = {"proc": [{"nom": "Processeur 8 coeurs", "coeurs": 8}], "carte": [{"nom": "Carte exemple"}], "bios": [{"version": "1.4", "date": "2026-02-10"}],
              "memoire": [{"taille": 16 * Go, "max": 6000, "vitesse": 4800, "type": 34, "ref": ""}] * 2, "video": [{"nom": "RTX 5060", "date": "2026-11-02"}], "evenements": [],
              "disques": [{"id": "0", "nom": "SSD exemple", "type": "SSD", "bus": "NVMe", "etat": "Healthy", "taille": 1e12}, {"id": "1", "nom": "Disque exemple", "type": "HDD", "bus": "SATA", "etat": "Healthy", "taille": 2e12}],
              "lettres": [{"lettre": "C:", "disque": "0"}, {"lettre": "D:", "disque": "1"}],
              "espaces": [{"lettre": "C:", "racine": "C:\\", "total": 1e12, "libre": 412e9}, {"lettre": "D:", "racine": "D:\\", "total": 2e12, "libre": 130e9}]}


# ------------------------------------------------------------------ le widget
class Sante:
    def __init__(self, app, chemin, ecrire, commande_carte, demo=False):
        self.app, self.chemin, self.ecrire, self.commande_carte, self.demo = app, chemin, ecrire, commande_carte, demo
        self.verrou, self.faits, self.faits_t, self.lit = threading.Lock(), {}, -1e9, False
        self.cours, self.annuler, self.message, self.place = None, False, "", None
        self.lhm, self.lhm_t, self.gpu_t, self.gpu = {}, -1e9, -1e9, None
        try:
            with open(chemin, encoding="utf-8") as f:
                self.test = json.load(f)
            assert isinstance(self.test, dict)
        except (OSError, ValueError, AssertionError):
            self.test = {}

    # ---- lecture
    def _lire_faits(self):
        d = dict(FAITS_DEMO) if self.demo else {}
        try:
            if WINDOWS and not self.demo:
                d = lire_windows()
                log.info("sante : lu %s ; illisible %s", sorted(k for k, v in d.items() if v), sorted(k for k, v in d.items() if v is None))
            elif not self.demo:
                d["proc"] = [{"nom": self._nom_processeur()}]
        except Exception as e:
            log.warning("sante illisible : %r", e)
        if not self.demo:
            d["espaces"] = espaces()
        t = dossier_temp()
        with self.verrou:
            self.faits, self.faits_t, self.lit = d, time.monotonic(), False
        if t and not self.demo:
            self.place = sum(s for _, s in vieux_fichiers(t))
        elif self.demo:
            self.place = 3.4e9

    @staticmethod
    def _nom_processeur():
        try:
            if sys.platform == "darwin":
                return subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True, timeout=5).stdout.strip()
            with open("/proc/cpuinfo", encoding="utf-8") as f:
                return re.search(r"model name\s*:\s*(.+)", f.read())[1]
        except (OSError, TypeError, subprocess.SubprocessError):
            return ""

    def _capteurs(self, age=8):
        if time.monotonic() - self.lhm_t > age and WINDOWS and not self.demo:
            try:
                self.lhm = lire_lhm(self.app.capteurs.demander())
            except Exception:                                              # LibreHardwareMonitor absent : on fait sans
                self.lhm = {}
            self.lhm_t = time.monotonic()
        return self.lhm

    def _mesures(self, age=8):
        m = {"ram": round(psutil.virtual_memory().percent)}
        if self.demo:
            m.update(ram=47, disques={"0": {"temp": 41, "vie": 96}, "1": {"temp": 32}})
        else:
            h = self._capteurs(age)
            m.update(disques=h.get("disques") or {}, pile=h.get("pile"))
        for c in self.app.capteurs.lire() or []:
            m[{"Carte mère": "carte", "Processeur": "proc"}.get(c["nom"], "autre")] = c["temp"]
        g = self.app.mesures.gpu()
        if g and g.get("titre") == "Processeur":                           # Linux sans carte graphique lisible
            m.setdefault("proc", g["temp"])
        elif g:
            m["gpu"] = {"nom": g["nom"], "temp": g["temp"]}
        return {k: v for k, v in m.items() if v is not None}

    def etat(self):
        with self.verrou:
            if not self.lit and time.monotonic() - self.faits_t > 900:
                self.lit = True
                threading.Thread(target=self._lire_faits, daemon=True).start()
            faits, lecture = self.faits, self.faits_t < 0
        t = self.test
        l = [] if lecture else composer(faits, self._mesures(), t.get("resultats") or {})
        return {"lecture": lecture, "composants": l, "cours": self.cours, "date": t.get("date"), "message": self.message,
                "place": self.place if self.place and self.place > 200e6 else None, "windows": WINDOWS or self.demo}

    # ---- test
    def tester(self):
        with self.verrou:
            if self.cours:
                return False
            self.cours, self.annuler, self.message = {"etape": ETAPES[0], "fait": 0}, False, ""
        threading.Thread(target=self._tester, daemon=True).start()
        return True

    def arreter(self):
        self.annuler = True

    def _tester(self):
        res, reveil = dict(self.test.get("resultats") or {}), None
        try:
            if WINDOWS:
                reveil = ctypes.windll.kernel32.SetThreadExecutionState
                reveil(0x80000001)                                         # le PC ne s'endort pas pendant le test
            while self.faits_t < 0 and not self.annuler:
                self.etat()
                time.sleep(0.3)
            for k, e in enumerate(ETAPES):
                self.cours = {"etape": e, "fait": round(k / len(ETAPES) * 100)}
                debut = time.monotonic()
                r = (self._demo if self.demo else getattr(self, "_" + e.replace(" ", "_")))(e, k)
                if r is None:
                    res.pop(e, None)
                else:
                    res[e] = r
                log.info("test %s (%.1f s) : %s", e, time.monotonic() - debut, r)
            self.test = {"date": time.strftime("%Y-%m-%d %H:%M"), "resultats": res}
            self.ecrire(self.chemin, self.test)
        except Stop as e:
            self.message = str(e)
            log.info("test arrete : %s", e)
        except Exception:
            log.exception("test interrompu")
            self.message = "Le test s'est interrompu. Réessaie."
        finally:
            if reveil:
                reveil(0x80000000)
            self.cours = None

    def _suivre(self, k, pics, gpu=False):
        """Appele tres souvent pendant un essai : avance la barre, note le plus chaud et arrete si besoin."""
        dernier = [-1e9]

        def continuer(p):
            if self.annuler:
                raise Stop("Test arrêté.")
            self.cours = {"etape": ETAPES[k], "fait": round((k + min(1, max(0, p))) / len(ETAPES) * 100)}
            if time.monotonic() - dernier[0] < 1.5:
                return
            dernier[0] = time.monotonic()
            if gpu:
                g = lire_nvidia() or self.app.mesures.gpu()
                if g and g.get("titre") != "Processeur":
                    pics["temp"] = max(pics.get("temp", 0), g["temp"])
                    if g["temp"] >= TROP_CHAUD["gpu"]:
                        pics["bride"] = True
                        raise Stop("Test arrêté : la carte graphique a atteint %d °C. Laisse-la refroidir et dépoussière les ventilateurs." % g["temp"])
                    if g.get("bride"):
                        pics["bride"] = True
                    if g.get("voies") and (g.get("charge") or 0) > 50:
                        pics["voies"] = g["voies"]
                return
            h = self._capteurs(1)
            p_ = next((c["temp"] for c in self.app.capteurs.lire() or [] if c["nom"] == "Processeur"), None)
            if p_:
                pics["temp"] = max(pics.get("temp", 0), p_)
                if p_ >= TROP_CHAUD["proc"]:
                    raise Stop("Test arrêté : le processeur a atteint %d °C. Dépoussière son ventilateur, puis réessaie." % p_)
            e = [v for n, v in (h.get("carte") or {}).items() if "vrm" in n or "mos" in n.split()]
            if e:
                pics["etages"] = max(pics.get("etages", 0), round(max(e)))
        return continuer

    def _processeur(self, e, k):
        pics = {}
        return dict(essai_processeur(self._suivre(k, pics)), **pics)

    def _memoire(self, e, k):
        return essai_memoire(self._suivre(k, {}))

    def _disques(self, e, k):
        out, f, vus = {}, self.faits, set()
        cibles = []
        for x in f["espaces"]:
            d = next((l["disque"] for l in f.get("lettres") or [] if l["lettre"] == x["lettre"]), x["lettre"])
            info = next((i for i in f.get("disques") or [] if i["id"] == d), {})
            if d in vus or x["libre"] < 5e9 or "usb" in str(info.get("bus")).lower():     # un seul essai par disque, jamais sur une cle USB ni un disque plein
                continue
            dossier = os.path.dirname(self.chemin) if WINDOWS and x["lettre"].upper() == os.environ.get("SystemDrive", "C:").upper() or not WINDOWS and x["racine"] == "/" else x["racine"]
            if os.access(dossier, os.W_OK):
                vus.add(d)
                cibles.append((x["lettre"], dossier, genre_disque(info)))
        suivre = self._suivre(k, {})
        for i, (lettre, dossier, genre) in enumerate(cibles):
            try:
                out[lettre] = essai_disque(dossier, lambda p: suivre((i + p) / len(cibles)), 128 * Mo if genre == HDD else 384 * Mo)
            except OSError as x:
                log.info("disque %s pas teste : %s", lettre, x)
        return out or None

    def _carte_graphique(self, e, k):
        if not WINDOWS:
            return None
        sortie, pics = os.path.join(os.path.dirname(self.chemin), "essai-carte.json"), {}
        if os.path.exists(sortie):
            os.unlink(sortie)
        suivre, p, t = self._suivre(k, pics, True), subprocess.Popen([*self.commande_carte, "--test-carte", sortie], creationflags=SANS_FENETRE), time.monotonic()
        try:
            while p.poll() is None:
                suivre((time.monotonic() - t) / 13)
                if time.monotonic() - t > 40:
                    raise TimeoutError
                time.sleep(0.4)
            with open(sortie, encoding="utf-8") as f:
                return dict(json.load(f), **pics)
        except (OSError, ValueError, TimeoutError) as x:
            log.warning("carte graphique pas testee : %r", x)
            return None
        finally:
            if p.poll() is None:
                for f in psutil.Process(p.pid).children(recursive=True) + [p]:
                    try:
                        f.kill()
                    except psutil.Error:
                        pass
            if os.path.exists(sortie):
                os.unlink(sortie)

    def _demo(self, e, k):
        s = self._suivre(k, {})
        for i in range(8):
            s(i / 8)
            time.sleep(0.25)
        return {"processeur": {"erreurs": 0, "calculs": 4210, "baisse": 2, "temp": 74, "etages": 52}, "memoire": {"erreurs": 0, "teste": Go, "duree": 2.1},
                "disques": {"C:": {"lecture": 3420, "ecriture": 2810, "erreurs": 0}, "D:": {"lecture": 168, "ecriture": 151, "erreurs": 0}},
                "carte graphique": {"erreurs": 0, "temp": 66, "images": 700, "nom": "RTX 5060"}}[e]

    # ---- reglages sans danger
    def ouvrir(self, quoi):
        """Ouvre une page de Windows ou le site d'une marque sur le PC. Rien n'est change sans la personne."""
        if not isinstance(quoi, str):
            return False
        if self.demo and (quoi in PAGES or quoi == "memoire"):
            return True
        if not WINDOWS or quoi not in PAGES and quoi != "memoire":
            return False
        os.startfile(PAGES[quoi] if quoi in PAGES else os.path.join(os.environ["SystemRoot"], "System32", "mdsched.exe"))
        log.info("sante : ouvre %s", quoi)
        return True

    def nettoyer(self):
        """Efface les fichiers temporaires vieux d'une semaine. Ceux qui servent encore sont refuses par Windows et restent."""
        if self.demo:
            self.place = None
            return 3.4e9
        d, libere = dossier_temp(), 0
        if not d:
            return None
        for chemin, s in list(vieux_fichiers(d)):
            try:
                os.unlink(chemin)
                libere += s
            except OSError:
                continue
        self.place = sum(s for _, s in vieux_fichiers(d))
        with self.verrou:
            self.faits = dict(self.faits, espaces=espaces())
        log.info("sante : %d Mo de fichiers temporaires effaces", libere // Mo)
        return libere
