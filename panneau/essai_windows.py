import json, os, sys, tempfile, time
d = tempfile.mkdtemp(); os.environ["PANNEAU_DONNEES"] = d
import logging; logging.basicConfig(level=20, stream=sys.stdout)
import panneau, extras
a = panneau.Panneau(panneau.charger_reglages())
b = extras.adresse_box(); print("box", b, extras.ping(b) if b else None); print("ping soi-meme", extras.ping("127.0.0.1")); print("adresse morte", extras.ping("192.0.2.1"), "1.1.1.1", extras.ping("1.1.1.1"))
a.connexion.etat(); time.sleep(5); print(a.connexion.etat())
c = extras.Connexion(); c.CIBLE = "127.0.0.1"; c.etat(); time.sleep(4); print("local", c.etat()["verdict"])
t = time.time(); print("luminosite", a.luminosite.etat(), a.luminosite.regler(None, 50), a.luminosite.regler(0, 50), "%.2f s" % (time.time() - t))
print(a.minuteurs.ajouter("Pizza", 5)); time.sleep(8); print(a.minuteurs.etat()); t = time.time(); extras.sonner(); print("son %.1f s" % (time.time() - t))
