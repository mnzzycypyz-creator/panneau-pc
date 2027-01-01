"""panneau.py - panneau de controle du PC, affiche sur l'iPhone (meme Wi-Fi).
  pythonw panneau.py                lance le panneau et ouvre la page d'association sur le PC
  pythonw panneau.py --silencieux   lance sans rien ouvrir (demarrage automatique)
  python  panneau.py --arreter      arrete le panneau
  python  panneau.py --auto-oui     (Mac, Linux) demarre avec l'ordinateur ; --auto-non pour l'annuler
Ne modifie aucun fichier des agents, sauf l'etat du monteur (etat.json), comme le font deja /pause et Ctrl+Alt+P."""
import asyncio
import base64
import concurrent.futures
import datetime
import glob
import hashlib
import hmac
import io
import ipaddress
import json
import logging
import logging.handlers
import os
import re
import secrets
import shutil
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import webbrowser
import zlib
from urllib.parse import parse_qs, quote, unquote, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psutil

import extras
import jeux
import obs
import plus
import sante
import services
import widgets
from commun import description, SANS_AVANCE, genre_media, identifier, meme_programme, nom_lecteur, nom_navigateur, type_image, valide  # noqa: F401

ICI = os.path.dirname(os.path.abspath(__file__))
VERSION = "1.9.1"
DEPOT = "mnzzycypyz-creator/panneau-pc"                               # "compte/projet" sur GitHub : nouvelle version et texte de la banniere ; vide = aucune demande vers Internet
APPLI = os.environ.get("PANNEAU_APPLI")                                  # chemin de "Panneau PC.exe" quand le panneau est installe comme un vrai programme
DISCORD = "https://discord.gg/ZUhQXygQrT"                            # invitation du serveur Discord pour signaler un bug ; annonce.json peut la remplacer
PARTAGE = "https://discord.com/channels/1586577055196381286/1587534066180423891"      # le salon styles-et-widgets
DONNEES = os.environ.get("PANNEAU_DONNEES") or ICI                      # reglages et journal ; a cote du programme dans la version "dossier"
WINDOWS = os.name == "nt"
DEMO = bool(os.environ.get("PANNEAU_DEMO"))
SYS = None                                    # Windows : tout est dans ce fichier ; Mac et Linux ont le leur
if not WINDOWS and not DEMO:
    if sys.platform == "darwin":
        import systeme_mac as SYS
    else:
        import systeme_linux as SYS
SANS_FENETRE = 0x08000000 if WINDOWS else 0
log = logging.getLogger("panneau")

DEFAUTS = {"port": 8765, "code": "", "secret": "", "dossier_monteur": r"C:\TIKTOK_AUTOMATION", "capteurs_port": 8085, "capteurs_mdp": ""}


class SansRepetition(logging.Filter):
    """Le telephone interroge le PC toutes les 2 s : sans cela, un seul probleme remplirait le journal."""

    def __init__(self):
        super().__init__()
        self.vus = {}

    def filter(self, r):
        if r.levelno < logging.WARNING:
            return True
        t, cle = time.monotonic(), r.getMessage()
        if t - self.vus.get(cle, -1e9) < 600:
            return False
        if len(self.vus) > 200:
            self.vus.clear()
        self.vus[cle] = t
        return True


# ------------------------------------------------------------------ reglages
def ecrire_json(chemin, donnees):
    """Ecriture en une fois : jamais de fichier a moitie ecrit. Windows refuse si le fichier est lu au meme instant : on insiste."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(chemin), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(donnees, f, ensure_ascii=False, indent=1)
    for essai in range(20):
        try:
            os.replace(tmp, chemin)
            return
        except PermissionError:
            time.sleep(0.05)
    os.unlink(tmp)
    raise OSError("fichier occupe : %s" % os.path.basename(chemin))


def charger_reglages():
    chemin = os.path.join(DONNEES, "reglages.json")
    r = dict(DEFAUTS)
    if os.path.exists(chemin):
        with open(chemin, encoding="utf-8-sig") as f:
            r.update(json.load(f))
    r["code"] = str(r["code"])
    if not r["code"] or not r["secret"] or not r["capteurs_mdp"]:
        r["capteurs_mdp"] = r["capteurs_mdp"] or secrets.token_hex(16)
        r["code"] = r["code"] or "%06d" % secrets.randbelow(10 ** 6)
        r["secret"] = r["secret"] or secrets.token_hex(32)
        ecrire_json(chemin, r)
    return r


# ------------------------------------------------------------------ son
class Son:
    """Toutes les commandes audio passent par un seul fil (exigence de Windows). Le peripherique par defaut est relu a chaque fois :
    brancher un casque suffit pour que le curseur le suive."""

    def __init__(self):
        self.demo, self.cache_appli = {"volume": 42, "muet": False}, (None, 0, [])
        self.nommer = lambda exe, pid: os.path.splitext(exe)[0]             # remplace par le vrai nom de l'appli
        self.demo_applis = [{"id": a, "nom": n, "volume": v, "muet": False, "joue": j} for a, n, v, j in (("rallye.exe", "Turbo Rallye", 100, True), ("discord.exe", "Discord", 80, True), ("spotify.exe", "Spotify", 45, True), ("chrome.exe", "Google Chrome", 100, False))]
        self.demo_micro, self.demo_sortie, self.micros_muets, self.nom_sortie = False, "casque", set(), (-1e9, None)
        self.fil = concurrent.futures.ThreadPoolExecutor(1, initializer=self._init)

    @staticmethod
    def _init():
        if WINDOWS:
            import comtypes
            try:
                comtypes.CoInitialize()
            except OSError:
                pass

    @staticmethod
    def _sortie():
        import comtypes
        from pycaw.api.endpointvolume import IAudioEndpointVolume
        from pycaw.api.mmdeviceapi import IMMDeviceEnumerator
        from pycaw.constants import CLSID_MMDeviceEnumerator
        enum = comtypes.CoCreateInstance(CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, comtypes.CLSCTX_INPROC_SERVER)
        dev = enum.GetDefaultAudioEndpoint(0, 1)
        return dev.Activate(IAudioEndpointVolume._iid_, comtypes.CLSCTX_ALL, None).QueryInterface(IAudioEndpointVolume)

    def _lire(self):
        if DEMO:
            return dict(self.demo, sortie=next(x["nom"] for x in self._sorties() if x["actuelle"]))
        s = self._sortie()
        if time.monotonic() - self.nom_sortie[0] > 6:
            try:
                self.nom_sortie = time.monotonic(), next((x["nom"] for x in self._sorties() if x["actuelle"]), None)
            except Exception as e:                                         # le volume marche quand meme
                log.warning("sorties audio illisibles : %r", e)
                self.nom_sortie = time.monotonic() + 60, None
        return {"volume": round(s.GetMasterVolumeLevelScalar() * 100), "muet": bool(s.GetMute()), "sortie": self.nom_sortie[1]}

    def _regler(self, volume, muet):
        if DEMO:
            if volume is not None:
                self.demo["volume"] = volume
            if muet is not None:
                self.demo["muet"] = muet
            return dict(self.demo)
        s = self._sortie()
        if volume is not None:
            s.SetMasterVolumeLevelScalar(volume / 100.0, None)
        if muet is not None:
            s.SetMute(1 if muet else 0, None)
        return self._lire()

    def lire(self):
        try:
            return self.fil.submit(self._lire).result(5)
        except Exception as e:
            log.warning("son illisible : %s", e)
            return None

    def regler(self, volume=None, muet=None):
        return self.fil.submit(self._regler, volume, muet).result(5)

    # ---- sorties audio et micros
    @staticmethod
    def _appareils(sens):
        """[(numero, nom, appareil)] des appareils branches : 0 = sorties, 1 = micros ; et le numero de celui par defaut."""
        import comtypes
        from pycaw.api.mmdeviceapi import IMMDeviceEnumerator
        from pycaw.constants import CLSID_MMDeviceEnumerator
        from pycaw.utils import AudioUtilities
        enum = comtypes.CoCreateInstance(CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, comtypes.CLSCTX_INPROC_SERVER)
        liste, out = enum.EnumAudioEndpoints(sens, 1), []
        for i in range(liste.GetCount()):
            d = liste.Item(i)
            out.append((d.GetId(), AudioUtilities.CreateDevice(d).FriendlyName or "Appareil %d" % (i + 1), d))
        try:
            defaut = enum.GetDefaultAudioEndpoint(sens, 1).GetId()
        except comtypes.COMError:                                          # aucun appareil
            defaut = None
        return out, defaut

    def _sorties(self):
        if DEMO:
            return [{"id": i, "nom": n, "actuelle": i == self.demo_sortie} for i, n in (("casque", "Casque (Audio USB)"), ("enceintes", "Haut-parleurs (Audio intégré)"), ("ecran", "Écran (Audio HDMI)"))]
        l, d = self._appareils(0)
        return [{"id": i, "nom": n, "actuelle": i == d} for i, n, _ in l]

    def sorties(self):
        return self.fil.submit(self._sorties).result(6)

    def _choisir_sortie(self, id_):
        if id_ not in [x["id"] for x in self._sorties()]:
            return None
        if DEMO:
            self.demo_sortie = id_
        else:
            from pycaw.constants import ERole
            from pycaw.utils import AudioUtilities
            AudioUtilities.SetDefaultDevice(id_, list(ERole)[:3])          # sons, musique et appels
            self.nom_sortie = -1e9, None
        return self._sorties()

    def choisir_sortie(self, id_):
        """La nouvelle liste, ou None si cet appareil n'est plus branche."""
        return self.fil.submit(self._choisir_sortie, id_).result(8)

    def _micro(self, muet):
        if DEMO:
            self.demo_micro = self.demo_micro if muet is None else muet
            return {"muet": self.demo_micro, "nombre": 2}
        import comtypes
        from pycaw.api.endpointvolume import IAudioEndpointVolume
        l = [(i, d.Activate(IAudioEndpointVolume._iid_, comtypes.CLSCTX_ALL, None).QueryInterface(IAudioEndpointVolume)) for i, _, d in self._appareils(1)[0]]
        if not l:
            return None
        etats = {i: bool(v.GetMute()) for i, v in l}
        if muet is not None:
            if muet and not all(etats.values()):
                self.micros_muets = {i for i, m in etats.items() if m}      # deja coupes avant nous : ils le resteront
            garder = self.micros_muets if not muet and len(self.micros_muets) < len(l) else set()
            for i, v in l:
                if muet or i not in garder:
                    v.SetMute(1 if muet else 0, None)
            return {"muet": muet, "nombre": len(l)}
        reste = [m for i, m in etats.items() if i not in self.micros_muets] or list(etats.values())
        return {"muet": all(reste), "nombre": len(l)}

    def micro(self, muet=None):
        """Coupe ou remet TOUS les micros du PC : l'appli qui ecoute n'a pas d'importance. None s'il n'y en a pas."""
        try:
            return self.fil.submit(self._micro, muet).result(6)
        except Exception as e:
            log.warning("micro : %r", e)
            return None

    # ---- son d'une seule appli (comme le melangeur de volume de Windows)
    @staticmethod
    def _sessions():
        """[(programme, commande du son, numero du programme, etat)] sur TOUTES les sorties audio : une appli peut jouer ailleurs que sur la sortie par defaut."""
        import comtypes
        from pycaw.api.audioclient import ISimpleAudioVolume
        from pycaw.api.audiopolicy import IAudioSessionControl2, IAudioSessionManager2
        from pycaw.api.mmdeviceapi import IMMDeviceEnumerator
        from pycaw.constants import CLSID_MMDeviceEnumerator
        enum = comtypes.CoCreateInstance(CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, comtypes.CLSCTX_INPROC_SERVER)
        sorties, out = enum.EnumAudioEndpoints(0, 1), []
        for i in range(sorties.GetCount()):
            try:
                m = sorties.Item(i).Activate(IAudioSessionManager2._iid_, comtypes.CLSCTX_ALL, None).QueryInterface(IAudioSessionManager2)
                liste = m.GetSessionEnumerator()
                for j in range(liste.GetCount()):
                    c = liste.GetSession(j)
                    try:
                        pid = c.QueryInterface(IAudioSessionControl2).GetProcessId()
                        out.append((psutil.Process(pid).name(), c.QueryInterface(ISimpleAudioVolume), pid, c.GetState()))
                    except (psutil.Error, comtypes.COMError, ValueError):
                        pass
            except comtypes.COMError:
                pass
        return out

    def _applis(self):
        return [(n, v) for n, v, _, _ in self._sessions()]

    def _volumes(self):
        if DEMO:
            return [dict(x) for x in self.demo_applis]
        out = {}
        for exe, v, pid, etat in self._sessions():
            if not pid or etat == 2:                                       # sons de Windows, ou appli fermee
                continue
            x = out.setdefault(exe.lower(), {"id": exe.lower(), "nom": self.nommer(exe, pid)[:40], "volume": 0, "muet": True, "joue": False})
            x["volume"], x["muet"], x["joue"] = max(x["volume"], round(v.GetMasterVolume() * 100)), x["muet"] and bool(v.GetMute()), x["joue"] or etat == 1
        return sorted(out.values(), key=lambda x: (not x["joue"], x["nom"].lower()))

    def volumes(self):
        """Les applis qui ont un son, celles qu'on entend d'abord."""
        return self.fil.submit(self._volumes).result(6)

    def _regler_appli(self, id_, volume, muet):
        if DEMO:
            l = [x for x in self.demo_applis if x["id"] == id_]
            for x in l:
                x.update({k: v for k, v in (("volume", volume), ("muet", muet)) if v is not None})
            return bool(l)
        # un curseur qu'on fait glisser envoie beaucoup d'ordres : on ne cherche l'appli dans Windows qu'une fois toutes les 3 secondes
        if self.cache_appli[0] == id_ and time.monotonic() - self.cache_appli[1] < 3:
            l = self.cache_appli[2]
        else:
            l = [v for exe, v, pid, etat in self._sessions() if pid and etat != 2 and exe.lower() == id_]
            self.cache_appli = id_, time.monotonic(), l
        for v in l:
            if volume is not None:
                v.SetMasterVolume(volume / 100.0, None)
            if muet is not None:
                v.SetMute(1 if muet else 0, None)
        return bool(l)

    def regler_appli(self, id_, volume=None, muet=None):
        return self.fil.submit(self._regler_appli, id_, volume, muet).result(6)

    def _muets(self):
        r = {}
        for nom, v in self._applis():
            r[nom] = r.get(nom, True) and bool(v.GetMute())
        return r

    def _couper(self, appli, muet):
        touches, autres = [], []
        for nom, v in self._applis():
            if meme_programme(appli, nom):
                v.SetMute(1 if muet else 0, None)
                touches.append(nom)
            else:
                autres.append(nom)
        log.info("muet=%s pour %s : %s%s", muet, appli, touches or "aucun son trouve", "" if touches else " parmi %s" % autres)
        return bool(touches)

    def muets(self):
        try:
            return self.fil.submit(self._muets).result(5)
        except Exception as e:
            log.warning("son des applis illisible : %r", e)
            return {}

    def couper(self, appli, muet):
        return self.fil.submit(self._couper, appli, muet).result(5)


