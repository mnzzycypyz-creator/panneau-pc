"""widgets.py - widgets crees par l'utilisateur : des boutons qui enchainent des actions simples et connues.
Un widget peut venir d'un ami ou de Claude, donc rien de libre ici : pas de commande, pas de chemin, pas de texte tape.
Les touches ne partent que vers une appli precise, deja ouverte, jamais vers un terminal."""
import json
import logging
import os
import re
import secrets
import threading
import time
import webbrowser
from urllib.parse import urlsplit

log = logging.getLogger("panneau")
WINDOWS = os.name == "nt"
ICONES = ("etoile", "panier", "micro", "note", "manette", "camera", "film", "bulle", "maison", "eclair", "livre", "globe", "chrono", "son", "crayon", "coeur", "fusee")
COULEURS = ("", "#c8372d", "#b4540a", "#8a6d00", "#23803c", "#0f7c80", "#2563c9", "#7a3fc4", "#b8327a")
AFFICHES = ("rien", "heure", "chrono", "volume", "graphique", "carte_mere", "processeur", "memoire")
MAX_WIDGETS, MAX_BOUTONS, MAX_ACTIONS, MAX_ATTENTE = 20, 6, 10, 30

# ---- touches : nom ecrit dans le widget -> numero Windows
TOUCHES = {"espace": 0x20, "entree": 0x0D, "echap": 0x1B, "tab": 0x09, "retour": 0x08, "suppr": 0x2E, "inser": 0x2D, "debut": 0x24, "fin": 0x23, "pagehaut": 0x21, "pagebas": 0x22,
           "gauche": 0x25, "haut": 0x26, "droite": 0x27, "bas": 0x28, **{"f%d" % i: 0x6F + i for i in range(1, 13)}, **{str(i): 0x30 + i for i in range(10)},
           **{chr(c): c - 32 for c in range(ord("a"), ord("z") + 1)}, **{"pave%d" % i: 0x60 + i for i in range(10)}, "pave*": 0x6A, "pave+": 0x6B, "pave-": 0x6D, "pave/": 0x6F}
MODIFS = {"ctrl": 0x11, "shift": 0x10, "alt": 0x12}
SYNONYMES = {"space": "espace", "enter": "entree", "entrée": "entree", "esc": "echap", "échap": "echap", "backspace": "retour", "delete": "suppr", "home": "debut", "début": "debut", "end": "fin",
             "left": "gauche", "right": "droite", "up": "haut", "down": "bas", "maj": "shift", "control": "ctrl", "cmd": "ctrl", "pageup": "pagehaut", "pagedown": "pagebas"}
ETENDUES = {0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E, 0x6F}
INTERDITES = {("alt", "tab"), ("alt", "echap"), ("alt", "espace"), ("alt", "f4"), ("ctrl", "echap"), ("ctrl", "shift", "echap"), ("alt", "shift", "tab"), ("alt", "ctrl", "suppr")}
# applis ou quelques touches suffiraient a lancer n'importe quoi
REFUSEES = {"cmd.exe", "powershell.exe", "pwsh.exe", "powershell_ise.exe", "windowsterminal.exe", "wt.exe", "openconsole.exe", "conhost.exe", "explorer.exe", "regedit.exe", "mmc.exe", "taskmgr.exe", "wsl.exe",
            "bash.exe", "mintty.exe", "python.exe", "pythonw.exe", "wscript.exe", "cscript.exe", "mshta.exe", "putty.exe", "alacritty.exe", "wezterm-gui.exe", "systemsettings.exe", "applicationframehost.exe",
            "searchhost.exe", "startmenuexperiencehost.exe", "shellexperiencehost.exe", "code.exe", "panneau pc.exe"}


# ---- exemples proposes seulement si l'appli ou le site sert deja sur ce PC : (motif du nom de l'appli, motif du titre d'un onglet)
CONNUS = {"flstudio": (r"^fl studio\b", None), "discord": (r"^discord\b", None), "shopify": (r"\bshopify\b", r"\bshopify\b")}


