#!/bin/bash
# Fabrique PanneauPC.apk. Outils (Ubuntu) : aapt apksigner zipalign dalvik-exchange libandroid-23-java default-jdk-headless
# CLE = fichier de signature, MDP_CLE = son mot de passe (jamais publies : sans eux, impossible de mettre l'app a jour).
set -euo pipefail
cd "$(dirname "$0")"; T=${TRAVAIL:-travail}; J=/usr/lib/android-sdk/platforms/android-23/android.jar; rm -rf "$T"; mkdir -p "$T/gen" "$T/classes"
aapt package -f -m -J "$T/gen" -M AndroidManifest.xml -S res -I $J -F "$T/a.apk"
javac -nowarn --release 8 -encoding UTF-8 -cp $J -d "$T/classes" $(find src "$T/gen" -name '*.java')
dalvik-exchange --dex --min-sdk-version=23 --output="$T/classes.dex" "$T/classes"
(cd "$T" && aapt add a.apk classes.dex >/dev/null && zipalign -f 4 a.apk b.apk)
apksigner sign --ks "$CLE" --ks-pass env:MDP_CLE --min-sdk-version 23 --out "$T/PanneauPC.apk" "$T/b.apk"
apksigner verify --min-sdk-version 23 "$T/PanneauPC.apk"; ls -l "$T/PanneauPC.apk"