# ------------------------------------------------------------------ carte mere et processeur
class Capteurs:
    """Windows ne donne pas ces temperatures. On les demande a LibreHardwareMonitor, un logiciel gratuit installe par 6_CARTE_MERE_INSTALLER,
    qui les publie sur ce PC seulement (adresse 127.0.0.1, avec mot de passe)."""

    CARTE = ("system", "motherboard", "mainboard", "system #1", "chipset", "pch", "pch chip", "vrm mos", "mos", "vrm", "temperature #1", "temperature #2")
    PROC = ("core (tctl/tdie)", "core (tctl)", "core (tdie)", "cpu package", "package", "core average")

    def __init__(self, r):
        self.url, self.r = "http://127.0.0.1:%d/data.json" % r["capteurs_port"], r
        self.verrou, self.t, self.v, self.dit = threading.Lock(), -1e9, [], None

    def demander(self):
        """LibreHardwareMonitor 0.9.6 a un defaut : a chaque arret, il remplace son mot de passe par l'empreinte de celui-ci. Le bon mot de
        passe est donc l'empreinte de l'empreinte... autant de fois qu'il a redemarre. On repart du dernier rang connu et on avance."""
        depart = int(self.r.get("capteurs_rang", 1))
        mdp, rangs = self.r["capteurs_mdp"], []
        for i in range(depart + 60):
            rangs.append(mdp)
            mdp = hashlib.sha256(mdp.encode()).hexdigest()
        for i in list(range(depart, depart + 60)) + list(range(depart)):
            q = urllib.request.Request(self.url, headers={"Authorization": "Basic " + base64.b64encode(("panneau:" + rangs[i]).encode()).decode()})
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q, timeout=2) as f:
                    d = json.load(f)
            except urllib.error.HTTPError as e:
                if e.code != 401:
                    raise
                continue
            if i != depart:
                self.r["capteurs_rang"] = i
                ecrire_json(os.path.join(DONNEES, "reglages.json"), self.r)
            return d
        raise PermissionError("LibreHardwareMonitor refuse le mot de passe : relance 6_CARTE_MERE_INSTALLER")

    @classmethod
    def choisir(cls, racine):
        """Une carte mere a souvent plusieurs capteurs : on garde celui qui represente le mieux l'ensemble."""
        carte, proc, pile = {}, {}, [racine]
        while pile:
            n = pile.pop()
            pile += n.get("Children") or []
            m = re.match(r"\s*(-?\d+(?:[.,]\d+)?)\s*°?\s*([CF])", str(n.get("Value") or ""))
            if n.get("Type") != "Temperature" or not m:
                continue
            t = float(m[1].replace(",", "."))
            t = (t - 32) / 1.8 if m[2] == "F" else t
            if not 5 < t < 115:                              # capteur non branche : 0, -128 ou 127
                continue
            nom, id_ = str(n.get("Text", "")).strip().lower(), str(n.get("SensorId", "")).lower()
            if id_.startswith(("/amdcpu", "/intelcpu")):
                proc[nom] = t
            elif id_.startswith(("/lpc", "/motherboard", "/ec")):
                carte[nom] = t
        out = []
        t = next((carte[n] for n in cls.CARTE if n in carte), None) or next((v for n, v in sorted(carte.items()) if "cpu" not in n and "peci" not in n), None)
        if t:
            out.append({"nom": "Carte mère", "temp": round(t)})
        t = next((proc[n] for n in cls.PROC if n in proc), None) or (max(proc.values()) if proc else None)
        if t:
            out.append({"nom": "Processeur", "temp": round(t)})
        return out, carte

    def lire(self):
        if DEMO:
            return [{"nom": "Carte mère", "temp": 38}, {"nom": "Processeur", "temp": 52}]
        with self.verrou:
            if time.monotonic() - self.t < (2.5 if self.v else 20):
                return self.v
            try:
                if SYS:
                    self.v = SYS.capteurs()
                else:
                    self.v, vus = self.choisir(self.demander())
                    if self.dit != sorted(vus):
                        self.dit = sorted(vus)
                        log.info("capteurs de la carte mere : %s ; affiche : %s", {k: round(v) for k, v in vus.items()}, self.v)
            except PermissionError as e:
                log.warning("%s", e)
                self.v = []
            except OSError:                                  # pas installe, ou pas encore demarre
                self.v = []
            except Exception as e:
                log.warning("capteurs illisibles : %r", e)
                self.v = []
            self.t = time.monotonic()
            return self.v


# ------------------------------------------------------------------ mesures
class Mesures:
    """Calculees seulement quand le telephone les demande : rien ne tourne pendant que le panneau est ferme."""

    def __init__(self):
        self.verrou_gpu, self.verrou_taches = threading.Lock(), threading.Lock()
        self.gpu_t, self.gpu_v = 0, None
        self.taches_t, self.taches_v = 0, None
        self.noms = {}
        psutil.cpu_percent(None)

    def gpu(self):
        with self.verrou_gpu:
            if time.monotonic() - self.gpu_t < (1.8 if self.gpu_v or not self.gpu_t else 60):
                return self.gpu_v
            if WINDOWS and not self.gpu_t:           # verifie une fois la lecture "toutes marques" en la comparant a NVIDIA
                log.info("temperature toutes marques : %s ; lecture normale : %s", gpu_windows(), self._gpu())
            self.gpu_v = self._gpu()
            self.gpu_t = time.monotonic()
            return self.gpu_v

    @staticmethod
    def _gpu():
        if DEMO:
            return {"nom": "RTX 5060", "temp": 47, "charge": 12}
        try:
            r = subprocess.run(["nvidia-smi", "--query-gpu=name,temperature.gpu,utilization.gpu", "--format=csv,noheader,nounits"],
                               capture_output=True, text=True, timeout=4, creationflags=SANS_FENETRE)
            nom, temp, charge = [x.strip() for x in r.stdout.strip().splitlines()[0].split(",")]
            nom = nom.replace("NVIDIA", "").replace("GeForce", "").strip()
            return {"nom": nom, "temp": int(temp), "charge": int(charge) if charge.isdigit() else None}
        except Exception:                                # pas de carte NVIDIA : AMD, Intel, Apple...
            return gpu_windows() if WINDOWS else SYS.temperature()

    def _nom(self, fichier, pid):
        """'chrome.exe' -> 'Google Chrome' (description inscrite dans le programme), sinon le nom sans .exe."""
        if fichier in self.noms:
            return self.noms[fichier]
        nom = fichier[:-4] if fichier.lower().endswith(".exe") else fichier
        if WINDOWS:
            try:
                nom = re.sub(r"\.exe$", "", description(psutil.Process(pid).exe()) or nom, flags=re.I)
            except Exception:
                pass
        self.noms[fichier] = nom
        return nom

    def taches(self):
        with self.verrou_taches:
            if self.taches_v is not None and time.monotonic() - self.taches_t < 5:
                return self.taches_v
            premiere = self.taches_v is None
            if premiere:                                     # la charge se mesure entre deux passages
                for _ in psutil.process_iter(["cpu_percent"]):
                    pass
                time.sleep(0.4)
            fenetres = fenetres_ouvertes()
            groupes = {}
            for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"] + (["exe"] if SYS else [])):
                i = p.info
                appli = SYS.appli_de(i) if SYS else None     # Mac et Linux : l'appli a laquelle appartient ce programme
                if not i["name"] or i["pid"] == 0 or i["name"] == "System Idle Process":
                    continue
                g = groupes.setdefault(appli or i["name"], {"pid": i["pid"], "cpu": 0.0, "mem": 0, "appli": False})
                g["cpu"] += i["cpu_percent"] or 0
                g["mem"] += i["memory_info"].rss if i["memory_info"] else 0
                g["appli"] = g["appli"] or bool(appli) or i["pid"] in fenetres and (i["name"] or "").lower() != "applicationframehost.exe"
            n = psutil.cpu_count() or 1
            brut = sorted(groupes.items(), key=lambda x: (-x[1]["cpu"], -x[1]["mem"]))
            garder = [x for k, x in enumerate(brut) if k < 40 or x[1]["appli"]]
            noms = {}
            for k, g in garder:                              # deux programmes de meme nom = une seule ligne
                x = noms.setdefault(self._nom(k, g["pid"]), {"cpu": 0, "mem": 0, "appli": False})
                x["cpu"], x["mem"], x["appli"] = x["cpu"] + g["cpu"], x["mem"] + g["mem"], x["appli"] or g["appli"]
            liste = [{"nom": k, "cpu": min(100, round(x["cpu"] / n)), "mem": round(x["mem"] / 1048576), "appli": x["appli"]} for k, x in noms.items()]
            liste.sort(key=lambda x: (-x["cpu"], -x["mem"]))
            self.taches_v = [x for k, x in enumerate(liste) if k < 25 or x["appli"]]
            self.taches_t = time.monotonic()
            return self.taches_v


