import json, os, subprocess, sys, tempfile, time
d = tempfile.mkdtemp(); os.environ["PANNEAU_DONNEES"] = d
json.dump({"actif": True, "parties": [{"id": "a", "jeu": "POLYGON", "debut": time.strftime("%Y-%m-%d 01:00"), "duree": 5732, "gpu_max": 64, "gpu_moy": 60, "charge": 90, "proc_max": 70, "proc_moy": 60, "cpu": 40, "ram": 50, "courbe": [1, 2]}]}, open(os.path.join(d, "parties.json"), "w"))
import logging; logging.basicConfig(level=20, stream=sys.stdout)
import panneau, services, plus
j = os.path.join(d, "steamapps", "common", "Essai"); os.makedirs(j); exe = os.path.join(j, "jeu.exe")
import shutil; shutil.copy(r"C:\Windows\System32\charmap.exe", exe)
a = panneau.Panneau(panneau.charger_reglages()); print("bilan", a.parties.etat()["bilan"])
vol = {"discord.exe": [80, False]}
a.son.volumes = lambda: [{"id": k, "volume": v, "muet": m} for k, (v, m) in vol.items()]
def r(i, v=None, m=None): vol[i] = [v if v is not None else vol[i][0], m if m is not None else vol[i][1]]; return True
a.son.regler_appli = r
print("rien :", a.son_jeu.garder(True), a.son_jeu.etat())
p = subprocess.Popen([exe]); time.sleep(4); print("devant", a.devant.etat()); r("discord.exe", 25); print("garder", a.son_jeu.garder(True), a.son_jeu.etat()); p.kill(); time.sleep(5); print("ferme", a.devant.etat()); r("discord.exe", 80); time.sleep(4)
p = subprocess.Popen([exe]); time.sleep(3); a.devant.etat(); time.sleep(5); print("relance -> 25 :", vol); p.kill(); time.sleep(8); print("ferme -> 80 :", vol, open(os.path.join(d, "sons.json")).read())
