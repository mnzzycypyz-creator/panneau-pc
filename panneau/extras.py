"""extras.py - connexion (box et Internet), minuteurs, jeux offerts, luminosite des ecrans.
Rien ne part vers Internet tant que le widget concerne n'est pas affiche sur un telephone."""
import collections
import ctypes
import datetime
import json
import logging
import os
import re
import secrets
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from urllib.parse import urlsplit

WINDOWS = os.name == "nt"
SANS_FENETRE = 0x08000000 if WINDOWS else 0
log = logging.getLogger("panneau")


# ------------------------------------------------------------------ connexion
def adresse_box():
    """Adresse de la box : la route que prend le PC pour aller sur Internet. None si elle est inconnue."""
    try:
        if WINDOWS:
            ligne = (ctypes.c_uint32 * 14)()                               # MIB_IPFORWARDROW : le 4e nombre est la prochaine etape
            dest = struct.unpack("<I", socket.inet_aton(Connexion.CIBLE))[0]
            if ctypes.WinDLL("iphlpapi").GetBestRoute(dest, 0, ctypes.byref(ligne)):
                return None
            ip = socket.inet_ntoa(struct.pack("<I", ligne[3]))
        elif sys.platform == "darwin":
            ip = re.search(r"gateway: (\S+)", subprocess.run(["route", "-n", "get", "default"], capture_output=True, text=True, timeout=5).stdout)[1]
            socket.inet_aton(ip)
        else:
            with open("/proc/net/route") as f:
                ip = next(socket.inet_ntoa(struct.pack("<I", int(c[2], 16))) for c in (l.split() for l in f) if c[1] == "00000000")
        return None if ip == "0.0.0.0" else ip
    except (OSError, TypeError, ValueError, StopIteration, subprocess.SubprocessError):
        return None


def ping(ip, attente=900):
    """Duree d'un aller-retour en millisecondes, ou None sans reponse."""
    if WINDOWS:
        from ctypes import wintypes as w
        d = ctypes.WinDLL("iphlpapi")
        d.IcmpCreateFile.restype = w.HANDLE
        d.IcmpCloseHandle.argtypes = [w.HANDLE]
        d.IcmpSendEcho.argtypes = [w.HANDLE, w.DWORD, ctypes.c_void_p, w.WORD, ctypes.c_void_p, ctypes.c_void_p, w.DWORD, w.DWORD]
        h = d.IcmpCreateFile()
        if h in (None, w.HANDLE(-1).value):
            return None
        try:
            rep = ctypes.create_string_buffer(256)
            n = d.IcmpSendEcho(h, struct.unpack("<I", socket.inet_aton(ip))[0], b"panneau", 7, None, rep, 256, attente)
            _, etat, ms = struct.unpack_from("<III", rep.raw)
            return ms if n and etat == 0 else None
        finally:
            d.IcmpCloseHandle(h)
    try:
        r = subprocess.run(["ping", "-n", "-c", "1", "-W", "1" if sys.platform != "darwin" else "900", ip], capture_output=True, text=True, timeout=3).stdout
        m = re.search(r"(?:time|temps)[=<]([\d.]+)", r)
        return round(float(m[1])) if m else None
    except (OSError, subprocess.SubprocessError):
        return None


def toquer(ip, attente=900):
    """Meme mesure en ouvrant une connexion vide : certains reseaux et VPN bloquent le ping alors qu'Internet marche."""
    t = time.perf_counter()
    try:
        socket.create_connection((ip, 443), attente / 1000).close()
        return round((time.perf_counter() - t) * 1000)
    except OSError:
        return None