def gpu_windows():
    """Temperature de n'importe quelle carte graphique (AMD, Intel, NVIDIA) : la valeur que montre le Gestionnaire des taches."""
    import ctypes
    from ctypes import wintypes as w

    class CARTE(ctypes.Structure):
        _fields_ = [("h", w.UINT), ("luid", w.DWORD * 2), ("sources", w.ULONG), ("precis", w.BOOL)]

    class LISTE(ctypes.Structure):
        _fields_ = [("n", w.ULONG), ("cartes", ctypes.c_void_p)]

    class DEMANDE(ctypes.Structure):
        _fields_ = [("h", w.UINT), ("type", w.UINT), ("p", ctypes.c_void_p), ("taille", w.UINT)]

    class PERF(ctypes.Structure):
        _fields_ = [("indice", w.UINT), ("memoire", ctypes.c_ulonglong * 5), ("ventilateur", w.ULONG), ("puissance", w.ULONG), ("temp", w.ULONG), ("etat", ctypes.c_ubyte)]

    class NOMS(ctypes.Structure):
        _fields_ = [(n, ctypes.c_wchar * 260) for n in ("carte", "bios", "dac", "puce")]

    try:
        g = ctypes.WinDLL("gdi32")
        tab = (CARTE * 16)()
        liste = LISTE(16, ctypes.cast(tab, ctypes.c_void_p))
        if g.D3DKMTEnumAdapters2(ctypes.byref(liste)):
            return None
        trouvees = []
        for c in tab[:liste.n]:
            try:
                perf, noms = PERF(), NOMS()
                q = DEMANDE(c.h, 62, ctypes.cast(ctypes.byref(perf), ctypes.c_void_p), ctypes.sizeof(perf))
                if g.D3DKMTQueryAdapterInfo(ctypes.byref(q)) == 0 and 50 < perf.temp < 1500:      # en dixiemes de degre
                    q = DEMANDE(c.h, 8, ctypes.cast(ctypes.byref(noms), ctypes.c_void_p), ctypes.sizeof(noms))
                    g.D3DKMTQueryAdapterInfo(ctypes.byref(q))
                    trouvees.append((perf.ventilateur > 0, perf.temp, noms.carte))
            finally:
                g.D3DKMTCloseAdapter(ctypes.byref(w.UINT(c.h)))
        if not trouvees:
            return None
        _, temp, nom = max(trouvees)
        for mot in ("NVIDIA", "GeForce", "AMD", "Radeon(TM)", "(TM)", "(R)", "Intel"):
            nom = nom.replace(mot, "")
        return {"nom": " ".join(nom.split()) or "Carte graphique", "temp": round(temp / 10), "charge": None}
    except Exception as e:
        log.warning("carte graphique illisible : %r", e)
        return None


def fenetres_ouvertes():
    """{numero de programme: [titres]} pour les vraies fenetres ouvertes (= ce que tu vois dans la barre des taches)."""
    if not WINDOWS:
        return {os.getpid(): ["Mix lofi - YouTube - Google Chrome"]} if DEMO else {}
    import ctypes
    from ctypes import wintypes
    u, dwm = ctypes.WinDLL("user32"), ctypes.WinDLL("dwmapi")
    u.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    dwm.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    pids = {}

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def voir(h, _):
        if u.IsWindowVisible(h) and u.GetWindowTextLengthW(h) and not u.GetWindowLongW(h, -20) & 0x80:
            cache = wintypes.DWORD()
            dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(cache), 4)
            if not cache.value:
                pid = wintypes.DWORD()
                u.GetWindowThreadProcessId(h, ctypes.byref(pid))
                t = ctypes.create_unicode_buffer(400)
                u.GetWindowTextW(h, t, 400)
                pids.setdefault(pid.value, []).append(t.value)
        return True

    u.EnumWindows(voir, 0)
    return pids


# ------------------------------------------------------------------ musique et videos
class AppleMusic:
    """Apple Music refuse les demandes de Windows pour avancer, melanger ou repeter. On agit donc sur ses propres boutons, par l'acces prevu
    pour les lecteurs d'ecran : la souris ne bouge pas et sa fenetre ne passe pas devant. Il faut que sa fenetre existe (reduite, ca va)."""

    ID, PLAGE, BASCULE, APPUI = 30011, 10003, 10015, 10000

    def __init__(self):
        self.fil = concurrent.futures.ThreadPoolExecutor(1, initializer=self._init)
        self.uia = self.mod = None
        self.elements, self.fenetre = {}, None
        self.connu, self.lu_t, self.en_cours, self.vu = {}, 0, False, None

    @staticmethod
    def _init():
        if WINDOWS:
            import comtypes
            try:
                comtypes.CoInitializeEx(0)
            except OSError:
                pass

    def _ouvrir(self):
        if self.uia is None:
            import comtypes
            import comtypes.client
            self.mod = comtypes.client.GetModule("UIAutomationCore.dll")
            try:
                self.uia = comtypes.CoCreateInstance(comtypes.GUID("{e22ad333-b25f-460c-83d0-0581107395c9}"), self.mod.IUIAutomation2, comtypes.CLSCTX_INPROC_SERVER)
                self.uia.ConnectionTimeout = self.uia.TransactionTimeout = 2000       # une appli bloquee ne bloque pas le panneau
            except (OSError, AttributeError):
                self.uia = comtypes.CoCreateInstance(comtypes.GUID("{ff48dba4-60ef-4201-aa87-54103eef594e}"), self.mod.IUIAutomation, comtypes.CLSCTX_INPROC_SERVER)

    @staticmethod
    def _fenetres():
        import ctypes
        from ctypes import wintypes
        pids = {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == "applemusic.exe"}
        u, out = ctypes.WinDLL("user32"), []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def voir(h, _):
            pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(h, ctypes.byref(pid))
            if pid.value in pids and u.IsWindowVisible(h) and u.GetWindowTextLengthW(h):
                out.append(h)
            return True

        if pids:
            u.EnumWindows(voir, 0)
        return out

    def _trouver(self, *ids):
        """Cherche dans la barre de lecture d'abord (rapide), puis dans toute la fenetre. Les elements trouves sont gardes."""
        for i in ids:
            if i in self.elements:
                return self.elements[i]
        self._ouvrir()
        for h in self._fenetres():
            racine = self.uia.ElementFromHandle(h)
            barre = racine.FindFirst(4, self.uia.CreatePropertyCondition(self.ID, "TransportBar"))
            for zone in ([barre] if barre else []) + [racine]:
                for i in ids:
                    e = zone.FindFirst(4, self.uia.CreatePropertyCondition(self.ID, i))
                    if e:
                        self.elements[i] = e
                        return e
        return None

    def _motif(self, e, numero, interface):
        m = e.GetCurrentPattern(numero) if e else None
        return m.QueryInterface(getattr(self.mod, interface)) if m else None

    def _repete(self):
        e = self._trouver("RepeatButton")
        if not e:
            return None
        m = self._motif(e, self.BASCULE, "IUIAutomationTogglePattern")
        n = (e.CurrentName or "").lower()
        if n.startswith(("do not", "ne pas")):
            return "non"
        if "all" in n.split() or "tout" in n or "tous" in n:
            return "liste"
        if n.split()[-1:] and n.split()[-1] in ("one", "un", "une", "titre", "morceau"):
            return "titre"
        return ("non", "liste", "titre")[m.CurrentToggleState] if m else None

    def _lire(self):
        plage = self._motif(self._trouver("LCDScrubber", "Scrubber"), self.PLAGE, "IUIAutomationRangeValuePattern")
        alea = self._motif(self._trouver("ShuffleButton"), self.BASCULE, "IUIAutomationTogglePattern")
        return {"avancer": bool(plage and plage.CurrentMaximum > 0), "aleatoire": alea.CurrentToggleState == 1 if alea else None,
                "repeter": self._repete(), "precedent": bool(self._trouver("TransportControl_SkipBack"))}

    def _essayer(self, f, *args):
        """Apple Music reconstruit parfois sa fenetre : les elements gardes ne valent alors plus rien, on les recherche une fois."""
        for essai in (1, 2):
            try:
                return f(*args)
            except Exception:
                self.elements = {}
                if essai == 2:
                    raise

    def _rafraichir(self):
        try:
            self.connu = self._essayer(self._lire)
        except Exception as e:
            self.connu = {}
            log.info("fenetre d'Apple Music illisible : %r", e)
        if self.connu != self.vu:
            self.vu = dict(self.connu)
            log.info("Apple Music : %s", self.connu)
        self.lu_t, self.en_cours = time.monotonic(), False

    def etat(self):
        """Reponse immediate avec le dernier etat connu ; la lecture se fait a cote, au plus toutes les 4 s."""
        if not self.en_cours and time.monotonic() - self.lu_t > 4 or not self.lu_t and not self.en_cours:
            self.en_cours = True
            self.fil.submit(self._rafraichir)
        return self.connu

    def _agir(self, action, valeur, duree):
        if action == "position":
            p = self._motif(self._trouver("LCDScrubber", "Scrubber"), self.PLAGE, "IUIAutomationRangeValuePattern")
            if not p or not duree or p.CurrentMaximum <= 0:
                return False
            avant, fin = p.CurrentValue, p.CurrentMaximum
            p.SetValue(min(fin, max(0, valeur / duree * fin)))              # proportion : juste, que la barre compte en secondes ou en %
            log.info("Apple Music : barre de %.1f a %.1f (demande %.1f s sur %.1f s, maximum %.1f)", avant, p.CurrentValue, valeur, duree, fin)
            return True
        e = self._trouver({"aleatoire": "ShuffleButton", "repeter": "RepeatButton", "precedent": "TransportControl_SkipBack"}[action])
        bascule = self._motif(e, self.BASCULE, "IUIAutomationTogglePattern")
        if action == "aleatoire" and bascule and (bascule.CurrentToggleState == 1) == valeur:
            return True
        appui = self._motif(e, self.APPUI, "IUIAutomationInvokePattern")
        if bascule:
            bascule.Toggle()
        elif appui:
            appui.Invoke()
        else:
            return False
        return True

    def agir(self, action, valeur, duree):
        ok = self._essayer(self._agir, action, valeur, duree)
        if ok and action in ("aleatoire", "repeter"):
            time.sleep(0.2)
            self._rafraichir()
        return ok


