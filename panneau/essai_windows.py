import ctypes, io, json, os, sys, tempfile, time
d = tempfile.mkdtemp(); os.environ["PANNEAU_DONNEES"] = d
import plus, panneau, widgets
from ctypes import wintypes as w
print("== dossier", plus.telechargements())
e = plus.Envois(); b = os.urandom(3000000); print(e.recevoir("../../Photo d'été?.jpg", len(b), io.BytesIO(b)), e.recevoir("Photo d'été?.jpg", 5, io.BytesIO(b"abcde"))[1]["recus"])
p = os.path.join(e.dossier, e.recus[1]); print(open(p, "rb").read() == b, open(p + ":Zone.Identifier").read().split(), e.recevoir("a.LNK", 5, io.BytesIO(b"abcde"))[0], e.recevoir("con.txt", 5, io.BytesIO(b"abcde"))[1]["nom"], e.recevoir("x.jpg", 9, io.BytesIO(b"abc")) if 0 else "")
try: e.recevoir("coupe.jpg", 9, io.BytesIO(b"abc"))
except ConnectionError as x: print("coupe :", x, sorted(os.listdir(e.dossier)))
print("== presse-papiers", plus.presse_papiers("héllo 🎮\nligne 2"))
import subprocess; print(subprocess.run(["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8;Get-Clipboard"], capture_output=True).stdout.decode())
print("== jeux", plus.Parties.connus_de_windows(), [plus.Parties.est_un_jeu(x) for x in (r"C:\Program Files (x86)\Steam\steamapps\common\Phasmophobia\Phasmophobia.exe", r"D:\Epic Games\rocketleague\Binaries\Win64\RocketLeague.exe", r"C:\Program Files (x86)\Steam\steam.exe", r"C:\Program Files (x86)\Steam\steamapps\common\wallpaper_engine\wallpaper64.exe", r"C:\Program Files\Google\Chrome\Application\chrome.exe")])
a = panneau.Panneau(panneau.charger_reglages())
pa = a.parties; print("devant", pa._devant()); c = {"jeu": "Essai", "t0": time.time() - 400, "fin": 0, "m": [], "p": None}
for _ in range(3): pa.noter(c); time.sleep(0.3)
pa._finir(c); print(json.dumps(pa.etat()["parties"], ensure_ascii=False))
print("== audio"); 
try: print(a.son.sorties(), a.son.micro(), a.son.lire(), a.son.choisir_sortie("x"))
except Exception as x: print("audio :", repr(x))
print("== souris"); q = a.pointeur; print(q.etat()); q.regler(True); print(q.etat(), json.load(open(os.path.join(d, "reglages.json")))["pointeur"])
u = ctypes.windll.user32; pt = w.POINT(); u.GetCursorPos(ctypes.byref(pt)); av = (pt.x, pt.y)
try: print(q.agir({"dx": 40, "dy": 25})); time.sleep(0.2); u.GetCursorPos(ctypes.byref(pt)); print(av, "->", (pt.x, pt.y)); print(q.agir({"molette": -120, "clic": "gauche"}), q.agir({"texte": "é🎮a", "effacer": 2, "touche": "ctrl+a"}), q.agir({"touche": "alt+f4"}), q.agir({"texte": 5}))
except Exception as x: print("souris :", repr(x))
print("== maj"); t = time.time(); m = plus.Maj(a, "1.3.1", panneau.DEPOT, d, True); f = m._telecharger("1.3.2"); print(f, os.path.getsize(f), m.fait, round(time.time() - t, 1)); a.annonces.version = None; print(m.chercher())
try: m._telecharger("0.0.1")
except Exception as x: print("absente :", repr(x))
