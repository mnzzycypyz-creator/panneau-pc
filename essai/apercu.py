"""apercu.py - photographie la vraie app avec le style ou le widget partage. Le navigateur Edge, deja present dans Windows, dessine la page sans rien afficher a l'ecran."""
import glob
import json
import logging
import os
import shutil
import subprocess
import tempfile

ICI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "apercu")
log = logging.getLogger("bugs")


def navigateur():
    if os.environ.get("APERCU_NAVIGATEUR"):
        return os.environ["APERCU_NAVIGATEUR"]
    for base in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        for suite in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
            c = os.path.join(os.environ.get(base) or "", suite)
            if os.environ.get(base) and os.path.isfile(c):
                return c
    return None


def faire(donnees):
    """PNG 1200 x 800, ou None si ca n'a pas marche. `donnees` : titre, sous, couleurs, et style ou widget."""
    n = navigateur()
    if not n:
        log.warning("apercu : pas de navigateur")
        return None
    d = tempfile.mkdtemp(prefix="panneau-apercu-")
    try:
        for f in glob.glob(os.path.join(ICI, "*.html")):
            shutil.copy(f, d)
        with open(os.path.join(d, "donnees.js"), "w", encoding="utf-8") as f:
            f.write("window.PARTAGE=" + json.dumps(donnees).replace("<", "\\u003c") + ";")
        s = os.path.join(d, "image.png")
        subprocess.run([n, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--mute-audio", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-sync", "--host-resolver-rules=MAP * ~NOTFOUND",
                        "--allow-file-access-from-files", "--user-data-dir=" + os.path.join(d, "profil"), "--window-size=1200,800", "--force-device-scale-factor=1.5", "--virtual-time-budget=9000", "--screenshot=" + s,
                        "file:///" + os.path.join(d, "carte.html").replace("\\", "/").lstrip("/")] + (["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, creationflags=0x08000000 if os.name == "nt" else 0)
        with open(s, "rb") as f:
            return f.read()
    except (OSError, subprocess.SubprocessError) as e:
        log.warning("apercu : %r", e)
        return None
    finally:
        shutil.rmtree(d, ignore_errors=True)