class Musique:
    """Les lecteurs declares a Windows (ceux que commandent les touches multimedia du clavier) : Spotify, Deezer, Apple Music, navigateurs..."""

    def __init__(self, son):
        self.pochettes, self.vus, self.sites, self.son = {}, {}, {}, son
        self.apple = AppleMusic()
        self.refus, self.essais = set(), {}          # commandes qu'un lecteur annonce mais n'execute pas
        self.demo = [{"id": "Spotify.exe#0", "source": "Spotify", "genre": "musique", "titre": "Nuit sur le port", "artiste": "Les Marées", "joue": True, "suivant": True, "precedent": True,
                      "aleatoire": True, "repeter": "non", "position": 63, "duree": 214, "avancer": True, "muet": False, "programme": "Spotify", "pochette": None},
                     {"id": "Chrome#0", "source": "Netflix", "genre": "film", "titre": "La Dernière Écluse", "artiste": "", "joue": False, "suivant": False, "precedent": False,
                      "aleatoire": None, "repeter": None, "position": 3725, "duree": 7260, "avancer": True, "muet": False, "programme": "Chrome", "pochette": None},
                     {"id": "Firefox#0", "source": "Twitch", "genre": "direct", "titre": "Soirée ranked avec les potes", "artiste": "", "joue": True, "suivant": False, "precedent": False,
                      "aleatoire": None, "repeter": None, "position": None, "duree": None, "avancer": False, "muet": True, "programme": "Firefox", "pochette": None}]
        self.boucle = self.gestion = None
        if WINDOWS:
            self.boucle = asyncio.new_event_loop()
            threading.Thread(target=self._fil, daemon=True, name="musique").start()

    def _fil(self):
        try:
            from winrt.runtime import ApartmentType, init_apartment
            init_apartment(ApartmentType.MULTI_THREADED)
        except Exception as e:
            log.warning("commande de la musique indisponible : %r", e)
            self.boucle = None
            return
        asyncio.set_event_loop(self.boucle)
        self.boucle.run_forever()

    def _faire(self, co):
        f = asyncio.run_coroutine_threadsafe(co, self.boucle)
        try:
            return f.result(6)
        finally:
            f.cancel()

    async def _sessions(self):
        if self.gestion is None:
            from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as G
            self.gestion = await G.request_async()
        n, out = {}, []
        for s in self.gestion.get_sessions():
            a = s.source_app_user_model_id or ""
            n[a] = n.get(a, -1) + 1
            out.append(("%s#%d" % (a, n[a]), a, s))
        return out

    @staticmethod
    def _temps(s, info, joue):
        """(position, duree) en secondes. Le lecteur ne donne sa position que de temps en temps : on ajoute le temps ecoule depuis."""
        t = s.get_timeline_properties()
        debut, duree = t.start_time.total_seconds(), (t.end_time - t.start_time).total_seconds()
        if not 1 <= duree < 172800:                    # direct : pas de fin
            return None, None
        p = t.position.total_seconds() - debut
        if joue and t.last_updated_time.year > 2000:
            p += max(0, (datetime.datetime.now(datetime.timezone.utc) - t.last_updated_time).total_seconds()) * (info.playback_rate or 1)
        return round(max(0, min(p, duree)), 1), round(duree, 1)

    async def _lire(self, titres, muets):
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionPlaybackStatus as S
        out = []
        for id_, appli, s in await self._sessions():
            try:
                info, p = s.get_playback_info(), await s.try_get_media_properties_async()
                if p is None or info is None or info.playback_status in (S.CLOSED, S.STOPPED):
                    continue
                c, joue = info.controls, info.playback_status == S.PLAYING
                nav = nom_navigateur(appli)
                programme = nav or nom_lecteur(appli)
                source, titre, artiste = identifier(appli, p.title or "", p.artist or "", titres)
                if source == "Apple Music" and not nav:       # il ecrit "Artiste \u2014 Album" a la place de l'artiste
                    artiste = artiste.split(" \u2014 ")[0]
                if nav and source != nav:              # site reconnu : on s'en souvient quand l'onglet n'est plus affiche
                    self.sites[id_] = (p.title, source)
                elif self.sites.get(id_, ("",))[0] == p.title:
                    source = self.sites[id_][1]
                if not titre and not joue:
                    continue
                position = duree = type_w = None
                try:
                    position, duree = self._temps(s, info, joue)
                    type_w = info.playback_type
                except Exception as e:
                    log.info("duree illisible (%s) : %r", appli, e)
                son = [m for nom, m in muets.items() if meme_programme(appli, nom)]
                repete = info.auto_repeat_mode
                out.append({"id": id_, "source": source, "titre": titre or source, "artiste": artiste, "joue": joue,
                            "genre": genre_media(source, bool(nav), titre, artiste, p.album_title or "", duree, type_w),
                            "suivant": bool(c.is_next_enabled), "precedent": bool(c.is_previous_enabled),
                            "aleatoire": bool(info.is_shuffle_active) if c.is_shuffle_enabled and (appli, "aleatoire") not in self.refus else None,
                            "repeter": ("non", "titre", "liste")[int(repete or 0)] if c.is_repeat_enabled and (appli, "repeter") not in self.refus else None,
                            "position": position, "duree": duree, "avancer": bool(duree and c.is_playback_position_enabled) and source not in SANS_AVANCE and (appli, "position") not in self.refus,
                            "muet": all(son) if son else None, "programme": programme, "pochette": await self._pochette(id_, p)})
                if source == "Apple Music" and not nav:
                    a = self.apple.etat()
                    out[-1].update(avancer=bool(duree and a.get("avancer")), aleatoire=a.get("aleatoire"), repeter=a.get("repeter"),
                                   precedent=out[-1]["precedent"] or a.get("precedent", False))
            except Exception as e:                     # un lecteur qui se ferme au meme instant ne doit pas cacher les autres
                log.info("lecteur ignore (%s) : %s", appli, e)
        out.sort(key=lambda x: not x["joue"])
        return out

    async def _pochette(self, id_, p):
        """L'image arrive parfois apres le titre : on la relit pendant les premiers passages, puis on la garde."""
        morceau, (ancien, passages, cle) = (p.title, p.artist), self.vus.get(id_, (None, 0, None))
        if morceau != ancien:
            passages, cle = 0, None
        if passages < 4 and p.thumbnail is not None:
            try:
                from winrt.windows.storage.streams import Buffer, InputStreamOptions
                flux = await p.thumbnail.open_read_async()
                if 0 < flux.size < 4000000:
                    b = Buffer(flux.size)
                    await flux.read_async(b, b.capacity, InputStreamOptions.READ_AHEAD)
                    octets = bytes(memoryview(b))[:b.length]
                    t = type_image(octets)
                    if t:
                        cle = hashlib.sha1(octets).hexdigest()
                        self.pochettes[cle] = (t, octets)
                        while len(self.pochettes) > 8:
                            self.pochettes.pop(next(iter(self.pochettes)))
                flux.close()
            except Exception as e:
                log.info("pochette illisible : %s", e)
        if cle not in self.pochettes:
            cle, passages = None, min(passages, 2)
        self.vus[id_] = (morceau, passages + 1, cle)
        return cle

    def lire(self):
        if DEMO:
            return self.demo
        if not self.boucle:
            return []
        try:
            return self._faire(self._lire([t for l in fenetres_ouvertes().values() for t in l], self.son.muets()))
        except Exception as e:
            log.warning("musique illisible : %r", e)
            self.gestion = None                        # apres une mise en veille, la connexion a Windows peut etre perdue
            return []

    @staticmethod
    async def _attendre(vrai, duree=3.0):
        """Certains lecteurs repondent 'oui' sans rien faire : on regarde si le changement arrive vraiment."""
        fin = time.monotonic() + duree
        while True:
            if vrai():
                return True
            if time.monotonic() > fin:
                return False
            await asyncio.sleep(0.25)

    def _bilan(self, id_, action, ok):
        """Deux refus de suite : le bouton disparait pour ce lecteur, jusqu'au prochain demarrage du panneau."""
        cle = (id_.rsplit("#", 1)[0], action)
        self.essais[cle] = 0 if ok else self.essais.get(cle, 0) + 1
        if self.essais[cle] >= 2:
            self.refus.add(cle)
        if not ok:
            log.info("%s n'execute pas la commande %s (essai %d)", cle[0], action, self.essais[cle])
        return ok

    async def _agir(self, id_, action, valeur):
        for i, _, s in await self._sessions():
            if i != id_:
                continue
            if "applemusic" in i.lower() and action in ("position", "aleatoire", "repeter", "precedent"):
                duree = self._temps(s, s.get_playback_info(), False)[1] if action == "position" else None
                try:
                    ok = await asyncio.wait_for(self.boucle.run_in_executor(self.apple.fil, self.apple.agir, action, valeur, duree), 5)
                except Exception as e:
                    log.warning("Apple Music n'a pas obei (%s) : %r", action, e)
                    ok = False
                if ok or action != "precedent":
                    return ok
            if action == "position":
                t = s.get_timeline_properties()
                fin = min(t.end_time, t.max_seek_time) if t.max_seek_time > t.start_time else t.end_time
                cible = max(t.start_time, min(t.start_time + datetime.timedelta(seconds=valeur), fin))
                avant = self._temps(s, s.get_playback_info(), True)[0] or 0
                if not await s.try_change_playback_position_async(cible // datetime.timedelta(microseconds=1) * 10):
                    return self._bilan(i, action, False)
                if abs(avant - valeur) < 8:            # trop proche pour savoir si le lecteur a obei
                    return True

                def arrive():
                    p = self._temps(s, s.get_playback_info(), True)[0]
                    return p is None or abs(p - valeur) < abs(p - avant)
                return self._bilan(i, action, await self._attendre(arrive))
            if action == "aleatoire":
                await s.try_change_shuffle_active_async(bool(valeur))
                return self._bilan(i, action, await self._attendre(lambda: bool(s.get_playback_info().is_shuffle_active) == valeur))
            if action == "repeter":
                from winrt.windows.media import MediaPlaybackAutoRepeatMode as R
                voulu = {"non": R.NONE, "titre": R.TRACK, "liste": R.LIST}[valeur]
                await s.try_change_auto_repeat_mode_async(voulu)
                return self._bilan(i, action, await self._attendre(lambda: int(s.get_playback_info().auto_repeat_mode or 0) == int(voulu)))
            return bool(await {"lecture": s.try_toggle_play_pause_async, "suivant": s.try_skip_next_async, "precedent": s.try_skip_previous_async}[action]())
        return False

    def agir(self, id_, action, valeur=None):
        if DEMO:
            for d in self.demo:
                if d["id"] == id_:
                    if action == "lecture":
                        d["joue"] = not d["joue"]
                    elif action in d and valeur is not None:
                        d[action] = valeur
            return True
        if action == "muet":
            return self.son.couper(id_.rsplit("#", 1)[0], bool(valeur))
        return bool(self.boucle) and self._faire(self._agir(id_, action, valeur))


# ------------------------------------------------------------------ logos des applis
def bgra_en_png(brut, l, h):
    """Image brute de Windows (bleu, vert, rouge, transparence) -> PNG carre, sans le vide autour du dessin."""
    alpha = brut[3::4]
    if not any(alpha):                                   # anciennes icones sans transparence
        alpha = b"\xff" * (l * h)
    lignes = [y for y in range(h) if any(alpha[y * l:(y + 1) * l])]
    cols = [x for x in range(l) if any(alpha[x::l])]
    y0, y1, x0, x1 = lignes[0], lignes[-1] + 1, cols[0], cols[-1] + 1
    # Windows pose les petites icones au milieu d'un cadre presque transparent : on ne garde alors que l'icone
    fl = [y for y in range(h) if max(alpha[y * l:(y + 1) * l]) > 110]
    fc = [x for x in range(l) if max(alpha[x::l]) > 110]
    if fl and fc and max(fl[-1] - fl[0], fc[-1] - fc[0]) < 0.6 * max(y1 - y0, x1 - x0):
        y0, y1, x0, x1 = fl[0], fl[-1] + 1, fc[0], fc[-1] + 1
    c = max(y1 - y0, x1 - x0)
    dy, dx = (c - (y1 - y0)) // 2, (c - (x1 - x0)) // 2
    px = bytearray(c * c * 4)
    for y in range(y0, y1):
        for x in range(x0, x1):
            i = y * l + x
            a = alpha[i]
            if a:
                j = ((y - y0 + dy) * c + x - x0 + dx) * 4
                b, v, r = brut[i * 4], brut[i * 4 + 1], brut[i * 4 + 2]
                if a < 255:                              # Windows assombrit les bords transparents : on retablit la couleur
                    b, v, r = (min(255, n * 255 // a) for n in (b, v, r))
                px[j:j + 4] = bytes((r, v, b, a))
    donnees = b"".join(b"\0" + bytes(px[y * c * 4:(y + 1) * c * 4]) for y in range(c))

    def bloc(nom, d):
        return struct.pack(">I", len(d)) + nom + d + struct.pack(">I", zlib.crc32(nom + d))
    return b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", struct.pack(">IIBBBBB", c, c, 8, 6, 0, 0, 0)) + bloc(b"IDAT", zlib.compress(donnees)) + bloc(b"IEND", b"")


def logo_windows(chemin, taille=128):
    """Le logo que Windows affiche lui-meme : marche pour les programmes, les raccourcis de jeux et les applis du Microsoft Store."""
    import ctypes
    from ctypes import wintypes as w
    from comtypes import COMMETHOD, GUID, HRESULT, IUnknown

    class Fabrique(IUnknown):
        _iid_ = GUID("{bcc18b79-ba16-442f-80c4-8a59c30c463b}")            # IShellItemImageFactory
        _methods_ = [COMMETHOD([], HRESULT, "GetImage", (["in"], w.SIZE, "size"), (["in"], ctypes.c_int, "flags"), (["out"], ctypes.POINTER(w.HBITMAP), "phbm"))]

    class BITMAP(ctypes.Structure):
        _fields_ = [("t", w.LONG), ("l", w.LONG), ("h", w.LONG), ("o", w.LONG), ("p", w.WORD), ("b", w.WORD), ("bits", ctypes.c_void_p)]

    class ENTETE(ctypes.Structure):
        _fields_ = [("taille", w.DWORD), ("l", w.LONG), ("h", w.LONG), ("plans", w.WORD), ("bits", w.WORD), ("comp", w.DWORD), ("octets", w.DWORD),
                    ("ppx", w.LONG), ("ppy", w.LONG), ("util", w.DWORD), ("imp", w.DWORD), ("reste", w.DWORD * 4)]

    creer = ctypes.WinDLL("shell32").SHCreateItemFromParsingName
    creer.argtypes, creer.restype = [w.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.POINTER(Fabrique))], HRESULT
    gdi, user = ctypes.WinDLL("gdi32"), ctypes.WinDLL("user32")
    gdi.GetObjectW.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p]
    gdi.GetDIBits.argtypes = [w.HDC, w.HBITMAP, w.UINT, w.UINT, ctypes.c_void_p, ctypes.c_void_p, w.UINT]
    gdi.DeleteObject.argtypes = [w.HANDLE]
    user.GetDC.argtypes, user.GetDC.restype = [w.HWND], w.HDC
    user.ReleaseDC.argtypes = [w.HWND, w.HDC]

    f = ctypes.POINTER(Fabrique)()
    creer(chemin, None, ctypes.byref(Fabrique._iid_), ctypes.byref(f))
    image = f.GetImage(w.SIZE(taille, taille), 4)                         # 4 = le logo, jamais un apercu du contenu
    dc = user.GetDC(None)
    try:
        bm = BITMAP()
        if not gdi.GetObjectW(image, ctypes.sizeof(bm), ctypes.byref(bm)):
            raise OSError("image illisible")
        h = abs(bm.h)
        e = ENTETE(40, bm.l, -h, 1, 32, 0)
        tampon = ctypes.create_string_buffer(bm.l * h * 4)
        if gdi.GetDIBits(dc, image, 0, h, tampon, ctypes.byref(e), 0) != h:
            raise OSError("image incomplete")
        return bgra_en_png(tampon.raw, bm.l, h)
    finally:
        user.ReleaseDC(None, dc)
        gdi.DeleteObject(image)


class Logos:
    """Chaque logo est cherche une seule fois, puis garde dans le dossier 'logos'."""

    def __init__(self):
        self.dossier = os.path.join(DONNEES, "logos")
        self.fil = concurrent.futures.ThreadPoolExecutor(1, initializer=Son._init)
        self.absents = set()
        for f in glob.glob(os.path.join(self.dossier, "*.png")):          # logos de l'ancienne version, refaits plus nets
            if not f.endswith("-2.png"):
                try:
                    os.unlink(f)
                except OSError:
                    pass

    def _chercher(self, a, fichier):
        if os.path.exists(fichier):
            with open(fichier, "rb") as f:
                return f.read()
        if DEMO:
            n = sum(a["nom"].encode()) % 200
            png = bgra_en_png(b"".join(bytes((n, 90, 255 - n, 255)) if (x - 32) ** 2 + (y - 32) ** 2 < 500 else bytes(4) for y in range(64) for x in range(64)), 64, 64)
        elif SYS:
            png = SYS.logo(a["cible"])
        else:
            png = logo_windows(("shell:AppsFolder\\" if a["genre"] == "menu" else "") + a["cible"])
        os.makedirs(self.dossier, exist_ok=True)
        with open(fichier + ".tmp", "wb") as f:
            f.write(png)
        os.replace(fichier + ".tmp", fichier)
        return png

    def lire(self, a):
        if a["id"] in self.absents or not (WINDOWS or DEMO or SYS):
            return None
        try:
            return self.fil.submit(self._chercher, a, os.path.join(self.dossier, a["id"] + "-2.png")).result(20)
        except Exception as e:
            log.warning("logo introuvable (%s) : %r", a["nom"], e)
            if not isinstance(e, TimeoutError):
                self.absents.add(a["id"])
            return None


# ------------------------------------------------------------------ applis a lancer
class Applis:
    """Le telephone ne peut lancer QUE les applis choisies dans la liste trouvee sur le PC : il n'envoie qu'un identifiant, jamais un chemin."""

    MAX = 24

    def __init__(self):
        self.chemin = os.path.join(DONNEES, "applis.json")
        self.verrou = threading.Lock()
        self.trouvees = {}
        try:
            with open(self.chemin, encoding="utf-8-sig") as f:
                self.choisies = [a for a in json.load(f) if {"id", "nom", "genre", "cible"} <= set(a)]
        except FileNotFoundError:
            self.choisies = []
        except (ValueError, TypeError) as e:
            log.warning("applis.json illisible : %s", e)
            self.choisies = []

    @staticmethod
    def _menu_demarrer():
        """Tout le menu Demarrer, applis du Microsoft Store comprises."""
        if SYS:
            return SYS.applis()
        if DEMO:
            return [("Spotify", "a"), ("Discord", "b"), ("Steam", "c"), ("Rocket League", "d"), ("Google Chrome", "e"), ("OBS Studio", "f"), ("Désinstaller Truc", "g")]
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                            "[Console]::OutputEncoding=[Text.Encoding]::UTF8; ConvertTo-Json -Compress @(Get-StartApps | Select-Object Name,AppID)"],
                           capture_output=True, timeout=25, creationflags=SANS_FENETRE)
        d = json.loads(r.stdout.decode("utf-8", "replace").lstrip("\ufeff") or "[]")
        return [(a["Name"], a["AppID"]) for a in (d if isinstance(d, list) else [d]) if a.get("Name") and a.get("AppID")]

    @staticmethod
    def _bureau():
        """Raccourcis du Bureau et de ses dossiers (les jeux Epic et Steam y sont souvent)."""
        out = []
        for base in (os.environ.get("USERPROFILE"), os.environ.get("PUBLIC")):
            racine = os.path.join(base, "Desktop") if base else None
            if not racine or not os.path.isdir(racine):
                continue
            for d in [racine] + [e.path for e in os.scandir(racine) if e.is_dir()]:
                try:
                    out += [(os.path.splitext(e.name)[0], e.path) for e in os.scandir(d) if e.name.lower().endswith((".lnk", ".url"))]
                except OSError:
                    pass
        return out

    def catalogue(self):
        with self.verrou:
            t, noms = {}, set()
            for genre, source in (("menu", self._menu_demarrer), ("fichier", self._bureau)):
                try:
                    liste = source()
                except Exception as e:
                    log.warning("liste des applis (%s) : %s", genre, e)
                    continue
                for nom, cible in liste:
                    n = nom.strip().lower()
                    if n in noms or any(m in n for m in ("uninstall", "désinstall", "desinstall", " manual", "documentation", "readme", "module docs", "nouveautés de la dern")) or \
                            n in ("more...", "manual", "manuel") or n.startswith(("aide de ", "manuel de", "page d'accueil")) or \
                            cible.lower().startswith(("http:", "https:")) or cible.lower().endswith((".pdf", ".chm", ".htm", ".html", ".txt", ".rtf")):
                        continue
                    noms.add(n)
                    id_ = hashlib.sha1((genre + cible).encode()).hexdigest()[:16]
                    t[id_] = {"id": id_, "nom": nom.strip()[:80], "genre": genre, "cible": cible}
            self.trouvees = t
            choisies = {a["id"] for a in self.choisies}
            tout = list(t.values()) + [a for a in self.choisies if a["id"] not in t]
            return [{"id": a["id"], "nom": a["nom"], "choisie": a["id"] in choisies} for a in sorted(tout, key=lambda a: a["nom"].lower())]

    def liste(self):
        return [{"id": a["id"], "nom": a["nom"]} for a in self.choisies]

    def trouver(self, id_):
        return self.trouvees.get(id_) or next((a for a in self.choisies if a["id"] == id_), None)

    def choisir(self, ids):
        with self.verrou:
            connues = {a["id"]: a for a in self.choisies}
            connues.update(self.trouvees)
            self.choisies = [connues[i] for i in dict.fromkeys(ids) if i in connues][:self.MAX]
            ecrire_json(self.chemin, self.choisies)
        return self.liste()

    def lancer(self, id_):
        a = next((a for a in self.choisies if a["id"] == id_), None)
        if not a:
            return False
        self.demarrer(a)
        return True

    @staticmethod
    def demarrer(a):
        log.info("lancement : %s", a["nom"])
        if WINDOWS:
            if a["genre"] == "menu":
                subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + a["cible"]])
            else:
                os.startfile(a["cible"])
        elif SYS:
            SYS.lancer(a["cible"])


