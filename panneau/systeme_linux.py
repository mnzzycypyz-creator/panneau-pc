"""systeme_linux.py - son, musique, applis et temperature sous Linux (PipeWire, PulseAudio ou ALSA ; GNOME, KDE, etc.)."""
import configparser
import glob
import hashlib
import json
import logging
import os
import re
import shlex
import shutil
import subprocess
import threading
import time
import urllib.parse
import urllib.request

import psutil

from commun import SANS_AVANCE, genre_media, identifier, nom_navigateur, type_image

log = logging.getLogger("panneau")
ENV = dict(os.environ, LC_ALL="C")


def cmd(*a, delai=4):
    r = subprocess.run(a, capture_output=True, text=True, timeout=delai, env=ENV)
    if r.returncode:
        raise OSError((r.stderr or r.stdout).strip()[:200] or "echec de %s" % a[0])
    return r.stdout


# ------------------------------------------------------------------ son
class Son:
    def __init__(self):
        self.outil = next((o for o in ("wpctl", "pactl", "amixer") if shutil.which(o)), None)
        self.verrou = threading.Lock()
        log.info("son : %s", self.outil or "aucun outil trouve (installe pulseaudio-utils ou wireplumber)")

    def _lire(self):
        if self.outil == "wpctl":
            t = cmd("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@")
            return {"volume": min(100, round(float(re.search(r"[\d.]+", t)[0]) * 100)), "muet": "MUTED" in t}
        if self.outil == "pactl":
            v = cmd("pactl", "get-sink-volume", "@DEFAULT_SINK@")
            return {"volume": min(100, int(re.search(r"(\d+)%", v)[1])), "muet": "yes" in cmd("pactl", "get-sink-mute", "@DEFAULT_SINK@")}
        t = cmd("amixer", "sget", "Master")
        return {"volume": int(re.search(r"\[(\d+)%\]", t)[1]), "muet": "[off]" in t}

    def lire(self):
        if not self.outil:
            return None
        try:
            with self.verrou:
                return self._lire()
        except Exception as e:
            log.warning("son illisible : %s", e)
            return None

    def regler(self, volume=None, muet=None):
        with self.verrou:
            if volume is not None:
                v = "%d%%" % round(volume)
                cmd(*{"wpctl": ("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", v), "pactl": ("pactl", "set-sink-volume", "@DEFAULT_SINK@", v),
                      "amixer": ("amixer", "sset", "Master", v)}[self.outil])
            if muet is not None:
                cmd(*{"wpctl": ("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", str(int(muet))), "pactl": ("pactl", "set-sink-mute", "@DEFAULT_SINK@", str(int(muet))),
                      "amixer": ("amixer", "sset", "Master", "mute" if muet else "unmute")}[self.outil])
            return self._lire()

    # ---- sorties et micro
    def sorties(self):
        if not shutil.which("pactl"):
            return []
        with self.verrou:
            d = cmd("pactl", "get-default-sink").strip()
            return [{"id": x["name"], "nom": x.get("description") or x["name"], "actuelle": x["name"] == d} for x in json.loads(cmd("pactl", "-f", "json", "list", "sinks") or "[]")]

    def choisir_sortie(self, id_):
        if id_ not in [x["id"] for x in self.sorties()]:
            return None
        cmd("pactl", "set-default-sink", id_)
        return self.sorties()

    def micro(self, muet=None):
        try:
            with self.verrou:
                if self.outil == "wpctl":
                    if muet is not None:
                        cmd("wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", str(int(muet)))
                    return {"muet": "MUTED" in cmd("wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"), "nombre": 1}
                if self.outil == "pactl":
                    if muet is not None:
                        cmd("pactl", "set-source-mute", "@DEFAULT_SOURCE@", str(int(muet)))
                    return {"muet": "yes" in cmd("pactl", "get-source-mute", "@DEFAULT_SOURCE@"), "nombre": 1}
        except (OSError, subprocess.SubprocessError) as e:
            log.info("micro : %s", e)
        return None

    def volumes(self):
        if not shutil.which("pactl"):
            return []
        out = {}
        with self.verrou:
            l = json.loads(cmd("pactl", "-f", "json", "list", "sink-inputs") or "[]")
        for f in l:
            p, v = f.get("properties", {}), [int(c["value_percent"].strip(" %")) for c in (f.get("volume") or {}).values()]
            b = p.get("application.process.binary") or p.get("application.name")
            if b and v:
                x = out.setdefault(b.lower(), {"id": b.lower(), "nom": str(p.get("application.name") or b)[:40], "volume": 0, "muet": True, "joue": False, "n": []})
                x["volume"], x["muet"], x["joue"] = max(x["volume"], min(100, max(v))), x["muet"] and bool(f.get("mute")), x["joue"] or not f.get("corked")
                x["n"].append(f["index"])
        return sorted(out.values(), key=lambda x: (not x["joue"], x["nom"].lower()))

    def regler_appli(self, id_, volume=None, muet=None):
        n = next((x["n"] for x in self.volumes() if x["id"] == id_), [])
        for i in n:
            if volume is not None:
                cmd("pactl", "set-sink-input-volume", str(i), "%d%%" % round(volume))
        if muet is not None:
            self.couper(n, muet)
        return bool(n)

    # ---- une seule appli
    @staticmethod
    def flux():
        """[(numero, programme, pid, muet)] pour chaque son en cours."""
        if not shutil.which("pactl"):
            return []
        try:
            out = []
            for f in json.loads(cmd("pactl", "-f", "json", "list", "sink-inputs") or "[]"):
                p = f.get("properties", {})
                out.append((f["index"], p.get("application.process.binary", ""), int(p.get("application.process.id") or 0), bool(f.get("mute"))))
            return out
        except Exception as e:
            log.warning("sons des applis illisibles : %s", e)
            return []

    @staticmethod
    def couper(numeros, muet):
        for n in numeros:
            cmd("pactl", "set-sink-input-mute", str(n), str(int(muet)))
        return bool(numeros)


