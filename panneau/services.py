"""services.py - du PC vers le telephone, arret du PC, commandes vocales, bibliotheque de widgets, appli au premier plan."""
import ctypes
import hashlib
import json
import logging
import mimetypes
import os
import secrets
import struct
import subprocess
import sys
import threading
import time
import urllib.request
import zlib

import psutil

import plus

WINDOWS = os.name == "nt"
SANS_FENETRE = 0x08000000 if WINDOWS else 0
log = logging.getLogger("panneau")


# ------------------------------------------------------------------ appli au premier plan
def programmes_ouverts():
    """Noms des programmes qui tournent, en minuscules. Une seule photo de Windows, bien plus rapide que d'interroger chaque programme."""
    if not WINDOWS:
        return set()
    from ctypes import wintypes as w

    class P(ctypes.Structure):
        _fields_ = [("taille", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD), ("tas", ctypes.c_size_t), ("module", w.DWORD), ("fils", w.DWORD), ("parent", w.DWORD), ("priorite", w.LONG), ("options", w.DWORD), ("nom", w.WCHAR * 260)]
    k, p, out = ctypes.WinDLL("kernel32"), P(), set()
    k.CreateToolhelp32Snapshot.restype = w.HANDLE
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [w.HANDLE, ctypes.POINTER(P)]
    k.CloseHandle.argtypes = [w.HANDLE]
    h = k.CreateToolhelp32Snapshot(2, 0)
    if h in (None, w.HANDLE(-1).value):
        return out
    try:
        p.taille = ctypes.sizeof(P)
        ok = k.Process32FirstW(h, ctypes.byref(p))
        while ok:
            out.add(p.nom.lower())
            ok = k.Process32NextW(h, ctypes.byref(p))
        return out
    finally:
        k.CloseHandle(h)


class Devant:
    """Programme affiche devant sur le PC, et jeu en cours. Le jeu reste "en cours" quand on passe sur une autre fenetre, jusqu'a sa fermeture."""

    def __init__(self, demo=False):
        self.demo, self.vu, self.jeu, self.connus, self.fictif = demo, (0, 0.0, None), None, (set(), -1e9), {"exe": None, "jeu": None}

    def etat(self):
        if self.demo or not WINDOWS:
            return self.fictif
        try:
            exe = self._lire()
            if self.jeu and not self.jeu.is_running():
                self.jeu = None
            return {"exe": exe, "jeu": self.jeu and self.jeu.name().lower()}
        except (psutil.Error, OSError):
            return {"exe": None, "jeu": None}

    def _lire(self):
        from ctypes import wintypes as w
        u, pid = ctypes.WinDLL("user32"), w.DWORD()
        u.GetForegroundWindow.restype = w.HWND
        u.GetWindowThreadProcessId(w.HWND(u.GetForegroundWindow()), ctypes.byref(pid))
        if pid.value != self.vu[0] or time.monotonic() - self.vu[1] > 30:      # un numero peut resservir a un autre programme
            try:
                p = psutil.Process(pid.value) if pid.value else None
                nom = p and p.name().lower()
                if time.monotonic() - self.connus[1] > 60:
                    self.connus = plus.Parties.connus_de_windows(), time.monotonic()
                if p and plus.Parties.est_un_jeu(p.exe(), self.connus[0]):
                    self.jeu = p
            except (psutil.Error, OSError):
                nom = None
            self.vu = pid.value, time.monotonic(), nom
        return self.vu[2]