# ------------------------------------------------------------------ monteur TikTok
class Monteur:
    """Meme mecanisme que /pause sur Discord et Ctrl+Alt+P : l'etat est ecrit dans etat.json, le programme le relit toutes les 2 s."""

    def __init__(self, racine):
        self.racine = racine
        self.verrou = threading.Lock()
        self.lance_t = 0

    def _cfg(self, cle, defaut):
        try:
            with open(os.path.join(self.racine, "config.json"), encoding="utf-8-sig") as f:
                return os.path.join(self.racine, json.load(f).get(cle, defaut))
        except Exception:
            return os.path.join(self.racine, defaut)

    def _lire(self):
        for _ in range(5):
            try:
                with open(self._cfg("fichier_etat", "database/etat.json"), encoding="utf-8") as f:
                    return json.load(f)
            except FileNotFoundError:
                return {}
            except (OSError, ValueError):
                time.sleep(0.05)
        raise OSError("etat du monteur illisible")

    def _ecrire(self, **champs):
        d = self._lire()
        d.update(champs)
        d["maj"] = time.strftime("%Y-%m-%d %H:%M:%S")
        ecrire_json(self._cfg("fichier_etat", "database/etat.json"), d)

    def _tourne(self, d):
        """Le numero de programme note par le superviseur existe encore ET c'est bien lui (Windows reutilise les numeros)."""
        try:
            p = psutil.Process(int(d.get("superviseur_pid") or 0))
            return any(os.path.basename(a) == "main.py" for a in p.cmdline()) and \
                os.path.normcase(os.path.realpath(p.cwd())) == os.path.normcase(os.path.realpath(self.racine))
        except (psutil.Error, ValueError, OSError):
            return False

    def etat(self):
        if not os.path.isdir(self.racine):
            return None
        d = self._lire()
        e = d.get("etat", "ACTIF")
        clip = d.get("clip_en_cours")
        tourne = self._tourne(d)
        if not tourne:
            code = "demarrage" if time.monotonic() - self.lance_t < 25 and self.lance_t else "arrete"
        elif e == "ARRÊTÉ":
            code = "arret" if clip else "arrete"
        else:
            code = {"PAUSE JEU": "pause_jeu", "PAUSE MANUELLE": "pause"}.get(e, "actif")
        r = {"etat": code, "clip": clip if tourne else None, "reprise": None, "attente": None, "verifier": None, "erreur": None}
        if code == "pause" and d.get("reprise_a"):
            r["reprise"] = time.strftime("%H:%M", time.localtime(float(d["reprise_a"])))
        try:
            base = "file:" + self._cfg("base_de_donnees", "database/queue.db").replace("\\", "/").replace("?", "%3f").replace("#", "%23")
            c = sqlite3.connect(base + "?mode=ro", uri=True, timeout=2)
            try:
                n = dict(c.execute("SELECT statut, COUNT(*) FROM liens GROUP BY statut").fetchall())
            finally:
                c.close()
            r.update(attente=n.get("EN ATTENTE", 0), verifier=n.get("À VÉRIFIER", 0), erreur=n.get("ERREUR", 0))
        except sqlite3.Error as e2:
            log.warning("file du monteur illisible : %s", e2)
        return r

    def action(self, nom):
        with self.verrou:
            tourne = self._tourne(self._lire())
            if nom == "pause":
                self._ecrire(etat="PAUSE MANUELLE", reprise_a=None, raison_pause="demande depuis l'iPhone")
            elif nom == "stop":
                self._ecrire(etat="ARRÊTÉ", reprise_a=None, raison_pause="arrêt depuis l'iPhone")
            elif nom in ("reprendre", "demarrer"):
                self._ecrire(etat="ACTIF", reprise_a=None, raison_pause=None)
                if not tourne and time.monotonic() - self.lance_t > 25 or not tourne and not self.lance_t:
                    self.lance_t = time.monotonic()
                    self._lancer()
            else:
                raise ValueError("action inconnue")
        log.info("monteur : %s", nom)
        return self.etat()

    def _lancer(self):
        if WINDOWS:
            subprocess.Popen(["cmd", "/c", os.path.join(self.racine, "lancer.bat")], cwd=self.racine, creationflags=SANS_FENETRE)


