# Panneau PC

[English version](README.en.md)

Un vieux téléphone devient un panneau de contrôle pour ton PC : son, musique, applis, jeux, températures et connexion. Gratuit, sans compte.

![Un téléphone posé à côté d'un écran d'ordinateur, avec la température, la connexion, le son, un minuteur et les applis](docs/bureau.jpg)

<p align="center"><img src="docs/demo.gif" width="320" alt="Démonstration : le doigt baisse le son, ouvre le widget de musique, puis le style et le fond d'écran changent"></p>

## Télécharger

| Ton ordinateur | Fichier |
|---|---|
| Windows 10 ou 11 | [PanneauPC-Installation.exe](../../releases/latest/download/PanneauPC-Installation.exe) |
| Mac ou Linux | [PanneauPC-Mac-Linux.zip](../../releases/latest/download/PanneauPC-Mac-Linux.zip) |

Sur le téléphone, il n'y a rien à télécharger : le panneau s'ouvre dans le navigateur. Une [app Android](../../releases/latest/download/PanneauPC.apk) existe aussi, en essai.

## Nouveau dans la 1.9.0

![Quatre écrans : le minuteur et la luminosité, la connexion, les jeux offerts et l'écran d'ambiance](docs/nouveautes.jpg)

- **Minuteur** : le téléphone t'avertit, et le PC sonne pour que tu l'entendes au casque.
- **Connexion** : ton ping en direct, et si le lag vient de chez toi ou d'Internet.
- **Jeux offerts** : les jeux PC gratuits du moment. Un appui ouvre la page sur le PC.
- **Luminosité** : règle tes écrans sans chercher leurs boutons.
- Aussi depuis la 1.7.0 : l'écran d'ambiance, l'alerte de chaleur, les volumes gardés pour chaque jeu et le bilan de ta semaine.

Pour les ajouter : **Réglages**, puis **Ajouter des widgets**.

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

- **Son** : volume, muet, muet pour une seule appli, et choix de la sortie audio (casque, enceintes, écran).
- **Micro** : un bouton coupe tous les micros du PC, dans toutes les applis.
- **Musique et vidéos** : pause, suivant, avancer. Fait pour Spotify, Apple Music, Deezer, YouTube et Twitch.
- **Applis** : lance tes applis et tes jeux depuis le téléphone.
- **Températures** : carte graphique, et carte mère avec un logiciel en plus (LibreHardwareMonitor).
- **Tâches** : ce qui utilise le processeur et la mémoire.
- **Santé du PC** : un test de moins d'une minute de la carte graphique, du processeur, de la mémoire et des disques, avec des conseils.
- **Mes parties** : la durée, les températures et l'utilisation de la carte graphique pendant tes jeux (Windows).
- **Envoyer au PC** : photos, vidéos, fichiers, liens et textes.
- **Souris et clavier** : le téléphone devient un pavé tactile (Windows, à activer sur le PC).
- **Fond d'écran** : une photo à toi ou un fond déjà prêt, derrière tes widgets. La photo reste sur le téléphone.
- **Volume par appli** : baisse le jeu sans baisser Discord ou la musique (Windows et Linux). Sur Windows, tes volumes peuvent être gardés pour chaque jeu.
- **Écran d'ambiance** : l'heure en grand, la musique et ton fond d'écran quand tu ne touches pas au panneau.
- **Alerte de chaleur** : l'écran devient rouge si la carte graphique ou le processeur chauffe trop.
- **Ma semaine** : ton temps de jeu, tes jeux et tes températures des 7 derniers jours (Windows).
- **Du PC vers le téléphone** : récupère le texte, l'image ou les fichiers copiés sur le PC.
- **Minuteur** : un rappel sur le téléphone, et un son sur le PC pour l'entendre avec un casque.
- **Connexion** : ton ping en direct, et si le lag vient de chez toi ou d'Internet. Le PC mesure vers 1.1.1.1 seulement quand ce widget est affiché.
- **Jeux offerts** : les jeux PC offerts en ce moment, d'après [GamerPower.com](https://www.gamerpower.com). La liste est demandée seulement quand ce widget est affiché.
- **Luminosité** : règle tes écrans depuis le téléphone (Windows, écrans compatibles DDC/CI).
- **OBS** : change de scène, lance un enregistrement ou un direct (à activer sur le PC).
- **Éteindre le PC** : verrouiller, mettre en veille, redémarrer ou éteindre, tout de suite ou plus tard.
- **Un panneau qui s'adapte** : pendant un jeu, ou devant l'appli de ton choix, les bons widgets passent en haut (Windows).
- **Commande vocale** : lance un bouton avec « Dis Siri » grâce à l'app Raccourcis de l'iPhone.
- **Bibliothèque** : des widgets tout faits à ajouter, et ceux des autres sur le Discord.
- **Mise à jour en un clic** : l'app télécharge la nouvelle version, vérifie son empreinte et l'installe (Windows, à partir de la 1.5.0).
- **Français et anglais** : l'app suit la langue du téléphone.
- **Tes propres widgets** : des boutons qui enchaînent plusieurs actions, comme appuyer sur une touche, lancer une appli ou régler le son.
- **Designs** : quatre styles, ou le tien, à partager avec un code.