# ------------------------------------------------------------------ du PC vers le telephone
def dib_png(d):
    """Image copiee sous Windows (24 ou 32 bits, sans compression) -> PNG. None si le format est autre."""
    if len(d) < 40:
        return None
    n, l, h, _, bits, comp = struct.unpack_from("<IiiHHI", d)
    if bits not in (24, 32) or comp not in (0, 3) or not 0 < l <= 20000 or not 0 < abs(h) <= 20000 or l * abs(h) > 60_000_000:
        return None
    debut, pas = n + (12 if comp == 3 and n == 40 else 0), (l * bits // 8 + 3) & ~3
    if comp == 3 and struct.unpack_from("<III", d, 40) != (0xFF0000, 0xFF00, 0xFF) or len(d) < debut + pas * abs(h):
        return None
    o, lignes = bits // 8, bytearray()
    for y in range(abs(h)):
        s = debut + pas * (h - 1 - y if h > 0 else y)
        r, v = d[s:s + l * o], bytearray(l * 3)
        v[0::3], v[1::3], v[2::3] = r[2::o], r[1::o], r[0::o]
        lignes += b"\0" + v

    def bloc(t, c):
        return struct.pack(">I", len(c)) + t + c + struct.pack(">I", zlib.crc32(t + c))
    return b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", struct.pack(">IIBBBBB", l, abs(h), 8, 2, 0, 0, 0)) + bloc(b"IDAT", zlib.compress(bytes(lignes), 3)) + bloc(b"IEND", b"")


def lire_presse():
    """{"texte"} ou {"fichiers"} ou {"image"} ; {"prive": True} quand un gestionnaire de mots de passe a demande le secret ; {} si vide."""
    if not WINDOWS:
        for c in (["pbpaste"], ["wl-paste", "-n"], ["xclip", "-selection", "clipboard", "-o"], ["xsel", "-bo"]):
            try:
                r = subprocess.run(c, capture_output=True, timeout=5)
                return {"texte": r.stdout.decode("utf-8", "replace")} if r.stdout else {}
            except (OSError, subprocess.SubprocessError):
                continue
        return {}
    from ctypes import wintypes as w
    u, k, s = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32"), ctypes.WinDLL("shell32")
    u.OpenClipboard.argtypes, u.GetClipboardData.argtypes, u.GetClipboardData.restype = [w.HWND], [w.UINT], w.HANDLE
    k.GlobalLock.argtypes, k.GlobalLock.restype, k.GlobalUnlock.argtypes, k.GlobalSize.argtypes, k.GlobalSize.restype = [w.HANDLE], ctypes.c_void_p, [w.HANDLE], [w.HANDLE], ctypes.c_size_t
    s.DragQueryFileW.argtypes = [w.HANDLE, w.UINT, w.LPWSTR, w.UINT]
    u.RegisterClipboardFormatW.argtypes = [w.LPCWSTR]

    def octets(f):
        h = u.GetClipboardData(f)
        p = h and k.GlobalLock(h)
        if not p:
            return None
        try:
            return ctypes.string_at(p, k.GlobalSize(h))
        finally:
            k.GlobalUnlock(h)
    for _ in range(10):
        if u.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return {}
    try:
        if u.IsClipboardFormatAvailable(u.RegisterClipboardFormatW("ExcludeClipboardContentFromMonitorProcessing")):
            return {"prive": True}
        f = u.RegisterClipboardFormatW("CanIncludeInClipboardHistory")
        if u.IsClipboardFormatAvailable(f) and (octets(f) or b"\1")[:4] == b"\0\0\0\0":
            return {"prive": True}
        if u.IsClipboardFormatAvailable(15):
            h, out = u.GetClipboardData(15), []
            for i in range(min(20, s.DragQueryFileW(h, 0xFFFFFFFF, None, 0))):
                b = ctypes.create_unicode_buffer(32768)
                s.DragQueryFileW(h, i, b, 32768)
                out.append(b.value)
            return {"fichiers": out}
        if u.IsClipboardFormatAvailable(13):
            return {"texte": (octets(13) or b"").decode("utf-16-le", "replace").split("\0")[0].replace("\r\n", "\n")}
        f = u.RegisterClipboardFormatW("PNG")
        if u.IsClipboardFormatAvailable(f):
            return {"image": octets(f)}
        if u.IsClipboardFormatAvailable(8):
            return {"image": octets(8), "dib": True}
        return {}
    finally:
        u.CloseClipboard()


class VersTelephone:
    """Ce qui est copie sur le PC, seulement quand la personne le demande. Un fichier part par un lien secret, valable dix minutes."""
    DUREE = 600

    def __init__(self, demo=False):
        self.demo, self.tickets, self.verrou = demo, {}, threading.Lock()

    def _ticket(self, nom, quoi):
        t = secrets.token_urlsafe(24)
        with self.verrou:
            self.tickets = {k: v for k, v in self.tickets.items() if v[2] > time.monotonic()}
            self.tickets[t] = nom, quoi, time.monotonic() + self.DUREE
        genre = mimetypes.guess_type(nom)[0] or ""
        return {"t": t, "nom": nom, "taille": len(quoi) if isinstance(quoi, bytes) else os.path.getsize(quoi), "image": genre in ("image/png", "image/jpeg", "image/gif", "image/webp")}

    def prendre(self):
        d = {"texte": "Rendez-vous à 21 h sur le vocal\nhttps://discord.gg/exemple"} if self.demo else lire_presse()
        if d.get("prive"):
            return {"erreur": "Ce texte est protégé : il vient sans doute d'un gestionnaire de mots de passe."}
        if d.get("texte"):
            return {"texte": d["texte"][:100000]}
        if d.get("image"):
            i = dib_png(d["image"]) if d.get("dib") else d["image"]
            if i:
                return {"fichiers": [self._ticket(time.strftime("Image du PC %Hh%M.png"), i)]}
        l = [self._ticket(os.path.basename(f), f) for f in d.get("fichiers") or [] if os.path.isfile(f)]
        if l:
            return {"fichiers": l}
        return {"erreur": "Un dossier ne peut pas partir. Copie plutôt des fichiers." if d.get("fichiers") else "Rien n'est copié sur le PC. Fais d'abord Ctrl + C sur un texte, une image ou un fichier."}

    def donner(self, t):
        """(nom, genre, taille, flux) ou None."""
        import io
        with self.verrou:
            v = self.tickets.get(t or "")
        if not v or v[2] < time.monotonic():
            return None
        try:
            f = io.BytesIO(v[1]) if isinstance(v[1], bytes) else open(v[1], "rb")
            return v[0], mimetypes.guess_type(v[0])[0] or "application/octet-stream", len(v[1]) if isinstance(v[1], bytes) else os.fstat(f.fileno()).st_size, f
        except OSError:
            return None


# ------------------------------------------------------------------ arret du PC
class Arret:
    """Verrouiller, mettre en veille, redemarrer, eteindre. Toujours avec un delai pour changer d'avis, et sans forcer : un travail non enregistre retient Windows."""
    NOMS = {"verrouiller": "Verrouillage", "veille": "Mise en veille", "redemarrer": "Redémarrage", "eteindre": "Arrêt"}
    DELAI = 10

    def __init__(self, demo=False):
        self.demo, self.verrou, self.prevu, self.journal = demo, threading.Lock(), None, []

    def etat(self):
        p = self.prevu
        return {"prevu": p and {"quoi": p[0], "reste": max(0, round(p[1] - time.monotonic()))}}

    def demander(self, quoi, minutes=0):
        if quoi == "annuler":
            with self.verrou:
                if self.prevu:
                    self.prevu[2].set()
                    log.info("%s annule", self.prevu[0])
                self.prevu = None
            return True
        if quoi not in self.NOMS or isinstance(minutes, bool) or not isinstance(minutes, (int, float)) or not 0 <= minutes <= 720:
            return False
        if quoi == "verrouiller":
            self._faire(quoi)
            return True
        self.demander("annuler")
        with self.verrou:
            stop, d = threading.Event(), minutes * 60 or self.DELAI
            self.prevu = quoi, time.monotonic() + d, stop
        threading.Thread(target=self._attendre, args=(quoi, d, stop), daemon=True).start()
        log.info("%s dans %d s", quoi, d)
        return True

    def _attendre(self, quoi, d, stop):
        if stop.wait(d):
            return
        with self.verrou:
            if stop.is_set():
                return
            self.prevu = None
        self._faire(quoi)

    def _faire(self, quoi):
        self.journal.append(quoi)
        if self.demo:
            return
        log.info("PC : %s", quoi)
        try:
            if WINDOWS:
                if quoi == "verrouiller":
                    ctypes.WinDLL("user32").LockWorkStation()
                elif quoi == "veille":
                    self._privilege()
                    ctypes.WinDLL("powrprof").SetSuspendState(0, 0, 0)
                else:
                    subprocess.run([os.path.join(os.environ["SystemRoot"], "System32", "shutdown.exe"), "/r" if quoi == "redemarrer" else "/s", "/t", "0"], creationflags=SANS_FENETRE, timeout=20)
            elif sys.platform == "darwin":
                c = {"verrouiller": ["pmset", "displaysleepnow"], "veille": ["pmset", "sleepnow"]}.get(quoi) or ["osascript", "-e", 'tell application "System Events" to ' + ("restart" if quoi == "redemarrer" else "shut down")]
                subprocess.run(c, timeout=20)
            else:
                subprocess.run({"verrouiller": ["loginctl", "lock-session"], "veille": ["systemctl", "suspend"], "redemarrer": ["systemctl", "reboot"], "eteindre": ["systemctl", "poweroff"]}[quoi], timeout=20)
        except (OSError, subprocess.SubprocessError) as e:
            log.warning("PC : %s impossible : %r", quoi, e)

    @staticmethod
    def _privilege():
        """La mise en veille demande le droit d'arreter le PC, que Windows donne a la personne connectee mais laisse eteint."""
        from ctypes import wintypes as w

        class LUID(ctypes.Structure):
            _fields_ = [("a", w.DWORD), ("b", w.LONG)]

        class TP(ctypes.Structure):
            _fields_ = [("n", w.DWORD), ("l", LUID), ("a", w.DWORD)]
        a, k, j, l = ctypes.WinDLL("advapi32"), ctypes.WinDLL("kernel32"), w.HANDLE(), LUID()
        k.GetCurrentProcess.restype = w.HANDLE
        a.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)]
        a.AdjustTokenPrivileges.argtypes = [w.HANDLE, w.BOOL, ctypes.c_void_p, w.DWORD, ctypes.c_void_p, ctypes.c_void_p]
        if a.OpenProcessToken(k.GetCurrentProcess(), 0x28, ctypes.byref(j)):
            a.LookupPrivilegeValueW(None, "SeShutdownPrivilege", ctypes.byref(l))
            a.AdjustTokenPrivileges(j, False, ctypes.byref(TP(1, l, 2)), 0, None, None)
            k.CloseHandle(j)