# ------------------------------------------------------------------ acces
class Acces:
    """Code a 6 chiffres. 5 erreurs = 60 s d'attente. Changer le code dans reglages.json deconnecte tous les telephones."""

    def __init__(self, r):
        self.code = r["code"]
        self.jeton = hmac.new(r["secret"].encode(), b"v1:" + self.code.encode(), hashlib.sha256).hexdigest()
        self.verrou, self.echecs, self.bloque = threading.Lock(), {}, {}

    def ouvrir(self, ip, code):
        with self.verrou:
            reste = self.bloque.get(ip, 0) - time.monotonic()
            if reste > 0:
                return None, int(reste) + 1
            if hmac.compare_digest(str(code).encode(), self.code.encode()):
                self.echecs.pop(ip, None)
                return self.jeton, 0
            self.echecs[ip] = self.echecs.get(ip, 0) + 1
            if self.echecs[ip] >= 5:
                self.echecs[ip] = 0
                self.bloque[ip] = time.monotonic() + 60
                log.warning("5 codes faux depuis %s", ip)
                return None, 60
            return None, 0

    def valide(self, entete):
        return hmac.compare_digest((entete or "").encode(), ("Bearer " + self.jeton).encode())


def adresse_locale():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))          # n'envoie rien : demande seulement a Windows quelle carte reseau serait utilisee
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


class Annonces:
    """Une fois par jour, lit annonce.json sur la page GitHub du projet : {"version": "1.1.0", "banniere": {...}}. N'envoie rien sur l'utilisateur."""

    def __init__(self):
        self.banniere, self.version, self.discord = None, None, DISCORD
        if DEPOT:
            threading.Thread(target=self._fil, daemon=True).start()

    def lire(self, adresse="https://raw.githubusercontent.com/%s/main/annonce.json" % DEPOT):
        with urllib.request.urlopen(urllib.request.Request(adresse, headers={"User-Agent": "PanneauPC/" + VERSION}), timeout=10) as f:
            d = json.loads(f.read(20000))
        if not isinstance(d, dict):
            raise ValueError("annonce.json illisible")
        v = str(d.get("version") or "")
        plus = re.fullmatch(r"\d+(\.\d+){1,3}", v) and [int(x) for x in v.split(".")] > [int(x) for x in VERSION.split(".")]
        self.version = v if plus else None
        self.banniere = trier_banniere(d.get("banniere"))
        self.discord = trier_discord(d.get("discord")) or DISCORD

    def _fil(self):
        while True:
            try:
                self.lire()
                attente = 86400
            except Exception as e:
                log.info("annonces : %s", e)
                attente = 3600
            time.sleep(attente)


def trier_discord(l):
    """Seulement une vraie invitation Discord : ce bouton ne doit jamais mener ailleurs."""
    return l if isinstance(l, str) and re.fullmatch(r"https://discord\.gg/[A-Za-z0-9-]{2,40}", l) else ""


def infos_bug():
    """Ce que la personne peut coller dans son signalement : ni nom du PC, ni adresse, ni code, ni liste d'applis."""
    import platform
    nom = {"win32": "Windows", "darwin": "macOS"}.get(sys.platform, "Linux")
    if WINDOWS:
        b = sys.getwindowsversion().build
        v = "%s (%d)" % ("11" if b >= 22000 else "10", b)
    else:
        v = platform.mac_ver()[0] if sys.platform == "darwin" else platform.release()
    return "Panneau PC %s, %s %s" % (VERSION, nom, v)


def trier_banniere(b):
    if not isinstance(b, dict):
        return None
    t, n, l = (str(b.get(k) or "").strip() for k in ("texte", "bouton", "lien"))
    if not l.startswith("https://"):
        n = l = ""
    return {"texte": t[:90], "bouton": n[:18], "lien": l[:300]} if t else None


def lire_banniere():
    """Texte du bas de l'ecran, fourni avec le programme : un simple texte et un lien https, jamais de code venu d'Internet."""
    for dossier in (DONNEES, os.path.join(ICI, "web")):
        try:
            with open(os.path.join(dossier, "banniere.json"), encoding="utf-8-sig") as f:
                return trier_banniere(json.load(f))
        except FileNotFoundError:
            continue
        except (OSError, ValueError) as e:
            log.warning("banniere illisible : %s", e)
    return None


# ------------------------------------------------------------------ programme installe (Windows)
CLE_DEMARRAGE = r"Software\Microsoft\Windows\CurrentVersion\Run"


def demarre_avec_windows(oui=None):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CLE_DEMARRAGE) as k:
        if oui is True:
            winreg.SetValueEx(k, "Panneau PC", 0, winreg.REG_SZ, '"%s" --silencieux' % APPLI)
        elif oui is False:
            try:
                winreg.DeleteValue(k, "Panneau PC")
            except FileNotFoundError:
                pass
        try:
            return bool(winreg.QueryValueEx(k, "Panneau PC")[0])
        except FileNotFoundError:
            return False


def installer_capteurs(r, retirer=False):
    """Ouvre la fenetre d'installation ou de retrait ; Windows demande l'accord de l'utilisateur."""
    import ctypes
    compte = "%s\\%s" % (os.environ.get("USERDOMAIN", "."), os.environ.get("USERNAME", ""))
    ligne = '-NoProfile -ExecutionPolicy Bypass -File "%s" installer %s %d "%s"' % (
        os.path.join(ICI, "outils", "capteurs.ps1"), hashlib.sha256(r["capteurs_mdp"].encode()).hexdigest(), r["capteurs_port"], compte)
    if retirer:
        ligne = '-NoProfile -ExecutionPolicy Bypass -File "%s" retirer' % os.path.join(ICI, "outils", "capteurs.ps1")
    return ctypes.windll.shell32.ShellExecuteW(None, "runas", "powershell.exe", ligne, None, 1) > 32


def reprendre_ancienne():
    """La version "dossier" tourne ou existe : on arrete son serveur et, la premiere fois, on reprend son code et ses applis."""
    sources, anciens = [], []
    for p in psutil.process_iter(["pid", "cmdline"]):
        for a in p.info["cmdline"] or []:
            d = os.path.dirname(a)
            if p.pid != os.getpid() and os.path.basename(a).lower() == "panneau.py" and os.path.normcase(d) != os.path.normcase(ICI) and os.path.exists(os.path.join(d, "commun.py")):
                sources.append(d)
                anciens.append(p)
    tele = os.path.join(os.path.expanduser("~"), "Downloads", "panneau-iphone")
    sources += [os.path.join(tele, "panneau-iphone"), tele]
    if not os.path.exists(os.path.join(DONNEES, "reglages.json")):
        for d in sources:
            if os.path.exists(os.path.join(d, "reglages.json")):
                for f in ("applis.json", "widgets.json", "reglages.json"):           # reglages en dernier : sa presence veut dire que tout est repris
                    if os.path.exists(os.path.join(d, f)):
                        shutil.copyfile(os.path.join(d, f), os.path.join(DONNEES, f))
                log.info("reglages repris de %s", d)
                break
    for p in anciens:
        try:
            p.terminate()
        except psutil.Error:
            pass
    psutil.wait_procs(anciens, timeout=5)
    lien = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup\Panneau iPhone.lnk")
    if os.path.exists(lien):
        os.unlink(lien)
        demarre_avec_windows(True)


# ------------------------------------------------------------------ serveur
FICHIERS = {"/": ("page.html", "text/html; charset=utf-8"), "/langue.js": ("langue.js", "text/javascript; charset=utf-8"), "/icone.png": ("icone.png", "image/png"),
            "/icone-192.png": ("icone-192.png", "image/png"), "/icone-512.png": ("icone-512.png", "image/png"), "/icone-masque.png": ("icone-masque.png", "image/png"),
            "/manifest.json": ("manifest.json", "application/manifest+json")}


