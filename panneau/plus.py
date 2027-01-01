"""plus.py - mise a jour en un clic, envois du telephone vers le PC, resume des parties, souris et clavier a distance.
Chaque classe refuse d'elle-meme ce qui sort de son role : le telephone choisit parmi des actions connues, jamais une commande libre."""
import ctypes
import datetime
import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser

import psutil

import jeux

WINDOWS = os.name == "nt"
SANS_FENETRE = 0x08000000 if WINDOWS else 0
Mo, Go = 1 << 20, 1 << 30
log = logging.getLogger("panneau")


# ------------------------------------------------------------------ mise a jour
class Maj:
    """Telecharge l'installateur publie sur la page GitHub du projet, verifie son empreinte, puis l'installe sans question. Les reglages sont gardes."""
    MAX = 80 * Mo

    def __init__(self, app, version, depot, dossier, auto, demo=False):
        self.app, self.version, self.depot, self.dossier, self.auto, self.demo = app, version, depot, os.path.join(dossier, "maj"), auto or demo, demo
        self.verrou, self.cours, self.fait, self.message = threading.Lock(), "", 0, ""
        shutil.rmtree(self.dossier, ignore_errors=True)                     # reste de la mise a jour precedente

    def etat(self):
        return {"version": self.version, "nouvelle": "9.9.9" if self.demo else self.app.annonces.version, "auto": bool(self.auto), "cours": self.cours, "fait": self.fait, "message": self.message,
                "page": "https://github.com/%s/releases/latest" % self.depot}

    def chercher(self):
        try:
            if not self.demo:
                self.app.annonces.lire()
            self.message = "" if self.etat()["nouvelle"] else "Tu as déjà la dernière version."
        except Exception as e:
            log.info("recherche de mise a jour : %s", e)
            self.message = "GitHub ne répond pas. Vérifie ta connexion à Internet."
        return self.etat()

    def lancer(self, fenetre=False):
        with self.verrou:
            v = self.etat()["nouvelle"]
            if self.cours or not self.auto or not v:
                return False
            self.cours, self.fait, self.message = "telecharge", 0, ""
        threading.Thread(target=self._fil, args=(v, fenetre), daemon=True).start()
        return True

    def _ouvrir(self, url):
        return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "PanneauPC/" + self.version}), timeout=20)

    def _telecharger(self, v):
        base, nom = "https://github.com/%s/releases/download/v%s/" % (self.depot, v), "PanneauPC-Installation.exe"
        with self._ouvrir(base + "empreintes.txt") as f:
            m = re.search(r"^([0-9a-f]{64})\s+\*?%s\s*$" % re.escape(nom), f.read(10000).decode("ascii", "replace"), re.M)
        if not m:
            raise ValueError("empreinte absente")
        os.makedirs(self.dossier, exist_ok=True)
        chemin, h, lu = os.path.join(self.dossier, nom), hashlib.sha256(), 0
        with self._ouvrir(base + nom) as f, open(chemin, "wb") as s:
            total = int(f.headers.get("Content-Length") or 0)
            if total > self.MAX:
                raise ValueError("fichier trop gros")
            while True:
                b = f.read(1 << 16)
                if not b:
                    break
                lu += len(b)
                if lu > self.MAX:
                    raise ValueError("fichier trop gros")
                h.update(b)
                s.write(b)
                self.fait = round(lu / total * 100) if total else 0
        if h.hexdigest() != m[1]:
            os.unlink(chemin)
            raise ValueError("empreinte differente")
        return chemin

    def _fil(self, v, fenetre):
        try:
            if self.demo:
                for self.fait in range(0, 101, 20):
                    time.sleep(0.3)
                self.cours = "installe"
                time.sleep(1.5)
                self.cours, self.message = "", "Mise à jour d'essai terminée."
                return
            chemin = self._telecharger(v)
            self.cours = "installe"
            log.info("mise a jour %s verifiee, installation", v)
            subprocess.Popen([chemin, "/S", "/FENETRE" if fenetre else "/RELANCER"], close_fds=True)      # l'installateur ferme ce programme, puis le rouvre
            time.sleep(90)
            self.cours, self.message = "", "L'installation n'a pas abouti. Télécharge la nouvelle version depuis GitHub."
        except Exception as e:
            log.warning("mise a jour : %r", e)
            self.cours, self.message = "", "La mise à jour n'a pas marché. Réessaie, ou télécharge-la depuis GitHub."