# ------------------------------------------------------------------ commandes vocales (Raccourcis de l'iPhone)
class Voix:
    """Une adresse secrete par bouton : elle ne peut lancer que ce bouton-la. Le PC n'en garde que l'empreinte."""

    def __init__(self, r, garder, app):
        self.r, self.garder, self.app = r, garder, app

    def _l(self):
        v = self.r.get("voix")
        return [x for x in v if isinstance(x, dict) and {"e", "id", "bouton"} <= set(x)] if isinstance(v, list) else []

    def liste(self):
        return [[x["id"], x["bouton"]] for x in self._l()]

    def regler(self, id_, bouton, creer):
        w = next((w for w in self.app.widgets.liste_ if w["id"] == id_), None)
        if not w or bouton not in [b["nom"] for b in w["boutons"]]:
            return None
        connus = {w["id"] for w in self.app.widgets.liste_}
        l, cle = [x for x in self._l() if (x["id"], x["bouton"]) != (id_, bouton) and x["id"] in connus][-59:], None
        if creer:
            cle = secrets.token_urlsafe(18)
            l.append({"e": hashlib.sha256(cle.encode()).hexdigest(), "id": id_, "bouton": bouton})
        self.r["voix"] = l
        self.garder()
        return {"cle": cle, "liste": self.liste()}

    def lancer(self, cle):
        """(code, phrase que Siri peut lire)"""
        e = hashlib.sha256(str(cle).encode()).hexdigest()
        x = next((x for x in self._l() if secrets.compare_digest(x["e"], e)), None)
        w = x and next((w for w in self.app.widgets.liste_ if w["id"] == x["id"]), None)
        n = next((i for i, b in enumerate(w["boutons"]) if b["nom"] == x["bouton"]), None) if w else None
        if n is None:
            return 404, "Cette commande n'existe plus."
        try:
            r = self.app.widgets.appuyer(w["id"], n)
        except ValueError as e:
            return 200, str(e)
        return 200, r.get("erreur") or ("Arrêté." if r.get("arrete") else "%s : OK." % x["bouton"])


