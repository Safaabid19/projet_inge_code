# Carte des conflits

Mini application qui affiche sur une carte du monde les conflits récents, à partir des données [GDELT](https://www.gdeltproject.org/). GDELT est une base mondiale d'événements tirés de la presse.

## Prérequis

- macOS ou Linux, avec `bash`
- `python3`, `curl` et `unzip` (déjà installés sur macOS)
- Une connexion internet, pour la carte, les images satellite et les données GDELT
- Optionnel : Google Chrome, pour ouvrir la carte dans une fenêtre sans barre d'adresse

## Lancer l'application

1. Ouvrir un Terminal et aller dans le dossier du projet :

   ```bash
   cd chemin/vers/projet
   ```

2. Lancer le script :

   ```bash
   bash lancer.sh
   ```

3. La carte s'ouvre automatiquement à l'adresse <http://localhost:8000/carte.html>.

4. Pour arrêter l'application, faire **Ctrl+C** dans le Terminal.

## Ce que fait `lancer.sh`

1. **Mise à jour des données** : il lance `maj.sh` en arrière-plan. GDELT publie un fichier toutes les 15 minutes. Le script télécharge tous ceux des **dernières 24 heures** dans le dossier `donnees/`, supprime ceux qui sont trop vieux, puis recommence toutes les 15 minutes. Il garde seulement :
   - les codes **18** : agression (point orange), **19** : combat (point rouge) et **20** : violence de masse (point rouge foncé) ;
   - les événements datés de moins de **2 jours**, ce qui écarte les articles qui parlent de faits anciens ;
   - les événements principaux de chaque article (`IsRootEvent`), pour limiter le bruit.

   Le résultat, sans doublons, est écrit dans `conflits.csv`, avec les colonnes `date, code, lieu, lat, lon, source`.

   Au premier lancement, le téléchargement des 24 h prend environ une minute. La carte se remplit au fur et à mesure.

   Les deux durées se règlent au lancement, par exemple : `HEURES=6 JOURS=1 bash lancer.sh`.

2. **Serveur local** : il démarre `python3 -m http.server 8000`. Ce serveur est nécessaire, car le navigateur refuse de lire `conflits.csv` si on ouvre `carte.html` directement comme fichier.

3. **Ouverture de la carte** : il ouvre `carte.html`, une carte satellite (Leaflet + Esri). Chaque événement y apparaît sous forme de point. Un clic sur un point affiche le lieu, la date, le code et un lien vers l'article source. La carte relit le CSV chaque minute.

## Lancement manuel (sans `lancer.sh`)

```bash
bash maj.sh &                 # mise à jour des données toutes les 15 min
python3 -m http.server 8000   # serveur local
```

Ouvrir ensuite <http://localhost:8000/carte.html> dans un navigateur.

## Fichiers du projet

| Fichier | Rôle |
|---|---|
| `lancer.sh` | Lance tout en une commande |
| `maj.sh` | Télécharge et filtre les données GDELT des dernières 24 h, en boucle |
| `carte.html` | Page web de la carte |
| `conflits.csv` | Conflits actuels filtrés, lus par la carte |
| `donnees/` | Un fichier filtré par quart d'heure GDELT (créé automatiquement) |
| `creer_carte.sh` | Recrée `carte.html` et `maj.sh` s'ils ont été supprimés |

## Dépannage

- **Le port 8000 est déjà utilisé** : changer `PORT=8000` dans `lancer.sh`, par exemple en `PORT=8080`.
- **La carte est vide** : attendre quelques secondes le premier téléchargement, puis vérifier que `conflits.csv` contient des lignes.
- **« échec du téléchargement »** : vérifier la connexion internet.

## Limites

GDELT classe les événements automatiquement à partir des articles, donc les données contiennent du bruit. Par exemple, un article d'histoire sur le « Boston Massacre » peut apparaître comme un combat à Boston.