# ------------------------------------------------------------------ envois
# un fichier qui s'executerait d'un double-clic n'a pas a venir d'un telephone
EXECUTABLES = set("exe msi msix msixbundle appx appxbundle appinstaller bat cmd com scr pif ps1 psm1 psd1 vbs vbe js jse wsf wsh wsc hta cpl jar reg lnk url inf msc msp mst dll sys gadget application chm hlp scf "
                  "settingcontent-ms library-ms search-ms xll iso img vhd vhdx sh command desktop app dmg pkg deb rpm appimage run".split())
RESERVES = re.compile(r"^(con|prn|aux|nul|com\d|lpt\d)$", re.I)


def nom_propre(nom):
    n = re.sub(r'[\x00-\x1f\\/:*?"<>|\u202a-\u202e\u2066-\u2069\u200b-\u200f]', "_", str(nom or "")).strip(" .")[-120:].strip(" .")
    base, ext = os.path.splitext(n)
    return ("_" + n if RESERVES.match(base.split(".")[0]) else n) or "fichier"


def telechargements():
    if WINDOWS:
        from ctypes import wintypes as w

        class GUID(ctypes.Structure):
            _fields_ = [("a", w.DWORD), ("b", w.WORD), ("c", w.WORD), ("d", ctypes.c_ubyte * 8)]
        s, o = ctypes.WinDLL("shell32"), ctypes.WinDLL("ole32")
        s.SHGetKnownFolderPath.argtypes, o.CoTaskMemFree.argtypes = [ctypes.c_void_p, w.DWORD, w.HANDLE, ctypes.POINTER(ctypes.c_void_p)], [ctypes.c_void_p]
        g, p = GUID(0x374DE290, 0x123F, 0x4565, (ctypes.c_ubyte * 8)(0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B)), ctypes.c_void_p()
        try:
            if s.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(p)) == 0:
                return ctypes.wstring_at(p.value)
        finally:
            o.CoTaskMemFree(p)
    return os.path.join(os.path.expanduser("~"), "Downloads")


