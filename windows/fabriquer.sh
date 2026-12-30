#!/bin/bash
# Fabrique PanneauPC-Installation.exe, sous Linux (Ubuntu).
# Outils : sudo apt install nsis g++-mingw-w64-x86-64 python3.12 rsync unzip ; pip install zstandard
set -euo pipefail
ICI=$(cd "$(dirname "$0")" && pwd); S=$ICI/../panneau; T=${TRAVAIL:-$ICI/travail}; B=$T/construit; P=$B/python
V=$(grep -oP '^VERSION = "\K[^"]+' "$S/panneau.py")
mkdir -p "$T/pieces" "$T/roues"; python3 "$ICI/pieces.py" "$T/pieces"; C=$T/pieces
grep -v linux "$S/bibliotheques.txt" | sed 's/ ;.*//' > "$T/roues.txt"; echo "typing_extensions==4.16.0" >> "$T/roues.txt"
python3 -m pip download -q --no-deps --only-binary=:all: --platform win_amd64 --python-version 3.12 --implementation cp -d "$T/roues" -r "$T/roues.txt"

# 1. le programme : fenetre, icone pres de l'horloge, lancement de Python
cd "$ICI"
x86_64-w64-mingw32-windres "-DV_NUM=${V//./,},0" "-DV_TXT=\\\"$V\\\"" hote.rc "$T/hote.o"
rm -rf "$B"; mkdir -p "$P/DLLs" "$P/Lib/site-packages" "$B/app"
x86_64-w64-mingw32-g++ -O2 -Wall -municode -mwindows -static -s hote.cpp "$T/hote.o" -o "$B/Panneau PC.exe" -lws2_32 -ldwmapi -lshell32 -lole32 -luuid -ladvapi32 -lgdi32
cp "$C/webview2-com-sys/webview2-com-sys-0.38.0/x64/WebView2Loader.dll" "$B/"

# 2. Python, seulement ce qui sert
cp "$C"/python/python3{12,}.dll "$C"/vc14_runtime/{vcruntime140,vcruntime140_1,msvcp140}.dll "$C/libzlib/zlib.dll" "$P/"
for x in openssl/Library/bin/lib{ssl,crypto}-3-x64 liblzma/Library/bin/liblzma libexpat/Library/bin/libexpat libsqlite/Library/bin/sqlite3 libffi/Library/bin/ffi-8 bzip2/Library/bin/libbz2; do cp "$C/$x.dll" "$P/"; done
for f in "$C"/python/DLLs/*.pyd; do case ${f##*/} in _test*|_tkinter*|_msi*|xx*|_ctypes_test*) ;; *) cp "$f" "$P/DLLs/";; esac; done
rsync -a --exclude={__pycache__,site-packages,test,tests,idlelib,tkinter,turtledemo,ensurepip,lib2to3,venv,msilib,pydoc_data,curses} "$C/python/Lib/" "$P/Lib/"
for w in "$T"/roues/*.whl; do unzip -qo "$w" -d "$P/Lib/site-packages"; done
rm -rf "$P"/Lib/site-packages/{psutil/tests,comtypes/test,bin}

# 3. le panneau
cp "$S"/{panneau,commun,widgets,sante,plus,services,obs,jeux,extras}.py "$B/app/"; cp -r "$S/web" "$S/outils" "$B/app/"
python3.12 -m compileall -q -j0 --invalidation-mode unchecked-hash -s "$B" -p . "$P/Lib" "$B/app"
{ echo "Panneau PC utilise ces logiciels libres ou gratuits."; cat licence-webview2.txt
  { echo "$C/python/LICENSE_PYTHON.txt"; find "$C"/{openssl,libffi,libexpat,libsqlite,bzip2,liblzma,libzlib} "$P/Lib/site-packages" -type f -ipath '*licen[sc]e*' ! -name '*.py*' | sort; } | while read -r f; do
    n=${f#"$P/Lib/site-packages/"}; printf '\n==== %s ====\n' "${n#"$C/"}"; cat "$f"; done; } | tr -d '\r' | sed 's/$/\r/' > "$B/LICENCES.txt"
makensis -V2 -INPUTCHARSET UTF8 "-DVERSION=$V" "-DDOSSIER=$B" "-DSORTIE=$T/PanneauPC-Installation.exe" installateur.nsi
ls -l "$T/PanneauPC-Installation.exe"
