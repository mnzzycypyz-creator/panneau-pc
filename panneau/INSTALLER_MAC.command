#!/bin/bash
# Installe le panneau (Mac), ou le met a jour, puis le lance.
cd "$(dirname "$0")" || exit 1
fin() { echo; read -n 1 -s -r -p "Appuie sur une touche pour fermer."; echo; exit "$1"; }
PY=""
for p in python3.13 python3.12 python3.11 python3.14 python3 /usr/local/bin/python3 /opt/homebrew/bin/python3; do
  if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then PY="$p"; break; fi
done
if [ -z "$PY" ]; then echo "Il manque Python 3. Telecharge-le sur python.org, installe-le, puis recommence."; fin 1; fi
if [ ! -x venv/bin/python ]; then
  "$PY" -m venv venv || { rm -rf venv; echo "L'installation a echoue. Telecharge-le sur python.org, installe-le, puis recommence."; fin 1; }
fi
venv/bin/python "$PWD/panneau.py" --arreter >/dev/null 2>&1
venv/bin/python -m pip install --disable-pip-version-check -r bibliotheques.txt || { echo "L'installation a echoue : envoie cette fenetre a Claude."; fin 1; }
nohup venv/bin/python "$PWD/panneau.py" >/dev/null 2>&1 &
echo
echo "C'EST INSTALLE. Le panneau s'ouvre dans ton navigateur."
echo "Si le Mac demande l'autorisation de controler Spotify ou Musique, ou d'accepter des connexions : autorise."
command -v media-control >/dev/null 2>&1 || echo "Pour voir aussi YouTube, Twitch ou Deezer : installe Homebrew (brew.sh), puis tape : brew install media-control"
read -r -p "Lancer le panneau tout seul a chaque demarrage ? (o/n) " R
if [ "$R" = "o" ] || [ "$R" = "O" ]; then venv/bin/python "$PWD/panneau.py" --auto-oui; else venv/bin/python "$PWD/panneau.py" --auto-non; fi
fin 0