![Les widgets en grand, en petit, et un petit widget ouvert](docs/widgets.jpg)

![Santé du PC dans trois styles : l'état de chaque composant et le bouton pour refaire le test](docs/sante.jpg)

![Cinq designs : Sobre, Clair, Néon, Rétro et un design personnel](docs/designs.jpg)

## Créer ton widget : l'exemple « Soirée jeu »

Un seul appui coupe la musique, règle le son, ouvre Discord et lance ton jeu.

![Choisir le nom et la couleur, ajouter les actions, puis tout lancer en un appui](docs/creer.jpg)

**1. Ouvre la création**

Dans les réglages du panneau, touche **Ajouter des widgets**, **Créer un widget**, puis **Partir de zéro**.

**2. Choisis son look**

- Nom : `Soirée jeu`, avec l'icône manette et la couleur de ton choix.
- Afficher en grand : **Carte graphique**, pour voir sa température pendant que tu joues.

**3. Remplis le bouton 1, « C'est parti »**

Touche **Ajouter une action…** pour chaque ligne. Les actions se suivent dans cet ordre :

| Action | Réglage | À quoi ça sert |
|---|---|---|
| Commander la musique | Mettre en pause | Couper la musique |
| Régler le volume | 40 % | Avoir le bon son pour jouer |
| Lancer une appli | Discord | Retrouver tes amis |
| Attendre | 3 secondes | Laisser Discord s'ouvrir |
| Lancer une appli | Ton jeu | Jouer |

**4. Ajoute le bouton 2, « Fini de jouer »**

Touche **Ajouter un bouton**, puis mets **Régler le volume** à 25 % et **Commander la musique** sur Reprendre.

**5. Touche Enregistrer**

Ton widget apparaît sur le panneau. Pour le donner à un ami, touche **Modifier**, puis **Copier pour un ami**. Il colle le code dans **Coller un widget** et choisit son propre jeu s'il n'a pas le tien.

### Aller plus loin

- **Raccourci clavier en 1 clic** : un bouton qui appuie sur une touche dans l'appli de ton choix, par exemple Ctrl + S. Seulement sur Windows, avec l'appli déjà ouverte.
- **Demander à Claude** : décris ton idée, et Claude écrit le widget. Il faut un compte Claude, gratuit ou non.
- **Exemples déjà prêts** : FL Studio, Discord et Shopify apparaissent seulement si l'appli ou le site sert déjà sur ce PC. Pour un site, le panneau regarde le titre de l'onglet affiché, jamais l'historique, et cette information reste sur le PC.
- **Sécurité** : un widget ne peut lancer aucune commande ni écrire dans un terminal. Avant d'ajouter celui de quelqu'un d'autre, regarde quand même ce que font ses boutons.

Les applis, la musique et les chiffres de ces images sont inventés pour l'exemple.

## Ce qui est testé

| Appareil | État |
|---|---|
| Windows 11, carte NVIDIA, iPhone | Testé en vrai |
| Changement de sortie audio, micro et résumé de partie | Nouveaux, encore peu testés |
| Minuteur, connexion, jeux offerts et luminosité | Tout nouveaux, encore peu testés |
| Linux | Testé sur un ordinateur virtuel |
| Mac | Jamais testé sur un vrai Mac |
| Windows avec carte AMD ou Intel | Jamais testé sur une vraie carte |
| App Android | Jamais testée sur un vrai téléphone |

## Signaler un bug

Rejoins le [Discord de Panneau PC](https://discord.gg/ZUhQXygQrT) et appuie sur **Signaler un bug**. Le bot donne un numéro à ton bug et te prévient quand il avance.

Pour nous aider, ouvre les réglages du panneau, puis **Signaler un bug** et **Copier les infos**. Elles contiennent la version de l'app, celle de Windows, Mac ou Linux, et celle du téléphone. Ne montre jamais ton code à 6 chiffres.

Tu n'as pas Discord ? Ouvre un ticket dans [Issues](../../issues).

## Vie privée et sécurité

- Le téléphone parle directement au PC, sur ton réseau. Rien ne passe par un serveur.
- Un code à 6 chiffres protège l'accès. Tu peux le changer à tout moment.
- Une fois par jour, le programme lit `annonce.json` sur cette page GitHub, pour savoir si une nouvelle version existe et quel texte afficher en bas de l'écran. Il n'envoie rien sur toi.
- La mise à jour se télécharge depuis cette page GitHub, seulement quand tu appuies sur le bouton.
- Le panneau lit ce qui est copié sur le PC seulement quand tu le demandes. Un texte protégé par un gestionnaire de mots de passe n'est pas envoyé, et le lien d'un fichier expire après dix minutes.
- Chaque commande vocale a une adresse secrète qui lance un seul bouton. Tu peux la supprimer dans le widget, et changer le code du panneau les supprime toutes.
- Le mot de passe d'OBS est lu dans les réglages d'OBS au moment de la connexion. Le panneau ne le garde pas.
- Les températures de tes parties restent sur le PC. Le panneau reconnaît un jeu à son dossier ou à la liste de la barre de jeu de Windows, et ne lit rien dans le jeu.
- Les fichiers envoyés depuis le téléphone vont dans Téléchargements, dossier Panneau PC. Les programmes sont refusés.
- La souris et le clavier sont éteints au départ. Active-les seulement si tu fais confiance aux téléphones reliés : ils pourront tout faire sur le PC. N'y tape pas de mot de passe, car le texte circule sur le Wi-Fi sans être chiffré.
- Le widget Connexion contacte 1.1.1.1 (Cloudflare) et le widget Jeux offerts contacte GamerPower.com. Ils sont retirés au départ et ne demandent rien tant que tu ne les affiches pas. Ces sites voient ton adresse Internet, comme quand tu les visites.
- La bannière du bas est un simple texte avec un lien. Elle ne suit personne. La croix la ferme pendant une minute.
- Utilise le panneau seulement sur un réseau de confiance, comme celui de ta maison.

## Fabriquer le programme soi-même

`bash windows/fabriquer.sh` fabrique l'installateur Windows sous Ubuntu, et `android/fabriquer.sh` l'app Android. Les outils nécessaires sont listés au début de chaque fichier.

## Licence

[MIT](LICENSE) : tu peux utiliser, modifier et partager ce projet. Panneau PC n'est lié ni à Microsoft, ni à Apple, ni aux applis citées.
