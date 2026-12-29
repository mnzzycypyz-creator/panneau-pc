"""partage.py - lit les codes de l'app (style ou widget) et les presente : ce que fait chaque bouton, ou une petite image des couleurs."""
import base64
import json
import re
import struct
import zlib

import widgets

STYLES = {"sobre": "Sobre", "clair": "Clair", "neon": "Néon", "retro": "Rétro", "perso": "Design fait main"}
DEPART = {"sobre": ("#171a24", "#222736", "#eef0f6", "#eef0f6", 22), "clair": ("#e6ebf2", "#ffffff", "#1b2333", "#1b2333", 26), "neon": ("#0b0620", "#150c33", "#f3edff", "#38e1ff", 4), "retro": ("#3f6b73", "#d6cfbd", "#221f18", "#1d2f6f", 0)}
COULEURS = {"Bleu": "#2f6fed", "Vert": "#1f9d63", "Orange": "#ff9f1c", "Rose": "#ff5fa2", "Violet": "#8b5cf6", "Rouge": "#d93a34"}
FONDS = {"aurore": "Aurore", "braise": "Braise", "ocean": "Océan", "sable": "Sable"}


def ouvrir(marque, texte):
    """Le JSON cache derriere `marque`, meme suivi de texte. None sans code ; Refus si le code est coupe."""
    m = re.search(re.escape(marque) + r"([\w-]+)", re.sub(r"[\s`]", "", texte or ""), re.A)
    if not m:
        return None
    c = m[1][:len(m[1]) - (len(m[1]) % 4 == 1)]
    try:
        d = json.JSONDecoder().raw_decode(base64.urlsafe_b64decode(c + "=" * (-len(c) % 4)).decode("utf-8", "replace"))[0]
        if isinstance(d, dict):
            return d
    except ValueError:
        pass
    raise widgets.Refus("Ce code est coupé ou abîmé.")


def ecrire(marque, d):
    return marque + base64.urlsafe_b64encode(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode()).decode().rstrip("=")


BLOCS = ["chaleur", "son", "musique", "applis", "monteur", "taches", "sante", "micro", "envoi", "parties", "pointeur", "obs", "arret"]
RECENTS = BLOCS[7:]


def raccourcir(d):
    """Le meme style en moins long : l'app remet toute seule ce qui est comme d'habitude."""
    r = {k: v for k, v in d.items() if v not in ("", [], {}, None)}
    demi = d.get("demi") if isinstance(d.get("demi"), dict) else {}
    if d.get("ordre") == BLOCS and all(demi.get(b) is True for b in RECENTS):
        r.pop("ordre")
        r["demi"] = {b: True for b in demi if demi[b] is True and b not in RECENTS}
    for k in ("demi", "caches"):
        if isinstance(r.get(k), dict):
            r[k] = {b: True for b, v in r[k].items() if v is True}
            if not r[k]:
                r.pop(k)
    return ecrire("PANNEAU1-", r)


def sans_code(texte):
    """Le petit mot de la personne, sans le code."""
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"`{0,3}\s*PANNEAUW?1-[\w-]+\s*`{0,3}", " ", texte or "", flags=re.A)).strip()[:900]


def lire_widget(texte):
    d = ouvrir("PANNEAUW1-", texte)
    return d and widgets.verifier(d, lambda i, n: {"id": "", "nom": str(n)[:60]} if n else None)


def lire_style(texte):
    d = ouvrir("PANNEAU1-", texte)
    if d is None:
        return None
    s, p = str(d.get("style")), d.get("perso") if isinstance(d.get("perso"), dict) else {}
    if s not in STYLES or s == "perso" and not p:
        raise widgets.Refus("Ce code est coupé ou abîmé.")
    c = list(DEPART.get(s, DEPART["sobre"]))
    if s == "perso":
        for i, k in enumerate(("fond", "carte", "texte", "accent")):
            if re.fullmatch(r"#[0-9a-fA-F]{6}", str(p.get(k))):
                c[i] = p[k].lower()
        if isinstance(p.get("rond"), (int, float)) and 0 <= p["rond"] <= 36:
            c[4] = round(p["rond"])
    elif str(d.get("couleur")) in COULEURS:
        c[3] = COULEURS[d["couleur"]]
    f = d.get("fond") if isinstance(d.get("fond"), dict) else {}
    k = f.get("image") if f.get("image") in tuple(FONDS) else None
    return {"nom": STYLES[s], "couleurs": c, "fond": FONDS.get(k), "fond_id": k, "brut": d, "code": raccourcir(d)}


def image_style(c):
    """PNG 600 x 340 : une temperature, un curseur et deux petits widgets, aux couleurs du style."""
    L, H = 600, 340
    fond, carte, texte, accent = ([int(x[i:i + 2], 16) for i in (1, 3, 5)] for x in c[:4])
    creux, px = [round(a + (b - a) * .13) for a, b in zip(carte, texte)], [bytearray(bytes(fond) * L) for _ in range(H)]

    def bloc(x, y, l, h, coul, r):
        r = min(r, l // 2, h // 2)
        for j in range(h):
            d = max(r - j, j - (h - 1 - r), 0)
            b = r - int(max(0, r * r - d * d) ** .5) if r and d else 0
            px[y + j][(x + b) * 3:(x + l - b) * 3] = bytes(coul) * (l - 2 * b)
    r = c[4]
    bloc(20, 20, 560, 124, carte, r)
    for x, s in ((44, "f63"), (92, "a4b")):                                # "47", en barres
        for z in {44: ((0, 0, 9, 42), (0, 34, 36, 9), (27, 0, 9, 84)), 92: ((0, 0, 36, 9), (27, 0, 9, 84))}[x]:
            bloc(x + z[0], 40 + z[1], z[2], z[3], texte, 2)
    for i, v in enumerate((60, 25, 45)):
        bloc(330, 48 + i * 30, 220, 9, creux, 4)
        bloc(330, 48 + i * 30, 220 * v // 100, 9, accent, 4)
    bloc(20, 158, 560, 64, carte, r)
    bloc(32, 170, 536, 40, creux, r * 2 // 3)
    bloc(32, 170, 240, 40, accent, r * 2 // 3)
    for x in (20, 306):
        bloc(x, 236, 274, 84, carte, r)
        bloc(x + 18, 254, 110, 10, creux, 4)
        bloc(x + 18, 282, 150, 16, texte, 3)
        bloc(x + 210, 262, 44, 44, accent if x == 20 else creux, r * 2 // 3)
    brut = b"".join(b"\0" + bytes(l) for l in px)

    def b_(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + b_(b"IHDR", struct.pack(">IIBBBBB", L, H, 8, 2, 0, 0, 0)) + b_(b"IDAT", zlib.compress(brut, 9)) + b_(b"IEND", b"")