class Presences:
    """Applis installees : menu Demarrer et Bureau. Sites : titre de l'onglet affiche en ce moment, jamais l'historique ni les favoris.
    Un site vu une fois est retenu par son nom de liste ("shopify"), rien d'autre n'est garde."""

    def __init__(self, chemin, ecrire, app, demo=False):
        self.chemin, self.ecrire, self.app, self.demo, self.sites, self.lu, self.verrou = chemin, ecrire, app, demo, set(), 0, threading.Lock()
        try:
            with open(chemin, encoding="utf-8-sig") as f:
                self.sites = {s for s in json.load(f)["sites"] if s in CONNUS}
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, KeyError) as e:
            log.warning("presences.json illisible : %s", e)
        if WINDOWS and not demo:
            threading.Thread(target=self._fil, daemon=True).start()

    def _fil(self):
        while any(site and k not in self.sites for k, (_, site) in CONNUS.items()):
            time.sleep(20)
            try:
                self.regarder(self._onglets())
            except Exception as e:
                log.info("sites ouverts : %s", e)

    def _onglets(self):
        import psutil
        from commun import nom_navigateur
        out = []
        for pid, titres in self.app.fenetres().items():
            try:
                if nom_navigateur(psutil.Process(pid).name()):
                    out += titres
            except psutil.Error:
                pass
        return out

    def regarder(self, titres):
        vus = {k for k, (_, site) in CONNUS.items() if site and any(re.search(site, t, re.I) for t in titres)} - self.sites
        if vus:
            self.sites |= vus
            self.ecrire(self.chemin, {"sites": sorted(self.sites)})
            log.info("site utilise sur ce PC : %s", ", ".join(vus))

    def liste(self):
        """La liste des applis est relue au plus une fois par minute : une appli installee entre-temps apparait donc toute seule."""
        a = self.app.applis
        with self.verrou:
            if not a.trouvees or time.monotonic() - self.lu > 60:
                a.catalogue()
                self.lu = time.monotonic()
        noms = [x["nom"] for x in a.trouvees.values()]
        return sorted(self.sites | {k for k, (appli, _) in CONNUS.items() if any(re.search(appli, n, re.I) for n in noms)})


class Refus(ValueError):
    """Message ecrit pour l'utilisateur."""


def lire_touche(t):
    """'Ctrl+Shift+S' -> (['ctrl', 'shift'], 's')"""
    if not isinstance(t, str) or not t.strip() or t.strip().endswith("+") and not t.strip().endswith("pave+"):
        raise Refus("Choisis la touche à appuyer.")
    m = [SYNONYMES.get(x, x) for x in re.sub(r"\s", "", str(t)).lower().replace("pave+", "pave\x00").split("+")]
    m = [x.replace("\x00", "+") for x in m]
    *mods, k = m
    if k not in TOUCHES or any(x not in MODIFS for x in mods) or len(set(mods)) != len(mods):
        raise Refus("La touche « %s » n'existe pas." % str(t)[:30])
    mods.sort()
    if tuple(mods + [k]) in INTERDITES:
        raise Refus("La touche « %s » est réservée à Windows." % str(t)[:30])
    return mods, k


def texte(v, n, nom):
    v = re.sub(r"[\x00-\x1f]", "", v).strip() if isinstance(v, str) else ""
    if not v:
        raise Refus("Il manque %s." % nom)
    return v[:n]


def verifier_exe(v):
    v = str(v or "").strip()
    if not re.fullmatch(r"[^\\/:*?\"<>|\x00-\x1f]{1,60}", v):
        raise Refus("Choisis l'appli qui reçoit la touche.")
    if v.lower() in REFUSEES or v.lower() + ".exe" in REFUSEES:
        raise Refus("Pour ta sécurité, un widget ne peut pas envoyer de touches à %s." % v)
    return v


