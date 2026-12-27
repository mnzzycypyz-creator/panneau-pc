# Panneau PC

Un vieux téléphone devient un panneau de contrôle pour ton PC : son, musique, applis, températures et tâches en cours. Gratuit, sans compte.

![Un téléphone posé à côté d'un écran d'ordinateur, avec les températures, le son, les applis et la musique](docs/bureau.jpg)

<p align="center"><img src="docs/demo.gif" width="320" alt="Démonstration : le doigt baisse le son, ouvre le widget de musique, puis le style change"></p>

## Télécharger

| Ton ordinateur | Fichier |
|---|---|
| Windows 10 ou 11 | [PanneauPC-Installation.exe](../../releases/latest/download/PanneauPC-Installation.exe) |
| Mac ou Linux | [PanneauPC-Mac-Linux.zip](../../releases/latest/download/PanneauPC-Mac-Linux.zip) |

Sur le téléphone, il n'y a rien à télécharger : le panneau s'ouvre dans le navigateur. Une [app Android](../../releases/latest/download/PanneauPC.apk) existe aussi, en essai.

## Installer sur Windows

1. Ouvre `PanneauPC-Installation.exe`. Si Windows affiche « Windows a protégé votre ordinateur », c'est parce que le programme est récent et n'a pas de signature payante. Le code est visible ici, et `empreintes.txt` permet de vérifier le fichier.
2. Clique sur **Installer**, puis accepte la demande de Windows. Elle permet au téléphone de joindre le PC sur ton réseau.
3. Vise le carré avec l'appareil photo du téléphone, puis tape le code affiché sur le PC.
4. Mets le panneau sur l'écran d'accueil, comme expliqué juste en dessous.

![La fenêtre du PC avec le carré à viser et les réglages](docs/pc.png)

## Le mettre sur le téléphone comme une app

### iPhone et iPad

1. Ouvre le panneau dans **Safari**.
2. Touche **Partager** (le carré avec une flèche vers le haut). Si tu ne le vois pas, touche d'abord **⋯**.
3. Fais défiler, puis touche **Sur l'écran d'accueil**.
4. Laisse **Ouvrir comme app web** activé si ce choix apparaît, puis touche **Ajouter**.
5. Ouvre la nouvelle icône. Le code est à taper une fois de plus.

### Android, sans rien installer

1. Ouvre le panneau dans **Chrome**.
2. Touche **⋮**, puis **Ajouter à l'écran d'accueil**.
3. Dans les réglages du panneau, touche **Passer en plein écran** pour cacher la barre d'adresse.

### Android, avec l'app (en essai)

1. Sur le téléphone, télécharge [PanneauPC.apk](../../releases/latest/download/PanneauPC.apk) et ouvre-le.
2. Android demande d'autoriser l'installation depuis cette source, car l'app ne vient pas du Play Store. Autorise-la seulement si tu as téléchargé le fichier ici.
3. Ouvre l'app : elle cherche le PC toute seule sur le Wi-Fi, puis demande le code.

## Ce qu'il fait

- **Son** : volume, muet, et muet pour une seule appli.
- **Musique et vidéos** : pause, suivant, avancer. Fait pour Spotify, Apple Music, Deezer, YouTube et Twitch.
- **Applis** : lance tes applis et tes jeux depuis le téléphone.
- **Températures** : carte graphique, et carte mère avec un logiciel en plus (LibreHardwareMonitor).
- **Tâches** : ce qui utilise le processeur et la mémoire.
- **Tes propres widgets** : des boutons qui enchaînent plusieurs actions, comme appuyer sur une touche, lancer une appli ou régler le son.
- **Designs** : quatre styles, ou le tien, à partager avec un code.

![Les widgets en grand, en petit, et un petit widget ouvert](docs/widgets.jpg)

![Cinq designs : Sobre, Clair, Néon, Rétro et un design personnel](docs/designs.jpg)

## Créer un widget

![Créer un widget, programmer ses boutons, puis tout lancer en un appui](docs/creer.jpg)

Réglages, **Ajouter des widgets**, puis **Créer un widget**. Tu peux partir d'un exemple, de zéro, coller le code d'un ami, ou décrire ton idée à Claude avec ton propre compte.

Exemple : un musicien dans sa cabine appuie sur **Enregistrer**, et FL Studio démarre l'enregistrement sur le PC.

FL Studio demande une petite préparation, une seule fois :

1. Éteins le clavier piano (Ctrl + T), sinon la touche R joue une note.
2. Mets-toi en mode SONG.
3. Appuie sur Record, choisis « Audio, dans la playlist comme clip audio » et coche « Ne pas redemander ».
4. Clic droit sur Record, puis active « Disarm on stop ».

- Les exemples pour FL Studio, Discord et Shopify apparaissent seulement si l'appli ou le site sert déjà sur ce PC. Pour un site, le panneau regarde le titre de l'onglet affiché, jamais l'historique, et cette information reste sur le PC.
- Les touches du clavier marchent seulement sur Windows, dans une appli déjà ouverte.
- Un widget ne peut lancer aucune commande ni écrire dans un terminal. Avant d'ajouter celui de quelqu'un d'autre, regarde quand même ce que font ses boutons.

Les applis, la musique et les chiffres de ces images sont inventés pour l'exemple.

## Ce qui est testé

| Appareil | État |
|---|---|
| Windows 11, carte NVIDIA, iPhone | Testé en vrai |
| Linux | Testé sur un ordinateur virtuel |
| Mac | Jamais testé sur un vrai Mac |
| Windows avec carte AMD ou Intel | Jamais testé sur une vraie carte |
| App Android | Jamais testée sur un vrai téléphone |

Un problème ? Ouvre un ticket dans [Issues](../../issues) avec le nom de ton appareil.

## Vie privée et sécurité

- Le téléphone parle directement au PC, sur ton réseau. Rien ne passe par un serveur.
- Un code à 6 chiffres protège l'accès. Tu peux le changer à tout moment.
- Une fois par jour, le programme lit `annonce.json` sur cette page GitHub, pour savoir si une nouvelle version existe et quel texte afficher en bas de l'écran. Il n'envoie rien sur toi.
- La bannière du bas est un simple texte avec un lien. Elle ne suit personne. La croix la ferme pendant une minute.
- Utilise le panneau seulement sur un réseau de confiance, comme celui de ta maison.

## Fabriquer le programme soi-même

`bash windows/fabriquer.sh` fabrique l'installateur Windows sous Ubuntu, et `android/fabriquer.sh` l'app Android. Les outils nécessaires sont listés au début de chaque fichier.

## Licence

[MIT](LICENSE) : tu peux utiliser, modifier et partager ce projet. Panneau PC n'est lié ni à Microsoft, ni à Apple, ni aux applis citées.
