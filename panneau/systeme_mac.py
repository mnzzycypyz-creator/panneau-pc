"""systeme_mac.py - son, musique, applis sur Mac. Spotify et Musique (Apple Music) se commandent directement ; pour les navigateurs et
les autres lecteurs, l'outil gratuit 'media-control' (brew install media-control) est utilise s'il est installe."""
import base64
import glob
import hashlib
import json
import logging
import os
import plistlib
import re
import shutil
import subprocess
import tempfile
import threading
import urllib.request

import psutil

from commun import SANS_AVANCE, genre_media, identifier, nom_navigateur, type_image

log = logging.getLogger("panneau")
SEP = "\x1f"


def cmd(*a, delai=6):
    r = subprocess.run(a, capture_output=True, text=True, timeout=delai)
    if r.returncode:
        raise OSError((r.stderr or r.stdout).strip()[:200] or "echec de %s" % a[0])
    return r.stdout.rstrip("\n")


def osa(script):
    return cmd("osascript", "-e", script)


def nombre(t):
    try:
        return float(t.replace(",", "."))             # un Mac en francais ecrit 12,5
    except ValueError:
        return None


# ------------------------------------------------------------------ son
class Son:
    def lire(self):
        try:
            v, m = osa('set v to get volume settings\nreturn (output volume of v as text) & "|" & (output muted of v as text)').split("|")
            return {"volume": int(v), "muet": m == "true"} if v.isdigit() else None        # ecran HDMI : volume non reglable
        except Exception as e:
            log.warning("son illisible : %s", e)
            return None

    def regler(self, volume=None, muet=None):
        if volume is not None:
            osa("set volume output volume %d" % round(volume))
        if muet is not None:
            osa("set volume output muted %s" % ("true" if muet else "false"))
        return self.lire()

    def sorties(self):                                       # macOS ne laisse pas changer de sortie sans logiciel en plus
        return []

    def choisir_sortie(self, id_):
        return None

    def volumes(self):                                       # pareil pour le volume d'une seule appli
        return []

    def regler_appli(self, id_, volume=None, muet=None):
        return False

    def micro(self, muet=None):
        try:
            v = int(osa("input volume of (get volume settings)"))
            if muet is not None and muet != (v == 0):
                self.avant = v or getattr(self, "avant", 0) or 75
                osa("set volume input volume %d" % (0 if muet else self.avant))
                v = 0 if muet else self.avant
            return {"muet": v == 0, "nombre": 1}
        except Exception as e:
            log.info("micro : %s", e)
            return None


# ------------------------------------------------------------------ musique et videos
CHAMPS = {
    "Spotify": '(player state as text) & s & (name of current track) & s & (artist of current track) & s & (album of current track) & s & ((duration of current track) as text) & s & '
               '(player position as text) & s & (shuffling as text) & s & (repeating as text) & s & (sound volume as text) & s & (artwork url of current track)',
    "Music": '(player state as text) & s & (name of current track) & s & (artist of current track) & s & (album of current track) & s & ((duration of current track) as text) & s & '
             '(player position as text) & s & (shuffle enabled as text) & s & (song repeat as text) & s & (sound volume as text) & s & ""'}


