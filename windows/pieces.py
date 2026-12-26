"""Telecharge les pieces de pieces.txt (Python pour Windows et ses bibliotheques) et verifie leur empreinte."""
import hashlib, io, os, re, sys, tarfile, urllib.request, zipfile
import zstandard

ici, sortie = os.path.dirname(os.path.abspath(__file__)), sys.argv[1]
for ligne in open(os.path.join(ici, "pieces.txt")):
    empreinte, url = ligne.split()
    fichier = url.rsplit("/", 1)[1]
    cible = os.path.join(sortie, re.match(r"[a-z0-9_-]+?(?=-\d+\.)", fichier)[0])
    if os.path.exists(cible):
        continue
    b = urllib.request.urlopen(url).read()
    if hashlib.sha256(b).hexdigest() != empreinte:
        sys.exit("empreinte differente : " + fichier)
    if fichier.endswith(".conda"):
        z = zipfile.ZipFile(io.BytesIO(b))
        interieur = z.read(next(n for n in z.namelist() if n.startswith("pkg-")))
        t = tarfile.open(fileobj=io.BytesIO(zstandard.ZstdDecompressor().stream_reader(interieur).read()))
    else:
        t = tarfile.open(fileobj=io.BytesIO(b))
    t.extractall(cible, filter="data")
    print("ok", fichier)