# ------------------------------------------------------------------ musique et videos (norme MPRIS : Spotify, VLC, navigateurs...)
PREFIXE = "org.mpris.MediaPlayer2."
LECTEUR = "org.mpris.MediaPlayer2.Player"


class Musique:
    def __init__(self, son):
        self.son, self.pochettes, self.adresses = son, {}, {}
        self.verrou, self.bus = threading.RLock(), None
        self.refus, self.essais = set(), {}

    def _appel(self, dest, chemin, interface, methode, signature=None, corps=()):
        from jeepney import DBusAddress, MessageType, new_method_call
        from jeepney.io.blocking import open_dbus_connection
        with self.verrou:
            if self.bus is None:
                self.bus = open_dbus_connection(bus="SESSION")
            try:
                r = self.bus.send_and_get_reply(new_method_call(DBusAddress(chemin, dest, interface), methode, signature, corps), timeout=2)
            except Exception:
                self.bus = None                      # la connexion est refaite au prochain passage
                raise
        if r.header.message_type == MessageType.error:
            raise OSError("%s : %s" % (methode, r.body))
        return r.body

    def _props(self, nom, interface):
        return {k: v[1] for k, v in self._appel(nom, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "GetAll", "s", (interface,))[0].items()}

    def _ecrire(self, nom, cle, type_, valeur):
        self._appel(nom, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "Set", "ssv", (LECTEUR, cle, (type_, valeur)))

    def _lecteurs(self):
        noms = [n for n in self._appel("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListNames")[0] if n.startswith(PREFIXE)]
        return sorted(n for n in noms if not n.endswith(("playerctld", "plasma-browser-integration")))

    def _sons_de(self, nom, flux):
        """Les sons d'un lecteur. Un navigateur joue depuis un autre de ses programmes : on compare donc aussi le nom."""
        pid = self._appel("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "GetConnectionUnixProcessID", "s", (nom,))[0]
        try:
            prog = psutil.Process(pid).name()
        except psutil.Error:
            prog = None
        return [f for f in flux if f[2] == pid or prog and f[1] == prog]

    def lire(self):
        try:
            noms, flux = self._lecteurs(), self.son.flux()
        except Exception as e:
            log.warning("musique illisible : %r", e)
            return []
        out = []
        for nom in noms:
            try:
                x = self._un(nom, flux)
                if x and not any(x["titre"] == y["titre"] and x["duree"] == y["duree"] for y in out):
                    out.append(x)
            except Exception as e:
                log.info("lecteur ignore (%s) : %r", nom, e)
        return sorted(out, key=lambda x: not x["joue"])

    def _un(self, nom, flux):
        p, ident = self._props(nom, LECTEUR), self._props(nom, "org.mpris.MediaPlayer2")
        if p.get("PlaybackStatus") not in ("Playing", "Paused"):
            return None
        m = {k: v[1] for k, v in (p.get("Metadata") or {}).items()}
        appli = nom[len(PREFIXE):]
        nav = nom_navigateur(ident.get("Identity", "") + " " + appli)
        artiste = m.get("xesam:artist") or ""
        artiste = ", ".join(artiste) if isinstance(artiste, list) else artiste
        joue = p["PlaybackStatus"] == "Playing"
        source, titre, artiste = identifier(nav or appli, m.get("xesam:title") or "", artiste, [], m.get("xesam:url"))
        if not nav:
            source = ident.get("Identity") or source
        if not titre and not joue:
            return None
        duree = (m.get("mpris:length") or 0) / 1e6
        duree = round(duree, 1) if 1 <= duree < 172800 else None
        sons = self._sons_de(nom, flux)
        cle = appli.split(".")[0]
        return {"id": nom, "source": source, "titre": titre or source, "artiste": artiste, "joue": joue,
                "genre": genre_media(source, bool(nav), titre, artiste, m.get("xesam:album") or "", duree, 0),
                "suivant": bool(p.get("CanGoNext")), "precedent": bool(p.get("CanGoPrevious")),
                "aleatoire": p["Shuffle"] if "Shuffle" in p and p.get("CanControl", True) and (cle, "aleatoire") not in self.refus else None,
                "repeter": {"None": "non", "Track": "titre", "Playlist": "liste"}.get(p.get("LoopStatus")) if (cle, "repeter") not in self.refus else None,
                "position": round(min(max(p.get("Position", 0) / 1e6, 0), duree), 1) if duree else None, "duree": duree,
                "avancer": bool(duree and p.get("CanSeek") and "mpris:trackid" in m) and source not in SANS_AVANCE and (cle, "position") not in self.refus,
                "muet": all(f[3] for f in sons) if sons else None, "programme": nav or source, "pochette": self._pochette(m.get("mpris:artUrl") or "")}

    def _pochette(self, url):
        if not url or url in self.adresses:
            return self.adresses.get(url)
        cle = None
        try:
            if url.startswith("file://"):
                with open(urllib.parse.unquote(url[7:]), "rb") as f:
                    octets = f.read(4000000)
            elif url.startswith("https://"):
                with urllib.request.urlopen(url, timeout=3) as f:
                    octets = f.read(4000000)
            else:
                return None
            t = type_image(octets)
            if t:
                cle = hashlib.sha1(octets).hexdigest()
                self.pochettes[cle] = (t, octets)
        except Exception as e:
            log.info("pochette illisible : %s", e)
        self.adresses[url] = cle
        while len(self.pochettes) > 8:
            vieux = next(iter(self.pochettes))
            self.pochettes.pop(vieux)
            self.adresses = {u: c for u, c in self.adresses.items() if c != vieux}
        return cle

    def _attendre(self, nom, vrai, duree=2.0):
        fin = time.monotonic() + duree
        while time.monotonic() < fin:
            if vrai(self._props(nom, LECTEUR)):
                return True
            time.sleep(0.15)
        return False

    def agir(self, id_, action, valeur=None):
        if id_ not in self._lecteurs():
            return False
        if action == "muet":
            return self.son.couper([f[0] for f in self._sons_de(id_, self.son.flux())], valeur)
        appel = lambda m, *a: self._appel(id_, "/org/mpris/MediaPlayer2", LECTEUR, m, *a)
        if action in ("lecture", "suivant", "precedent"):
            appel({"lecture": "PlayPause", "suivant": "Next", "precedent": "Previous"}[action])
            return True
        avant = self._props(id_, LECTEUR)
        if action == "position":
            appel("SetPosition", "ox", (avant["Metadata"]["mpris:trackid"][1], int(valeur * 1e6)))
            p0 = avant.get("Position", 0) / 1e6
            ok = abs(p0 - valeur) < 8 or self._attendre(id_, lambda p: abs(p.get("Position", 0) / 1e6 - valeur) < abs(p.get("Position", 0) / 1e6 - p0))
        elif action == "aleatoire":
            self._ecrire(id_, "Shuffle", "b", valeur)
            ok = self._attendre(id_, lambda p: p.get("Shuffle") == valeur)
        else:
            v = {"non": "None", "titre": "Track", "liste": "Playlist"}[valeur]
            self._ecrire(id_, "LoopStatus", "s", v)
            ok = self._attendre(id_, lambda p: p.get("LoopStatus") == v)
        cle = (id_[len(PREFIXE):].split(".")[0], action)
        self.essais[cle] = 0 if ok else self.essais.get(cle, 0) + 1
        if self.essais[cle] >= 2:                    # il accepte sans rien faire : le bouton disparait
            self.refus.add(cle)
        return ok


# ------------------------------------------------------------------ applis
def dossiers_donnees():
    maison = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return [maison] + (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":") + \
        [os.path.expanduser("~/.local/share/flatpak/exports/share"), "/var/lib/flatpak/exports/share", "/var/lib/snapd/desktop"]


def lire_desktop(chemin):
    c = configparser.ConfigParser(interpolation=None, strict=False, delimiters=("=",), comment_prefixes=("#",))
    c.optionxform = str
    c.read(chemin, encoding="utf-8")
    return c["Desktop Entry"]


PROGRAMMES = {}


def applis():
    out, vus = [], set()
    PROGRAMMES.clear()
    for d in dossiers_donnees():
        for f in sorted(glob.glob(os.path.join(d, "applications", "**", "*.desktop"), recursive=True)):
            if os.path.basename(f) in vus:
                continue
            vus.add(os.path.basename(f))
            try:
                e = lire_desktop(f)
                if e.get("Type") != "Application" or e.get("NoDisplay") == "true" or e.get("Hidden") == "true" or not e.get("Exec"):
                    continue
                nom = e.get("Name[fr]") or e["Name"]
                out.append((nom, f))
                mots = [m for m in shlex.split(e["Exec"]) if "=" not in m and m not in ("env", "sh", "-c")]
                prog = os.path.basename(mots[0]) if mots else ""
                if prog and prog not in ("flatpak", "snap", "python3", "bash", "gapplication"):
                    PROGRAMMES.setdefault(prog, nom)
                    vrai = os.path.realpath(shutil.which(mots[0]) or mots[0])        # 'google-chrome' -> '/opt/google/chrome/google-chrome'
                    PROGRAMMES.setdefault(os.path.dirname(vrai) if vrai.startswith("/opt/") else vrai, nom)
            except Exception:
                pass
    return out


def appli_de(i):
    """L'appli (menu des applications) a laquelle appartient un programme en cours, ou None pour le systeme."""
    if not PROGRAMMES:
        applis()
    exe = i.get("exe") or ""
    return PROGRAMMES.get(i["name"]) or PROGRAMMES.get(exe) or PROGRAMMES.get(os.path.dirname(exe))


def lancer(chemin):
    if shutil.which("gio"):
        c = ["gio", "launch", chemin]
    else:
        e = lire_desktop(chemin)
        c = [m for m in shlex.split(e["Exec"]) if not re.fullmatch(r"%[a-zA-Z]", m)]
    subprocess.Popen(c, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=os.path.expanduser("~"))


def logo(chemin):
    nom = lire_desktop(chemin).get("Icon") or ""
    if os.path.isabs(nom):
        choix = [nom]
    else:
        nom = re.sub(r"\.(png|svg|xpm)$", "", nom)
        choix = []
        for d in dossiers_donnees() + [os.path.expanduser("~")]:
            for base in ("icons", ".icons", "pixmaps"):
                choix += glob.glob(os.path.join(d, base, "*", "*", "apps", glob.escape(nom) + ".*")) + glob.glob(os.path.join(d, base, glob.escape(nom) + ".*"))

        def note(f):
            t = re.search(r"/(\d+)x\d+", f)
            return ("hicolor" in f, f.endswith(".svg") and 256 or min(int(t[1]) if t else 48, 256))
        choix.sort(key=note, reverse=True)
    for f in choix:
        if f.endswith((".png", ".svg")):
            with open(f, "rb") as x:
                b = x.read(2000000)
            if type_image(b) or b"<svg" in b[:3000]:
                return b
    raise OSError("pas d'image")


# ------------------------------------------------------------------ temperature
def lire(f):
    with open(f) as x:
        return x.read().strip()


def temperature():
    """Carte AMD ou Intel d'abord (NVIDIA est lue avant, par nvidia-smi), sinon le processeur."""
    for carte in sorted(glob.glob("/sys/class/drm/card[0-9]/device")):
        for t in sorted(glob.glob(carte + "/hwmon/hwmon*/temp1_input")):
            try:
                marque = {"0x1002": "AMD Radeon", "0x8086": "Intel", "0x10de": "NVIDIA"}.get(lire(carte + "/vendor"), "Carte graphique")
                charge = carte + "/gpu_busy_percent"
                return {"nom": marque, "temp": round(int(lire(t)) / 1000), "charge": int(lire(charge)) if os.path.exists(charge) else None}
            except (OSError, ValueError):
                pass
    try:
        capteurs = psutil.sensors_temperatures()
        for nom in ("k10temp", "zenpower", "coretemp", "cpu_thermal", "acpitz"):
            if capteurs.get(nom):
                return {"titre": "Processeur", "nom": "Température du processeur", "temp": round(max(c.current for c in capteurs[nom])), "charge": None}
    except Exception:
        pass
    return None


def capteurs():
    """Carte mere et processeur, donnes directement par Linux quand le pilote de la carte est charge."""
    s, out = psutil.sensors_temperatures(), []
    choix = [(("motherboard", "systin", "system", "mainboard", "chipset"), c) for n, l in s.items() if n.startswith(("nct", "it8", "f71", "w83", "asus", "gigabyte", "dell")) for c in l]
    bons = [(mots.index(c.label.lower()) if c.label.lower() in mots else 9, c.current) for mots, c in choix if 5 < c.current < 115 and "cpu" not in c.label.lower()]
    if bons:
        out.append({"nom": "Carte mère", "temp": round(min(bons)[1])})
    for n in ("k10temp", "zenpower", "coretemp", "cpu_thermal"):
        if s.get(n):
            out.append({"nom": "Processeur", "temp": round(max(c.current for c in s[n]))})
            break
    return out


def demarrage_auto(oui, python, script):
    f = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "autostart", "panneau-pc.desktop")
    if not oui:
        return os.path.exists(f) and os.unlink(f)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "w", encoding="utf-8") as x:
        x.write('[Desktop Entry]\nType=Application\nName=Panneau PC\nExec="%s" "%s" --silencieux\nX-GNOME-Autostart-enabled=true\n' % (python, script))