def verifier(d, trouver, touches=True):
    """Widget propre, ou Refus avec la raison. `trouver(id, nom)` rend une appli connue du PC, ou None."""
    if not isinstance(d, dict):
        raise Refus("Ce widget est illisible.")
    w = {"nom": texte(d.get("nom"), 30, "le nom du widget"), "icone": d.get("icone") if d.get("icone") in ICONES else "etoile",
         "couleur": d.get("couleur") if d.get("couleur") in COULEURS else "", "affiche": d.get("affiche") if d.get("affiche") in AFFICHES else "rien", "boutons": []}
    avec = d.get("avec") if isinstance(d.get("avec"), str) else ""         # "" , "jeu", ou le programme qui fait passer ce widget en haut
    if avec == "jeu" or re.fullmatch(r"[^\\/:*?\"<>|\x00-\x1f]{1,60}", avec):
        w["avec"] = avec
        if avec != "jeu":
            w["avec_nom"] = str(d.get("avec_nom") or os.path.splitext(avec)[0])[:40]
    boutons = d.get("boutons")
    if not isinstance(boutons, list) or not boutons:
        raise Refus("Ajoute au moins un bouton.")
    if len(boutons) > MAX_BOUTONS:
        raise Refus("%d boutons au maximum." % MAX_BOUTONS)
    for b in boutons:
        if not isinstance(b, dict):
            raise Refus("Ce widget est illisible.")
        n, actions, attente = texte(b.get("nom"), 20, "le nom d'un bouton"), [], 0
        if not isinstance(b.get("actions"), list) or not b["actions"]:
            raise Refus("Le bouton « %s » ne fait rien : ajoute une action." % n)
        if len(b["actions"]) > MAX_ACTIONS:
            raise Refus("%d actions au maximum par bouton." % MAX_ACTIONS)
        for a in b["actions"]:
            a = a if isinstance(a, dict) else {}
            t = a.get("t")
            if t == "appli":
                app = trouver(a.get("id"), a.get("nom"))
                if not app:
                    raise Refus("Bouton « %s » : choisis l'appli à lancer%s." % (n, " (« %s » n'est pas sur ce PC)" % str(a["nom"])[:40] if a.get("nom") else ""))
                actions.append({"t": t, "id": app["id"], "nom": app["nom"]})
            elif t == "site":
                u = str(a.get("url") or "").strip()
                if "://" not in u:
                    u = "https://" + u
                p = urlsplit(u)
                if p.scheme != "https" or not p.hostname or "." not in p.hostname or p.username or re.search(r"[\s\"<>\\^`{|}\x00-\x1f]", u) or len(u) > 300:
                    raise Refus("Bouton « %s » : cette adresse de site n'est pas valable." % n)
                actions.append({"t": t, "url": u})
            elif t == "son":
                v = a.get("v")
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 100:
                    raise Refus("Bouton « %s » : le volume va de 0 à 100." % n)
                actions.append({"t": t, "v": round(v)})
            elif t == "muet" and a.get("v") in ("oui", "non", "inverse"):
                actions.append({"t": t, "v": a["v"]})
            elif t == "micro" and a.get("v") in ("oui", "non", "inverse"):
                actions.append({"t": t, "v": a["v"]})
            elif t == "musique" and a.get("v") in ("pause", "lecture", "suivant", "precedent"):
                actions.append({"t": t, "v": a["v"]})
            elif t == "chrono" and a.get("v") in ("demarrer", "arreter"):
                actions.append({"t": t, "v": a["v"]})
            elif t == "pc" and a.get("v") in ("verrouiller", "veille", "eteindre"):
                actions.append({"t": t, "v": a["v"]})
            elif t == "obs" and a.get("v") in ("enregistrer", "arreter", "direct", "fin_direct"):
                actions.append({"t": t, "v": a["v"]})
            elif t == "obs" and a.get("v") == "scene":
                actions.append({"t": t, "v": "scene", "scene": texte(a.get("scene"), 100, "le nom de la scène")})
            elif t == "attendre":
                v = a.get("s")
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0.1 <= v <= 20:
                    raise Refus("Bouton « %s » : une attente dure entre 0,1 et 20 secondes." % n)
                attente += v
                actions.append({"t": t, "s": round(v, 1)})
            elif t == "touche":
                if not touches:
                    raise Refus("Les touches du clavier marchent seulement sur Windows.")
                mods, k = lire_touche(a.get("k"))
                exe = verifier_exe(a.get("exe"))
                actions.append({"t": t, "k": "+".join(mods + [k]), "exe": exe, "nom": str(a.get("nom") or os.path.splitext(exe)[0])[:40]})
            else:
                raise Refus("Le bouton « %s » contient une action inconnue." % n)
        if attente > MAX_ATTENTE:
            raise Refus("Bouton « %s » : %d secondes d'attente au maximum." % (n, MAX_ATTENTE))
        w["boutons"].append({"nom": n, "actions": actions})
    return w


