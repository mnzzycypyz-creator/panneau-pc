import json, os, subprocess, sys, tempfile, time
d = tempfile.mkdtemp(); os.environ["PANNEAU_DONNEES"] = d
json.dump({"actif": True, "parties": [{"id": "a", "jeu": "POLYGON", "debut": time.strftime("%Y-%m-%d 01:00"), "duree": 5732, "gpu_max": 64, "gpu_moy": 60, "charge": 90, "proc_max": 70, "proc_moy": 60, "cpu": 40, "ram": 50, "courbe": [1, 2]}]}, open(os.path.join(d, "parties.json"), "w"))
import logging; logging.basicConfig(level=20, stream=sys.stdout)
import panneau, services, plus
j = os.path.join(d, "steamapps", "common", "Essai"); os.makedirs(j); exe = os.path.join(j, "jeu.exe")
print(subprocess.run(["powershell", "-NoProfile", "-Command", "Add-Type -ReferencedAssemblies System.Windows.Forms -OutputType WindowsApplication -OutputAssembly '%s' -TypeDefinition 'using System.Windows.Forms; class P { [System.STAThread] static void Main() { Application.Run(new Form()); } }'" % exe], capture_output=True, text=True).stderr[:300], os.path.exists(exe))
import ctypes
def lancer():
    p = subprocess.Popen([exe]); time.sleep(2); u = ctypes.windll.user32; l = []
    F = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def f(h, _):
        n = ctypes.c_ulong(); u.GetWindowThreadProcessId(ctypes.c_void_p(h), ctypes.byref(n))
        if n.value == p.pid and u.IsWindowVisible(ctypes.c_void_p(h)): l.append(h)
        return True
    u.EnumWindows(F(f), None); u.keybd_event(0x12, 0, 0, 0); print("fenetre", l, l and u.SetForegroundWindow(ctypes.c_void_p(l[0]))); u.keybd_event(0x12, 0, 2, 0); time.sleep(2); return p
a = panneau.Panneau(panneau.charger_reglages()); print("bilan", a.parties.etat()["bilan"])
vol = {"discord.exe": [80, False]}
a.son.volumes = lambda: [{"id": k, "volume": v, "muet": m} for k, (v, m) in vol.items()]
def r(i, v=None, m=None): vol[i] = [v if v is not None else vol[i][0], m if m is not None else vol[i][1]]; return True
a.son.regler_appli = r

def attendre(quoi, n):
    t = time.time()
    while vol["discord.exe"][0] != n and time.time() - t < 15: time.sleep(0.02)
    print(quoi, vol, "%.2f s" % (time.time() - t))
t = time.time(); [services.programmes_ouverts() for _ in range(20)]; print("photo des programmes : %.1f ms, %d noms" % ((time.time() - t) * 50, len(services.programmes_ouverts())), "python.exe" in services.programmes_ouverts())
p = lancer(); a.devant.etat(); time.sleep(3); r("discord.exe", 25); print("garder", a.son_jeu.garder(True)); time.sleep(1); p.kill(); attendre("premiere fermeture -> 80 :", 80)
p = subprocess.Popen([exe]); attendre("relance -> 25 :", 25); p.kill(); attendre("fermeture -> 80 :", 80)
c = os.path.join(j, "Essai.exe".replace("Essai", "JeuEAC")); src = "[assembly: System.Reflection.AssemblyTitle(\"Easy Anti-Cheat Bootstrapper (EOS)\")] class P { static void Main() {} }"
open(os.path.join(d, "e.cs"), "w").write(src); subprocess.run([r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe", "/nologo", "/out:" + c, os.path.join(d, "e.cs")]); from commun import description; print("anti-triche :", description(c), plus.Parties.est_un_jeu(c), "jeu :", plus.Parties.est_un_jeu(exe))
