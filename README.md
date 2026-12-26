# WiiU Presence

Affiche le titre du jeu Wii U, son icône si elle est référencée et la durée de la session sur Discord. Version expérimentale pour Aroma et Discord de bureau. Tests sur console à réaliser.

## Installation sans terminal

1. Dans les [versions publiques](https://github.com/Heivoli-dev/WiiU-Presence/releases/latest), télécharge **WiiU-Presence.zip** pour Aroma et **WiiU-Mac.zip** (Apple Silicon) ou **WiiU-Windows.zip** (x64). Les exécutables ne sont pas signés par un éditeur certifié.
2. Ferme l’ancien relais Python. Décompresse l’application dans un emplacement permanent, lance-la et ouvre son icône de manette dans la barre des menus ou près de l’horloge. Coche **Lancer à l’ouverture de session** si tu le souhaites.
3. Console éteinte, copie le contenu de `sd` à la racine de la carte SD. Le fichier doit être dans `sd:/wiiu/environments/aroma/plugins/WiiUPresence.wps`. Retire les autres plugins Rich Presence. Démarre sur Aroma, qui charge le plugin automatiquement.
4. Sur le même réseau privé, ouvre **Adresse à saisir dans Aroma** sur l’ordinateur. Dans Aroma (L + bas + moins), ouvre **WiiU Presence → Advanced** et saisis cette IPv4 locale. Garde le port UDP 5005. Ferme le menu pour enregistrer. Mets à jour cette adresse si elle change.
5. Ouvre Discord de bureau et active le partage d’activité. Dans le menu de la manette, confirme **Associer la Wii U** après avoir vérifié son IP. Le choix reste enregistré. Si l’IP de la console change, choisis **Oublier la Wii U** et associe-la à nouveau.

La console envoie son activité dès que le réseau et les informations du titre sont disponibles. Le menu Wii U reste privé par défaut. Active **Partager le menu Wii U** pour le voir sur Discord dès le démarrage. Tu peux masquer le jeu en cours, puis décocher cette option en le relançant. Les réglages sont dans `~/.wiiu-presence/settings.json`. Désactive le lancement automatique avant de déplacer ou supprimer l’application.

## Relais en ligne de commande (alternative)

1. Télécharge [WiiU-Presence.zip](https://github.com/Heivoli-dev/WiiU-Presence/releases/latest) dès qu’une version est disponible. Décompresse le fichier et copie le contenu de `sd` à la racine de la carte SD. Désactive tout autre plugin Rich Presence.
2. Connecte la Wii U et l’ordinateur au même réseau privé. Dans le menu Aroma (L + bas + moins), ouvre **WiiU Presence → Advanced** et indique l’IPv4 locale de l’ordinateur. Le plugin reste silencieux sans adresse configurée.
3. Lance Discord sur ordinateur et active le partage d’activité. Avec Python 3.13, ouvre un terminal dans le dossier décompressé et remplace l’adresse ci-dessous par celle de la **console**.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python bridge.py 192.168.1.42
```

Sous Windows, utilise `py` puis `.venv\Scripts\python.exe`. Autorise si nécessaire UDP 5005 sur le réseau privé uniquement. Pour un autre port, règle les deux côtés avec la même valeur et ajoute `--port 5006` au relais. Ctrl+C arrête le partage.

## Confidentialité et fonctionnement

La console envoie chaque seconde au démarrage puis toutes les cinq secondes les titres anglais et localisé et la durée au PC configuré. Le relais filtre l’IP source, sans authentification. Utilise un réseau de confiance. Les applications système peuvent apparaître. Après 18 secondes sans signal, le relais efface l’activité. Aucun identifiant Nintendo ni jeton Discord requis.

Le relais charge le [catalogue communautaire](https://github.com/FlamingNineteen/RichPresenceWUPS-DB) au démarrage et utilise l’ID public de RichPresenceWUPS. Discord récupère l’image depuis GitHub. Pour ta propre application Discord, ajoute `--app-id ID` et crée une image de secours nommée `preview`.

## Développement

Installe `requirements-desktop.txt`, puis utilise `python -m unittest` et `python package.py`. [Compilation locale avec Docker](wiiu/README.md). GitHub Actions compile chaque push sur main. Un nouveau numéro vX.Y.Z dans `VERSION` publie automatiquement le ZIP et sa somme SHA-256. Le remplacement du plugin sur la carte SD reste manuel.

Fork GPLv3 de [RichPresenceWUPS par Flaming19](https://github.com/FlamingNineteen/RichPresenceWUPS/tree/71816016317477a3d676f392fe71bad5bbca6c3f), modifié le 26 décembre 2026. Nouveau protocole WUP1, envoi ciblé, menu simplifié et relais Python indépendant. Les anciens clients sont incompatibles. Projet communautaire indépendant de Nintendo et Discord.
Au démarrage, le relais consulte GitHub Releases et télécharge la dernière version différente dans son dossier (Téléchargements pour l’application graphique) après vérification SHA-256. Décompresse le ZIP et recopie le plugin sur la carte SD pour appliquer la mise à jour.