def resume(l):
    """(mediane, variation, pertes en %, nombre de pertes) des dernieres mesures."""
    bons = sorted(x for x in l if x is not None)
    if not l:
        return None
    perdus = len(l) - len(bons)
    if not bons:
        return {"ms": None, "varie": None, "pertes": 100, "perdus": perdus}
    suite = [x for x in l if x is not None]
    ecarts = [abs(a - b) for a, b in zip(suite, suite[1:])]
    return {"ms": bons[len(bons) // 2], "varie": round(sum(ecarts) / len(ecarts)) if ecarts else 0, "pertes": round(100 * perdus / len(l)), "perdus": perdus}


def juger(box, net, box_connue=True):
    """D'ou vient le probleme ? `box` et `net` sont des resumes. Une seule reponse perdue ne prouve rien."""
    if not net or net["perdus"] + (net["ms"] is not None) < 2 and net["ms"] is None:
        return "mesure"
    if net["ms"] is None:
        return "coupe" if not box_connue or not box or box["ms"] is not None else "reseau"
    # beaucoup de box ne repondent pas aux tests : sans aucune reponse d'elle, on ne l'accuse pas
    if box and box["ms"] is not None and (box["perdus"] >= 2 and box["pertes"] >= 5 or box["ms"] > 25 or box["varie"] > 20):
        return "maison"
    if net["perdus"] >= 2 and net["pertes"] >= 3:
        return "pertes"
    if net["ms"] > 80:
        return "lent"
    if net["varie"] > 20:
        return "instable"
    return "bon"


class Connexion:
    """Une mesure par seconde vers la box et vers Internet, seulement pendant qu'un telephone regarde."""
    CIBLE, GARDE, FENETRE = "1.1.1.1", 60, 30

    def __init__(self, demo=False, ping=ping, box=adresse_box, toquer=toquer):
        self.toquer, self.muet = toquer, False
        self.demo, self.ping, self.trouver, self.verrou = demo, ping, box, threading.Lock()
        self.net, self.maison, self.box, self.vu, self.tourne = collections.deque(maxlen=self.GARDE), collections.deque(maxlen=self.GARDE), None, 0, False

    def etat(self):
        if self.demo:
            net = [18, 17, 19, 18, 22, 18, 17, 18, 41, 18, 19, 17, 18, 18, 20, 18, 17, 19, 18, 18, 17, 25, 18, 18, 19, 18, 17, 18, 18, 18]
            box = [1] * 30
            return {"net": resume(net), "box": resume(box), "suite": net, "verdict": juger(resume(box), resume(net))}
        with self.verrou:
            vieux, self.vu = time.monotonic() - self.vu > 10, time.monotonic()
            if not self.tourne:
                if vieux:
                    self.net.clear()
                    self.maison.clear()
                self.tourne = True
                threading.Thread(target=self._fil, daemon=True).start()
            net, box = list(self.net), list(self.maison)
        a, b = resume(net[-self.FENETRE:]), resume(box[-self.FENETRE:])
        return {"net": a, "box": b if b and b["ms"] is not None else None, "suite": net, "verdict": juger(b, a, bool(self.box))}

    def _fil(self):
        self.box = self.trouver()
        tour, self.muet = 0, False
        while True:
            t, res = time.monotonic(), {}

            def mesurer(quoi, ip):
                res[quoi] = (self.toquer if quoi == "net" and self.muet else self.ping)(ip)
            fils = [threading.Thread(target=mesurer, args=x, daemon=True) for x in [("net", self.CIBLE)] + ([("box", self.box)] if self.box else [])]
            for f in fils:
                f.start()
            for f in fils:
                f.join(4)
            if not self.muet and res.get("net") is None and not any(x is not None for x in self.net):
                res["net"] = self.toquer(self.CIBLE)                       # aucun ping n'est jamais revenu : on essaie l'autre facon, et on la garde si elle marche
                self.muet = res["net"] is not None
            with self.verrou:
                self.net.append(res.get("net"))
                if self.box:
                    self.maison.append(res.get("box"))
                if time.monotonic() - self.vu > 10:
                    self.tourne = False
                    return
            tour += 1
            if tour % 30 == 0:                                             # passage du Wi-Fi au cable, partage du telephone...
                n = self.trouver()
                if n != self.box:
                    with self.verrou:
                        self.box = n
                        self.maison.clear()
            time.sleep(max(0.05, 1 - (time.monotonic() - t)))


# ------------------------------------------------------------------ minuteurs
def sonner():
    """Le PC sonne aussi : avec un casque, on n'entend pas le telephone."""
    try:
        if WINDOWS:
            import winsound
            for _ in range(3):
                winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS)
                time.sleep(0.25)
        elif sys.platform == "darwin":
            subprocess.run(["afplay", "/System/Library/Sounds/Glass.aiff"], timeout=10)
        else:
            subprocess.run(["paplay", "/usr/share/sounds/freedesktop/stereo/complete.oga"], capture_output=True, timeout=10)
    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
        log.info("minuteur : pas de son (%r)", e)


class Minuteurs:
    MAX, DUREE_MAX, OUBLI = 5, 24 * 3600, 600

    def __init__(self, demo=False, sonner=sonner, horloge=time.monotonic):
        self.demo, self.sonner, self.horloge, self.verrou, self.l = demo, sonner, horloge, threading.Lock(), []

    def etat(self):
        with self.verrou:
            t = self.horloge()
            self.l = [m for m in self.l if t - m["fin"] < self.OUBLI]
            return [{"id": m["id"], "nom": m["nom"], "duree": m["duree"], "reste": max(0, round(m["fin"] - t, 1)), "sonne": t >= m["fin"]} for m in sorted(self.l, key=lambda m: m["fin"])]

    def ajouter(self, nom, secondes):
        """None si tout va bien, sinon la raison."""
        if isinstance(secondes, bool) or not isinstance(secondes, (int, float)) or not 5 <= secondes <= self.DUREE_MAX:
            return "Un minuteur dure entre 5 secondes et 24 heures."
        nom = re.sub(r"[\x00-\x1f]", "", nom).strip()[:40] if isinstance(nom, str) else ""
        with self.verrou:
            t = self.horloge()
            self.l = [m for m in self.l if t < m["fin"]]
            if len(self.l) >= self.MAX:
                return "%d minuteurs au maximum. Supprime-en un d'abord." % self.MAX
            m = {"id": secrets.token_hex(4), "nom": nom, "duree": round(secondes), "fin": t + secondes, "stop": threading.Event()}
            self.l.append(m)
        threading.Thread(target=self._attendre, args=(m,), daemon=True).start()

    def retirer(self, id_):
        with self.verrou:
            for m in self.l:
                if m["id"] == id_:
                    m["stop"].set()
            self.l = [m for m in self.l if m["id"] != id_]

    def _attendre(self, m):
        while True:
            r = m["fin"] - self.horloge()
            if r <= 0:
                break
            if m["stop"].wait(min(r, 5)):
                return
        log.info("minuteur termine")
        if not self.demo:
            self.sonner()


# ------------------------------------------------------------------ jeux offerts
class JeuxOfferts:
    """Jeux complets offerts en ce moment, d'apres GamerPower.com (utilisation libre, avec un lien vers le site)."""
    URL, SITE = "https://www.gamerpower.com/api/giveaways?platform=pc&type=game", "https://www.gamerpower.com"
    BOUTIQUES = (("epic", "Epic Games"), ("steam", "Steam"), ("gog", "GOG"), ("ubisoft", "Ubisoft"), ("origin", "EA"), ("battle.net", "Battle.net"), ("itch", "itch.io"))
    GARDE, RETENTE = 3 * 3600, 600

    def __init__(self, demo=False):
        self.demo, self.verrou, self.l, self.prochain, self.cours, self.rate = demo, threading.Lock(), None, 0, False, False
        if demo:
            j = datetime.date.today() + datetime.timedelta(days=3)
            self.l = self.trier([{"id": 1, "title": "Rallye des Dunes (Epic Games) Giveaway", "worth": "$19.99", "platforms": "PC, Epic Games Store", "end_date": "%s 23:59:00" % j, "status": "Active", "type": "Game", "gamerpower_url": self.SITE + "/a"},
                                 {"id": 2, "title": "Petite Ferme (Steam) Giveaway", "worth": "$9.99", "platforms": "PC, Steam", "end_date": "N/A", "status": "Active", "type": "Game", "gamerpower_url": self.SITE + "/b"},
                                 {"id": 3, "title": "Tunnel 9 (itch.io) Giveaway", "worth": "N/A", "platforms": "PC, Itch.io, DRM-Free", "end_date": "N/A", "status": "Active", "type": "Game", "gamerpower_url": self.SITE + "/c"}])
            self.prochain = float("inf")

    @classmethod
    def trier(cls, d):
        out, auj = [], datetime.datetime.now()
        for x in d if isinstance(d, list) else []:
            if not isinstance(x, dict) or not isinstance(x.get("title"), str) or str(x.get("type") or "Game").lower() != "game" or str(x.get("status") or "Active").lower() != "active":
                continue
            u = urlsplit(str(x.get("gamerpower_url") or ""))
            if u.scheme != "https" or u.hostname not in ("www.gamerpower.com", "gamerpower.com") or u.username:
                continue
            fin = None
            try:
                fin = datetime.datetime.strptime(str(x.get("end_date")), "%Y-%m-%d %H:%M:%S")
                if fin < auj - datetime.timedelta(days=1):                 # l'heure du site n'est pas la notre : une journee de marge
                    continue
            except ValueError:
                pass
            pl = str(x.get("platforms") or "").lower()
            rang, boutique = next(((i, n) for i, (k, n) in enumerate(cls.BOUTIQUES) if k in pl), (len(cls.BOUTIQUES), "Autre boutique"))
            nom = re.sub(r"\s*\bGiveaway\s*$", "", re.sub(r"[\x00-\x1f]", "", x["title"]), flags=re.I)
            nom = re.sub(r"\s*\([^()]*\)\s*$", "", nom).strip()[:80]
            prix = re.fullmatch(r"\$(\d{1,4}(?:\.\d\d)?)", str(x.get("worth") or "").strip())
            if nom:
                out.append((rang, fin or datetime.datetime.max, {"id": str(x.get("id")), "nom": nom, "boutique": boutique, "prix": prix[1] if prix and float(prix[1]) else None,
                                                                  "fin": fin.strftime("%Y-%m-%d") if fin else None, "url": u.geturl()}))
        return [x[2] for x in sorted(out, key=lambda x: x[:2])][:12]

    def etat(self):
        with self.verrou:
            if not self.cours and time.monotonic() >= self.prochain:
                self.cours = True
                threading.Thread(target=self._lire, daemon=True).start()
            return {"jeux": self.l and [{k: v for k, v in j.items() if k != "url"} for j in self.l], "rate": self.rate and self.l is None}

    def _lire(self):
        l = None
        try:
            with urllib.request.urlopen(urllib.request.Request(self.URL, headers={"User-Agent": "PanneauPC", "Accept": "application/json"}), timeout=12) as f:
                l = [] if f.status == 201 else self.trier(json.loads(f.read(2000000).decode("utf-8")))
        except (OSError, ValueError) as e:
            log.info("jeux offerts : %r", e)
        with self.verrou:
            self.cours, self.rate, self.prochain = False, l is None, time.monotonic() + (self.RETENTE if l is None else self.GARDE)
            if l is not None:
                self.l = l

    def ouvrir(self, id_):
        """Le telephone n'envoie qu'un numero : l'adresse vient toujours de la liste du PC."""
        u = self.SITE if id_ == "site" else next((j["url"] for j in self.l or [] if j["id"] == id_), None)
        if u and not self.demo:
            os.startfile(u) if WINDOWS else webbrowser.open(u)
        return bool(u)


# ------------------------------------------------------------------ luminosite
class Luminosite:
    """Luminosite des ecrans branches au PC, par le cable video (norme DDC/CI). Windows seulement."""

    def __init__(self, demo=False):
        self.demo, self.verrou, self.fictif = demo, threading.Lock(), [70, 55]
        self.possible = WINDOWS or demo

    def etat(self):
        if not self.possible:
            return {"possible": False, "ecrans": []}
        with self.verrou:
            return {"possible": True, "ecrans": self._nommer([(x * 1920, not x, v) for x, v in enumerate(self.fictif)] if self.demo else self._parcourir())}

    @staticmethod
    def _nommer(l):
        """`l` : (position, principal, valeur ou None), dans l'ordre de Windows. Le numero sert ensuite a choisir l'ecran."""
        ordre = sorted(range(len(l)), key=lambda i: l[i][0])
        noms = {1: ["Écran"], 2: ["Écran de gauche", "Écran de droite"]}.get(len(l)) or ["Écran %d" % (i + 1) for i in range(len(l))]
        return [{"id": i, "nom": noms[r], "principal": bool(l[i][1]) and len(l) > 1, "v": l[i][2]} for r, i in enumerate(ordre)]

    def regler(self, id_, v):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 100 or id_ is not None and (isinstance(id_, bool) or not isinstance(id_, int)):
            return False
        if not self.possible:
            return False
        with self.verrou:
            if self.demo:
                if id_ is not None and not 0 <= id_ < len(self.fictif):
                    return False
                self.fictif = [round(v) if id_ in (None, i) else x for i, x in enumerate(self.fictif)]
                return True
            return any(x[3] for x in self._parcourir(id_, round(v), True))

    def _parcourir(self, id_=None, v=None, poser=False):
        from ctypes import wintypes as w

        class Physique(ctypes.Structure):
            _fields_ = [("h", w.HANDLE), ("nom", w.WCHAR * 128)]

        class Infos(ctypes.Structure):
            _fields_ = [("taille", w.DWORD), ("zone", w.RECT), ("travail", w.RECT), ("options", w.DWORD)]
        u, d, ecrans, out = ctypes.WinDLL("user32"), ctypes.WinDLL("dxva2"), [], []
        P = ctypes.POINTER(w.DWORD)
        d.GetNumberOfPhysicalMonitorsFromHMONITOR.argtypes = [w.HMONITOR, P]
        d.GetPhysicalMonitorsFromHMONITOR.argtypes = [w.HMONITOR, w.DWORD, ctypes.POINTER(Physique)]
        d.GetMonitorBrightness.argtypes = [w.HANDLE, P, P, P]
        d.SetMonitorBrightness.argtypes = [w.HANDLE, w.DWORD]
        d.DestroyPhysicalMonitors.argtypes = [w.DWORD, ctypes.POINTER(Physique)]
        u.GetMonitorInfoW.argtypes = [w.HMONITOR, ctypes.POINTER(Infos)]
        proc = ctypes.WINFUNCTYPE(w.BOOL, w.HMONITOR, w.HDC, ctypes.POINTER(w.RECT), w.LPARAM)

        @proc
        def voir(h, *_):
            ecrans.append(h)
            return True
        u.EnumDisplayMonitors.argtypes = [w.HDC, ctypes.POINTER(w.RECT), proc, w.LPARAM]
        u.EnumDisplayMonitors(None, None, voir, 0)
        for h in ecrans:
            i, n = Infos(taille=ctypes.sizeof(Infos)), w.DWORD()
            u.GetMonitorInfoW(h, ctypes.byref(i))
            if not d.GetNumberOfPhysicalMonitorsFromHMONITOR(h, ctypes.byref(n)) or not n.value:
                continue
            l = (Physique * n.value)()
            if not d.GetPhysicalMonitorsFromHMONITOR(h, n, l):
                continue
            try:
                for p in l:
                    a, b, c, lu, fait = w.DWORD(), w.DWORD(), w.DWORD(), None, False
                    if not poser or id_ in (None, len(out)):
                        for _ in range(3):                                 # un ecran occupe ne repond pas toujours du premier coup
                            if d.GetMonitorBrightness(p.h, ctypes.byref(a), ctypes.byref(b), ctypes.byref(c)) and b.value > a.value:
                                lu = round(100 * (c.value - a.value) / (b.value - a.value))
                                break
                            time.sleep(0.05)
                        if poser and lu is not None:
                            fait = bool(d.SetMonitorBrightness(p.h, a.value + round(v * (b.value - a.value) / 100)))
                    out.append((i.zone.left, bool(i.options & 1), lu, fait))
            finally:
                d.DestroyPhysicalMonitors(n, l)
        return out if poser else [x[:3] for x in out]
