import json, os, subprocess, sys, time, tempfile
d = tempfile.mkdtemp(); os.environ["PANNEAU_DONNEES"] = d
import sante as s
print("== lecture"); t = time.time(); f = s.lire_windows(); f["espaces"] = s.espaces(); print(round(time.time() - t, 1), json.dumps(f, ensure_ascii=False)[:3500])
print("== temp", s.dossier_temp(), sum(x for _, x in s.vieux_fichiers(tempfile.gettempdir())) // s.Mo)
print("== carte"); o = os.path.join(d, "c.json"); t = time.time()
p = subprocess.run([sys.executable, "panneau/panneau.py", "--test-carte", o], capture_output=True, text=True); print(p.returncode, p.stderr[-800:], round(time.time() - t, 1), open(o).read() if os.path.exists(o) else None)
print("== disque", s.essai_disque(d, lambda p: None))
import ctypes
import panneau
a = panneau.Panneau(panneau.charger_reglages()); w = a.sante
w.tester(); vus = []
while w.cours:
    c = dict(w.cours); vus.append((c["etape"], c["fait"])) if not vus or vus[-1] != (c["etape"], c["fait"]) else None; time.sleep(0.5)
print("== parcours", vus); e = w.etat(); print(e["message"], json.dumps(w.test, ensure_ascii=False))
for c in e["composants"]: print(c["titre"], "|", c["nom"], "|", c["etat"], "|", c["phrase"], "|", c["mesures"], "|", [k["texte"][:60] for k in c["conseils"]])
print("== arret"); w.tester(); time.sleep(3); w.arreter()
while w.cours: time.sleep(0.2)
print(w.etat()["message"], [x for x in os.listdir(d)])
b = os.path.join(tempfile.gettempdir(), "vieux-panneau"); os.makedirs(b, exist_ok=True)
for n, j in (("a", 9), ("b", 1)):
    q = os.path.join(b, n); open(q, "wb").write(b"x" * 5000); k = time.time() - j * 86400; os.utime(q, (k, k))
print("== vieux (creation recente : rien a effacer)", [x for x, _ in s.vieux_fichiers(b)])