# ------------------------------------------------------------------ bibliotheque
class Bibliotheque:
    """Widgets proposes sur la page GitHub du projet. Chacun est montre et verifie avant d'etre ajoute, comme un code d'ami."""

    def __init__(self, depot, local, demo=False):
        self.url, self.local, self.demo, self.l, self.t = "https://raw.githubusercontent.com/%s/main/panneau/web/bibliotheque.json" % depot, local, demo, None, -1e9

    @staticmethod
    def trier(d):
        out = []
        for x in d if isinstance(d, list) else []:
            if isinstance(x, dict) and isinstance(x.get("widget"), dict) and isinstance(x["widget"].get("boutons"), list) and isinstance(x["widget"].get("nom"), str):
                out.append({"description": str(x.get("description") or "")[:120], "auteur": str(x.get("auteur") or "")[:40], "widget": x["widget"]})
        return out[:200]

    def liste(self):
        if self.l is None or time.monotonic() - self.t > 3600:
            self.t = time.monotonic()
            try:
                if self.demo:
                    raise OSError("demo")
                with urllib.request.urlopen(urllib.request.Request(self.url, headers={"User-Agent": "PanneauPC"}), timeout=8) as f:
                    self.l = self.trier(json.loads(f.read(300000).decode("utf-8"))) or None
            except (OSError, ValueError) as e:
                log.info("bibliotheque : %s", e)
            if not self.l:
                with open(self.local, encoding="utf-8") as f:
                    self.l = self.trier(json.load(f))
        return self.l