class Requete(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 20
    app = None

    def log_message(self, *a):
        pass

    def repondre(self, code, corps, type_="application/json; charset=utf-8"):
        if not isinstance(corps, bytes):
            corps = json.dumps(corps, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", type_)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(corps)

    def autorise(self):
        """Seulement le reseau de la maison, et seulement si la page est demandee par son adresse directe."""
        ip = ipaddress.ip_address(self.client_address[0])
        hote = (self.headers.get("Host") or "").rsplit(":", 1)[0].lower()
        nom = socket.gethostname().lower()
        ok = hote in ("localhost", nom, nom + ".local")
        if not ok:
            try:
                ok = ipaddress.ip_address(hote).is_private
            except ValueError:
                pass
        if ok and ip.is_private:
            return True
        self.close_connection = True
        self.repondre(403, {"erreur": "acces refuse"})
        return False

    def do_GET(self):
        self.traiter(self.get)

    def do_POST(self):
        self.traiter(self.post)

    def traiter(self, f):
        try:
            if self.autorise():
                f(self.path.split("?")[0])
        except (ConnectionError, TimeoutError):
            pass
        except Exception as e:
            log.exception("erreur %s", self.path)
            try:
                self.repondre(500, {"erreur": str(e)})
            except OSError:
                pass

    def du_pc(self):
        """Demande venue de la page ouverte sur ce PC : un autre site ne peut pas envoyer cette cle."""
        return self.client_address[0] == "127.0.0.1" and hmac.compare_digest((self.headers.get("X-Panneau") or "").encode(), self.app.cle_pc.encode())

    def get(self, chemin):
        a = self.app
        if chemin in FICHIERS:
            nom, t = FICHIERS[chemin]
            with open(os.path.join(ICI, "web", nom), "rb") as f:
                return self.repondre(200, f.read(), t)
        if chemin == "/pc":
            if self.client_address[0] != "127.0.0.1":
                return self.repondre(403, "Cette page s'ouvre seulement sur le PC.".encode(), "text/plain; charset=utf-8")
            return self.repondre(200, a.page_pc(), "text/html; charset=utf-8")
        if chemin == "/pc/etat":
            return self.repondre(200, a.etat_pc()) if self.du_pc() else self.repondre(403, {"erreur": "acces refuse"})
        if chemin.startswith("/v/"):                                       # commande vocale : l'adresse secrete tient lieu de cle, pour un seul bouton
            code, t = a.voix.lancer(chemin[3:])
            return self.repondre(code, t.encode(), "text/plain; charset=utf-8")
        if chemin.startswith("/f/"):
            return self.fichier(chemin[3:])
        if not chemin.startswith("/api/"):
            return self.repondre(404, {"erreur": "introuvable"})
        if not a.acces.valide(self.headers.get("Authorization")):
            return self.repondre(401, {"erreur": "code demande"})
        if chemin == "/api/etat":
            try:
                monteur = a.monteur.etat()
            except OSError as e:
                log.warning("%s", e)
                monteur = None
            return self.repondre(200, {"son": a.son.lire(), "gpu": a.mesures.gpu(), "capteurs": a.capteurs.lire(), "cpu": round(psutil.cpu_percent(None)),
                                       "ram": round(psutil.virtual_memory().percent), "monteur": monteur, "version": VERSION, "nouvelle": a.maj.etat()["nouvelle"], "devant": a.devant.etat(), "minuteurs": a.minuteurs.etat()})
        if chemin == "/api/aide":
            return self.repondre(200, {"lien": a.annonces.discord, "partage": PARTAGE, "infos": infos_bug()})
        if chemin == "/api/banniere":
            return self.repondre(200, a.annonces.banniere or lire_banniere() or {})
        if chemin == "/api/musique":
            return self.repondre(200, a.musique.lire())
        if chemin == "/api/pochette":
            image = a.musique.pochettes.get((parse_qs(urlsplit(self.path).query).get("c") or [""])[0])
            return self.repondre(200, image[1], image[0]) if image else self.repondre(404, {"erreur": "introuvable"})
        if chemin == "/api/logo":
            appli = a.applis.trouver((parse_qs(urlsplit(self.path).query).get("i") or [""])[0])
            image = a.logos.lire(appli) if appli else None
            return self.repondre(200, image, type_image(image) or "image/svg+xml") if image else self.repondre(404, {"erreur": "introuvable"})
        if chemin == "/api/applis":
            return self.repondre(200, a.applis.liste())
        if chemin == "/api/catalogue":
            return self.repondre(200, a.applis.catalogue())
        if chemin == "/api/plus":
            return self.repondre(200, {"micro": a.son.micro(), "envois": a.envois.etat(), "parties": a.parties.etat(), "pointeur": a.pointeur.etat(), "obs": a.obs.etat(), "arret": a.arret.etat()})
        if chemin == "/api/connexion":
            return self.repondre(200, a.connexion.etat())
        if chemin == "/api/offerts":
            return self.repondre(200, a.offerts.etat())
        if chemin == "/api/luminosite":
            return self.repondre(200, a.luminosite.etat())
        if chemin == "/api/volumes":
            return self.repondre(200, a.son.volumes())
        if chemin == "/api/sonjeu":
            return self.repondre(200, a.son_jeu.etat())
        if chemin == "/api/voix":
            return self.repondre(200, a.voix.liste())
        if chemin == "/api/bibliotheque":
            return self.repondre(200, a.biblio.liste())
        if chemin == "/api/maj":
            return self.repondre(200, a.maj.etat())
        if chemin == "/api/sorties":
            return self.repondre(200, a.son.sorties())
        if chemin == "/api/sante":
            return self.repondre(200, a.sante.etat())
        if chemin == "/api/taches":
            return self.repondre(200, a.mesures.taches())
        if chemin == "/api/widgets":
            return self.repondre(200, a.widgets.liste())
        if chemin == "/api/presences":
            return self.repondre(200, a.presences.liste())
        if chemin == "/api/cibles":
            return self.repondre(200, a.widgets.cibles())
        self.repondre(404, {"erreur": "introuvable"})

    def fichier(self, ticket):
        """Un fichier copie sur le PC. Seules les images s'affichent ; tout le reste se telecharge."""
        d = self.app.vers.donner(ticket)
        if not d:
            return self.repondre(404, "Ce lien n'est plus valable. Demande à nouveau le fichier dans le panneau.".encode(), "text/plain; charset=utf-8")
        nom, genre, taille, flux = d
        voir = "voir=1" in self.path and genre in ("image/png", "image/jpeg", "image/gif", "image/webp")
        with flux:
            self.send_response(200)
            for k, v in (("Content-Type", genre if voir else "application/octet-stream" if genre.startswith("text/html") or "svg" in genre else genre), ("Content-Length", str(taille)), ("Cache-Control", "no-store"),
                         ("X-Content-Type-Options", "nosniff"), ("Content-Security-Policy", "default-src 'none'; sandbox"), ("Content-Disposition", ("inline" if voir else "attachment") + "; filename*=UTF-8''" + quote(nom, safe=""))):
                self.send_header(k, v)
            self.end_headers()
            while taille > 0:
                b = flux.read(min(taille, 262144))
                if not b:
                    self.close_connection = True
                    break
                self.wfile.write(b)
                taille -= len(b)

    def post(self, chemin):
        a = self.app
        n = int(self.headers.get("Content-Length") or 0)
        if chemin == "/api/envoi" and a.acces.valide(self.headers.get("Authorization")):
            code, rep = a.envois.recevoir(unquote(self.headers.get("X-Nom") or ""), n, self.rfile)
            self.close_connection = code != 200                             # le fichier refuse n'a pas ete lu
            return self.repondre(code, rep)
        if n > 20000 or n < 0:
            self.close_connection = True
            return self.repondre(413, {"erreur": "trop long"})
        try:
            d = json.loads(self.rfile.read(n) or b"{}")
            assert isinstance(d, dict)
        except (ValueError, AssertionError):
            return self.repondre(400, {"erreur": "demande illisible"})
        if chemin == "/pc/action":
            return self.repondre(200, a.action_pc(d.get("action"), d.get("valeur"))) if self.du_pc() else self.repondre(403, {"erreur": "acces refuse"})
        if chemin == "/api/ouvrir":
            jeton, attente = a.acces.ouvrir(self.client_address[0], d.get("code", ""))
            return self.repondre(200, {"jeton": jeton}) if jeton else self.repondre(429 if attente else 403, {"attente": attente})
        if not a.acces.valide(self.headers.get("Authorization")):
            return self.repondre(401, {"erreur": "code demande"})
        if chemin == "/api/son":
            v, m = d.get("volume"), d.get("muet")
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 100) or m not in (None, True, False):
                return self.repondre(400, {"erreur": "volume invalide"})
            return self.repondre(200, a.son.regler(v, m))
        if chemin == "/api/sorties":
            l = a.son.choisir_sortie(d.get("id"))
            return self.repondre(200, l) if l else self.repondre(404, {"erreur": "Cet appareil n'est plus branché."})
        if chemin == "/api/volumes":
            v, m = d.get("volume"), d.get("muet")
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 100) or m not in (None, True, False) or not isinstance(d.get("id"), str):
                return self.repondre(400, {"erreur": "volume invalide"})
            if not a.son.regler_appli(d["id"], v, m):
                return self.repondre(404, {"erreur": "Cette appli n'a plus de son."})
            a.son_jeu.noter(d["id"], v, m)
            return self.repondre(200, {"ok": True})
        if chemin == "/api/sonjeu":
            if isinstance(d.get("oublier"), str):
                a.son_jeu.oublier(d["oublier"])
            elif not a.son_jeu.garder(d.get("garder") is True):
                return self.repondre(409, {"erreur": "Aucun jeu n'est ouvert en ce moment."})
            return self.repondre(200, a.son_jeu.etat())
        if chemin == "/api/minuteurs":
            if isinstance(d.get("retirer"), str):
                a.minuteurs.retirer(d["retirer"])
            else:
                e = a.minuteurs.ajouter(d.get("nom"), d.get("secondes"))
                if e:
                    return self.repondre(400, {"erreur": e})
            return self.repondre(200, a.minuteurs.etat())
        if chemin == "/api/offerts":
            return self.repondre(200, {"ok": True}) if a.offerts.ouvrir(d.get("id")) else self.repondre(404, {"erreur": "Ce jeu n'est plus dans la liste."})
        if chemin == "/api/luminosite":
            if not a.luminosite.regler(d.get("id"), d.get("v")):
                return self.repondre(400, {"erreur": "Cet écran n'a pas accepté le réglage."})
            return self.repondre(200, {"ok": True})
        if chemin == "/api/copie":
            r = a.vers.prendre()
            return self.repondre(404 if "erreur" in r else 200, r)
        if chemin == "/api/arret":
            return self.repondre(200, a.arret.etat()) if a.arret.demander(d.get("quoi"), d.get("minutes", 0)) else self.repondre(400, {"erreur": "action inconnue"})
        if chemin == "/api/obs":
            e = a.obs.agir(d.get("action"), d.get("scene"))
            return self.repondre(400, {"erreur": e}) if e else self.repondre(200, a.obs.etat())
        if chemin == "/api/voix":
            r = a.voix.regler(d.get("id"), d.get("bouton"), d.get("creer") is True)
            return self.repondre(200, r) if r else self.repondre(404, {"erreur": "Ce bouton n'existe plus."})
        if chemin == "/api/micro":
            if d.get("muet") not in (True, False):
                return self.repondre(400, {"erreur": "action inconnue"})
            m = a.son.micro(d["muet"])
            return self.repondre(200, m) if m else self.repondre(404, {"erreur": "Aucun micro trouvé sur le PC."})
        if chemin == "/api/pointeur":
            if not a.pointeur.ouvert:
                return self.repondre(403, {"erreur": "Active d'abord la souris dans la fenêtre du PC."})
            return self.repondre(200, {"ok": True, "bloque": a.pointeur.bloque}) if a.pointeur.agir(d) else self.repondre(400, {"erreur": "demande illisible"})
        if chemin == "/api/texte":
            return self.repondre(*a.envois.texte(d.get("texte"), d.get("ouvrir") is True))
        if chemin == "/api/dossier":
            return self.repondre(*a.envois.montrer())
        if chemin == "/api/parties":
            return self.repondre(200, a.parties.regler(d.get("actif") if isinstance(d.get("actif"), bool) else None, d.get("effacer") is True))
        if chemin == "/api/maj":
            if d.get("action") == "chercher":
                return self.repondre(200, a.maj.chercher())
            ok = a.maj.lancer()
            return self.repondre(200, dict(a.maj.etat(), ok=ok))
        if chemin == "/api/musique":
            if not valide(d):
                return self.repondre(400, {"erreur": "action inconnue"})
            return self.repondre(200, {"ok": a.musique.agir(d["id"], d["action"], d.get("valeur"))})
        if chemin == "/api/applis":
            if not isinstance(d.get("ids"), list) or not all(isinstance(i, str) for i in d["ids"]):
                return self.repondre(400, {"erreur": "liste invalide"})
            return self.repondre(200, a.applis.choisir(d["ids"]))
        if chemin == "/api/lancer":
            return self.repondre(200, {"ok": True}) if a.applis.lancer(d.get("id")) else self.repondre(404, {"erreur": "appli inconnue"})
        if chemin.startswith("/api/widget"):
            try:
                if chemin == "/api/widget":
                    return self.repondre(200, a.widgets.appuyer(d.get("id"), d.get("bouton")))
                if chemin == "/api/widgets/supprimer":
                    a.widgets.supprimer(d.get("id"))
                    return self.repondre(200, a.widgets.liste())
                if chemin == "/api/widgets":
                    w = a.widgets.enregistrer(d)
                    return self.repondre(200, dict(a.widgets.liste(), id=w["id"]))
            except widgets.Refus as e:
                return self.repondre(400, {"erreur": str(e)})
        if chemin == "/api/sante":
            q, ok = d.get("action"), True
            if q == "tester":
                ok = a.sante.tester()
            elif q == "arreter":
                a.sante.arreter()
            elif q == "nettoyer":
                libere = a.sante.nettoyer()
                return self.repondre(200, dict(a.sante.etat(), libere=libere))
            elif q == "ouvrir":
                ok = a.sante.ouvrir(d.get("quoi"))
            else:
                return self.repondre(400, {"erreur": "action inconnue"})
            return self.repondre(200, dict(a.sante.etat(), ok=ok))
        if chemin == "/api/monteur":
            if d.get("action") not in ("pause", "reprendre", "stop", "demarrer"):
                return self.repondre(400, {"erreur": "action inconnue"})
            return self.repondre(200, a.monteur.action(d["action"]))
        self.repondre(404, {"erreur": "introuvable"})