# ------------------------------------------------------------------ clavier (Windows)
def _fenetres(exe):
    """Fenetres visibles de ce programme, la premiere devant."""
    import ctypes
    from ctypes import wintypes
    import psutil
    u, out = ctypes.WinDLL("user32"), []
    u.GetWindow.restype, u.GetWindow.argtypes = wintypes.HWND, [wintypes.HWND, wintypes.UINT]
    noms = {}

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def voir(h, _):
        if u.IsWindowVisible(h) and u.GetWindowTextLengthW(h):
            pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(h, ctypes.byref(pid))
            if pid.value not in noms:
                try:
                    noms[pid.value] = psutil.Process(pid.value).name().lower()
                except psutil.Error:
                    noms[pid.value] = ""
            if noms[pid.value] == exe.lower():
                r = wintypes.RECT()
                u.GetWindowRect(h, ctypes.byref(r))
                out.append((bool(u.GetWindow(h, 4)), -(r.right - r.left) * (r.bottom - r.top), len(out), h))       # fenetre principale : sans proprietaire, puis la plus grande
        return True
    u.EnumWindows(voir, 0)
    return [x[3] for x in sorted(out)]


def _devant(exe):
    """Vrai si la fenetre active appartient a ce programme."""
    import ctypes
    from ctypes import wintypes
    import psutil
    u = ctypes.WinDLL("user32")
    u.GetForegroundWindow.restype = wintypes.HWND
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(wintypes.HWND(u.GetForegroundWindow()), ctypes.byref(pid))
    try:
        return psutil.Process(pid.value).name().lower() == exe.lower()
    except psutil.Error:
        return False


def question():
    """Numero de la fenetre active si c'est une question qui bloque le reste de l'appli, sinon 0."""
    import ctypes
    from ctypes import wintypes
    u = ctypes.WinDLL("user32")
    u.GetForegroundWindow.restype = u.GetWindow.restype = wintypes.HWND
    u.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
    h = u.GetForegroundWindow()
    maitre = h and u.GetWindow(h, 4)
    return h if maitre and not u.IsWindowEnabled(wintypes.HWND(maitre)) else 0


def activer(exe, nom):
    import ctypes
    from ctypes import wintypes
    if _devant(exe):
        return
    l = _fenetres(exe)
    if not l:
        raise Refus("%s n'est pas ouvert sur le PC." % nom)
    u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
    u.GetForegroundWindow.restype = wintypes.HWND
    h, moi = wintypes.HWND(l[0]), k.GetCurrentThreadId()
    for essai in range(5):
        if u.IsIconic(h):
            u.ShowWindow(h, 9)
        # Windows n'accepte de changer de fenetre que pour le programme qui a envoye la derniere entree : un mouvement de souris nul suffit
        u.mouse_event(1, 0, 0, 0, 0)
        # Windows n'autorise ce changement qu'au programme actif : on se rattache a lui un instant
        autre = u.GetWindowThreadProcessId(wintypes.HWND(u.GetForegroundWindow()), None)
        lie = bool(autre) and autre != moi and u.AttachThreadInput(moi, autre, True)
        u.BringWindowToTop(h)
        u.SetForegroundWindow(h)
        if lie:
            u.AttachThreadInput(moi, autre, False)
        for _ in range(10):
            if _devant(exe):
                time.sleep(0.12)
                return
            time.sleep(0.04)
        if essai >= 2:
            u.SwitchToThisWindow(h, True)
            time.sleep(0.15)
    raise Refus("Windows n'a pas laissé %s passer devant. Clique une fois dessus, puis réessaie." % nom)


