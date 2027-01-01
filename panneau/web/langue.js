/* Version anglaise : le panneau est ecrit en francais, et ce fichier traduit ce qui s'affiche, au moment ou ca s'affiche.
   Une ligne = le francais ¦ l'anglais ; {0}, {1}... = un morceau variable, traduit a son tour s'il est connu. */
(()=>{
let l=null;try{l=localStorage.getItem("langue")}catch(e){}
if(l!=="fr"&&l!=="en")l=/^fr/i.test(navigator.language||"")?"fr":"en";
window.LANGUE=l;window.changerLangue=n=>{try{localStorage.setItem("langue",n)}catch(e){}location.reload()};
document.documentElement.lang=l;if(l==="fr")return;
const TEXTES=`
Code du panneau¦Panel code
Il est affiché sur la page ouverte par le panneau sur ton PC.¦It's shown in the Panneau PC window on your computer.
Mon PC¦My PC
Carte graphique¦Graphics card
Graphique¦Graphics
Processeur¦Processor
Mémoire¦Memory
Musique et vidéos¦Music and videos
Monteur TikTok¦TikTok editor
Micro¦Microphone
Coupe tous les micros du PC, dans toutes les applis.¦Mutes every microphone on the PC, in every app.
Envoyer au PC¦Send to PC
Photos, vidéos¦Photos, videos
Autre fichier¦Other file
Ouvrir le lien¦Open link
Copier sur le PC¦Copy to PC
Montrer le dossier sur le PC¦Show the folder on the PC
Santé du PC¦PC health
Mes parties¦My game sessions
Souris et clavier¦Mouse and keyboard
Applis¦Apps
Modifier¦Edit
Tâches en cours¦Running tasks
Tout¦All
Fermer¦Close
Réglages¦Settings
Terminé¦Done
Passer en plein écran¦Go full screen
Quitter le plein écran¦Exit full screen
Mes designs enregistrés¦My saved designs
Enregistrer le design actuel¦Save the current design
Mon design¦My design
Effacer mon design¦Delete my design
Couleur¦Color
Mes widgets¦My widgets
Ajouter des widgets¦Add widgets
Partager¦Share
Le code contient ton style, tes couleurs et ta disposition. Il ne contient ni ton code d'accès ni la liste de tes applis.¦The code holds your style, colors and layout. It doesn't hold your access code or your list of apps.
Copier mon design¦Copy my design
Utiliser le design d'un ami¦Use a friend's design
Utiliser ce design¦Use this design
Reprendre mon design d'avant¦Go back to my previous design
Mise à jour¦Update
Chercher une mise à jour¦Check for updates
Langue¦Language
Signaler un bug¦Report a bug
Quelque chose ne marche pas ? Dis-le sur le Discord de Panneau PC et suis la réparation. Copie d'abord ces infos, elles nous aident à trouver le problème.¦Something not working? Tell us on the Panneau PC Discord and follow the fix. Copy this info first, it helps us find the problem.
Copier les infos¦Copy info
Ouvrir le Discord¦Open Discord
Créer un widget¦Create a widget
Choisir mes applis¦Choose my apps
Déjà prêts pour tes applis¦Ready for your apps
Les boutons sont déjà remplis. D'autres apparaissent quand leur appli ou leur site sert sur ce PC.¦The buttons are already set up. More appear when their app or site is used on this PC.
À remplir toi-même¦Fill in yourself
Partir de zéro¦Start from scratch
Demander à Claude¦Ask Claude
Décris ton idée. Claude écrit le widget, et tu le vérifies avant de l'ajouter. Il te faut un compte Claude, gratuit ou non.¦Describe your idea. Claude writes the widget, and you check it before adding it. You need a Claude account, free or paid.
Copier la demande¦Copy the request
Ouvrir Claude¦Open Claude
Coller un widget¦Paste a widget
La réponse de Claude, ou le code d'un ami.¦Claude's answer, or a friend's code.
Voir ce widget¦See this widget
Annuler¦Cancel
Nom¦Name
Icône¦Icon
Afficher en grand¦Show large
Ajouter un bouton¦Add a button
Enregistrer¦Save
Copier pour un ami¦Copy for a friend
Supprimer ce widget¦Delete this widget
Code à 6 chiffres¦6-digit code
Volume du PC¦PC volume
Baisser le son de {0}¦Volume down by {0}
Augmenter le son de {0}¦Volume up by {0}
Couper le son¦Mute
Remettre le son¦Unmute
Colle un lien ou écris un texte¦Paste a link or type some text
Lien ou texte à envoyer¦Link or text to send
Annonce¦Notice
Fermer l'annonce¦Close the notice
Nom du design¦Design name
Code de mon design¦My design code
Colle son code ici¦Paste their code here
Code d'un ami¦A friend's code
Infos à coller dans ton message¦Info to paste in your message
Chercher une appli ou un jeu¦Find an app or game
Chercher¦Search
Exemple : dans FL Studio, un bouton pour lancer l'enregistrement et un pour arrêter¦Example: in FL Studio, one button to start recording and one to stop
Ce que le widget doit faire¦What the widget should do
Demande à copier¦Request to copy
Colle ici¦Paste here
Widget à coller¦Widget to paste
Nom du widget¦Widget name
Code du widget¦Widget code
Sobre¦Plain
Clair¦Light
Néon¦Neon
Rétro¦Retro
Température¦Temperature
Son¦Sound
Musique¦Music
Arrondie¦Rounded
Élégante¦Elegant
Géométrique¦Geometric
Étroite¦Narrow
Livre¦Book
Machine à écrire¦Typewriter
Informatique¦Code
Craie¦Chalk
Feutre¦Marker
Aucun¦None
Lumineux¦Glow
Fond¦Background
Blocs¦Blocks
Texte¦Text
Son et boutons¦Sound and buttons
Créer mon design, à partir du style choisi¦Create my design from the chosen style
Le texte se lit mal sur les blocs. Choisis deux couleurs plus différentes.¦The text is hard to read on the blocks. Pick two colors that differ more.
Police des lettres¦Letter font
Police des chiffres¦Number font
Taille de la température¦Temperature size
Couleur : fond¦Color: background
Couleur : blocs¦Color: blocks
Couleur : texte¦Color: text
Couleur : son et boutons¦Color: sound and buttons
Coins arrondis¦Rounded corners
Effet¦Effect
Sûr ? Appuie encore pour effacer¦Sure? Tap again to delete
Sûr ? Appuie encore pour supprimer¦Sure? Tap again to delete
Sûr ?¦Sure?
Du style¦From style
Bleu¦Blue
Vert¦Green
Rose¦Pink
Violet¦Purple
Rouge¦Red
Monter {0}¦Move {0} up
Descendre {0}¦Move {0} down
Monter cette action¦Move this action up
Retirer cette action¦Remove this action
Petit¦Small
Grand¦Large
Format de {0} : petit¦Size of {0}: small
Format de {0} : grand¦Size of {0}: large
Retirer¦Remove
Retirer {0}¦Remove {0}
Ajouter¦Add
Ajouter une action…¦Add an action…
Ajouter une action au bouton {0}¦Add an action to button {0}
Ajouter {0}¦Add {0}
Ouvrir {0}¦Open {0}
Aucun widget pour l'instant.¦No widgets yet.
Carte mère¦Motherboard
Carte mère {0}¦Motherboard {0}
Proc.¦CPU
Proc. {0} %, mém. {1} %¦CPU {0}%, mem. {1}%
Mémoire {0} %¦Memory {0}%
Coupé¦Muted
Rien en lecture¦Nothing playing
Rien en lecture. Lance une musique ou une vidéo sur le PC.¦Nothing playing. Start some music or a video on the PC.
Lecture¦Play
Pause, stop et démarrage¦Pause, stop and start
À choisir¦Not chosen
Reprendre¦Resume
Reprendre le monteur¦Resume the editor
Démarrer¦Start
Démarrer le monteur¦Start the editor
Pause le monteur¦Pause the editor
Clip n° {0}¦Clip no. {0}
{0} en attente¦{0} waiting
Rien à monter¦Nothing to edit
{0} boutons¦{0} buttons
1 bouton¦1 button
Ouvert¦On
Remettre le micro¦Unmute the microphone
Couper le micro¦Mute the microphone
Couper ou remettre le micro¦Mute or unmute the microphone
Tout le PC¦Whole PC
Photo, lien, texte¦Photo, link, text
Reçu¦Received
Vers le PC¦To the PC
Lance un jeu¦Start a game
Suivi arrêté¦Tracking off
En jeu¦In game
Aucune¦None
Souris¦Mouse
Prête¦Ready
À activer¦Turn on first
Et clavier¦And keyboard
Sur le PC¦On the PC
Testé le {0}¦Tested {0}
Pas encore testé¦Not tested yet
appli¦app
applis¦apps
Bon¦Good
À surveiller¦Watch
Problème¦Problem
Inconnu¦Unknown
Lecture…¦Reading…
Test en cours¦Test running
{0} problèmes¦{0} problems
1 problème¦1 problem
{0} points à voir¦{0} things to check
1 point à voir¦1 thing to check
Tout va bien¦All good
Rien n'a pu être effacé.¦Nothing could be deleted.
{0} libérés.¦{0} freed.
C'est ouvert sur le PC.¦It's open on the PC.
Impossible à ouvrir sur ce PC.¦Can't be opened on this PC.
Le PC ne répond pas. Réessaie.¦The PC isn't responding. Try again.
Le PC ne répond pas.¦The PC isn't responding.
Le PC ne répond pas. Nouvel essai…¦The PC isn't responding. Trying again…
Le PC lit ses composants, quelques secondes…¦The PC is reading its parts, a few seconds…
le processeur¦the processor
la mémoire¦the memory
les disques¦the drives
la carte graphique¦the graphics card
Il teste {0} : {1} %¦Testing {0}: {1}%
Arrêter le test¦Stop the test
Refaire le test¦Test again
Tester mon PC¦Test my PC
Dernier test le {0}. {1}¦Last test: {0}. {1}
Le test dure moins d'une minute et fait travailler tout le PC. Ferme tes jeux avant.¦The test takes less than a minute and works the whole PC. Close your games first.
Libérer {0}¦Free up {0}
Efface les fichiers temporaires de plus d'une semaine. Tes documents et tes photos ne sont pas touchés.¦Deletes temporary files older than a week. Your documents and photos aren't touched.
Conseils¦Tips
Conseil¦Tip
Changer la sortie audio¦Change the audio output
Sortie audio¦Audio output
Utilisée¦In use
Aucune sortie audio trouvée.¦No audio output found.
Le son du PC passe aussitôt sur l'appareil choisi.¦The PC's sound switches to the chosen device right away.
Cet appareil n'est plus branché.¦This device is no longer connected.
Micro coupé¦Microphone muted
Micro ouvert¦Microphone on
Le micro n'a pas changé. Réessaie.¦The microphone didn't change. Try again.
Aucun micro trouvé sur le PC.¦No microphone found on the PC.
L'envoi s'est arrêté. Vérifie le Wi-Fi, puis réessaie.¦The transfer stopped. Check the Wi-Fi, then try again.
L'envoi n'a pas marché. Réessaie.¦The transfer didn't work. Try again.
Envoi {0} sur {1}¦Sending {0} of {1}
Envoi en cours¦Sending
Pour ta sécurité, un programme ne peut pas être envoyé depuis le téléphone.¦For your safety, a program can't be sent from the phone.
{0} fichiers sont dans Téléchargements, dossier Panneau PC.¦{0} files are in Downloads, in the Panneau PC folder.
C'est dans Téléchargements, dossier Panneau PC.¦It's in Downloads, in the Panneau PC folder.
{0} fichiers envoyés. {1}¦{0} files sent. {1}
{0} fichier envoyé. {1}¦{0} file sent. {1}
Le lien est ouvert sur le PC.¦The link is open on the PC.
Copié. Sur le PC, fais Ctrl + V.¦Copied. On the PC, press Ctrl + V.
Le dossier est ouvert sur le PC.¦The folder is open on the PC.
Ce fichier est trop gros : 2 Go au maximum.¦This file is too big: 2 GB at most.
Ce fichier est vide.¦This file is empty.
Il n'y a plus assez de place sur le PC.¦There isn't enough space left on the PC.
Écris ou colle d'abord un lien ou un texte.¦Type or paste a link or some text first.
Ce n'est pas un lien. Utilise plutôt Copier sur le PC.¦That isn't a link. Use Copy to PC instead.
Le PC n'a pas pu copier ce texte. Réessaie.¦The PC couldn't copy this text. Try again.
en cours depuis {0}¦running for {0}
Lance un jeu : le résumé arrive ici quand tu le fermes.¦Start a game: the summary shows up here when you close it.
Le suivi est arrêté.¦Tracking is off.
Tout voir¦See all
Réglages des parties¦Session settings
Arrêter le suivi¦Turn tracking off
Reprendre le suivi¦Turn tracking on
Effacer les résumés¦Delete the summaries
Pendant un jeu, le PC note les températures et l'utilisation toutes les 10 secondes. Tout reste sur le PC, et rien n'est lu dans le jeu.¦During a game, the PC notes temperatures and usage every 10 seconds. Everything stays on the PC, and nothing is read from the game.
Température de la carte graphique, du début à la fin¦Graphics card temperature, start to finish
Température du processeur, du début à la fin¦Processor temperature, start to finish
Début¦Start
Durée¦Length
Carte graphique, au plus chaud¦Graphics card, hottest
Carte graphique, en moyenne¦Graphics card, average
Utilisation de la carte graphique¦Graphics card usage
Processeur, au plus chaud¦Processor, hottest
Utilisation du processeur¦Processor usage
Mémoire, au plus haut¦Memory, highest
La carte graphique a eu très chaud. Dépoussière ses ventilateurs et vérifie que l'air circule dans le boîtier.¦The graphics card got very hot. Dust off its fans and check that air flows through the case.
La carte graphique a eu chaud, mais c'est encore acceptable.¦The graphics card got hot, but that's still acceptable.
Les températures sont bonnes. La carte graphique n'était pas à fond : c'est le jeu, sa limite d'images ou le processeur qui fixait la vitesse.¦Temperatures are good. The graphics card wasn't at full speed: the game, its frame limit or the processor set the pace.
Les températures sont bonnes.¦Temperatures are good.
Avec la souris et le clavier, on peut tout faire sur le PC. Pour ta sécurité, il faut l'activer une fois sur le PC : ouvre la fenêtre Panneau PC, puis « Souris et clavier depuis le téléphone ».¦With a mouse and keyboard, anyone can do anything on the PC. For your safety, turn this on once on the PC: open the Panneau PC window, then "Mouse and keyboard from the phone".
Glisse pour bouger, touche pour cliquer. Deux doigts : défiler, ou clic droit.¦Drag to move, tap to click. Two fingers: scroll, or right-click.
Clic gauche¦Left click
Clic droit¦Right click
Écrire sur le PC¦Type on the PC
Échap¦Esc
Effacer¦Delete
Entrée¦Enter
Copier¦Copy
Coller¦Paste
Flèche gauche¦Left arrow
Flèche droite¦Right arrow
Flèche haut¦Up arrow
Flèche bas¦Down arrow
N'y tape pas de mot de passe : le texte circule sur ton Wi-Fi sans être chiffré.¦Don't type passwords here: the text travels over your Wi-Fi unencrypted.
Active d'abord la souris dans la fenêtre du PC.¦Turn on the mouse in the PC window first.
Windows a refusé la commande.¦Windows refused the command.
Version {0}. La version {1} est sortie.¦Version {0}. Version {1} is out.
Mettre à jour¦Update
Voir la nouvelle version¦See the new version
Panneau PC {0} est sorti¦Panneau PC {0} is out
Installation. Le panneau revient tout seul dans un instant.¦Installing. The panel comes back by itself in a moment.
Téléchargement : {0} %¦Downloading: {0}%
Tes réglages et tes widgets sont gardés.¦Your settings and widgets are kept.
Télécharger¦Download
Plus tard¦Later
Recherche…¦Checking…
Tu as déjà la dernière version.¦You already have the latest version.
GitHub ne répond pas. Vérifie ta connexion à Internet.¦GitHub isn't responding. Check your internet connection.
Mise à jour d'essai terminée.¦Test update finished.
L'installation n'a pas abouti. Télécharge la nouvelle version depuis GitHub.¦The install didn't finish. Download the new version from GitHub.
La mise à jour n'a pas marché. Réessaie, ou télécharge-la depuis GitHub.¦The update didn't work. Try again, or download it from GitHub.
Carte graphique, carte mère et processeur¦Graphics card, motherboard and processor
Volume du PC et bouton muet¦PC volume and mute button
Titre en cours, avance et boutons du lecteur¦Current track, progress and player buttons
Lancer tes applis et tes jeux¦Start your apps and games
Ce qui tourne sur le PC¦What's running on the PC
Teste chaque composant et donne des conseils¦Tests each part and gives tips
Couper tous les micros du PC¦Mute every microphone on the PC
Photos, fichiers, liens et textes¦Photos, files, links and text
Températures pendant tes jeux¦Temperatures while you play
Le téléphone devient un pavé tactile¦Your phone becomes a touchpad
Remplacer ce design¦Replace this design
Actuel¦Current
« {0} » est installé.¦"{0}" is in use.
« {0} » est enregistré.¦"{0}" is saved.
Utiliser {0}¦Use {0}
Supprimer {0}¦Delete {0}
Design supprimé.¦Design deleted.
20 designs au maximum. Supprimes-en un d'abord.¦20 designs at most. Delete one first.
L'enregistrement n'a pas marché sur ce téléphone.¦Saving didn't work on this phone.
Infos copiées¦Info copied
Appuie longtemps sur les infos, puis Copier¦Press and hold the info, then Copy
Copié, envoie-le à tes amis¦Copied, send it to your friends
Appuie longtemps sur le code, puis touche Copier.¦Press and hold the code, then tap Copy.
Ce code n'est pas complet. Demande à ton ami de le copier à nouveau.¦This code isn't complete. Ask your friend to copy it again.
Design installé. Tu peux l'enregistrer dans « Mes designs ».¦Design in use. You can save it under "My saved designs".
Ton design est revenu.¦Your design is back.
Vidéo¦Video
Film¦Movie
Série¦TV show
En direct¦Live
{0} · {1}¦{0} · {1}
Remettre le son de {0}¦Unmute {0}
Couper le son de {0}¦Mute {0}
Lecture aléatoire¦Shuffle
Reculer de 10 secondes¦Back 10 seconds
Avancer de 10 secondes¦Forward 10 seconds
Précédent¦Previous
Suivant¦Next
Répéter : non¦Repeat: off
Répéter la liste¦Repeat all
Répéter ce titre¦Repeat this track
Position dans {0}¦Position in {0}
Aucun son trouvé pour {0}.¦No sound found for {0}.
{0} ne permet pas d'avancer depuis le téléphone.¦{0} doesn't allow seeking from the phone.
{0} n'a pas accepté la commande.¦{0} didn't accept the command.
La commande n'est pas passée. Réessaie.¦The command didn't go through. Try again.
{0} ne s'est pas lancée.¦{0} didn't start.
Lancer {0}¦Start {0}
Recherche des applis sur le PC…¦Looking for apps on the PC…
Recherche des applis du PC…¦Looking for the PC's apps…
Recherche des applis ouvertes sur le PC…¦Looking for open apps on the PC…
La liste n'est pas arrivée. Touche Terminé, puis réessaie.¦The list didn't arrive. Tap Done, then try again.
La liste n'est pas arrivée.¦The list didn't arrive.
24 applis au maximum.¦24 apps at most.
Ton choix n'a pas été enregistré. Réessaie.¦Your choice wasn't saved. Try again.
Aucune appli trouvée avec ce nom.¦No app found with this name.
Appuyer sur une touche¦Press a key
Lancer une appli¦Start an app
Régler le volume¦Set the volume
Muet du PC¦Mute the PC
Commander la musique¦Control the music
Ouvrir un site¦Open a website
Attendre¦Wait
Attendre {0} s¦Wait {0} s
Chronomètre¦Stopwatch
Chronomètre : démarrer à zéro¦Stopwatch: start from zero
Chronomètre : arrêter¦Stopwatch: stop
Rien¦Nothing
Heure¦Time
Changer¦Toggle
Mettre en pause¦Pause
Titre suivant¦Next track
Titre précédent¦Previous track
Démarrer à zéro¦Start from zero
Arrêter¦Stop
Retour arrière¦Backspace
Suppr¦Del
Fin¦End
Espace¦Space
Haut¦Up
Bas¦Down
Gauche¦Left
Droite¦Right
Page haut¦Page up
Page bas¦Page down
Pavé {0}¦Numpad {0}
{0} dans {1}¦{0} in {1}
Volume à {0} %¦Volume at {0}%
Arrêté¦Stopped
{0} : en cours, un appui l'arrête¦{0}: running, tap to stop
{0} : fait¦{0}: done
Créé par toi¦Made by you
Raccourci clavier en 1 clic¦One-tap keyboard shortcut
Appuyer sur une touche dans l'appli de ton choix¦Press a key in the app you choose
Donne un nom au bouton, choisis l'appli, puis la touche. L'appli doit être ouverte sur le PC.¦Name the button, choose the app, then the key. The app must be open on the PC.
Mode jeu¦Game mode
Lancer un jeu, régler le son et couper la musique¦Start a game, set the volume and pause the music
C'est parti¦Let's go
Fini de jouer¦Done playing
Il reste à choisir ton jeu.¦You still need to choose your game.
Enregistrer, écouter et sauvegarder à distance¦Record, listen and save remotely
Lecture / Stop¦Play / Stop
Annuler la prise¦Undo the take
Métronome¦Metronome
Sauvegarder¦Save
Clavier piano¦Piano keyboard
À préparer une seule fois dans FL Studio. 1. Si l'icône du petit clavier piano est allumée en haut, éteins-la (Ctrl + T, ou le bouton « Clavier piano » du widget). 2. Mets-toi en mode SONG. 3. Appuie sur Record : choisis « Audio, dans la playlist comme clip audio » et coche « Ne pas redemander ». 4. Clic droit sur Record : active « Disarm on stop ». « Enregistrer » ferme les fenêtres ouvertes de FL Studio, puis affiche la Playlist.¦Set this up once in FL Studio. 1. If the small piano keyboard icon at the top is lit, turn it off (Ctrl + T, or the widget's "Piano keyboard" button). 2. Switch to SONG mode. 3. Press Record: choose "Audio, into the playlist as an audio clip" and tick "Don't ask again". 4. Right-click Record: turn on "Disarm on stop". "Save" closes FL Studio's open windows, then shows the Playlist.
Couper ton micro ou ton casque¦Mute your microphone or headset
Casque¦Headset
Discord passera devant les autres fenêtres du PC au moment de l'appui.¦Discord will come to the front of the PC when you tap.
Ouvrir les pages de ta boutique sur le PC¦Open your store's pages on the PC
Commandes¦Orders
Produits¦Products
Statistiques¦Analytics
Clients¦Customers
Réductions¦Discounts
Thème¦Theme
Les pages s'ouvrent dans le navigateur du PC, où tu dois être connecté à Shopify. Si tu as plusieurs boutiques, choisis la bonne une première fois dans Shopify.¦The pages open in the PC's browser, where you must be signed in to Shopify. If you have several stores, pick the right one once in Shopify.
Modifier le widget¦Edit the widget
Nouveau widget¦New widget
Choisir…¦Choose…
Quelle appli reçoit la touche ?¦Which app gets the key?
Le PC n'a pas répondu.¦The PC didn't respond.
Aucune appli ouverte sur le PC.¦No app is open on the PC.
Ton appli n'est pas là ? Ouvre-la sur le PC, puis touche Actualiser.¦Don't see your app? Open it on the PC, then tap Refresh.
Actualiser¦Refresh
Quelle appli lancer ?¦Which app should start?
Réessayer¦Try again
Quelle touche ?¦Which key?
Touches courantes¦Common keys
Lettres¦Letters
Chiffres¦Numbers
Pavé numérique¦Numpad
Avec, si besoin¦With, if needed
Appli¦App
Choisir l'appli¦Choose the app
Touche¦Key
Choisir la touche¦Choose the key
Appli ou jeu à lancer¦App or game to start
Adresse du site¦Website address
Aucune couleur¦No color
Appli : {0}¦App: {0}
Touche : {0}¦Key: {0}
Appli ou jeu à lancer : {0}¦App or game to start: {0}
à choisir¦not chosen
F1 à F12¦F1 to F12
Couleur {0}¦Color {0}
Ce que le widget montre¦What the widget shows
Bouton {0}¦Button {0}
Retirer le bouton {0}¦Remove button {0}
Nom du bouton {0}¦Name of button {0}
Nom du bouton¦Button name
Enregistrement…¦Saving…
Widget enregistré¦Widget saved
secondes¦seconds
Ce texte ne contient pas de widget complet. Copie-le à nouveau en entier.¦This text doesn't contain a complete widget. Copy all of it again.
Vérifie ce que fait chaque bouton avant d'enregistrer, surtout si le widget vient de quelqu'un d'autre.¦Check what each button does before saving, especially if the widget comes from someone else.
Écris d'abord ce que tu veux.¦Write what you want first.
Demande copiée¦Request copied
Copié¦Copied
Ouvre Claude, colle la demande et envoie-la. Copie ensuite sa réponse et colle-la ci-dessous.¦Open Claude, paste the request and send it. Then copy its answer and paste it below.
Appuie longtemps sur le texte, puis touche Copier.¦Press and hold the text, then tap Copy.
Trop d'essais. Attends {0} secondes.¦Too many tries. Wait {0} seconds.
Code faux, réessaie.¦Wrong code, try again.
{0} %, coupé¦{0}%, muted
En marche¦Running
En pause¦Paused
S'arrête…¦Stopping…
Démarre…¦Starting…
Aucun clip en attente¦No clips waiting
Le son n'a pas pu être réglé.¦The volume couldn't be changed.
Utilisation¦Usage
Un bug ? Dis-le sur le Discord de Panneau PC.¦Found a bug? Tell us on the Panneau PC Discord.
Panneau PC est gratuit. Parles-en à tes amis !¦Panneau PC is free. Tell your friends!
Choisis la touche à appuyer.¦Choose the key to press.
La touche « {0} » n'existe pas.¦The key "{0}" doesn't exist.
La touche « {0} » est réservée à Windows.¦The key "{0}" is reserved for Windows.
Il manque le nom du widget.¦The widget needs a name.
Il manque le nom d'un bouton.¦A button needs a name.
Choisis l'appli qui reçoit la touche.¦Choose the app that gets the key.
Pour ta sécurité, un widget ne peut pas envoyer de touches à {0}.¦For your safety, a widget can't send keys to {0}.
Ce widget est illisible.¦This widget can't be read.
Ajoute au moins un bouton.¦Add at least one button.
{0} boutons au maximum.¦{0} buttons at most.
Le bouton « {0} » ne fait rien : ajoute une action.¦The button "{0}" does nothing: add an action.
{0} actions au maximum par bouton.¦{0} actions at most per button.
Bouton « {0} » : choisis l'appli à lancer (« {1} » n'est pas sur ce PC).¦Button "{0}": choose the app to start ("{1}" isn't on this PC).
Bouton « {0} » : choisis l'appli à lancer.¦Button "{0}": choose the app to start.
Bouton « {0} » : cette adresse de site n'est pas valable.¦Button "{0}": this website address isn't valid.
Bouton « {0} » : le volume va de 0 à 100.¦Button "{0}": volume goes from 0 to 100.
Bouton « {0} » : une attente dure entre 0,1 et 20 secondes.¦Button "{0}": a wait lasts between 0.1 and 20 seconds.
Bouton « {0} » : {1} secondes d'attente au maximum.¦Button "{0}": {1} seconds of waiting at most.
Les touches du clavier marchent seulement sur Windows.¦Keyboard keys only work on Windows.
Le bouton « {0} » contient une action inconnue.¦The button "{0}" contains an unknown action.
{0} n'est pas ouvert sur le PC.¦{0} isn't open on the PC.
Windows n'a pas laissé {0} passer devant. Clique une fois dessus, puis réessaie.¦Windows didn't let {0} come to the front. Click on it once, then try again.
Windows a refusé la touche.¦Windows refused the key.
{0} widgets au maximum. Supprime-en un d'abord.¦{0} widgets at most. Delete one first.
Ce bouton n'existe plus.¦This button no longer exists.
L'action n'a pas marché ({0}).¦The action didn't work ({0}).
{0} pose une question sur l'écran du PC. Réponds-y, puis réessaie.¦{0} is asking a question on the PC screen. Answer it, then try again.
{0} n'est plus sur ce PC.¦{0} is no longer on this PC.
Aucun lecteur ne peut changer de titre en ce moment.¦No player can change tracks right now.
Température illisible sur ce PC¦Temperature can't be read on this PC
Erreurs de calcul pendant le test¦Calculation errors during the test
Si la carte est overclockée, remets ses réglages d'origine. Installe le dernier pilote, puis relance le test. Si les erreurs reviennent, fais vérifier la carte.¦If the card is overclocked, restore its original settings. Install the latest driver, then test again. If the errors come back, have the card checked.
Trop chaude pendant le test : {0}¦Too hot during the test: {0}
Trop chaude pendant le test¦Too hot during the test
Dépoussière les ventilateurs de la carte et vérifie que l'air circule dans le boîtier.¦Dust off the card's fans and check that air flows through the case.
Chaude pendant le test : {0}¦Hot during the test: {0}
Le pilote s'est arrêté {0} fois en 30 jours¦The driver stopped {0} times in 30 days
La carte utilise {0} voies sur {1}. Vérifie qu'elle est bien enfoncée, dans l'emplacement le plus proche du processeur.¦The card uses {0} of {1} lanes. Check that it's fully seated, in the slot closest to the processor.
Âge du pilote¦Driver age
{0} mois¦{0} months
{0} jours¦{0} days
Un pilote récent corrige des bugs et améliore souvent les jeux.¦A recent driver fixes bugs and often improves games.
Ouvrir le site du pilote sur le PC¦Open the driver website on the PC
Au plus chaud du test¦Hottest during the test
Images identiques¦Identical images
oui¦yes
non¦no
non, -{0} %¦no, -{0}%
Aucune erreur, {0} au plus chaud¦No errors, {0} at the hottest
Test réussi¦Test passed
Température normale¦Normal temperature
Chaude en ce moment¦Hot right now
Si le processeur ou la mémoire sont overclockés, remets les réglages d'origine dans le BIOS, puis relance le test.¦If the processor or memory is overclocked, restore the original settings in the BIOS, then test again.
Windows a noté {0} erreur grave en 30 jours¦Windows logged {0} serious error in 30 days
Windows a noté {0} erreurs graves en 30 jours¦Windows logged {0} serious errors in 30 days
Ces erreurs viennent souvent d'un overclocking, de la mémoire ou de l'alimentation. Remets d'abord les réglages d'origine du BIOS.¦These errors often come from overclocking, memory or the power supply. Restore the BIOS's original settings first.
Windows a corrigé {0} erreurs en 30 jours¦Windows corrected {0} errors in 30 days
Très chaud pendant le test : {0}¦Very hot during the test: {0}
Certains processeurs récents montent à 95 °C sans danger. Si le PC est bruyant ou ralentit, dépoussière le ventilateur et vérifie la pâte thermique.¦Some recent processors reach 95 °C safely. If the PC is loud or slows down, dust off the fan and check the thermal paste.
Il ralentit de {0} % quand il travaille longtemps¦It slows down by {0}% under long loads
Ferme les jeux et les applis lourdes, puis relance le test. Si ça continue, vérifie le refroidissement.¦Close games and heavy apps, then test again. If it keeps happening, check the cooling.
Calculs vérifiés¦Checked calculations
Vitesse tenue¦Speed held
Test réussi, aucune erreur¦Test passed, no errors
Rien d'anormal¦Nothing unusual
Moins d'applis au démarrage, c'est un PC prêt plus vite.¦Fewer startup apps means a PC that's ready faster.
Choisir les applis sur le PC¦Choose the apps on the PC
Des données relues sont fausses¦Some data read back is wrong
Remets la mémoire à sa vitesse d'origine dans le BIOS, puis fais le contrôle complet de Windows.¦Set the memory back to its original speed in the BIOS, then run the full Windows check.
Ouvrir le contrôle sur le PC¦Open the check on the PC
Elle tourne à {0} MT/s au lieu de {1}¦It runs at {0} MT/s instead of {1}
Active le profil XMP ou EXPO dans le BIOS : la mémoire ira plus vite, et les jeux aussi. Note les réglages avant de changer, et reviens en arrière si le PC devient instable.¦Turn on the XMP or EXPO profile in the BIOS: the memory will run faster, and so will games. Note the settings before you change them, and go back if the PC becomes unstable.
Une seule barrette est installée. Deux barrettes identiques font travailler le processeur plus vite.¦Only one memory stick is installed. Two identical sticks let the processor work faster.
Presque pleine : {0} % utilisés¦Almost full: {0}% used
Ferme les applis lourdes. Le widget Tâches en cours montre lesquelles.¦Close heavy apps. The Running tasks widget shows which ones.
Barrettes¦Sticks
Vitesse¦Speed
Testé¦Tested
{0} Go, sans erreur¦{0} GB, no errors
erreurs¦errors
Aucune erreur¦No errors
SSD NVMe ({0})¦NVMe SSD ({0})
SSD NVMe¦NVMe SSD
Disque dur ({0})¦Hard drive ({0})
Disque dur¦Hard drive
Disque ({0})¦Drive ({0})
Disque¦Drive
Copie tes fichiers importants ailleurs dès maintenant, puis prévois de changer ce disque.¦Copy your important files somewhere else now, then plan to replace this drive.
Windows signale une panne¦Windows reports a failure
Zones illisibles notées {0} fois en 30 jours¦Unreadable areas logged {0} times in 30 days
Windows demande de le surveiller¦Windows says to keep an eye on it
Erreurs notées {0} fois en 30 jours¦Errors logged {0} times in 30 days
Copie tes fichiers importants ailleurs. Vérifie aussi que le câble du disque est bien branché.¦Copy your important files somewhere else. Also check that the drive's cable is firmly connected.
Usé : il reste {0} % de sa durée de vie¦Worn out: {0}% of its life left
Il reste {0} % de sa durée de vie¦{0}% of its life left
Il marche encore. Garde une copie de tes fichiers et prévois son remplacement.¦It still works. Keep a copy of your files and plan to replace it.
Chaud : {0}¦Hot: {0}
Vérifie que l'air circule autour. Un petit radiateur aide les SSD NVMe.¦Check that air flows around it. A small heatsink helps NVMe SSDs.
Lecture lente : {0}¦Slow reads: {0}
Relance le test quand rien ne se télécharge ni ne s'installe. Si le disque reste lent, surveille-le.¦Test again when nothing is downloading or installing. If the drive stays slow, keep an eye on it.
Libre sur {0}¦Free on {0}
Presque plein : {0} libres sur {1}¦Almost full: {0} free on {1}
Un disque trop plein ralentit Windows. Garde au moins 10 % de libre.¦A drive that's too full slows Windows down. Keep at least 10% free.
Voir ce qui prend de la place¦See what takes up space
Déplace ou supprime des gros fichiers pour garder au moins 10 % de libre.¦Move or delete large files to keep at least 10% free.
Santé selon Windows¦Health according to Windows
bonne¦good
à surveiller¦watch
mauvaise¦bad
Durée de vie restante¦Life left
Écriture¦Write
En bonne santé, {0} % de vie restante¦Healthy, {0}% life left
En bonne santé, {0}¦Healthy, {0}
En bonne santé¦Healthy
Pas lisible sur ce PC¦Can't be read on this PC
La petite pile est faible : {0} V¦The small battery is low: {0} V
Change la pile ronde CR2032 de la carte mère, PC débranché. Sinon le PC peut oublier l'heure et les réglages du BIOS.¦Replace the motherboard's round CR2032 battery, with the PC unplugged. Otherwise the PC may forget the time and the BIOS settings.
Chaude : {0}¦Hot: {0}
Vérifie que les ventilateurs du boîtier tournent et que l'air circule.¦Check that the case fans spin and that air flows.
Le PC s'est éteint brutalement {0} fois en 30 jours¦The PC shut off suddenly {0} times in 30 days
Si tu n'as pas coupé le courant toi-même, vérifie les branchements et la multiprise. L'alimentation du PC peut aussi fatiguer.¦If you didn't cut the power yourself, check the cables and the power strip. The PC's power supply may also be wearing out.
Le BIOS a plus de deux ans. Mets-le à jour seulement si tu as un problème, avec le fichier du site de la marque, et ne coupe jamais le courant pendant l'opération.¦The BIOS is more than two years old. Update it only if you have a problem, with the file from the maker's website, and never cut the power while it runs.
Étages d'alimentation pendant le test¦Power stages during the test
Pile¦Battery cell
Arrêts brutaux en 30 jours¦Sudden shutdowns in 30 days
Batterie¦Battery
Usée : elle garde {0} % de sa capacité¦Worn: it holds {0}% of its capacity
Elle garde {0} % de sa capacité¦It holds {0}% of its capacity
Elle peut être remplacée. En attendant, évite de la laisser à 100 % en permanence.¦It can be replaced. Until then, avoid keeping it at 100% all the time.
Capacité restante¦Capacity left
Le test s'est interrompu. Réessaie.¦The test was interrupted. Try again.
Test arrêté.¦Test stopped.
Test arrêté : la carte graphique a atteint {0}. Laisse-la refroidir et dépoussière les ventilateurs.¦Test stopped: the graphics card reached {0}. Let it cool down and dust off the fans.
Test arrêté : le processeur a atteint {0}. Dépoussière son ventilateur, puis réessaie.¦Test stopped: the processor reached {0}. Dust off its fan, then try again.
Relie ton téléphone¦Connect your phone
Mets le téléphone sur le même Wi-Fi que ce PC.¦Put your phone on the same Wi-Fi as this PC.
Ouvre son appareil photo, vise le carré, puis touche le lien.¦Open its camera, point it at the square, then tap the link.
: touche Partager, puis « Sur l'écran d'accueil ».¦: tap Share, then "Add to Home Screen".
: touche le menu ⋮, puis « Ajouter à l'écran d'accueil ».¦: tap the ⋮ menu, then "Add to Home screen".
Ouvre la nouvelle icône et tape ce code :¦Open the new icon and type this code:
Changer le code¦Change the code
Si le carré ne marche pas, tape cette adresse :¦If the square doesn't work, type this address:
Démarrer avec Windows¦Start with Windows
Le panneau attend près de l'horloge, sans fenêtre.¦The panel waits near the clock, with no window.
Température de la carte mère¦Motherboard temperature
Vérification…¦Checking…
Installer¦Install
Réinstaller¦Reinstall
Souris et clavier depuis le téléphone¦Mouse and keyboard from the phone
Les téléphones reliés pourront tout faire sur ce PC. Active-le seulement si tu leur fais confiance.¦Connected phones will be able to do anything on this PC. Turn it on only if you trust them.
Vérifier que tout marche¦Check that everything works
Essaie chaque fonction en une minute environ.¦Tries each feature in about a minute.
Vérifier¦Check
. La version¦. Version
est sortie :¦is out:
la télécharger¦download it
Un problème ?¦A problem?
Signaler un bug sur Discord¦Report a bug on Discord
Changer le code ?¦Change the code?
Tous les téléphones reliés seront déconnectés. Il faudra taper le nouveau code sur chacun.¦All connected phones will be disconnected. You'll need to type the new code on each one.
Lire la carte mère¦Read the motherboard
Windows ne donne pas cette température. Le panneau installe LibreHardwareMonitor, un logiciel gratuit, avec son pilote PawnIO.¦Windows doesn't provide this temperature. The panel installs LibreHardwareMonitor, a free program, with its PawnIO driver.
Windows demandera ton accord d'administrateur.¦Windows will ask for administrator permission.
Le logiciel démarrera avec Windows.¦The program will start with Windows.
L'anti-triche d'un jeu peut refuser ce pilote. Dans ce cas, reviens ici et clique sur Retirer.¦A game's anti-cheat may refuse this driver. If so, come back here and click Remove.
Installation. Cette fenêtre va se fermer, puis se rouvrir.¦Installing. This window will close, then open again.
La version {0} est sortie. Tes réglages sont gardés.¦Version {0} is out. Your settings are kept.
Pas encore lue sur ce PC.¦Not read on this PC yet.
Vérification en cours…¦Check in progress…
À revoir : {0}.¦Needs attention: {0}.
{0} vérifications, aucun problème.¦{0} checks, no problems.
Le panneau ne répond pas. Réessaie.¦The panel isn't responding. Try again.
Volume par appli¦Volume per app
Aucune appli n'a de son en ce moment. Lance une musique, un jeu ou une vidéo sur le PC.¦No app is playing sound right now. Start some music, a game or a video on the PC.
Le son du PC règle tout ; ici, tu règles une seule appli.¦The PC volume changes everything; here you change a single app.
Cette appli n'a plus de son.¦This app no longer has any sound.
Copié sur le PC¦Copied on the PC
Copier sur le téléphone¦Copy to the phone
Texte copié sur le PC¦Text copied on the PC
Ouvrir¦Open
Appuie longtemps sur l'image pour la garder dans tes photos.¦Press and hold the image to keep it in your photos.
Le lien reste valable dix minutes.¦The link works for ten minutes.
Récupérer ce qui est copié sur le PC¦Get what's copied on the PC
Ce texte est protégé : il vient sans doute d'un gestionnaire de mots de passe.¦This text is protected: it probably comes from a password manager.
Un dossier ne peut pas partir. Copie plutôt des fichiers.¦A folder can't be sent. Copy files instead.
Rien n'est copié sur le PC. Fais d'abord Ctrl + C sur un texte, une image ou un fichier.¦Nothing is copied on the PC. First press Ctrl + C on some text, a picture or a file.
Sûr ? Appuie encore¦Sure? Tap again
OBS n'est pas encore relié. Sur le PC, ouvre la fenêtre Panneau PC et active « Piloter OBS ».¦OBS isn't linked yet. On the PC, open the Panneau PC window and turn on "Control OBS".
Connexion à OBS…¦Connecting to OBS…
Arrêter l'enregistrement¦Stop recording
Lancer l'enregistrement¦Start recording
Arrêter le direct¦Stop the stream
Lancer le direct¦Start the stream
Changer de scène¦Change scene
Scène¦Scene
Nom exact de la scène dans OBS¦Exact name of the scene in OBS
En direct depuis {0}. Enregistre depuis {1}.¦Live for {0}. Recording for {1}.
En direct depuis {0}.¦Live for {0}.
Enregistre depuis {0}.¦Recording for {0}.
Scènes, enregistrement et direct¦Scenes, recording and streaming
Dans OBS, ouvre Outils, puis Paramètres du serveur WebSocket, et coche Activer le serveur WebSocket.¦In OBS, open Tools, then WebSocket Server Settings, and check Enable WebSocket server.
Ouvre OBS sur le PC.¦Open OBS on the PC.
OBS a refusé la connexion. Ferme OBS, rouvre-le, puis réessaie.¦OBS refused the connection. Close OBS, open it again, then retry.
Relie d'abord OBS dans la fenêtre du PC.¦First link OBS in the PC window.
Cette scène n'existe plus dans OBS.¦This scene no longer exists in OBS.
OBS n'a pas lancé le direct. Vérifie tes réglages de stream dans OBS.¦OBS didn't start the stream. Check your stream settings in OBS.
OBS n'a pas lancé l'enregistrement. Il tourne peut-être déjà.¦OBS didn't start recording. It may already be running.
OBS n'a pas arrêté : rien ne tournait.¦OBS had nothing to stop.
OBS ne répond plus. Réessaie dans un instant.¦OBS stopped responding. Try again in a moment.
À relier¦Not linked
Fermé¦Closed
Enregistre¦Recording
Prêt¦Ready
Piloter OBS¦Control OBS
Piloter OBS depuis le téléphone¦Control OBS from the phone
Change de scène, lance un enregistrement ou un direct.¦Change scenes, start a recording or a stream.
OBS est relié.¦OBS is linked.
Éteindre le PC¦Turn off the PC
Le PC¦The PC
Allumé¦On
Verrouiller¦Lock
Mettre en veille¦Sleep
Redémarrer¦Restart
Éteindre¦Shut down
Éteindre plus tard¦Shut down later
Verrouiller, veille, redémarrer, éteindre¦Lock, sleep, restart, shut down
Le PC est verrouillé.¦The PC is locked.
Mise en veille¦Sleep
Redémarrage¦Restart
Arrêt¦Shutdown
Mise en veille dans {0}¦Sleep in {0}
Redémarrage dans {0}¦Restart in {0}
Arrêt dans {0}¦Shutdown in {0}
Dans 15 minutes¦In 15 minutes
Dans 30 minutes¦In 30 minutes
Dans 1 heure¦In 1 hour
Dans 1 heure 30¦In 1 hour 30
Dans 2 heures¦In 2 hours
Dans 3 heures¦In 3 hours
Tu peux annuler jusqu'au dernier moment. Si un travail n'est pas enregistré, Windows attend ta réponse.¦You can cancel until the last moment. If some work isn't saved, Windows waits for your answer.
Verrouiller ou éteindre le PC¦Lock or shut down the PC
Pendant un jeu¦During a game
Choisis ce qui passe en haut tout seul quand tu lances un jeu. Tout reprend sa place quand tu le fermes.¦Choose what moves to the top by itself when you start a game. Everything goes back when you close it.
Passer en haut tout seul¦Move to the top by itself
Jamais¦Never
Quand une appli est devant¦When an app is in front
Pour quelle appli ?¦For which app?
Commande vocale¦Voice command
Lance un bouton avec « Dis Siri », sans ouvrir le panneau.¦Run a button with "Hey Siri", without opening the panel.
Créer ›¦Create ›
Activée ›¦On ›
Création…¦Creating…
Adresse secrète¦Secret address
Copier l'adresse¦Copy the address
Adresse copiée¦Address copied
Appuie longtemps sur l'adresse, puis touche Copier.¦Press and hold the address, then tap Copy.
Copie l'adresse ci-dessus.¦Copy the address above.
Ouvre l'app Raccourcis de l'iPhone et touche le +.¦Open the iPhone's Shortcuts app and tap +.
Cherche « Obtenir le contenu de l'URL », ajoute-la, puis colle l'adresse à la place de URL.¦Search for "Get Contents of URL", add it, then paste the address in place of URL.
Touche le nom du raccourci en haut et écris ta phrase, par exemple « soirée jeu ».¦Tap the shortcut's name at the top and write your phrase, for example "game night".
Touche OK, puis dis « Dis Siri, soirée jeu ». La première fois, touche Autoriser.¦Tap Done, then say "Hey Siri, game night". The first time, tap Allow.
Cette adresse lance seulement ce bouton, et seulement sur ton Wi-Fi. Ne la partage pas. Si tu changes le nom du bouton, crée-la à nouveau.¦This address only runs this button, and only on your Wi-Fi. Don't share it. If you rename the button, create it again.
Ce bouton a déjà une commande vocale. Pour ta sécurité, son adresse n'est plus affichée.¦This button already has a voice command. For your safety, its address is no longer shown.
Créer une nouvelle adresse¦Create a new address
Supprimer la commande¦Delete the command
Bibliothèque¦Library
Des widgets tout faits. Tu vois ce qu'ils font avant de les ajouter.¦Ready-made widgets. You see what they do before adding them.
Voir ceux des autres sur Discord¦See other people's on Discord
Lancer¦Start
Je reviens¦Be right back
Pause, micro coupé et PC verrouillé¦Pause, mic off and PC locked
Je m'absente¦I'm leaving
Je suis là¦I'm back
Bonne nuit¦Good night
Arrête la musique, puis éteint le PC¦Stops the music, then shuts down the PC
Juste en veille¦Just sleep
Je suis au téléphone¦On the phone
Coupe le son et la musique le temps d'un appel¦Mutes sound and music during a call
J'appelle¦I'm calling
J'ai fini¦I'm done
Concentration¦Focus
Son bas et chronomètre pour travailler¦Low volume and a stopwatch for working
Au travail¦Start work
Enregistrer avec OBS¦Record with OBS
Lancer et arrêter l'enregistrement OBS¦Start and stop OBS recording
Pause, vidéo suivante, plein écran¦Pause, next video, full screen
Suivante¦Next
Précédente¦Previous
Plein écran¦Full screen
Présentation¦Presentation
Avancer tes diapos PowerPoint¦Move through your PowerPoint slides
Commencer¦Start
Quitter¦Quit
Caméra¦Camera
Micro et caméra pendant une réunion Zoom¦Mic and camera during a Zoom meeting
Micro et caméra pendant une réunion Teams¦Mic and camera during a Teams meeting
Fond d'écran¦Wallpaper
Choisir une photo¦Choose a photo
Ma photo¦My photo
Aurore¦Aurora
Braise¦Ember
Océan¦Ocean
Sable¦Sand
Adoucir le fond¦Soften the wallpaper
Flou¦Blur
Blocs transparents¦See-through blocks
Changer de photo¦Change photo
Supprimer la photo¦Delete the photo
Ta photo reste sur ce téléphone. Elle n'est pas dans le code que tu partages.¦Your photo stays on this phone. It isn't in the code you share.
Préparation…¦Preparing…
Cette image n'est pas lisible. Choisis-en une autre.¦This image can't be read. Choose another one.
La photo n'a pas pu être gardée sur ce téléphone.¦The photo couldn't be saved on this phone.
Revenir au panneau¦Back to the panel
Écran d'ambiance¦Ambient screen
L'heure en grand et la musique, quand tu ne touches pas au panneau. Un appui le fait revenir.¦A big clock and your music when you leave the panel alone. One tap brings it back.
Après {0} min¦After {0} min
Aussi pendant un jeu¦Also during a game
Voir maintenant¦See it now
Alerte de chaleur¦Heat alert
L'écran devient rouge si le PC chauffe trop pendant quelques secondes.¦The screen turns red if the PC gets too hot for a few seconds.
Activée¦On
Désactivée¦Off
Beaucoup de processeurs récents montent à 90 °C sans danger. Baisse la limite si tu veux être prévenu plus tôt.¦Many recent processors reach 90 °C safely. Lower the limit to be warned earlier.
Le processeur est trop chaud. Ferme ce qui tourne pour rien et vérifie que l'air circule.¦The processor is too hot. Close what you don't need and check the airflow.
C'est trop chaud. Baisse les graphismes du jeu et vérifie que l'air circule.¦That's too hot. Lower the game's graphics and check the airflow.
J'ai vu, tais-toi 10 minutes¦Got it, quiet for 10 minutes
Ma semaine¦My week
{0} parties en 7 jours¦{0} sessions in 7 days
1 partie en 7 jours¦1 session in 7 days
Temps de jeu, 7 derniers jours¦Play time, last 7 days
C'est la première semaine notée.¦This is the first week recorded.
Comme les 7 jours d'avant.¦Same as the 7 days before.
{0} de plus que les 7 jours d'avant.¦{0} more than the 7 days before.
{0} de moins que les 7 jours d'avant.¦{0} less than the 7 days before.
Tes jeux¦Your games
Ton jeu¦Your game
Le jeu qui chauffe le plus :¦The hottest game:
Tout est resté à une bonne température.¦Everything stayed at a good temperature.
Températures¦Temperatures
Ces volumes reviendront tout seuls au lancement de¦These volumes will come back by themselves when you start
Garder ces volumes pour¦Keep these volumes for
Garder ces volumes¦Keep these volumes
Ne plus les garder¦Stop keeping them
Volumes gardés¦Saved volumes
Oublier¦Forget
Astuce : ouvre cette page pendant un jeu pour garder ses volumes. Ils reviendront à chaque lancement.¦Tip: open this page during a game to keep its volumes. They'll come back every time you start it.
Aucun jeu n'est ouvert en ce moment.¦No game is open right now.
Partager sur Discord¦Share on Discord
Ton code est copié. Dans Discord, touche Nouveau post, donne un nom à ton style et colle le code.¦Your code is copied. In Discord, tap New Post, name your style and paste the code.
Ton code est copié. Dans Discord, touche Nouveau post, donne un nom à ton widget et colle le code.¦Your code is copied. In Discord, tap New Post, name your widget and paste the code.
Copie d'abord le code avec le bouton du dessus, puis colle-le dans Discord.¦First copy the code with the button above, then paste it in Discord.
Minuteur¦Timer
Connexion¦Connection
Jeux offerts¦Free games
Luminosité¦Brightness
Nouveau¦New
Un rappel sur le téléphone et dans ton casque¦A reminder on your phone and in your headset
Ton ping, et d'où vient le lag¦Your ping, and where lag comes from
Les jeux PC offerts en ce moment¦PC games being given away right now
Régler tes écrans sans leurs boutons¦Adjust your monitors without their buttons
Appuie ici¦Tap here
En cours¦Running
Pour quoi ? (facultatif)¦What for? (optional)
Nom du minuteur¦Timer name
Autre¦Other
Arrêter ce minuteur¦Stop this timer
Nombre de minutes¦Number of minutes
Heure du rappel¦Reminder time
Dans combien de minutes ?¦In how many minutes?
À quelle heure ?¦At what time?
Me prévenir¦Remind me
Écris un nombre entre 1 et 1440.¦Enter a number between 1 and 1440.
Choisis une heure.¦Choose a time.
Un minuteur dure entre 5 secondes et 24 heures.¦A timer lasts between 5 seconds and 24 hours.
{0} minuteurs au maximum. Supprime-en un d'abord.¦{0} timers at most. Delete one first.
Le temps est écoulé¦Time's up
C'est l'heure !¦It's time!
J'ai vu¦Got it
Minuteur terminé¦Timer finished
Mesure…¦Measuring…
Vers Internet¦To the Internet
Bonne connexion¦Good connection
Souci chez toi¦Issue at home
Réponses perdues¦Lost replies
Lente¦Slow
Irrégulière¦Unsteady
Internet coupé¦Internet is down
Pas de réponse¦No reply
Ta connexion est rapide et stable. Si un jeu lague quand même, cela vient plutôt du serveur du jeu ou du PC.¦Your connection is fast and steady. If a game still lags, the cause is more likely the game server or the PC.
Ça bloque entre le PC et ta box. Branche un câble si tu peux, ou rapproche le PC de la box.¦The problem is between the PC and your router. Plug in a cable if you can, or move the PC closer to the router.
Ta box répond bien, mais Internet perd des réponses. Redémarre la box. Si ça dure, le souci vient sûrement de ton opérateur.¦Your router replies fine, but the Internet is losing replies. Restart the router. If it continues, the problem is probably your provider.
Internet met du temps à répondre. Regarde si un téléchargement ou une mise à jour tourne chez toi.¦The Internet is slow to reply. Check whether a download or an update is running at home.
Le temps de réponse change beaucoup. Souvent, quelqu'un télécharge ou regarde une vidéo sur la même connexion.¦The reply time varies a lot. Often, someone is downloading or watching a video on the same connection.
Internet ne répond plus. Regarde les voyants de ta box, puis redémarre-la.¦The Internet no longer replies. Check the lights on your router, then restart it.
Ni la box ni Internet ne répondent. Vérifie le câble ou le Wi-Fi du PC.¦Neither the router nor the Internet replies. Check the PC's cable or Wi-Fi.
Internet¦Internet
Box¦Router
Perdues¦Lost
Quelques secondes suffisent.¦It only takes a few seconds.
Ta box ne répond pas aux tests, c'est fréquent.¦Your router doesn't reply to tests, which is common.
Mesuré depuis le PC vers 1.1.1.1, seulement quand ce widget est affiché.¦Measured from the PC to 1.1.1.1, only while this widget is shown.
Dernier jour¦Last day
Jusqu'à demain¦Until tomorrow
Encore {0} jours¦{0} days left
Jusqu'au {0}¦Until {0}
Liste fournie par GamerPower.com¦List provided by GamerPower.com
La liste n'est pas disponible pour le moment. Le panneau réessaiera tout seul.¦The list isn't available right now. The panel will try again by itself.
Offert¦Free
Autre boutique¦Other store
Aucun jeu offert en ce moment.¦No free games right now.
Touche un jeu pour ouvrir sa page sur le PC.¦Tap a game to open its page on the PC.
La page est ouverte sur le PC.¦The page is open on the PC.
Ce jeu n'est plus dans la liste.¦This game is no longer in the list.
jeux¦games
jeu¦game
{0} écrans¦{0} monitors
Écran du PC¦PC monitor
Non réglable¦Not adjustable
Écran¦Monitor
Écran de gauche¦Left monitor
Écran de droite¦Right monitor
Écran {0}¦Monitor {0}
Nuit¦Night
Soir¦Evening
Jour¦Day
Cet écran n'a pas accepté le réglage.¦This monitor didn't accept the change.
Aucun écran ne se laisse régler par le PC. Dans le menu de ton écran, cherche « DDC/CI » et active-le. Les écrans d'ordinateur portable ne sont pas encore gérés.¦No monitor lets the PC adjust it. In your monitor's menu, look for "DDC/CI" and turn it on. Laptop screens aren't supported yet.
Soirée film¦Movie night
Volume, micro coupé et écran d'accueil de Netflix¦Volume, muted mic and the Netflix home page
C'est fini¦It's over
Direct avec OBS¦Stream with OBS
Lancer et arrêter ton direct¦Start and stop your stream
Couper, annuler et sauvegarder un montage¦Cut, undo and save an edit
Lecture / Pause¦Play / Pause
Couper¦Cut
Le curseur ne bouge pas. Un jeu, ou une fenêtre ouverte en administrateur, bloque peut-être la souris.¦The cursor isn't moving. A game, or a window opened as administrator, may be blocking the mouse.
`;
const E=new Map(),P=[],faits=new Set(),memoire=new Map(),MOIS="Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
const net=s=>s.replace(/[\u00a0\u202f]/g," ").replace(/’/g,"'");
for(const l of TEXTES.split("\n")){const[f,e]=l.split("¦");if(!e)continue;
  if(!/\{0\}/.test(f)){E.set(f,e);faits.add(e);continue}
  P.push([new RegExp("^"+f.replace(/[.*+?^$()|[\]\\]/g,"\\$&").replace(/\{\d\}/g,"([^]+?)")+"$"),e,f.replace(/\{\d\}/g,"").length])}
P.sort((a,b)=>b[2]-a[2]);                                              /* la phrase la plus precise d'abord */
const mesure=s=>s.replace(/(\d),(\d)/g,"$1.$2").replace(/(\d)\s(\d{3})(?!\d)/g,"$1,$2").replace(/ (To|Go|Mo|Ko)\b/g,(_,u)=>" "+{To:"TB",Go:"GB",Mo:"MB",Ko:"kB"}[u]).replace(/(\d) %/g,"$1%")
  .replace(/\b(\d\d)\/(\d\d)( à |$)/g,(t,j,m,a)=>MOIS[m-1]?MOIS[m-1]+" "+ +j+(a.trim()?" at ":""):t);
function traduire(s,fond){
  const m=/^(\s*)([^]*?)(\s*)$/.exec(s),x=net(m[2]);if(!x||!/[A-Za-zÀ-ÿ%\d]/.test(x)||faits.has(x))return s;
  if(memoire.has(x))return m[1]+memoire.get(x)+m[3];let r=E.get(x);
  if(r==null)for(const[re,e]of P){const c=re.exec(x);if(c){r=e.replace(/\{(\d)\}/g,(_,i)=>traduire(c[+i+1],(fond||0)+1));break}}
  if(r==null&&x.endsWith(".")){const y=x.slice(0,-1),q=traduire(y,1);if(q!==y)r=q+"."}
  if(r==null&&!fond){const p=x.split(/(?<=[.!?]) /);if(p.length>1){const q=p.map(y=>traduire(y,1));if(q.some((y,i)=>y!==p[i]))r=q.join(" ")}}
  if(r==null)r=mesure(x);if(memoire.size>3000)memoire.clear();memoire.set(x,r);if(r!==x&&memoire.size<3000)memoire.set(r,r);return m[1]+r+m[3]}
window.traduire=traduire;
/* jamais les noms venus du PC : titres, applis, appareils, fichiers */
const BRUT="[data-brut],script,style,.titre,.chanson,.artiste,.appli span,#liste li:not(.titres) span:first-child,b#code,#url",ATTR=["aria-label","placeholder"];
function noeud(n){
  if(n.nodeType===3){const p=n.parentElement;if(!p||p.closest(BRUT))return;const t=traduire(n.data);if(t!==n.data)n.data=t;return}
  if(n.nodeType!==1||n.closest(BRUT))return;
  for(const a of ATTR){const v=n.getAttribute(a);if(v){const t=traduire(v);if(t!==v)n.setAttribute(a,t)}}
  for(const c of n.childNodes)noeud(c)}
new MutationObserver(l=>{for(const m of l){if(m.type==="childList")for(const n of m.addedNodes)noeud(n);else if(m.type==="characterData")noeud(m.target);else if(!m.target.closest(BRUT)){const v=m.target.getAttribute(m.attributeName);if(v){const t=traduire(v);if(t!==v)m.target.setAttribute(m.attributeName,t)}}}})
  .observe(document.documentElement,{childList:true,characterData:true,attributes:true,attributeFilter:ATTR,subtree:true});
noeud(document.documentElement);
})();
