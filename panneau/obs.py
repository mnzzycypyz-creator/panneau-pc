"""obs.py - pilote OBS Studio par son serveur WebSocket integre (protocole 5), sur ce PC seulement.
La personne relie OBS depuis la fenetre du PC. Le mot de passe est relu dans les reglages d'OBS a chaque connexion : le panneau ne le garde jamais."""
import base64
import configparser
import hashlib
import json
import logging
import os
import socket
import struct
import sys
import threading
import time

log = logging.getLogger("panneau")


def dossier_obs():
    if os.name == "nt":
        return os.path.join(os.environ.get("APPDATA", ""), "obs-studio")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Application Support/obs-studio")
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "obs-studio")


def reglages_obs():
    """Le serveur WebSocket d'OBS : config.json aujourd'hui, une section de global.ini dans les anciennes versions."""
    try:
        with open(os.path.join(dossier_obs(), "plugin_config", "obs-websocket", "config.json"), encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        pass
    try:
        i = configparser.RawConfigParser(strict=False)
        i.read(os.path.join(dossier_obs(), "global.ini"), encoding="utf-8-sig")
        s = i["OBSWebSocket"]
        return {"server_enabled": s.get("ServerEnabled") == "true", "server_port": s.get("ServerPort"), "server_password": s.get("ServerPassword")}
    except (OSError, ValueError, KeyError, configparser.Error):
        return {}


class Refuse(Exception):
    """OBS a repondu non ; le texte est pour les journaux."""


class Prise:
    """Client WebSocket minimal : texte seulement, vers 127.0.0.1."""

    def __init__(self, port):
        self.s = socket.create_connection(("127.0.0.1", port), 3)
        self.s.settimeout(5)
        cle = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(("GET / HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: obswebsocket.json\r\n\r\n" % (port, cle)).encode())
        tete = b""
        while not tete.endswith(b"\r\n\r\n"):
            b = self.s.recv(1)
            if not b or len(tete) > 8000:
                raise OSError("reponse illisible")
            tete += b
        attendu = base64.b64encode(hashlib.sha1((cle + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest())
        if b" 101 " not in tete.split(b"\r\n")[0] or attendu not in tete:
            raise OSError("ce n'est pas OBS")

    def _exact(self, n):
        out = b""
        while len(out) < n:
            b = self.s.recv(n - len(out))
            if not b:
                raise OSError("OBS a ferme la connexion")
            out += b
        return out

    def _trame(self, code, d):
        n, m = len(d), os.urandom(4)
        t = bytes([0x80 | code]) + (bytes([0x80 | n]) if n < 126 else bytes([0xFE]) + struct.pack(">H", n) if n < 65536 else bytes([0xFF]) + struct.pack(">Q", n)) + m
        self.s.sendall(t + bytes(c ^ m[i & 3] for i, c in enumerate(d)))

    def envoyer(self, o):
        self._trame(1, json.dumps(o).encode())

    def lire(self):
        tout = b""
        while True:
            a, b = self._exact(2)
            n = b & 127
            if n > 125:
                n = struct.unpack(">H", self._exact(2))[0] if n == 126 else struct.unpack(">Q", self._exact(8))[0]
            if n + len(tout) > 4 << 20:
                raise OSError("message trop long")
            d, code = self._exact(n), a & 15
            if code == 8:
                raise Refuse("ferme %s" % (struct.unpack(">H", d[:2])[0] if len(d) > 1 else ""))
            if code == 9:
                self._trame(10, d)
            elif code in (0, 1):
                tout += d
                if a & 0x80:
                    return json.loads(tout.decode("utf-8"))

    def fermer(self):
        try:
            self.s.close()
        except OSError:
            pass


class Obs:
    ACTIONS = {"enregistrer": "StartRecord", "arreter": "StopRecord", "direct": "StartStream", "fin_direct": "StopStream"}

    def __init__(self, r, garder, demo=False):
        self.r, self.garder, self.demo, self.verrou, self.p, self.n = r, garder, demo, threading.RLock(), None, 0
        self.vu, self.message = None, ""
        self.fictif = {"scenes": ["Jeu", "Caméra", "Je reviens"], "scene": "Jeu", "direct": None, "enregistre": None}
        self.reveil = threading.Event()
        if not demo:
            threading.Thread(target=self._fil, daemon=True).start()

    @property
    def relie(self):
        return self.r.get("obs") is True

    def possible(self):
        return self.demo or self.relie or os.path.isdir(dossier_obs())

    def regler(self, oui):
        self.r["obs"] = bool(oui)
        self.garder()
        if not oui:
            with self.verrou:
                self._couper()
            self.message = ""
        self.reveil.set()

    def etat(self):
        if self.demo:
            t = time.time()
            v = dict(self.fictif, **{k: self.fictif[k] and round(t - self.fictif[k]) for k in ("direct", "enregistre")})
            return {"possible": True, "relie": self.relie, "vu": v if self.relie else None, "message": ""}
        return {"possible": self.possible(), "relie": self.relie, "vu": self.vu if self.relie else None, "message": self.message}

    # ---- connexion
    def _couper(self):
        if self.p:
            self.p.fermer()
        self.p = self.vu = None

    def _relier(self):
        """Rend le message a montrer, ou "" si OBS repond."""
        c = reglages_obs()
        aide = "Dans OBS, ouvre Outils, puis Paramètres du serveur WebSocket, et coche Activer le serveur WebSocket."
        if not c.get("server_enabled"):
            return aide
        try:
            p = Prise(int(c.get("server_port") or 4455))
        except (OSError, ValueError):
            return "Ouvre OBS sur le PC."
        try:
            h = p.lire()["d"]
            d, a = {"rpcVersion": 1, "eventSubscriptions": 0}, h.get("authentication")
            if a:
                s = base64.b64encode(hashlib.sha256((str(c.get("server_password") or "") + a["salt"]).encode()).digest()).decode()
                d["authentication"] = base64.b64encode(hashlib.sha256((s + a["challenge"]).encode()).digest()).decode()
            p.envoyer({"op": 1, "d": d})
            if p.lire().get("op") != 2:
                raise Refuse("identification")
        except (OSError, ValueError, KeyError, Refuse) as e:
            p.fermer()
            log.info("OBS : %r", e)
            return "OBS a refusé la connexion. Ferme OBS, rouvre-le, puis réessaie."
        self.p = p
        log.info("OBS relie, version %s", h.get("obsStudioVersion") or h.get("obsWebSocketVersion"))
        return ""

    def _demander(self, genre, **d):
        self.n += 1
        moi = str(self.n)
        self.p.envoyer({"op": 6, "d": {"requestType": genre, "requestId": moi, "requestData": d}})
        while True:
            m = self.p.lire()
            if m.get("op") == 7 and m["d"].get("requestId") == moi:
                s = m["d"]["requestStatus"]
                if not s.get("result"):
                    raise Refuse("%s : %s %s" % (genre, s.get("code"), s.get("comment") or ""))
                return m["d"].get("responseData") or {}

    def _regarder(self):
        s, r, e = self._demander("GetSceneList"), self._demander("GetStreamStatus"), self._demander("GetRecordStatus")
        self.vu = {"scenes": [str(x["sceneName"])[:100] for x in reversed(s.get("scenes") or [])][:40], "scene": s.get("currentProgramSceneName"),
                   "direct": round(r.get("outputDuration", 0) / 1000) if r.get("outputActive") else None, "enregistre": round(e.get("outputDuration", 0) / 1000) if e.get("outputActive") else None}

    def _fil(self):
        while True:
            self.reveil.wait(3 if self.p else 10)
            self.reveil.clear()
            if not self.relie:
                continue
            with self.verrou:
                try:
                    if not self.p:
                        self.message = self._relier()
                    if self.p:
                        self._regarder()
                except (OSError, ValueError, KeyError, Refuse) as e:
                    log.info("OBS deconnecte : %r", e)
                    self._couper()
                    self.message = "Ouvre OBS sur le PC."

    # ---- actions
    def agir(self, quoi, scene=None):
        """Rend "" si c'est fait, sinon la phrase a montrer."""
        if quoi != "scene" and quoi not in self.ACTIONS or quoi == "scene" and not isinstance(scene, str):
            return "Cette action n'existe pas."
        if not self.relie:
            return "Relie d'abord OBS dans la fenêtre du PC."
        if self.demo:
            if quoi == "scene":
                self.fictif["scene"] = scene
            else:
                self.fictif["direct" if "direct" in quoi else "enregistre"] = time.time() if quoi in ("direct", "enregistrer") else None
            return ""
        with self.verrou:
            if not self.p:
                self.message = self._relier()
                if not self.p:
                    return self.message
            try:
                if quoi == "scene":
                    self._demander("SetCurrentProgramScene", sceneName=scene)
                else:
                    self._demander(self.ACTIONS[quoi])
                for _ in range(12 if quoi == "direct" else 1):             # sans cle de stream, OBS dit oui puis ne lance rien
                    time.sleep(0.5)
                    self._regarder()
                    if self.vu["direct"] is not None:
                        break
                return "OBS n'a pas lancé le direct. Vérifie tes réglages de stream dans OBS." if quoi == "direct" and self.vu["direct"] is None else ""
            except Refuse as e:
                log.info("OBS : %s", e)
                return {"scene": "Cette scène n'existe plus dans OBS.", "direct": "OBS n'a pas lancé le direct. Vérifie tes réglages de stream dans OBS.",
                        "enregistrer": "OBS n'a pas lancé l'enregistrement. Il tourne peut-être déjà."}.get(quoi, "OBS n'a pas arrêté : rien ne tournait.")
            except (OSError, ValueError, KeyError) as e:
                log.info("OBS : %r", e)
                self._couper()
                return "OBS ne répond plus. Réessaie dans un instant."
