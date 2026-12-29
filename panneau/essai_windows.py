import ctypes, io, json, os, subprocess, sys, tempfile, time, threading, struct
d = tempfile.mkdtemp(); os.environ["PANNEAU_DONNEES"] = d
import logging; logging.basicConfig(level=20, stream=sys.stdout)
import panneau, services, obs, widgets, plus
a = panneau.Panneau(panneau.charger_reglages()); A = a.arret
def ps(c): r = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", c], capture_output=True, text=True); r.stderr and print("PS", r.stderr[:500])
print("== presse-papiers"); plus.presse_papiers("héllo 🎮\nligne 2"); print(services.lire_presse())
f = os.path.join(d, "été à moi.txt"); open(f, "w").write("abc"); ps("Set-Clipboard -Path '%s'" % f); print(services.lire_presse()); v = a.vers.prendre(); print(v); t = a.vers.donner(v["fichiers"][0]["t"]); print(t[:3], t[3].read()); t[3].close()
ps("Set-Clipboard -Path '%s'" % d); print(a.vers.prendre())
ps("Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $b=New-Object System.Drawing.Bitmap 7,5; $b.SetPixel(1,0,[System.Drawing.Color]::FromArgb(255,10,20,30)); [System.Windows.Forms.Clipboard]::SetImage($b); Start-Sleep 1")
r = services.lire_presse(); i = r.get("image"); p = services.dib_png(i) if r.get("dib") else i; print({k: (len(x) if isinstance(x, bytes) else x) for k, x in r.items()}, p and p[:8]); open(os.path.join(d, "i.png"), "wb").write(p or b"")
ps("Add-Type -AssemblyName System.Drawing; $b=[System.Drawing.Bitmap]::FromFile('%s'); Write-Output $b.Width | Out-File '%s'; $b.GetPixel(1,0).ToString() | Out-File -Append '%s'" % (os.path.join(d, "i.png"), os.path.join(d, "o"), os.path.join(d, "o"))); print(open(os.path.join(d, "o"), encoding="utf-16").read().split("\n"))
ps("Add-Type -AssemblyName System.Windows.Forms; $o=New-Object System.Windows.Forms.DataObject; $o.SetText('secret'); $o.SetData('ExcludeClipboardContentFromMonitorProcessing',$true); [System.Windows.Forms.Clipboard]::SetDataObject($o,$true)"); print(a.vers.prendre())
ps("Add-Type -AssemblyName System.Windows.Forms; $o=New-Object System.Windows.Forms.DataObject; $o.SetText('secret2'); $o.SetData('CanIncludeInClipboardHistory',(New-Object System.IO.MemoryStream(,[byte[]](0,0,0,0)))); [System.Windows.Forms.Clipboard]::SetDataObject($o,$true)"); print(a.vers.prendre())
print("== devant", a.devant.etat()); n = subprocess.Popen(["notepad.exe"]); time.sleep(3); print(a.devant.etat())
print("== volumes"); 
try: print(a.son.volumes(), a.son.regler_appli("x.exe", 5))
except Exception as x: print(repr(x))
print("== obs", a.obs.etat()); a.obs.regler(True); time.sleep(1); print(a.obs.etat(), a.obs.agir("enregistrer"))
print("== arret"); faits = []; vrai = subprocess.run
subprocess.run = lambda c, **k: faits.append(c)
A.DELAI = 1; A.demander("eteindre"); print(A.etat()); time.sleep(1.5); A.demander("redemarrer"); A.demander("annuler"); time.sleep(1.5); print(faits, A.etat(), A.demander("eteindre", 9999), A.demander("rm")); subprocess.run = vrai
A._privilege(); w = ctypes.wintypes
class L(ctypes.Structure): _fields_ = [("a", w.DWORD), ("b", w.LONG)]
print("veille possible :", ctypes.windll.powrprof.IsPwrSuspendAllowed()); print("shutdown /t 600 accepte :", vrai(["shutdown", "/s", "/t", "600"]).returncode, "annule :", vrai(["shutdown", "/a"]).returncode)
print("verrou :", ctypes.windll.user32.LockWorkStation())
