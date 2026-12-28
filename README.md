# WiiU Presence

Affiche le titre du jeu Wii U, son icône si elle est référencée et la durée de la session sur Discord. Version expérimentale pour Aroma et Discord de bureau. Tests sur console à réaliser.

## Installation rapide

Télécharge et décompresse le [pack WiiU Presence](https://github.com/Heivoli-dev/WiiU-Presence/releases/latest/download/WiiU-Presence.zip). Il contient le plugin Aroma et le relais pour ordinateur. Installe Python 3.13 et ouvre Discord de bureau avec le partage d’activité activé.

1. Console éteinte, copie le contenu du dossier `sd` à la racine de la carte SD. Le fichier doit se trouver dans `sd:/wiiu/environments/aroma/plugins/WiiUPresence.wps`.
2. Connecte les deux appareils au même réseau privé. Double-clique sur **WiiU Presence.command** sur Mac ou **WiiU Presence.bat** sur Windows. Le premier lancement installe pypresence dans le dossier du pack.
3. Démarre la console sous Aroma. Appuie sur **L + bas + −**, puis ouvre **WiiU Presence → Advanced**. Entre l’IPv4 locale de l’ordinateur affichée dans le terminal. Garde le port UDP 5005 et ferme le menu.
4. Vérifie la console détectée et tape **o** puis Entrée. Laisse le terminal ouvert pendant que tu joues. Ctrl+C arrête le partage.

Aroma lance automatiquement le plugin. Aux sessions suivantes, ouvre Discord et le lanceur. Si l’adresse de la console change, relance `terminal.py --reset` avec le Python de l’environnement virtuel. Si celle du PC change, corrige-la dans Aroma.

## Relais déjà actif sur Mac

Si tu as déjà configuré le démarrage automatique, le lanceur vérifie que le service WiiU Presence utilise bien le port UDP 5005. Dans ce cas, tu peux fermer le terminal et laisser Discord ouvert. Si un autre programme occupe le port, le lanceur signale le conflit et conserve la console associée, même avec `--reset`.

## Confidentialité et fonctionnement

La console envoie chaque seconde au démarrage puis toutes les cinq secondes les titres anglais et localisé et la durée au PC configuré. Le relais filtre l’IP source, sans authentification. Utilise un réseau de confiance. Les applications système peuvent apparaître. Après 18 secondes sans signal, le relais efface l’activité. Aucun identifiant Nintendo ni jeton Discord requis.

Le relais charge le [catalogue communautaire](https://github.com/FlamingNineteen/RichPresenceWUPS-DB) au démarrage et utilise l’ID public de RichPresenceWUPS. Discord récupère l’image depuis GitHub. Pour ta propre application Discord, ajoute `--app-id ID` et crée une image de secours nommée `preview`.

## Développement

Installe `requirements-desktop.txt`, puis utilise `python -m unittest` et `python package.py`. [Compilation locale avec Docker](wiiu/README.md). GitHub Actions compile chaque push sur main. Un nouveau numéro vX.Y.Z dans `VERSION` publie automatiquement le ZIP et sa somme SHA-256. Le remplacement du plugin sur la carte SD reste manuel.

Fork GPLv3 de [RichPresenceWUPS par Flaming19](https://github.com/FlamingNineteen/RichPresenceWUPS/tree/71816016317477a3d676f392fe71bad5bbca6c3f), modifié le 26 décembre 2026. Nouveau protocole WUP1, envoi ciblé, menu simplifié et relais Python indépendant. Les anciens clients sont incompatibles. Projet communautaire indépendant de Nintendo et Discord.
Au démarrage, le relais consulte GitHub Releases et télécharge la dernière version différente dans son dossier (Téléchargements pour l’application graphique) après vérification SHA-256. Décompresse le ZIP et recopie le plugin sur la carte SD pour appliquer la mise à jour.

## Pack personnalisé

Dans [Configurer mon pack](https://presence.heivoli-network.fr/#configurer), saisis l’IP privée affichée dans Aroma sous **L + bas + − → WiiUPresence → IP Wii U** (depuis la v0.2.3). Si elle est indisponible, connecte la console au réseau puis rouvre le menu. Choisis ensuite le port UDP. Le navigateur ajoute uniquement au ZIP local le fichier de réglages `connexion.json`. Évite de partager ce ZIP. Lance WiiU Presence après extraction. Dans Aroma, entre l’adresse du PC et le port affichés. L’association est déjà faite.

Si tu coches le démarrage automatique, le premier lancement configure ta prochaine ouverture de session. Sur Windows, conserve le dossier en place. Pour désactiver cette option, lance « Desactiver demarrage ». Une case décochée laisse intact un démarrage automatique déjà installé.

Pour générer les ressources du site, utilise `python3 web/build_pack.py archive-de-release.zip dossier-assets node_modules/fflate`. Insère le formulaire de `web/form.html` et charge preset.css, fflate.js et preset.js dans cet ordre.
