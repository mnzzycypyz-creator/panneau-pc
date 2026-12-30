"""commun.py - ce qui est identique sur Windows, Mac et Linux : reconnaitre les sites, le type de lecture, les images."""
import re

ACTIONS = ("lecture", "suivant", "precedent", "aleatoire", "repeter", "position", "muet")

LECTEURS = [("spotify", "Spotify"), ("deezer", "Deezer"), ("applemusic", "Apple Music"), ("itunes", "iTunes"), ("vlc", "VLC"), ("zunemusic", "Lecteur Windows"),
            ("tidal", "TIDAL"), ("soundcloud", "SoundCloud"), ("discord", "Discord")]
NAVIGATEURS = [("chromium", "Chromium"), ("chrome", "Chrome"), ("microsoft-edge", "Edge"), ("edgemac", "Edge"), ("safari", "Safari"), ("msedge", "Edge"), ("microsoftedge", "Edge"), ("firefox", "Firefox"), ("brave", "Brave"),
               ("opera", "Opera"), ("vivaldi", "Vivaldi"), ("norton", "Norton Browser"), ("arc", "Arc")]
SITES = [("youtube music", "YouTube Music"), ("youtube", "YouTube"), ("twitch", "Twitch"), ("spotify", "Spotify"), ("deezer", "Deezer"), ("apple music", "Apple Music"),
         ("soundcloud", "SoundCloud"), ("netflix", "Netflix"), ("disney+", "Disney+"), ("prime video", "Prime Video"), ("kick", "Kick"), ("dailymotion", "Dailymotion")]


DOMAINES = {"music.youtube.com": "YouTube Music", "youtube.com": "YouTube", "twitch.tv": "Twitch", "spotify.com": "Spotify", "deezer.com": "Deezer",
            "music.apple.com": "Apple Music", "soundcloud.com": "SoundCloud", "tidal.com": "TIDAL", "netflix.com": "Netflix", "disneyplus.com": "Disney+",
            "primevideo.com": "Prime Video", "kick.com": "Kick", "dailymotion.com": "Dailymotion", "crunchyroll.com": "Crunchyroll", "france.tv": "france.tv",
            "tf1.fr": "TF1+", "6play.fr": "M6+", "m6.fr": "M6+", "arte.tv": "ARTE", "canalplus.com": "CANAL+", "max.com": "HBO Max", "hbomax.com": "HBO Max"}


def domaine(texte):
    """Un site sans fiche de lecture laisse le navigateur mettre son adresse a la place de l'artiste : 'www.twitch.tv'."""
    t = (texte or "").strip().lower()
    t = re.sub(r"^https?://", "", t).split("/")[0]
    return re.sub(r"^www\.", "", t) if re.fullmatch(r"([a-z0-9-]+\.)+[a-z]{2,10}", t) else None


def est_firefox(appli):
    return bool(re.fullmatch(r"[0-9A-Fa-f]{15,16}", appli))         # Firefox se presente avec un numero, different selon l'installation


def nom_navigateur(appli):
    a = appli.lower()
    if est_firefox(appli):
        return "Firefox"
    return next((nom for cle, nom in NAVIGATEURS if cle in a), None)


def nom_lecteur(appli):
    a = appli.lower()
    connu = next((nom for cle, nom in LECTEURS if cle in a), None)
    if connu:
        return connu
    court = appli.split("!")[-1].split("\\")[-1]
    court = court[:-4] if court.lower().endswith(".exe") else court
    return (court.split(".")[-1] or "Lecteur")[:30].capitalize()


def identifier(appli, titre, artiste, titres_fenetres, url=None):
    """-> (source, titre, artiste) nettoyes. Windows ne donne que le navigateur : le site se devine par son adresse, la fin du titre
    ('xxx - Twitch'), ou le titre de la fenetre quand l'onglet est affiche."""
    nav = nom_navigateur(appli)
    if not nav:
        return nom_lecteur(appli), titre, artiste
    d = domaine(artiste)
    if d:
        artiste = ""
    d = domaine(url) or d                              # Linux et Mac donnent parfois l'adresse exacte de la page
    if d:
        for cle, site in DOMAINES.items():
            if d == cle or d.endswith("." + cle):
                return site, sans_site(titre, site), artiste
    for _, site in SITES:
        if titre.lower().endswith((" - " + site.lower(), " | " + site.lower())):
            return site, sans_site(titre, site), artiste
    t = titre.strip().lower()
    for f in titres_fenetres:
        f = f.lower()
        if len(t) > 2 and t[:40] in f:
            reste = f.replace(t, " ")
            for cle, site in SITES:
                if cle in reste:
                    return site, titre, artiste
    return d or nav, titre, artiste