class Musique:
    def __init__(self, son):
        self.pochettes, self.adresses, self.volumes = {}, {}, {}
        self.verrou = threading.Lock()

    @staticmethod
    def _ouverts():
        """Ne parle qu'aux applis deja ouvertes : sinon le Mac les lancerait."""
        noms = {p.info["name"] for p in psutil.process_iter(["name"])}
        return [a for a in CHAMPS if a in noms]

    def _garder(self, octets):
        t = type_image(octets)
        if not t:
            return None
        cle = hashlib.sha1(octets).hexdigest()
        self.pochettes[cle] = (t, octets)
        while len(self.pochettes) > 8:
            self.pochettes.pop(next(iter(self.pochettes)))
        return cle

    def _pochette(self, url):
        if not url.startswith("https://"):
            return None
        if self.adresses.get(url) not in self.pochettes:
            try:
                with urllib.request.urlopen(url, timeout=3) as f:
                    self.adresses = {url: self._garder(f.read(4000000))}
            except Exception as e:
                log.info("pochette illisible : %s", e)
                return None
        return self.adresses.get(url)

    def _appli(self, a):
        x = osa('set s to character id 31\ntell application "%s" to return %s' % (a, CHAMPS[a])).split(SEP)
        if len(x) != 10 or x[0] not in ("playing", "paused"):
            return None
        duree, position = nombre(x[4]), nombre(x[5])
        duree = duree / 1000 if duree and a == "Spotify" else duree
        repete = {"false": "non", "true": "liste", "off": "non", "one": "titre", "all": "liste"}.get(x[7])
        return {"id": a, "source": "Apple Music" if a == "Music" else a, "titre": x[1], "artiste": x[2], "joue": x[0] == "playing", "genre": "musique",
                "suivant": True, "precedent": True, "aleatoire": x[6] == "true", "repeter": repete, "position": round(position or 0, 1), "duree": duree and round(duree, 1),
                "avancer": bool(duree), "muet": x[8] == "0", "programme": a, "pochette": self._pochette(x[9])}

    def _autre(self):
        """Le lecteur affiche dans le centre de controle du Mac : navigateur, VLC, Deezer..."""
        if not shutil.which("media-control"):
            return None
        d = json.loads(cmd("media-control", "get", "--now") or "null")
        if not d or not d.get("title"):
            return None
        appli = d.get("bundleIdentifier") or ""
        if appli in ("com.spotify.client", "com.apple.Music"):
            return None
        nav = nom_navigateur(d.get("parentApplicationBundleIdentifier") or appli)
        source, titre, artiste = identifier(nav or appli, d["title"], d.get("artist") or "", [])
        duree = d.get("duration") or None
        duree = round(duree, 1) if duree and 1 <= duree < 172800 else None
        position = d.get("elapsedTimeNow", d.get("elapsedTime")) or 0
        image = d.get("artworkData")
        return {"id": "autre", "source": source, "titre": titre, "artiste": artiste, "joue": bool(d.get("playing")),
                "genre": genre_media(source, bool(nav), titre, artiste, d.get("album") or "", duree, 0), "suivant": True, "precedent": True, "aleatoire": None, "repeter": None,
                "position": round(min(position, duree), 1) if duree else None, "duree": duree, "avancer": bool(duree) and source not in SANS_AVANCE,
                "muet": None, "programme": nav or source, "pochette": self._garder(base64.b64decode(image)) if image else None}

    def lire(self):
        out = []
        with self.verrou:
            for f in [lambda a=a: self._appli(a) for a in self._ouverts()] + [self._autre]:
                try:
                    x = f()
                    if x:
                        out.append(x)
                except Exception as e:                # refus d'autorisation, appli qui se ferme...
                    log.warning("lecteur illisible : %s", e)
        return sorted(out, key=lambda x: not x["joue"])

    def agir(self, id_, action, valeur=None):
        with self.verrou:
            if id_ == "autre":
                if action == "position":
                    cmd("media-control", "seek", "%.1f" % valeur)
                elif action in ("lecture", "suivant", "precedent"):
                    cmd("media-control", {"lecture": "toggle-play-pause", "suivant": "next-track", "precedent": "previous-track"}[action])
                else:
                    return False
                return True
            if id_ not in self._ouverts():
                return False
            dire = lambda t: osa('tell application "%s" to %s' % (id_, t))
            if action == "muet":                      # le Mac n'a pas de muet par appli : on met le volume de l'appli a 0, puis on le remet
                if valeur:
                    self.volumes[id_] = int(nombre(dire("get sound volume")) or 0) or self.volumes.get(id_, 60)
                dire("set sound volume to %d" % (0 if valeur else self.volumes.get(id_, 60)))
            elif action == "position":
                dire("set player position to %d" % valeur)
            elif action == "aleatoire":
                dire("set %s to %s" % ("shuffling" if id_ == "Spotify" else "shuffle enabled", "true" if valeur else "false"))
            elif action == "repeter":
                dire("set repeating to %s" % ("false" if valeur == "non" else "true") if id_ == "Spotify" else
                     "set song repeat to %s" % {"non": "off", "titre": "one", "liste": "all"}[valeur])
            else:
                dire({"lecture": "playpause", "suivant": "next track", "precedent": "previous track"}[action])
        return True


# ------------------------------------------------------------------ applis
def applis():
    out = []
    for d in ("/Applications", "/System/Applications", os.path.expanduser("~/Applications")):
        for f in glob.glob(d + "/*.app") + glob.glob(d + "/*/*.app"):
            out.append((os.path.basename(f)[:-4], f))
    return out


def appli_de(i):
    m = re.match(r"(?:/System)?(?:/Users/[^/]+)?/Applications/(?:[^/]+/)?([^/]+)\.app/", i.get("exe") or "")
    return m and m[1]


def lancer(chemin):
    subprocess.Popen(["open", chemin], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def logo(chemin):
    with open(os.path.join(chemin, "Contents", "Info.plist"), "rb") as f:
        nom = plistlib.load(f).get("CFBundleIconFile") or "AppIcon"
    icone = os.path.join(chemin, "Contents", "Resources", nom if nom.endswith(".icns") else nom + ".icns")
    with tempfile.TemporaryDirectory() as d:
        sortie = os.path.join(d, "i.png")
        cmd("sips", "-s", "format", "png", "-Z", "128", icone, "--out", sortie)
        with open(sortie, "rb") as f:
            return f.read()


def temperature():
    """Apple ne laisse pas les programmes lire la temperature sans droits administrateur : le panneau montre l'utilisation a la place."""
    return None


def capteurs():
    return []


def demarrage_auto(oui, python, script):
    f = os.path.expanduser("~/Library/LaunchAgents/fr.panneau-pc.plist")
    if not oui:
        return os.path.exists(f) and os.unlink(f)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "wb") as x:
        plistlib.dump({"Label": "fr.panneau-pc", "ProgramArguments": [python, script, "--silencieux"], "RunAtLoad": True}, x)