class Serveur(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = not WINDOWS         # sous Windows, cette option laisserait lancer le panneau deux fois


class Panneau:
    fenetres = staticmethod(fenetres_ouvertes)

    def __init__(self, r):
        self.r = r
        self.acces, self.son, self.mesures, self.monteur = Acces(r), (SYS or sys.modules[__name__]).Son(), Mesures(), Monteur(r["dossier_monteur"])
        self.capteurs, self.cle_pc, self.essais = Capteurs(r), secrets.token_hex(16), None
        self.annonces = Annonces()
        self.widgets = widgets.Widgets(os.path.join(DONNEES, "widgets.json"), ecrire_json, self, DEMO)
        self.presences = widgets.Presences(os.path.join(DONNEES, "presences.json"), ecrire_json, self, DEMO)
        self.sante = sante.Sante(self, os.path.join(DONNEES, "sante.json"), ecrire_json,
                                 [APPLI, "--serveur"] if APPLI else [sys.executable, os.path.join(ICI, "panneau.py")], DEMO)
        self.maj = plus.Maj(self, VERSION, DEPOT, DONNEES, APPLI and WINDOWS, DEMO)
        self.envois = plus.Envois(os.path.join(tempfile.gettempdir(), "panneau-envois") if DEMO else None, DEMO)
        self.parties = plus.Parties(self, os.path.join(DONNEES, "parties.json"), ecrire_json, DEMO)
        self.pointeur = plus.Pointeur(r, lambda: ecrire_json(os.path.join(DONNEES, "reglages.json"), r), DEMO)
        garder = lambda: ecrire_json(os.path.join(DONNEES, "reglages.json"), r)  # noqa: E731
        self.son.nommer = self.mesures._nom
        self.obs, self.arret, self.vers = obs.Obs(r, garder, DEMO), services.Arret(DEMO), services.VersTelephone(DEMO)
        self.voix, self.devant = services.Voix(r, garder, self), services.Devant(DEMO)
        self.son_jeu = jeux.SonParJeu(self.son, self.devant, self.mesures._nom, os.path.join(DONNEES, "sons.json"), ecrire_json, DEMO, services.programmes_ouverts)
        self.connexion, self.minuteurs, self.offerts, self.luminosite = extras.Connexion(DEMO), extras.Minuteurs(DEMO), extras.JeuxOfferts(DEMO), extras.Luminosite(DEMO)
        self.biblio = services.Bibliotheque(DEPOT, os.path.join(ICI, "web", "bibliotheque.json"), DEMO)
        self.musique, self.applis, self.logos = (SYS or sys.modules[__name__]).Musique(self.son), Applis(), Logos()

    def page_pc(self):
        import segno
        url = "http://%s:%d/" % (adresse_locale(), self.r["port"])
        b = io.BytesIO()
        segno.make(url, error="m").save(b, kind="svg", scale=7, border=2, dark="#171a24", light="#ffffff", xmldecl=False, svgns=True, omitsize=True)
        with open(os.path.join(ICI, "web", "pc.html"), encoding="utf-8") as f:
            return f.read().replace("{{QR}}", b.getvalue().decode()).replace("{{URL}}", url).replace("{{CLE}}", self.cle_pc)\
                .replace("{{VERSION}}", VERSION).replace("{{APPLI}}", "true" if APPLI and WINDOWS else "false").replace("{{CODE}}", self.r["code"][:3] + " " + self.r["code"][3:]).encode()

    def etat_pc(self):
        e = {"code": self.r["code"][:3] + " " + self.r["code"][3:], "url": "http://%s:%d/" % (adresse_locale(), self.r["port"]), "nouvelle": self.annonces.version,
             "page": "https://github.com/%s/releases/latest" % DEPOT, "discord": self.annonces.discord, "infos": infos_bug(), "pointeur": self.pointeur.etat(), "maj": self.maj.etat(), "obs": self.obs.etat()}
        if APPLI and WINDOWS:
            e.update(auto=demarre_avec_windows(), capteurs=self.capteurs.lire() or [], essais=self.essais and self.essais())
        return e

    def action_pc(self, action, valeur):
        if action == "code":                                         # deconnecte tous les telephones
            self.r.update(code="%06d" % secrets.randbelow(10 ** 6), secret=secrets.token_hex(32), voix=[])
            ecrire_json(os.path.join(DONNEES, "reglages.json"), self.r)
            self.acces = Acces(self.r)
        elif action == "pointeur":
            self.pointeur.regler(valeur is True)
        elif action == "obs":
            self.obs.regler(valeur is True)
        elif action == "maj":
            self.maj.lancer(fenetre=True)
        elif action == "chercher_maj":
            self.maj.chercher()
        elif APPLI and WINDOWS and action == "auto":
            demarre_avec_windows(bool(valeur))
        elif APPLI and WINDOWS and action == "capteurs":
            return dict(self.etat_pc(), ok=installer_capteurs(self.r, valeur == "retirer"))
        elif APPLI and WINDOWS and action == "essayer" and not (self.essais and self.essais()["encours"]):
            self.essais = self._essayer()
        return self.etat_pc()

    @staticmethod
    def _essayer():
        chemin = os.path.join(DONNEES, "diagnostic.json")
        if os.path.exists(chemin):
            os.unlink(chemin)
        p = subprocess.Popen([APPLI, "--serveur", "--diagnostic"], creationflags=SANS_FENETRE)

        def bilan():
            if p.poll() is None:
                return {"encours": True}
            try:
                with open(chemin, encoding="utf-8") as f:
                    e = json.load(f)["essais"]
                rates = [n for n, v in e.items() if v["erreur"]]
                if e["serveur"]["resultat"] and e["serveur"]["resultat"]["ratees"]:
                    rates.append("serveur")
                return {"encours": False, "total": len(e), "rates": rates}
            except (OSError, ValueError, KeyError) as x:
                log.warning("essais : %s", x)
                return {"encours": False, "total": 0, "rates": ["essais interrompus"]}
        return bilan


def arreter():
    arretes = []
    for p in psutil.process_iter(["pid", "cmdline"]):
        c = p.info["cmdline"] or []
        if p.pid != os.getpid() and "--arreter" not in c and any(os.path.normcase(a) == os.path.normcase(os.path.join(ICI, "panneau.py")) for a in c):
            try:
                p.terminate()
                arretes.append(p)
            except psutil.Error:
                pass
    psutil.wait_procs(arretes, timeout=5)
    print("Panneau arrete." if arretes else "Le panneau n'etait pas lance.")


def diagnostic():
    """Essaie chaque fonction sur cet ordinateur et ecrit diagnostic.json. Rien n'est lance ni ferme ; le son bouge d'un cran, puis est remis."""
    r = charger_reglages()
    p, res = Panneau(r), {"version": sys.version.split()[0], "systeme": sys.platform, "essais": {}}

    def essai(nom, f):
        t = time.perf_counter()
        try:
            v, err = f(), None
        except Exception as e:
            v, err = None, repr(e)
        res["essais"][nom] = {"ms": round((time.perf_counter() - t) * 1000), "erreur": err, "resultat": v}
        print("%-22s %6d ms  %s" % (nom, res["essais"][nom]["ms"], err or "ok"))
        return v

    son = essai("son", p.son.lire)
    if son:
        v = son["volume"]
        essai("son +1 puis retour", lambda: [p.son.regler(v + (1 if v < 100 else -1)), p.son.regler(v)])
        essai("muet inverse, retour", lambda: [p.son.regler(muet=not son["muet"]), p.son.regler(muet=son["muet"])])
    for i in (1, 2, 3):
        essai("carte graphique %d" % i, p.mesures._gpu)
    if WINDOWS:
        essai("toutes marques", gpu_windows)
    essai("carte mere", p.capteurs.lire)
    if WINDOWS:
        def bruts():
            pile, out = [p.capteurs.demander()], []
            while pile:
                n = pile.pop()
                pile += n.get("Children") or []
                if n.get("Type") == "Temperature" or "°" in str(n.get("Value")):
                    out.append([n.get("SensorId"), n.get("Text"), n.get("Value"), n.get("Type")])
            return out
        essai("capteurs bruts", bruts)
    essai("musique 1", p.musique.lire)
    time.sleep(3)
    essai("musique 2", p.musique.lire)
    essai("son par appli", getattr(p.son, "muets", lambda: None))
    essai("taches 1", p.mesures.taches)
    time.sleep(5.2)
    essai("taches 2", p.mesures.taches)
    cat = essai("liste des applis", p.applis.catalogue) or []

    def logos():
        bons, sans = 0, []
        for a in cat:
            if p.logos.lire(p.applis.trouver(a["id"])):
                bons += 1
            else:
                sans.append(a["nom"])
        return {"avec": bons, "sans": sans}
    essai("logos", logos)
    essai("monteur", p.monteur.etat)

    def serveur():
        """200 demandes au panneau qui tourne vraiment, dont plusieurs a la fois, comme le ferait un telephone laisse allume."""
        ouvrir = urllib.request.build_opener(urllib.request.ProxyHandler({})).open

        def demander(chemin, cle=True):
            t = time.perf_counter()
            q = urllib.request.Request("http://127.0.0.1:%d%s" % (r["port"], chemin), headers={"Authorization": "Bearer " + p.acces.jeton} if cle else {})
            try:
                with ouvrir(q, timeout=10) as f:
                    f.read()
                    code = f.status
            except urllib.error.HTTPError as e:
                code = e.code
            return chemin, code, (time.perf_counter() - t) * 1000

        chemins = ["/", "/manifest.json", "/icone.png", "/api/etat", "/api/musique", "/api/taches", "/api/applis", "/api/etat", "/api/musique", "/api/etat"] * 20
        with concurrent.futures.ThreadPoolExecutor(6) as f:
            res_ = list(f.map(demander, chemins))
        temps = {}
        for c, _, ms in res_:
            temps.setdefault(c, []).append(ms)
        return {"demandes": len(res_), "ratees": [x for x in res_ if x[1] != 200], "sans code": demander("/api/etat", False)[1],
                "ms (moyenne, max)": {c: [round(sum(v) / len(v)), round(max(v))] for c, v in temps.items()}}
    essai("serveur", serveur)
    ecrire_json(os.path.join(DONNEES, "diagnostic.json"), res)
    print("\nTermine. Resultat dans diagnostic.json")
    os._exit(0)


def main():
    if "--arreter" in sys.argv:
        return arreter()
    if "--cle-capteurs" in sys.argv:                 # empreinte du mot de passe, pour 6_CARTE_MERE_INSTALLER
        r = charger_reglages()
        return print(hashlib.sha256(r["capteurs_mdp"].encode()).hexdigest(), r["capteurs_port"])
    for option in ("--auto-oui", "--auto-non"):
        if option in sys.argv and SYS:
            SYS.demarrage_auto(option == "--auto-oui", sys.executable, os.path.join(ICI, "panneau.py"))
            return print("OK : le panneau demarrera tout seul." if option == "--auto-oui" else "OK : demarrage automatique retire.")
    if "--test-carte" in sys.argv:                    # a part : si le pilote graphique plante, le panneau continue
        return sante.essai_carte(sys.argv[-1])
    h = logging.handlers.RotatingFileHandler(os.path.join(DONNEES, "panneau.log"), maxBytes=300000, backupCount=1, encoding="utf-8")
    h.addFilter(SansRepetition())
    logging.getLogger("comtypes").setLevel(logging.WARNING)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=[h])
    if "--diagnostic" in sys.argv:
        return diagnostic()
    if APPLI and WINDOWS:
        reprendre_ancienne()
        if not os.path.exists(os.path.join(DONNEES, "reglages.json")):     # premier demarrage : une place libre, gardee ensuite pour que le telephone la retrouve
            r = charger_reglages()
            for r["port"] in range(8765, 8785):
                try:
                    Serveur(("0.0.0.0", r["port"]), Requete).server_close()
                    break
                except OSError:
                    continue
            ecrire_json(os.path.join(DONNEES, "reglages.json"), r)
    r = charger_reglages()
    local = "http://localhost:%d/pc" % r["port"]
    try:
        s = Serveur(("0.0.0.0", r["port"]), Requete)
    except OSError as e:
        log.warning("deja lance, ou port occupe : %s", e)
        if APPLI:
            logging.shutdown()
            os._exit(3)
        if "--silencieux" not in sys.argv:
            webbrowser.open(local)
        return
    Requete.app = Panneau(r)
    log.info("version " + VERSION + ", panneau pret : http://%s:%d/", adresse_locale(), r["port"])
    if "--silencieux" not in sys.argv:
        threading.Timer(0.8, webbrowser.open, (local,)).start()
    s.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log.exception("arret sur erreur")
        raise