def taper(mods, touche):
    import ctypes
    from ctypes import wintypes

    class Clavier(ctypes.Structure):
        _fields_ = [("vk", wintypes.WORD), ("scan", wintypes.WORD), ("flags", wintypes.DWORD), ("temps", wintypes.DWORD), ("extra", ctypes.c_size_t)]

    class Union(ctypes.Union):
        _fields_ = [("k", Clavier), ("place", ctypes.c_byte * 32)]

    class Entree(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", Union)]
    u = ctypes.WinDLL("user32", use_last_error=True)
    vks = [MODIFS[m] for m in mods] + [TOUCHES[touche]]

    def envoyer(vk, haut):
        e = Entree(type=1)
        e.u.k = Clavier(vk, u.MapVirtualKeyW(vk, 0), (2 if haut else 0) | (1 if vk in ETENDUES else 0), 0, 0)
        if u.SendInput(1, ctypes.byref(e), ctypes.sizeof(Entree)) != 1:
            raise Refus("Windows a refusé la touche.")
    poses = []
    try:
        for vk in vks:
            envoyer(vk, False)
            poses.append(vk)
            time.sleep(0.02)
        time.sleep(0.04)
    finally:
        for vk in reversed(poses):
            envoyer(vk, True)


# ------------------------------------------------------------------ widgets
class Widgets:
    def __init__(self, chemin, ecrire, app, demo=False):
        self.chemin, self.ecrire, self.app, self.demo = chemin, ecrire, app, demo
        self.touches = WINDOWS or demo
        self.verrou, self.marche, self.arret, self.journal = threading.Lock(), threading.Lock(), threading.Event(), []
        self.liste_, self.applis = [], {}
        try:
            with open(chemin, encoding="utf-8-sig") as f:
                d = json.load(f)
            self.applis = {k: a for k, a in d["applis"].items() if {"id", "nom", "genre", "cible"} <= set(a)}
            for w in d["widgets"][:MAX_WIDGETS]:
                try:
                    self.liste_.append(dict(verifier(w, lambda i, n: self.applis.get(i), self.touches), id=w["id"]))
                except Refus as e:
                    log.warning("widget ignore : %s", e)
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
            log.warning("widgets.json illisible : %s", e)

    def liste(self):
        return {"widgets": self.liste_, "touches": self.touches}

    def _trouver(self, id_, nom):
        """Par numero, sinon par nom exact : un widget partage designe l'appli par son nom."""
        a = self.app.applis
        if isinstance(id_, str) and (a.trouver(id_) or self.applis.get(id_)):
            return a.trouver(id_) or self.applis[id_]
        if not isinstance(nom, str) or not nom.strip():
            return None
        n = nom.strip().lower()
        connues = list(a.trouvees.values()) + a.choisies + list(self.applis.values())
        x = next((x for x in connues if x["nom"].lower() == n), None)
        if not x and not a.trouvees:
            a.catalogue()
            x = next((x for x in a.trouvees.values() if x["nom"].lower() == n), None)
        return x

    def enregistrer(self, d):
        w = verifier(d, self._trouver, self.touches)
        with self.verrou:
            ancien = next((i for i, x in enumerate(self.liste_) if x["id"] == (d.get("id") or "")), None)
            if ancien is None and len(self.liste_) >= MAX_WIDGETS:
                raise Refus("%d widgets au maximum. Supprime-en un d'abord." % MAX_WIDGETS)
            w["id"] = self.liste_[ancien]["id"] if ancien is not None else "w" + secrets.token_hex(4)
            l = list(self.liste_)
            if ancien is None:
                l.append(w)
            else:
                l[ancien] = w
            self._garder(l)
        return w

    def supprimer(self, id_):
        with self.verrou:
            self._garder([w for w in self.liste_ if w["id"] != id_])

    def _garder(self, l):
        ids = {a["id"] for w in l for b in w["boutons"] for a in b["actions"] if a["t"] == "appli"}
        applis = {i: self.app.applis.trouver(i) or self.applis.get(i) for i in ids}
        self.ecrire(self.chemin, {"widgets": l, "applis": applis})
        self.liste_, self.applis = l, applis

    def cibles(self):
        """Applis ouvertes qui peuvent recevoir des touches."""
        if self.demo:
            return [{"exe": "FL64.exe", "nom": "FL Studio"}, {"exe": "Discord.exe", "nom": "Discord"}]
        if not WINDOWS:
            return []
        import psutil
        out = {}
        for pid in self.app.fenetres():
            try:
                exe = psutil.Process(pid).name()
            except psutil.Error:
                continue
            if exe.lower() not in REFUSEES:
                out.setdefault(exe.lower(), {"exe": exe, "nom": self.app.mesures._nom(exe, pid)[:40]})
        return sorted(out.values(), key=lambda x: x["nom"].lower())

    def appuyer(self, id_, n):
        """Lance les actions d'un bouton. Repond des la fin, ou apres 3 s si ca continue. Un deuxieme appui pendant ce temps arrete la suite."""
        w = next((w for w in self.liste_ if w["id"] == id_), None)
        if not w or isinstance(n, bool) or not isinstance(n, int) or not 0 <= n < len(w["boutons"]):
            raise Refus("Ce bouton n'existe plus.")
        if not self.marche.acquire(blocking=False):
            self.arret.set()
            return {"arrete": True}
        self.arret.clear()
        b, res, fini = w["boutons"][n], {}, threading.Event()

        def suite():
            suivi = {}
            try:
                for a in b["actions"]:
                    if self.arret.is_set():
                        res["arrete"] = True
                        break
                    self._faire(a, suivi)
                res.setdefault("ok", True)
            except Refus as e:
                log.info("widget %s, bouton %s : %s", w["nom"], b["nom"], e)
                res["erreur"] = str(e)
            except Exception as e:
                log.exception("widget %s, bouton %s", w["nom"], b["nom"])
                res["erreur"] = "L'action n'a pas marché (%s)." % type(e).__name__
            finally:
                self.marche.release()
                fini.set()
        log.info("widget %s : %s", w["nom"], b["nom"])
        threading.Thread(target=suite, daemon=True).start()
        if not fini.wait(3):
            return {"ok": True, "encours": True}
        return res

    def _faire(self, a, suivi):
        t, p = a["t"], self.app
        if t == "attendre":
            self.arret.wait(a["s"])
        elif t == "touche":
            if self.demo:
                return self.journal.append((a["exe"], a["k"]))
            mods, k = lire_touche(a["k"])
            verifier_exe(a["exe"])
            activer(a["exe"], a["nom"])
            q = question()
            if q and suivi and q != suivi.get(a["exe"], q):       # une question vient d'apparaitre : la touche suivante y repondrait au hasard
                raise Refus("%s pose une question sur l'écran du PC. Réponds-y, puis réessaie." % a["nom"])
            taper(mods, k)
            time.sleep(0.08)
            suivi[a["exe"]] = q
        elif t == "appli":
            app = p.applis.trouver(a["id"]) or self.applis.get(a["id"])
            if not app:
                raise Refus("%s n'est plus sur ce PC." % a["nom"])
            p.applis.demarrer(app)
        elif t == "site":
            if self.demo:
                self.journal.append(("site", a["url"]))
            elif WINDOWS:
                os.startfile(a["url"])
            else:
                webbrowser.open(a["url"])
        elif t == "pc":
            p.arret.demander(a["v"])
        elif t == "obs":
            e = p.obs.agir(a["v"], a.get("scene"))
            if e:
                raise Refus(e)
        elif t == "son":
            p.son.regler(a["v"], False)
        elif t == "muet":
            p.son.regler(muet=not p.son.lire()["muet"] if a["v"] == "inverse" else a["v"] == "oui")
        elif t == "micro":
            m = p.son.micro()
            if not m or not p.son.micro(not m["muet"] if a["v"] == "inverse" else a["v"] == "oui"):
                raise Refus("Aucun micro trouvé sur le PC.")
        elif t == "musique":
            l = p.musique.lire()
            if a["v"] in ("pause", "lecture"):
                l = [m for m in l if bool(m["joue"]) == (a["v"] == "pause")]
                for m in l if a["v"] == "pause" else l[:1]:
                    p.musique.agir(m["id"], "lecture")
            else:
                l = [m for m in l if m.get(a["v"])]
                if not l:
                    raise Refus("Aucun lecteur ne peut changer de titre en ce moment.")
                p.musique.agir(l[0]["id"], a["v"])
