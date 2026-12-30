"""jeux.py - les volumes gardes pour chaque jeu, et le bilan des sept derniers jours."""
import datetime
import json
import logging
import threading
import time

log = logging.getLogger("panneau")


class SonParJeu:
    """Quand un jeu demarre, remet les volumes choisis pour lui. Quand il se ferme, remet ceux d'avant.
    Une appli ouverte apres le jeu est reglee a son arrivee, une seule fois : ensuite la personne reste libre d'y toucher."""
    PAS = 0.5

    def __init__(self, son, devant, nommer, chemin, ecrire, demo=False, ouverts=lambda: set()):
        self.son, self.devant, self.nommer, self.chemin, self.ecrire, self.demo = son, devant, nommer, chemin, ecrire, demo
        self.ouverts, self.a_ecrire, self.depart, self.presse, self.prochain = ouverts, False, {}, 0, 0
        self.verrou, self.profils, self.jeu, self.faits, self.avant = threading.RLock(), {}, None, set(), {}
        try:
            with open(chemin, encoding="utf-8") as f:
                self.profils = {str(k): {"nom": str(p["nom"])[:40], "volumes": {str(a): {"volume": max(0, min(100, int(v["volume"]))), "muet": v["muet"] is True} for a, v in p["volumes"].items()}} for k, p in json.load(f).items()}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        if not demo:
            threading.Thread(target=self._fil, daemon=True).start()

    def etat(self):
        j = self.devant.etat()["jeu"]
        return {"jeu": j and {"exe": j, "nom": self._nom(j)}, "garde": j in self.profils, "profils": sorted(({"exe": k, "nom": p["nom"]} for k, p in self.profils.items()), key=lambda x: x["nom"].lower())}

    def _nom(self, exe):
        if exe in self.profils:
            return self.profils[exe]["nom"]
        p = getattr(self.devant, "jeu", None)
        return (self.nommer(exe, p.pid) if p else exe.rsplit(".", 1)[0])[:40]

    def _garder(self):
        if not self.demo:
            self.ecrire(self.chemin, self.profils)

    def garder(self, oui):
        """Retient les volumes du moment pour le jeu en cours, ou les oublie."""
        with self.verrou:
            j = self.devant.etat()["jeu"]
            if not j:
                return False
            if oui:
                l = self.son.volumes()
                self.profils[j] = {"nom": self._nom(j), "volumes": {x["id"]: {"volume": x["volume"], "muet": bool(x["muet"])} for x in l}}
                self.jeu, self.faits = j, {x["id"] for x in l}
                for x in l:                                                # a la fermeture, chaque appli retrouve son volume d'avant le jeu
                    v = self.depart.get(x["id"])
                    if v and x["id"] != j and v != {"volume": x["volume"], "muet": bool(x["muet"])}:
                        self.avant.setdefault(x["id"], v)
            else:
                self.profils.pop(j, None)
                self.avant = {}
            self._garder()
            return True

    def oublier(self, exe):
        with self.verrou:
            if self.profils.pop(exe, None):
                self._garder()

    def noter(self, appli, volume=None, muet=None):
        """Un volume change depuis le panneau pendant le jeu fait partie de ses reglages."""
        with self.verrou:
            j = self.devant.etat()["jeu"]
            if j not in self.profils:
                return
            v = self.profils[j]["volumes"].get(appli) or next(({"volume": x["volume"], "muet": bool(x["muet"])} for x in self.son.volumes() if x["id"] == appli), None)
            if v:
                self.profils[j]["volumes"][appli] = dict(v, **({} if volume is None else {"volume": round(volume)}), **({} if muet is None else {"muet": muet}))
                self.faits.add(appli)
                if appli in self.depart and appli != j:
                    self.avant.setdefault(appli, self.depart[appli])
                self.a_ecrire = True                                       # ecrit par le fil : un curseur qui glisse n'attend pas le disque

    def passer(self):
        """Un tour de surveillance."""
        with self.verrou:
            # le programme du jeu suffit : sa fenetre n'arrive que bien plus tard
            o = self.ouverts()
            j = self.jeu if self.jeu in o and self.jeu in self.profils else next((k for k in self.profils if k in o), None) or self.devant.etat()["jeu"]
            if j != self.jeu:
                self.jeu, self.faits, self.presse = j, set(), time.monotonic() + 20
                self.depart = {x["id"]: {"volume": x["volume"], "muet": bool(x["muet"])} for x in self.son.volumes()} if j and not self.avant else {}
            p = self.profils.get(j, {"volumes": {}})["volumes"]
            rendre = [a for a in self.avant if a not in p]                 # une appli deja fermee attend ici : elle sera remise a son retour
            t = time.monotonic()
            if not rendre and set(p) <= self.faits or t > self.presse and t < self.prochain:
                return
            self.prochain = t + 5                                          # passe le lancement, chercher les applis absentes peut attendre : le PC est pris par le jeu
            for x in self.son.volumes():
                a, v = x["id"], None
                if a in rendre:
                    v = self.avant.pop(a)
                elif a in p and a not in self.faits:
                    v = p[a]
                    self.faits.add(a)
                    if a != j and (x["volume"], bool(x["muet"])) != (v["volume"], v["muet"]):
                        self.avant.setdefault(a, {"volume": x["volume"], "muet": bool(x["muet"])})
                if v and (x["volume"], bool(x["muet"])) != (v["volume"], v["muet"]):
                    self.son.regler_appli(a, v["volume"], v["muet"])
                    log.info("son : %s a %d %%, %s", a, v["volume"], "comme avant" if a in rendre else "pour ce jeu")

    def _fil(self):
        while True:
            time.sleep(self.PAS if self.profils else 2)
            try:
                if self.a_ecrire:
                    self.a_ecrire = False
                    self._garder()
                self.passer()
            except Exception as e:
                log.warning("son par jeu : %r", e)


def bilan(histoire, aujourdhui=None):
    """Sept derniers jours, compares aux sept d'avant. `histoire` : [debut, jeu, duree, gpu_max, proc_max], du plus recent au plus ancien."""
    a = aujourdhui or datetime.date.today()
    jours = [(a - datetime.timedelta(days=6 - i)).isoformat() for i in range(7)]
    avant = {(a - datetime.timedelta(days=i)).isoformat() for i in range(7, 14)}
    l = [h for h in histoire if h[0][:10] in jours]
    jeux = {}
    for h in l:
        jeux[h[1]] = jeux.get(h[1], 0) + h[2]
    chaud = max((h for h in l if h[3] or h[4]), key=lambda h: h[3] or h[4], default=None)
    return {"total": sum(h[2] for h in l), "avant": sum(h[2] for h in histoire if h[0][:10] in avant), "nombre": len(l), "jours": [[j, sum(h[2] for h in l if h[0][:10] == j)] for j in jours],
            "jeux": sorted(([k, v] for k, v in jeux.items()), key=lambda x: -x[1])[:5], "gpu_max": max((h[3] for h in l if h[3]), default=None), "proc_max": max((h[4] for h in l if h[4]), default=None), "chaud": chaud and chaud[1]}