def sans_site(titre, site):
    return re.sub(r"\s+[-|–]\s+%s$" % re.escape(site), "", titre, flags=re.I).strip() or titre


def meme_programme(appli, exe):
    """Relie le nom donne par le lecteur ('SpotifyAB.SpotifyMusic_x!Spotify') au programme qui joue le son ('Spotify.exe')."""
    def net(t):
        return "".join(c for c in t.lower() if c.isalnum())
    sans = lambda t: t[:-4] if t.lower().endswith(".exe") else t
    a, e = net(appli), net(sans(exe))
    if est_firefox(appli):
        return e == "firefox"
    for cle, prog in (("microsoftedge", "msedge"), ("zunemusic", "microsoftmediaplayer"),
                      ("applemusic", "applemusic amplibraryagent")):       # Apple Music confie le son a un programme separe
        if cle in a:
            return e in prog.split()
    return bool(e) and (e == net(sans(appli.split("\\")[-1])) or len(e) >= 4 and e in a)


SANS_AVANCE = ("Netflix",)       # son lecteur s'arrete sur une erreur (M7375) quand un autre programme deplace la video
MUSIQUES = ("Spotify", "Deezer", "Apple Music", "iTunes", "TIDAL", "SoundCloud", "YouTube Music")
FILMS = ("Netflix", "Disney+", "Prime Video", "HBO Max", "CANAL+", "Crunchyroll", "france.tv", "TF1+", "M6+", "ARTE")
INDICES_MUSIQUE = ("official video", "official music", "official audio", "clip officiel", "audio officiel", "lyric", "paroles", "visualizer")


def genre_media(source, navigateur, titre, artiste, album, duree, type_windows):
    """musique | video | film | serie | direct | None. Windows ne le dit pas de facon fiable (Chrome annonce souvent 'musique' pour tout) :
    on regarde d'abord le site, puis la duree et les mots du titre."""
    long = (duree or 0) >= 65 * 60
    if source in MUSIQUES:
        return "musique"
    if source in FILMS:
        return "film" if long else "serie" if duree else None
    if source in ("Twitch", "Kick"):
        return "video" if duree else "direct"
    if source in ("YouTube", "Dailymotion"):
        t, a = titre.lower(), artiste.lower()
        if not long and (a.endswith("- topic") or a.endswith("vevo") or any(m in t for m in INDICES_MUSIQUE)):
            return "musique"
        return "video"
    if type_windows == 2:
        return "film" if long else "video"
    if album or type_windows == 1 and not navigateur:
        return "musique"
    return "film" if long else None


def type_image(b):
    for debut, t in ((b"\x89PNG", "image/png"), (b"\xff\xd8\xff", "image/jpeg"), (b"BM", "image/bmp"), (b"GIF8", "image/gif")):
        if b.startswith(debut):
            return t
    return "image/webp" if b[:4] == b"RIFF" and b[8:12] == b"WEBP" else None


def valide(d):
    a, v = d.get("action"), d.get("valeur")
    if a not in ACTIONS or not isinstance(d.get("id"), str):
        return False
    if a == "position":
        return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 172800
    if a == "repeter":
        return v in ("non", "titre", "liste")
    return isinstance(v, bool) if a in ("aleatoire", "muet") else True


def description(exe):
    import ctypes
    from ctypes import wintypes
    v = ctypes.WinDLL("version")
    taille = v.GetFileVersionInfoSizeW(exe, None)
    if not taille:
        return None
    buf = ctypes.create_string_buffer(taille)
    if not v.GetFileVersionInfoW(exe, 0, taille, buf):
        return None
    p, n = ctypes.c_void_p(), wintypes.UINT()
    if not v.VerQueryValueW(buf, "\\VarFileInfo\\Translation", ctypes.byref(p), ctypes.byref(n)) or n.value < 4:
        return None
    langue, page = ctypes.cast(p, ctypes.POINTER(wintypes.WORD))[0:2]
    if not v.VerQueryValueW(buf, "\\StringFileInfo\\%04x%04x\\FileDescription" % (langue, page), ctypes.byref(p), ctypes.byref(n)) or not n.value:
        return None
    return ctypes.wstring_at(p.value).strip()[:60] or None