def presse_papiers(texte):
    if not WINDOWS:
        for c in (["pbcopy"], ["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-bi"]):
            if shutil.which(c[0]):
                return subprocess.run(c, input=texte.encode(), timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
        return False
    from ctypes import wintypes as w
    u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
    k.GlobalAlloc.restype, k.GlobalLock.restype = w.HGLOBAL, ctypes.c_void_p
    k.GlobalAlloc.argtypes, k.GlobalLock.argtypes, k.GlobalUnlock.argtypes, k.GlobalFree.argtypes = [w.UINT, ctypes.c_size_t], [w.HGLOBAL], [w.HGLOBAL], [w.HGLOBAL]
    u.SetClipboardData.argtypes, u.SetClipboardData.restype, u.OpenClipboard.argtypes = [w.UINT, w.HANDLE], w.HANDLE, [w.HWND]
    b = (texte.replace("\r\n", "\n").replace("\n", "\r\n") + "\0").encode("utf-16-le")
    for _ in range(10):                                                    # une autre appli peut le tenir un instant
        if u.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return False
    try:
        u.EmptyClipboard()
        h = k.GlobalAlloc(2, len(b))
        ctypes.memmove(k.GlobalLock(h), b, len(b))
        k.GlobalUnlock(h)
        if not u.SetClipboardData(13, h):
            k.GlobalFree(h)
            return False
        return True
    finally:
        u.CloseClipboard()


class Envois:
    MAX = 2 * Go

    def __init__(self, dossier=None, demo=False):
        self.demo, self.recus, self.verrou = demo, [], threading.Lock()
        self.dossier = dossier or os.path.join(telechargements(), "Panneau PC")

    def etat(self):
        return {"recus": self.recus[:5], "dossier": "Téléchargements, dossier Panneau PC"}

    def recevoir(self, nom, longueur, flux):
        """Rend (code, reponse). Le fichier est d'abord ecrit sous un nom provisoire, et n'ecrase jamais rien."""
        nom = nom_propre(nom)
        ext = nom.rsplit(".", 1)[-1].lower() if "." in nom else ""
        if ext in EXECUTABLES:
            return 400, {"erreur": "Pour ta sécurité, un programme ne peut pas être envoyé depuis le téléphone."}
        if not 0 < longueur <= self.MAX:
            return 413, {"erreur": "Ce fichier est trop gros : 2 Go au maximum." if longueur else "Ce fichier est vide."}
        os.makedirs(self.dossier, exist_ok=True)
        if shutil.disk_usage(self.dossier).free < longueur + Go:
            return 507, {"erreur": "Il n'y a plus assez de place sur le PC."}
        prov, reste = os.path.join(self.dossier, "." + hashlib.sha256(os.urandom(16)).hexdigest()[:12] + ".part"), longueur
        try:
            with open(prov, "xb") as f:
                while reste:
                    b = flux.read(min(1 << 18, reste))
                    if not b:
                        raise ConnectionError("envoi interrompu")
                    f.write(b)
                    reste -= len(b)
            base, point = os.path.splitext(nom)
            with self.verrou:
                final = nom
                for i in range(2, 10000):
                    if not os.path.exists(os.path.join(self.dossier, final)):
                        break
                    final = "%s (%d)%s" % (base, i, point)
                os.rename(prov, os.path.join(self.dossier, final))
            if WINDOWS:                                                    # Windows le traite comme un fichier venu d'ailleurs
                try:
                    with open(os.path.join(self.dossier, final) + ":Zone.Identifier", "w") as f:
                        f.write("[ZoneTransfer]\r\nZoneId=3\r\n")
                except OSError:
                    pass
        finally:
            if os.path.exists(prov):
                os.unlink(prov)
        self.recus.insert(0, final)
        del self.recus[20:]
        log.info("fichier recu : %d Ko", longueur // 1024)
        return 200, dict(self.etat(), ok=True, nom=final)

    def texte(self, t, ouvrir):
        t = t.strip() if isinstance(t, str) else ""
        if not t or len(t) > 10000:
            return 400, {"erreur": "Écris ou colle d'abord un lien ou un texte."}
        if ouvrir:
            u = t if "://" in t else "https://" + t
            if not re.fullmatch(r"https?://[^\s\"<>\\^`{|}\x00-\x1f]+\.[^\s\"<>\\^`{|}\x00-\x1f]+", u, re.I) or len(u) > 2000:
                return 400, {"erreur": "Ce n'est pas un lien. Utilise plutôt Copier sur le PC."}
            if not self.demo:
                os.startfile(u) if WINDOWS else webbrowser.open(u)
            log.info("lien ouvert depuis le telephone")
            return 200, {"ok": True}
        if not self.demo and not presse_papiers(t):
            return 500, {"erreur": "Le PC n'a pas pu copier ce texte. Réessaie."}
        return 200, {"ok": True}

    def montrer(self):
        os.makedirs(self.dossier, exist_ok=True)
        if not self.demo:
            if WINDOWS:
                os.startfile(self.dossier)
            else:
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", self.dossier])
        return 200, {"ok": True}


# ------------------------------------------------------------------ parties
DOSSIERS_JEUX = re.compile(r"[\\/](steamapps[\\/]common|epic games|riot games|xboxgames|gog galaxy[\\/]games|gog games|ubisoft game launcher[\\/]games|ea games|origin games|battle\.net games|rockstar games|"
                           r"roblox[\\/]versions|heroic|minecraft launcher|\.minecraft|curseforge[\\/]minecraft|modrinthapp|overwatch|call of duty|diablo [iv]+|world of warcraft|hearthstone)[\\/]", re.I)
PAS_UN_JEU = re.compile(r"^(steam|steamwebhelper|steamservice|gameoverlayui|epicgameslauncher|epicwebhelper|riotclient.*|leagueclient.*|galaxyclient.*|upc|uplay.*|ubisoftconnect|eadesktop|ealauncher|origin|battle\.net|"
                        r"launcher|start_protected_game|easy.?anti.?cheat.*|eac.?bootstrap.*|.*launcher|.*crash.*|unins.*|setup|wallpaper(32|64)|.*wallpaper.*|soundpad|obs(64|32)?|blender|fpsvr|vrserver|vrmonitor|easyanticheat.*|beservice.*|unitycrashhandler.*|explorer)$", re.I)


class Parties:
    """Pendant qu'un jeu tourne, note toutes les 10 secondes les temperatures et l'utilisation. Rien ne sort du PC, et rien n'est lu dans le jeu."""
    PAS, MIN = 10, 180

    def __init__(self, app, chemin, ecrire, demo=False):
        self.app, self.chemin, self.ecrire, self.demo, self.verrou = app, chemin, ecrire, demo, threading.Lock()
        self.actif, self.parties, self.cours, self.histoire = True, [], None, []
        try:
            with open(chemin, encoding="utf-8") as f:
                d = json.load(f)
            self.actif, self.parties = d.get("actif") is not False, [p for p in d["parties"] if isinstance(p, dict)][:20]
            h = d.get("histoire") if isinstance(d.get("histoire"), list) else [self._ligne(p) for p in self.parties]      # avant la 1.8.0, seules les parties detaillees existaient
            self.histoire = [x for x in h if isinstance(x, list) and len(x) == 5 and isinstance(x[0], str) and isinstance(x[1], str) and isinstance(x[2], int) and all(t is None or isinstance(t, (int, float)) for t in x[3:])]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        if demo:
            self.parties = [{"id": "a1", "jeu": "Turbo Rallye", "debut": "2026-12-28 15:10", "duree": 5400, "gpu_max": 71, "gpu_moy": 64, "charge": 92, "proc_max": 68, "proc_moy": 61, "cpu": 44, "ram": 71,
                             "courbe": [41, 52, 58, 61, 64, 65, 66, 68, 69, 71, 70, 69, 70, 68, 66, 67]},
                            {"id": "a2", "jeu": "Île perdue", "debut": "2026-12-27 21:02", "duree": 2520, "gpu_max": 85, "gpu_moy": 79, "charge": 99, "proc_max": 74, "proc_moy": 66, "cpu": 51, "ram": 78, "courbe": [44, 60, 70, 77, 80, 83, 85, 84]}]
            j = lambda n, h: (datetime.date.today() - datetime.timedelta(days=n)).isoformat() + " " + h  # noqa: E731
            self.histoire = [[j(0, "15:10"), "Turbo Rallye", 5400, 71, 68], [j(1, "21:02"), "Île perdue", 2520, 85, 74], [j(3, "20:10"), "Turbo Rallye", 7800, 72, 69], [j(4, "18:00"), "Turbo Rallye", 3000, 70, 66],
                             [j(6, "21:30"), "Château de sable", 4100, 64, 61], [j(8, "20:00"), "Turbo Rallye", 9000, 71, 67], [j(10, "20:00"), "Île perdue", 5000, 83, 72]]
        if WINDOWS and not demo:
            threading.Thread(target=self._fil, daemon=True).start()

    @staticmethod
    def _ligne(p):
        return [p.get("debut"), p.get("jeu"), p.get("duree"), p.get("gpu_max"), p.get("proc_max")]

    def _garder(self):
        limite = (datetime.date.today() - datetime.timedelta(days=60)).isoformat()
        self.histoire = [h for h in self.histoire if h[0][:10] >= limite][:1000]
        self.ecrire(self.chemin, {"actif": self.actif, "parties": self.parties, "histoire": self.histoire})

    def etat(self):
        c = self.cours
        return {"actif": self.actif, "possible": WINDOWS or self.demo, "cours": c and {"jeu": c["jeu"], "duree": round(time.time() - c["t0"])}, "parties": self.parties, "bilan": jeux.bilan(self.histoire)}

    def regler(self, actif=None, effacer=False):
        with self.verrou:
            if actif is not None:
                self.actif = actif
                if not actif:
                    self.cours = None
            if effacer:
                self.parties, self.histoire = [], []
            if not self.demo:
                self._garder()
        return self.etat()

    # ---- reperer un jeu
    @staticmethod
    def connus_de_windows():
        """Jeux deja reconnus par la barre de jeu de Windows."""
        import winreg
        out = set()
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore\Children") as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    try:
                        with winreg.OpenKey(k, winreg.EnumKey(k, i)) as e:
                            out.add(os.path.normcase(winreg.QueryValueEx(e, "MatchedExeFullPath")[0]))
                    except OSError:
                        continue
        except OSError:
            pass
        return out

    @staticmethod
    def est_un_jeu(exe, connus=()):
        from commun import description, nom_navigateur
        n = re.sub(r"\.exe$", "", re.split(r"[\\/]", exe)[-1], flags=re.I)
        if PAS_UN_JEU.match(n) or nom_navigateur(n + ".exe"):
            return False
        if not (DOSSIERS_JEUX.search(exe) or os.path.normcase(exe) in connus and not re.search(r"[\\/]windows[\\/]", exe, re.I)):
            return False
        return not (WINDOWS and re.search(r"anti.?cheat|bootstrapper|crash report", description(exe) or "", re.I))      # l'ecran anti-triche porte souvent le nom du jeu

    def _devant(self):
        from ctypes import wintypes as w
        u, pid = ctypes.WinDLL("user32"), w.DWORD()
        u.GetForegroundWindow.restype = w.HWND
        u.GetWindowThreadProcessId(w.HWND(u.GetForegroundWindow()), ctypes.byref(pid))
        try:
            p = psutil.Process(pid.value)
            return p if pid.value and self.est_un_jeu(p.exe(), self.connus_de_windows()) else None
        except (psutil.Error, OSError):
            return None

    def _fil(self):
        dernier = time.time()
        while True:
            time.sleep(self.PAS)
            try:
                saut = time.time() - dernier > 90                          # le PC dormait
                dernier = time.time()
                if not self.actif:
                    continue
                c = self.cours
                if c and (saut or not c["p"].is_running()):
                    self._finir(c)
                    c = None
                if not c:
                    p = self._devant()
                    if p:
                        c = self.cours = {"p": p, "jeu": self.app.mesures._nom(p.name(), p.pid)[:40], "t0": time.time(), "fin": time.time(), "m": []}
                        psutil.cpu_percent(None)
                        log.info("partie : %s", c["jeu"])
                if c:
                    self.noter(c)
            except Exception as e:
                log.warning("suivi des parties : %r", e)

    def noter(self, c):
        g = self.app.mesures.gpu() or {}
        q = next((x["temp"] for x in self.app.capteurs.lire() or [] if x["nom"] == "Processeur"), None)
        c["m"].append((g.get("temp"), g.get("charge"), q, round(psutil.cpu_percent(None)), round(psutil.virtual_memory().percent)))
        c["fin"] = time.time()

    def _finir(self, c):
        self.cours = None
        r = resumer(c)
        if r["duree"] >= self.MIN and c["m"]:
            with self.verrou:
                if self.actif:
                    self.parties = [r] + self.parties[:19]
                    self.histoire = [self._ligne(r)] + self.histoire
                    self._garder()
        log.info("fin de partie : %s, %d s", c["jeu"], r["duree"])


def resumer(c):
    def col(i):
        return [x[i] for x in c["m"] if x[i] is not None]

    def moy(l):
        return round(sum(l) / len(l)) if l else None
    t, ch, q, cpu, ram = (col(i) for i in range(5))
    src = t or q
    n = min(60, len(src))
    return {"id": hashlib.sha256(repr(c["t0"]).encode()).hexdigest()[:8], "jeu": c["jeu"], "debut": time.strftime("%Y-%m-%d %H:%M", time.localtime(c["t0"])), "duree": round(c["fin"] - c["t0"]),
            "gpu_max": max(t, default=None), "gpu_moy": moy(t), "charge": moy(ch), "proc_max": max(q, default=None), "proc_moy": moy(q), "cpu": moy(cpu), "ram": max(ram, default=None),
            "courbe": [max(src[i * len(src) // n:(i + 1) * len(src) // n]) for i in range(n)]}


# ------------------------------------------------------------------ souris et clavier
class Pointeur:
    """Ferme tant que la personne ne l'a pas ouvert SUR LE PC : celui qui tient la souris et le clavier peut tout faire."""
    TOUCHES = ("entree", "echap", "tab", "retour", "suppr", "espace", "gauche", "droite", "haut", "bas", "debut", "fin", "pagehaut", "pagebas", "ctrl+c", "ctrl+v", "ctrl+x", "ctrl+z", "ctrl+a", "f11")
    SILENCE = 4                                                            # secondes sans nouvelles avant de relacher un clic tenu

    def __init__(self, r, garder, demo=False):
        self.r, self.garder, self.demo, self.verrou, self.journal, self.tenu = r, garder, demo, threading.Lock(), [], False
        self.vu, self.fixe = 0, 0

    @property
    def ouvert(self):
        return self.r.get("pointeur") is True and (WINDOWS or self.demo)

    def etat(self):
        return {"possible": WINDOWS or self.demo, "ouvert": self.ouvert}

    def regler(self, oui):
        self.r["pointeur"] = bool(oui)
        if not oui:
            self.relacher()
        self.garder()
        log.info("souris et clavier depuis le telephone : %s", "ouvert" if oui else "ferme")

    def relacher(self):
        """Le clic tenu ne doit jamais rester enfonce : sinon la vraie souris du PC semble bloquee."""
        with self.verrou:
            if self.tenu:
                self.tenu = False
                log.info("souris : clic relache, le telephone ne repond plus")
                self.journal.append({"c": "lacher"}) if self.demo else self._envoyer([(0, 0, 0, 0, 4)])

    def _veiller(self):
        while self.tenu:
            if time.monotonic() - self.vu > self.SILENCE:
                try:
                    return self.relacher()
                except OSError:
                    pass
            time.sleep(0.5)

    @staticmethod
    def _curseur():
        """(x, y, au bord de l'ecran ou de la zone permise)"""
        from ctypes import wintypes as w
        u, p, z = ctypes.WinDLL("user32"), w.POINT(), w.RECT()
        if not u.GetCursorPos(ctypes.byref(p)) or not u.GetClipCursor(ctypes.byref(z)):
            return None
        return p.x, p.y, p.x <= z.left or p.y <= z.top or p.x >= z.right - 1 or p.y >= z.bottom - 1

    def agir(self, d):
        """Une demande peut tout regrouper : deplacement, molette, clic, texte. Rend False si elle est mal formee."""
        def entier(k, m):
            v = d.get(k, 0)
            return max(-m, min(m, round(v))) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else 0
        x, y, mol, eff, t, k, clic = entier("dx", 3000), entier("dy", 3000), entier("molette", 2400), max(0, entier("effacer", 200)), d.get("texte", ""), d.get("touche"), d.get("clic")
        if not isinstance(t, str) or len(t) > 1000 or k is not None and k not in self.TOUCHES or clic not in (None, "gauche", "droit", "double", "tenir", "lacher"):
            return False
        t = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", t)
        with self.verrou:
            self.vu = time.monotonic()
            if clic in ("tenir", "lacher", "gauche", "double"):
                neuf, self.tenu = clic == "tenir" and not self.tenu, clic == "tenir"
                if neuf:
                    threading.Thread(target=self._veiller, daemon=True).start()
            if self.demo:
                self.journal.append({a: b for a, b in (("d", (x, y)), ("m", mol), ("e", eff), ("t", t), ("k", k), ("c", clic)) if b and b != (0, 0)})
                return True
            e = []
            if x or y:
                e.append((0, x, y, 0, 0x1))
            if mol:
                e.append((0, 0, 0, mol & 0xFFFFFFFF, 0x800))
            for f in {"gauche": (2, 4), "droit": (8, 16), "double": (2, 4, 2, 4), "tenir": (2,), "lacher": (4,)}.get(clic, ()):
                e.append((0, 0, 0, 0, f))
            for _ in range(eff):
                e += [(1, 8, 0, 0), (1, 8, 0, 2)]
            for c in t:
                if c == "\n":
                    e += [(1, 13, 0, 0), (1, 13, 0, 2)]
                    continue
                b = c.encode("utf-16-le")
                for i in range(0, len(b), 2):
                    u = b[i] | b[i + 1] << 8
                    e += [(1, 0, u, 4), (1, 0, u, 6)]
            avant = self._curseur() if abs(x) + abs(y) > 4 else None
            if e:
                self._envoyer(e)
            if avant:
                self.fixe = self.fixe + 1 if self._curseur() == avant and not avant[2] else 0
                if self.fixe == 8:
                    log.info("souris : le curseur ne bouge pas, une fenetre le bloque")
            if k:
                import widgets
                mods, touche = widgets.lire_touche(k)
                widgets.taper(mods, touche)
        return True

    @property
    def bloque(self):
        return self.fixe >= 8

    @staticmethod
    def _envoyer(l):
        from ctypes import wintypes as w

        class Souris(ctypes.Structure):
            _fields_ = [("dx", w.LONG), ("dy", w.LONG), ("data", w.DWORD), ("flags", w.DWORD), ("temps", w.DWORD), ("extra", ctypes.c_size_t)]

        class Clavier(ctypes.Structure):
            _fields_ = [("vk", w.WORD), ("scan", w.WORD), ("flags", w.DWORD), ("temps", w.DWORD), ("extra", ctypes.c_size_t)]

        class Union(ctypes.Union):
            _fields_ = [("s", Souris), ("k", Clavier)]

        class Entree(ctypes.Structure):
            _fields_ = [("type", w.DWORD), ("u", Union)]
        t = (Entree * len(l))()
        for x, v in zip(t, l):
            x.type = v[0]
            if v[0]:
                x.u.k = Clavier(v[1], v[2], v[3], 0, 0)
            else:
                x.u.s = Souris(v[1], v[2], v[3], v[4], 0, 0)
        u = ctypes.WinDLL("user32", use_last_error=True)
        if u.SendInput(len(l), t, ctypes.sizeof(Entree)) != len(l):
            raise OSError("Windows a refusé la commande.")
