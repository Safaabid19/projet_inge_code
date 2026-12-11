# Documentation des fichiers : carte des matières premières

Documentation technique du projet [`matieres_premieres/`](matieres_premieres/). Elle décrit le code tel qu'il est au 9 novembre 2026. Pour l'usage courant (lancer, lire la carte), voir [matieres_premieres/README.md](matieres_premieres/README.md).

## Sommaire

1. [Vue d&#39;ensemble](#1-vue-densemble)
2. [Enchaînement à l&#39;exécution](#2-enchaînement-à-lexécution)
3. [Fiches par fichier](#3-fiches-par-fichier)
4. [Provenance et format des données](#4-provenance-et-format-des-données)
5. [Documentation existante](#5-documentation-existante)
6. [Commandes utiles](#6-commandes-utiles)
7. [Section commune : dépôt, méthode, git](#7-section-commune--dépôt-méthode-git)
8. [Points à surveiller dans le code](#8-points-à-surveiller-dans-le-code)

---

## 1. Vue d'ensemble

**Objectif** : afficher sur une carte du monde, pour chaque matière première minérale :

- la **production 2025** et les **réserves** de chaque pays, avec leur part mondiale et leur rang ;
- **le prix** et son évolution sur un an.

**État** : **v0**, un prototype fonctionnel. Il couvre 75 minerais et métaux, dont 66 ont un prix : 12 en prix mensuel, 54 en prix annuel. 104 tests automatiques (au 29/11/2026). Une image Docker est construite et testée.

**Ce que l'utilisateur voit et peut faire** sur `carte_mp.html` :

| Élément                                       | Comportement                                                                                                                                                      |
| ----------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Menu « Matière première »                   | 75 matières triées par nom français. ★ = minerai critique selon l'USGS ; « · prix mensuel » = prix Banque mondiale. Le cuivre est sélectionné au départ |
| Boutons « Production 2025 » / « Réserves » | Changent la mesure qui colore la carte, le classement et la légende                                                                                              |
| Pays colorés                                   | 6 classes en échelle logarithmique. Gris : absence de données                                                                                                        |
| Survol d'un pays                                | Contour renforcé                                                                                                                                                 |
| Clic sur un pays                                | Production, unité, part mondiale, rang, réserves ; sinon « Pas de production connue »                                                                         |
| Fiche à gauche                                 | Nom, ligne de production retenue, total mondial, prix (dernière valeur, période, variation sur un an, courbe), 8 premiers pays, unité et sources               |
| Légende en bas à droite                       | Seuils des 6 classes et case « Absence de données »                                                                                                                 |

---

## 2. Enchaînement à l'exécution

Le projet a trois points d'entrée.

### 2.1 Lancement local : `bash lancer_mp.sh`

> Ce script demande Python 3.8 ou plus récent. Sans Python, il renvoie vers `bash deploy.sh` (racine du projet), qui propose de télécharger un Python portable (voir le [README](README.md#sans-python-installé), section « Sans Python installé »). *Note ajoutée le 11/12/2026 ; le tableau ci-dessous décrit le fonctionnement des autres étapes.*

| Étape | Ce qui se passe                                                                                                                                                                                                       | Entrée → sortie                                                                                           |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| 1      | `lancer_mp.sh` se place dans son propre dossier et fixe `PORT` (8001 par défaut, modifiable par variable d'environnement)                                                                                        | —                                                                                                          |
| 2      | Appelle `bash telecharger.sh` : télécharge chaque source **seulement si le fichier est absent**                                                                                                             | Internet → `data/brut/usgs_mcs2026.csv`, `data/brut/pays.geojson`, `data/brut/wb_prix_mensuels.xlsx` |
| 2a     | Pour la Banque mondiale, lit d'abord la page `commodity-markets` pour trouver le lien du jour du fichier Excel. Si le lien est introuvable, garde le fichier existant                                               | Page HTML → adresse du `.xlsx`                                                                           |
| 3      | Appelle `python3 python/preparer.py data/brut data/mp.json` **à chaque lancement** : lit les trois fichiers, construit et écrit le JSON                                                                     | `data/brut/*` → `data/mp.json` (~120 Ko)                                                               |
| 4      | Démarre `python3 -m http.server $PORT` en arrière-plan, sans afficher ses messages                                                                                                                                | Sert tout le dossier `matieres_premieres/`                                                                |
| 5      | Installe un `trap` : `Ctrl+C` (INT) ou TERM tue le serveur et affiche « Carte arrêtée. »                                                                                                                      | —                                                                                                          |
| 6      | Attend 1 seconde, puis ouvre `http://localhost:$PORT/carte_mp.html` avec `open` (macOS) ou `xdg-open` (Linux), ou affiche l'adresse                                                                             | —                                                                                                          |
| 7      | `wait` : le script reste actif tant que le serveur tourne                                                                                                                                                           | —                                                                                                          |
| 8      | **Dans le navigateur**, la page charge Leaflet 1.9.4 (servi par la carte, `vendor/leaflet/`), puis en parallèle `data/mp.json` et `data/brut/pays.geojson` | Fichiers servis → carte                                                                                    |

**Rien ne se répète en boucle** : les données ne changent qu'au prochain lancement, et seulement si un fichier source est absent ou si on lance `telecharger.sh --force`. La page ne se recharge pas d'elle-même.

**Arrêt** : `Ctrl+C` dans le terminal.

### 2.2 Construction de l'image : `docker build -t carte-matieres-premieres .`

1. Part de l'image `python:3.12-slim` et installe `curl` et `ca-certificates`.
2. Crée l'utilisateur `carte` (uid 1000), propriétaire de `/app`.
3. Copie `telecharger.sh`, `demarrer_conteneur.sh`, `carte_mp.html` et `python/`. Le dossier `data/` local est exclu par `.dockerignore`.
4. Sous l'utilisateur `carte`, exécute `telecharger.sh` puis `preparer.py`. **Les données sont donc figées dans l'image au jour de la construction**, et la construction demande internet.
5. Déclare `PORT=8001`, `MAJ=0`, le port 8001, un contrôle de santé, le signal d'arrêt `SIGINT` et la commande `bash demarrer_conteneur.sh`.

### 2.3 Démarrage du conteneur : `docker run --rm -p 8001:8001 carte-matieres-premieres`

1. `demarrer_conteneur.sh` lit `PORT` (8001) et `MAJ` (0).
2. Si `MAJ=1`, il relance `telecharger.sh --force`. En cas d'échec, il garde les données de l'image et affiche un avertissement.
3. Si `data/mp.json` manque, ou si `MAJ=1`, il relance `preparer.py`. Il télécharge d'abord les sources si `usgs_mcs2026.csv` manque.
4. `exec python3 -m http.server $PORT --bind 0.0.0.0` : le serveur remplace le script, devient le processus n° 1 et écoute sur toutes les interfaces du conteneur.
5. **Tâche répétée** : Docker lance le contrôle de santé toutes les 30 s (délai initial 20 s, 3 essais, 5 s d'attente maximum). Il demande `http://127.0.0.1:$PORT/data/mp.json` ; s'il échoue 3 fois, le conteneur passe en `unhealthy`.
6. **Arrêt** : `docker stop` envoie `SIGINT`, l'équivalent de `Ctrl+C`, et Python s'arrête aussitôt (code de sortie 0).

### 2.4 Schéma du flux

```mermaid
flowchart LR
  subgraph Sources["Sources en ligne"]
    U[USGS ScienceBase<br/>MCS 2026 CSV]
    W[Banque mondiale<br/>page commodity-markets<br/>puis Pink Sheet .xlsx]
    N[Natural Earth<br/>GeoJSON 1:110m]
  end
  subgraph Collecte["telecharger.sh (bash, curl)"]
    B[(data/brut/)]
  end
  subgraph Preparation["python/preparer.py<br/>+ lire_xlsx.py"]
    J[(data/mp.json)]
  end
  subgraph Affichage["http.server :8001"]
    H[carte_mp.html<br/>Leaflet, sans fond externe]
  end
  U --> B
  W --> B
  N --> B
  B --> J
  J --> H
  B -- pays.geojson --> H
  L[lancer_mp.sh] -. appelle .-> Collecte
  L -. appelle .-> Preparation
  L -. démarre .-> Affichage
  D[Dockerfile / demarrer_conteneur.sh] -. même chaîne,<br/>données figées au build .-> Preparation
```

---

## 3. Fiches par fichier

### 3.1 Points d'entrée

#### `lancer_mp.sh`

|                              |                                                                                                                                                   |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Rôle**              | Lance toute l'application en local, en une commande                                                                                               |
| **Lancement**          | `bash lancer_mp.sh`, depuis n'importe quel dossier, car le script se place dans le sien                                                         |
| **Entrées / sorties** | Aucune entrée. Produit `data/brut/*` et `data/mp.json`, puis ouvre le navigateur                                                             |
| **Fonctions**          | Aucune : une suite de commandes. `trap` arrête proprement le serveur lancé en arrière-plan                                                   |
| **Paramètres**        | `PORT` (variable d'environnement, 8001 par défaut)                                                                                             |
| **Dépendances**       | `telecharger.sh`, `python/preparer.py`, `carte_mp.html`. Commandes `python3`, `curl` (via `telecharger.sh`), `open` ou `xdg-open` |

### 3.2 Collecte

#### `telecharger.sh`

|                                  |                                                                                                                                                                                                                                                                                                                       |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Rôle**                  | Télécharge les trois sources dans `data/brut/`                                                                                                                                                                                                                                                                    |
| **Lancement**              | Par `lancer_mp.sh`, par le `Dockerfile` (`RUN`), par `demarrer_conteneur.sh`, ou à la main : `bash telecharger.sh [--force]`                                                                                                                                                                               |
| **Sorties**                | `data/brut/usgs_mcs2026.csv` (~3,2 Mo), `data/brut/pays.geojson` (~0,8 Mo), `data/brut/wb_prix_mensuels.xlsx` (~0,6 Mo)                                                                                                                                                                                         |
| **Fonction**               | `telecharger <adresse> <fichier>` : ne fait rien si le fichier existe (sauf `--force`). Sinon, télécharge avec `curl -sfL --retry 2` dans un fichier `.tmp`, puis le renomme, pour ne jamais laisser de fichier à moitié écrit. En cas d'échec, supprime le `.tmp`, affiche « ÉCHEC » et renvoie 1 |
| **Paramètres**            | `--force` : retélécharge tout. Les adresses USGS et Natural Earth sont fixées dans le script. Celle de la Banque mondiale est cherchée dans la page `https://www.worldbank.org/en/research/commodity-markets` (motif `…CMO-Historical-Data-Monthly.xlsx`)                                                  |
| **Comportement en erreur** | Le script tourne en `set -euo pipefail` : si l'USGS ou Natural Earth échoue, **il s'arrête** avant la Banque mondiale. Si le lien de la Banque mondiale est introuvable, il continue avec l'ancien fichier, sinon avec la copie de `secours/` ; sans aucun des deux, la préparation n'utilise que les prix USGS                                                                                                  |
| **Dépendances**           | `curl`, `grep`. Envoie l'en-tête `User-Agent: Mozilla/5.0`                                                                                                                                                                                                                                                     |

### 3.3 Préparation et règles

#### `python/preparer.py`

|                        |                                                                                                                                                               |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Rôle**        | Transforme les trois sources brutes en un seul fichier JSON prêt pour la carte                                                                               |
| **Lancement**    | `python3 python/preparer.py data/brut data/mp.json`, appelé par `lancer_mp.sh`, le `Dockerfile` et `demarrer_conteneur.sh`                           |
| **Entrées**     | `usgs_mcs2026.csv` (lu en `cp1252`), `wb_prix_mensuels.xlsx` (feuille « Monthly Prices »), `pays.geojson` (champ `properties.NAME`)               |
| **Sortie**       | `data/mp.json`, décrit en section 4.3. Affiche aussi le nombre de matières, de prix, et les pays sans forme sur la carte (aujourd'hui seulement Bahreïn) |
| **Dépendances** | `lire_xlsx.py`. Bibliothèque standard uniquement                                                                                                           |

**Fonctions :**

| Fonction                         | Ce qu'elle fait                                                                                                                                                                                                                                                                                                                                                                                                             | Paramètres → retour                                           |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| `nombre(v)`                    | Convertit un texte USGS ou Banque mondiale en nombre (`"1,234"` → `1234.0`). `W` (confidentiel), `NA`, `—` ou vide donnent `None`                                                                                                                                                                                                                                                                             | `str` → `float` ou `None`                                |
| `lire_usgs(chemin)`            | Parcourt le CSV et range : la **production 2025** (sections commençant par « World », `Statistics = Production`, `Year = 2025`) par matière, détail et pays ; les **réserves** (toutes années) par matière et pays ; les **prix** (`Statistics = Price`, années numériques) par matière, (détail, unité) et année ; le statut **critique** (`Is critical mineral 2025 = Yes`) | chemin → `(prod, reserves, prix, critique)`                  |
| `lire_banque_mondiale(chemin)` | Lit la feuille « Monthly Prices ». Ligne 5 : noms des matières ; ligne 6 : unités ; ensuite, une ligne par mois (`AAAAMmm`). Garde les valeurs numériques                                                                                                                                                                                                                                                            | chemin → `({colonne: {unite, serie}}, date de mise à jour)` |
| `choisir_detail(details)`      | Choisit la ligne de production à afficher : la première de `DETAILS_PREFERES` qui couvre au moins 3 pays, sinon celle qui couvre le plus de pays                                                                                                                                                                                                                                                                        | dict des détails → nom du détail                             |
| `total_mondial(details, d)`    | Cherche « World total » ou « World total (rounded) » dans le détail choisi, puis dans les détails voisins. Exemple : pour l'or, le total est sous « Mine production: rounded »                                                                                                                                                                                                                                      | → `float` ou `None`                                        |
| `main()`                       | Assemble le tout (voir le traitement ci-dessous) et écrit le JSON                                                                                                                                                                                                                                                                                                                                                          | arguments de ligne de commande → fichier                       |

**Traitement de `main()` pour chaque matière :**

1. **Ligne de production** : choisie par `choisir_detail`. L'unité est celle de la première ligne.
2. **Pays** : les noms USGS sont traduits en noms Natural Earth (`PAYS_USGS`), et « World total » et « Other countries » sont exclus. **Une matière avec moins de 3 pays chiffrés est écartée** : 85 matières au départ, 75 gardées.
3. **Total mondial** : `total_mondial`. À défaut, la somme des pays, y compris « Other countries ».
4. **Par pays** : production, part mondiale (en %, à 1 décimale, sur la plus grande des deux valeurs : total publié ou somme des pays, pour ne pas dépasser 100 %), rang, réserves, et `sur_carte` (le nom existe dans le GeoJSON).
5. **Prix** :
   - si la matière est dans `PRIX_BANQUE_MONDIALE`, prix mensuel avec les **36 derniers mois** et une variation sur 12 mois (même mois de l'année précédente) ;
   - sinon, la première série de prix USGS trouvée, sauf choix explicite (`PRIX_PREFERES` : argiles → bentonite, titane → ilménite) : prix annuel 2021-2025, variation seulement entre deux années consécutives. Chaque prix reçoit `facteur_t` (vers des dollars par tonne ; `null` pour un indice), `contenu` et `description` (traduction validée).

**Réglages modifiables dans le fichier :**

| Constante                | Contenu                                                                                                                                   |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `PAYS_USGS`            | Correspondance des noms de pays USGS vers Natural Earth (7 cas : Birmanie, les deux Congo, Côte d'Ivoire, les deux Corées, États-Unis) |
| `HORS_PAYS`            | Lignes qui ne sont pas des pays                                                                                                           |
| `PRIX_BANQUE_MONDIALE` | Les 12 matières associées à une colonne de la Pink Sheet                                                                               |
| `lexique_fr.csv`         | Noms français des pays et des matières (lignes validées seulement), lus par `preparer.py`. Un terme absent garde son nom anglais et est signalé        |
| `DETAILS_PREFERES`     | Ordre de préférence des lignes de production                                                                                            |
| Seuil « 3 pays »       | Codé en dur dans `main()` et `choisir_detail()`                                                                                      |

#### `python/lire_xlsx.py`

|                     |                                                                                                                                                                                                                      |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Rôle**     | Lit une feuille Excel `.xlsx` sans bibliothèque externe (pas d'`openpyxl`)                                                                                                                                      |
| **Lancement** | Importé par `preparer.py`                                                                                                                                                                                         |
| **Principe**  | Un `.xlsx` est une archive zip de fichiers XML. Le module lit les textes partagés (`sharedStrings.xml`), trouve la feuille par son nom dans `workbook.xml`, puis reconstitue chaque ligne cellule par cellule |
| **Fonctions** | `_col(ref)` : référence de colonne (`"AB12"`) → index commençant à 0 (`27`). `lire_feuille(chemin, nom_feuille)` → liste de lignes (listes de textes) ; lève `KeyError` si la feuille n'existe pas  |
| **Limites**   | Ne gère ni les formules (lit la dernière valeur calculée enregistrée), ni les dates Excel, ni les styles. Suffisant pour la Pink Sheet                                                                           |

### 3.4 Analyse et tests

**Aucun fichier.** La v0 n'a ni tests automatisés ni scripts d'analyse. Les vérifications faites jusqu'ici l'ont été à la main : cohérence des totaux mondiaux, pays non reliés, construction et démarrage de l'image Docker.

### 3.5 Affichage

#### `carte_mp.html`

|                     |                                                                                                                                                                                                                 |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Rôle**     | Page web de la carte, autonome (HTML, CSS et JavaScript dans un seul fichier)                                                                                                                                   |
| **Lancement** | Servie par `http.server` et ouverte par `lancer_mp.sh`. Elle **ne fonctionne pas** ouverte directement depuis le Finder (`file://`), car le navigateur bloque alors le chargement des fichiers JSON |
| **Entrées**  | `data/mp.json` et `data/brut/pays.geojson`, chargés par `fetch`. Bibliothèque Leaflet 1.9.4 servie par la carte (`vendor/leaflet/`). Aucun fond externe : mer et terre dessinées par la page, zoom maximal 10  |
| **Sorties**   | Aucune : affichage seulement, sans stockage dans le navigateur                                                                                                                                                  |

**Fonctions JavaScript :**

| Fonction               | Ce qu'elle fait                                                                                                                                        |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `seuils(valeurs)`    | Calcule 6 seuils régulièrement espacés **en logarithme** entre la plus petite et la plus grande valeur positive                               |
| `couleur(v, s)`      | Donne la classe de couleur d'une valeur (`null` si la valeur est absente ou nulle)                                                                   |
| `courbe(serie)`      | Dessine la courbe du prix en SVG (270 × 50 px), avec la première et la dernière période                                                            |
| `afficher()`         | Redessine tout selon la matière et la mesure choisies : couche des pays (couleur, info-bulle au clic, survol), fiche, prix, 8 premiers pays, légende |
| `fmt(n)`, `esc(s)` | Format des nombres à la française ; protection du texte inséré dans la page                                                                        |

**Réglages** : palette `COULEURS` (6 teintes du jaune au bordeaux), vue de départ `[20, 10]` au zoom 2, matière par défaut `Copper`. Le rapprochement avec les données se fait par **nom de pays** (`properties.NAME` du GeoJSON = clé de `pays` dans `mp.json`).

### 3.6 Docker

#### `Dockerfile`

|                           |                                                                                                                                                                                                 |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Rôle**           | Construit une image autonome de l'application, données comprises                                                                                                                               |
| **Lancement**       | `docker build -t carte-matieres-premieres .` depuis `matieres_premieres/`                                                                                                                   |
| **Contenu**         | Image de base `python:3.12-slim`, `curl` et `ca-certificates`, utilisateur `carte` (uid 1000), dossier `/app`, téléchargement et préparation des données à la construction       |
| **Paramètres**     | `ENV PORT=8001`, `MAJ=0`, `PYTHONDONTWRITEBYTECODE=1` ; `EXPOSE 8001` ; `HEALTHCHECK` (30 s, 5 s, 20 s, 3 essais) ; `STOPSIGNAL SIGINT` ; `CMD ["bash", "demarrer_conteneur.sh"]` |
| **Taille mesurée** | 228 Mo (Docker Desktop 29.9, processeur arm64)                                                                                                                                                  |

#### `demarrer_conteneur.sh`

|                           |                                                                                                                                                                                                   |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Rôle**           | Point d'entrée du conteneur : met à jour les données si on le demande, puis sert la carte                                                                                                      |
| **Lancement**       | Par la `CMD` de l'image                                                                                                                                                                         |
| **Paramètres**     | `MAJ=1` : retélécharge et reprépare au démarrage. `PORT` : port d'écoute dans le conteneur                                                                                               |
| **Particularités** | Le serveur écoute sur `0.0.0.0`, sinon il serait injoignable depuis l'extérieur du conteneur. `exec` fait du serveur le processus n° 1, pour qu'il reçoive directement le signal d'arrêt |

#### `.dockerignore`

Exclut de l'image : `data/`, `__pycache__/`, `*.pyc`, `.DS_Store`, ainsi que `lancer_mp.sh`, `README.md`, `Dockerfile` et `.dockerignore`, inutiles dans le conteneur.

### 3.7 Référentiels

**Aucun référentiel commité.** La correspondance des noms de pays est codée dans `preparer.py` (`PAYS_USGS`). Les frontières (`pays.geojson`) sont téléchargées à chaque installation.

### 3.8 Documentation

| Fichier                                                         | Contenu                                                                                                     |
| --------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| [`matieres_premieres/README.md`](matieres_premieres/README.md) | Lancement local et Docker, problèmes courants, ce que montre la carte, sources, fichiers, limites de la v0 |
| [`README.md`](README.md) (racine)                              | Présentation des deux projets, de leurs objectifs, fichiers et commandes                                   |
| Ce document                                                     | Fonctionnement détaillé, fichier par fichier                                                              |

---

## 4. Provenance et format des données

### 4.1 Sources

|                               | USGS Mineral Commodity Summaries 2026                                                                                                                | Banque mondiale, Pink Sheet                                                                                                                                                | Natural Earth                                                                                                                                                                                                                     |
| ----------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Organisme**           | U.S. Geological Survey, National Minerals Information Center                                                                                         | Banque mondiale, Prospects Group                                                                                                                                           | Natural Earth (projet collaboratif)                                                                                                                                                                                               |
| **Fichier du projet**   | `data/brut/usgs_mcs2026.csv`                                                                                                                       | `data/brut/wb_prix_mensuels.xlsx`                                                                                                                                        | `data/brut/pays.geojson`                                                                                                                                                                                                        |
| **Adresse**             | ScienceBase, élément `69837e43b66b01367d7ec7c7`, fichier `MCS2026_Commodities_Data.csv` (adresse complète dans `telecharger.sh`)            | Lien trouvé dans [https://www.worldbank.org/en/research/commodity-markets](https://www.worldbank.org/en/research/commodity-markets) (`CMO-Historical-Data-Monthly.xlsx`) | [https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson](https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson) |
| **Licence**             | Domaine public (CC0 1.0)                                                                                                                             | CC BY 4.0 (citer la source)                                                                                                                                                | Domaine public                                                                                                                                                                                                                    |
| **Mise à jour**        | Annuelle (édition 2026 publiée en février 2026). L'adresse change à chaque édition, à modifier à la main dans le script                       | Mensuelle, début de mois ; l'adresse change à chaque publication, mais le script la retrouve                                                                             | Rare                                                                                                                                                                                                                              |
| **Période**            | Production : estimations 2025. Réserves : surtout 2025 (718 lignes), quelques 2024 et 2023. Prix : 2021-2025                                        | 1960 à octobre 2026 (« Updated on November 03, 2026 ») ; la carte garde les 36 derniers mois                                                                            | —                                                                                                                                                                                                                                |
| **Volume**              | 8 886 lignes, 85 matières avec une production mondiale                                                                                              | 71 colonnes de prix (énergie, agriculture, métaux) ; 12 utilisées                                                                                                       | 177 pays                                                                                                                                                                                                                          |
| **Colonnes utilisées** | `Section`, `Commodity`, `Country`, `Statistics`, `Statistics_detail`, `Unit`, `Year`, `Value`, `Is critical mineral 2025`          | Feuille « Monthly Prices » : ligne des noms, ligne des unités, colonne des mois                                                                                         | `properties.NAME`, `geometry`                                                                                                                                                                                                 |
| **Limites**             | Valeurs masquées (`W`), estimations, unités différentes selon la matière ; prix = prix du marché américain ; pas d'agriculture ni d'énergie | Prix **mondiaux**, pas par pays ; seulement 12 des matières de la carte                                                                                             | Les petits pays (Bahreïn…) n'ont pas de forme à cette échelle                                                                                                                                                                 |

**Source évoquée mais non utilisée** : [CommoPrices](https://www.data.gouv.fr/reuses/commoprices-le-portail-des-cours-de-matieres-premieres), portail commercial dont la seule source ouverte déclarée est le commerce extérieur français. Voir le README du projet.

### 4.2 Fichiers intermédiaires et générés

| Fichier                                                                     | Créé par         | Contenu                                                                        |
| --------------------------------------------------------------------------- | ------------------ | ------------------------------------------------------------------------------ |
| `data/brut/*.tmp`                                                         | `telecharger.sh` | Téléchargement en cours, renommé ou supprimé à la fin                     |
| `data/brut/usgs_mcs2026.csv`, `wb_prix_mensuels.xlsx`, `pays.geojson` | `telecharger.sh` | Sources brutes, non modifiées                                                 |
| `data/mp.json`                                                            | `preparer.py`    | Données prêtes pour la carte                                                 |
| `python/__pycache__/`                                                     | Python             | Code compilé ; pas créé dans l'image Docker (`PYTHONDONTWRITEBYTECODE=1`) |

Tout le dossier `data/` est ignoré par git et exclu de l'image Docker.

### 4.3 Format de `data/mp.json`

```text
{
  "sources":  { "production": "...", "prix": "... Updated on ... ; sinon USGS", "frontieres": "..." },
  "matieres": {
    "<nom USGS, ex. Copper>": {
      "nom":            "Cuivre",                  // nom affiché (lexique_fr.csv, sinon anglais)
      "detail":         "Mine production",         // ligne de production retenue
      "unite":          "thousand metric tons",
      "annee":          "2025 (estimation)",
      "monde":          23000.0,                   // total mondial de production (somme des pays si monde_publie est faux)
      "monde_publie":   true,                      // faux : pas de total publié par l'USGS (2 matières)
      "base_parts":     23013.0,                   // base des parts : max(total publié, somme des pays + autres pays)
      "reserves_monde": 980000.0,                  // total mondial des réserves publié (19 matières), sinon null
      "reserves_annee": "2025",                    // année des réserves (« 2024–2025 » si les lignes diffèrent)
      "base_parts_reserves": 980200.0,             // même règle pour les réserves ; null sans total
      "critique":       true,                      // minerai critique USGS 2025
      "reserves_unite": "thousand metric tons",
      "pays": {
        "<nom Natural Earth, ex. Chile>": {
          "production": 5300.0, "part": 23.0, "rang": 1,
          "reserves": 180000.0, "sur_carte": true
        }
      },
      "prix": {                                    // ou null (9 matières)
        "source": "Banque mondiale (Pink Sheet), prix mondial mensuel",
        "unite": "$/mt", "dernier": 14508.0, "periode": "2026M10",
        "variation_12_mois": 35.1,
        "serie": [["2023M11", 8190.0], ...]           // 36 mois (BM) ou 2021-2025 (USGS)
      }
    }
  }
}
```

---

## 5. Documentation existante

Le gabarit de ce document prévoyait une ligne par document de `conflits/docs/`. **Ce point ne s'applique pas** : `conflits/docs/` documente l'autre projet, et `matieres_premieres/` n'a pas de dossier `docs/`. Sa documentation se compose de son README et de ce fichier (voir 3.8).

---

## 6. Commandes utiles

Toutes depuis le dossier `matieres_premieres/`.

| Besoin                                  | Commande                                                                             |
| --------------------------------------- | ------------------------------------------------------------------------------------ |
| Lancer en local                         | `bash lancer_mp.sh` (sur un autre port : `PORT=8005 bash lancer_mp.sh`)          |
| Arrêter                                | `Ctrl+C`, ou depuis un autre terminal : `pkill -f "http.server 8001"`            |
| Mettre à jour les données             | `bash telecharger.sh --force && python3 python/preparer.py data/brut data/mp.json` |
| Reprendre seulement la préparation     | `python3 python/preparer.py data/brut data/mp.json`                                |
| Vérifier la syntaxe des scripts        | `bash -n lancer_mp.sh telecharger.sh demarrer_conteneur.sh`                        |
| Construire l'image Docker               | `docker build -t carte-matieres-premieres .`                                       |
| Lancer le conteneur                     | `docker run --rm -p 8001:8001 carte-matieres-premieres`                            |
| … avec données rafraîchies           | `docker run --rm -p 8001:8001 -e MAJ=1 carte-matieres-premieres`                   |
| … en arrière-plan, sur un autre port  | `docker run -d --name carte-mp -p 8002:8001 carte-matieres-premieres`              |
| État du contrôle de santé            | `docker ps` (colonne STATUS : `healthy`)                                         |
| Arrêter et supprimer le conteneur      | `docker stop carte-mp && docker rm carte-mp`                                       |
| Commande `docker` introuvable (macOS) | `export PATH="$HOME/.docker/bin:$PATH"`                                            |

**Analyses et tests** : aucun script pour l'instant (voir 3.4).

---

## 7. Section commune : dépôt, méthode, git

### Organisation du dépôt

```
projet/
├── README.md                          présentation des deux projets
├── documentation_fichiers_matprem.md  ce document
├── conflits/                          projet 1 : carte des conflits (GDELT), avec son README et ses docs/
└── matieres_premieres/                projet 2 : carte des matières premières
    ├── README.md                      usage, sources, limites
    ├── lancer_mp.sh                   point d'entrée local
    ├── telecharger.sh                 collecte (bash, curl)
    ├── python/
    │   ├── preparer.py                préparation → data/mp.json
    │   └── lire_xlsx.py               lecture Excel sans dépendance
    ├── carte_mp.html                  affichage (Leaflet)
    ├── Dockerfile                     image Docker
    ├── .dockerignore                  exclusions de l'image
    ├── demarrer_conteneur.sh          point d'entrée du conteneur
    └── data/                          généré, ignoré par git
        ├── brut/                      sources téléchargées
        └── mp.json                    données préparées
```

### Points communs avec le projet des conflits

Les deux projets suivent la même chaîne :

| Étape                                        | Conflits                                                                      | Matières premières                          |
| --------------------------------------------- | ----------------------------------------------------------------------------- | --------------------------------------------- |
| Collecte (bash, `curl`)                     | `maj.sh` (GDELT, toutes les 15 min)                                         | `telecharger.sh` (une fois, ou `--force`) |
| Préparation (Python, bibliothèque standard) | filtres `awk` dans `maj.sh` ; règles avancées dans `python/regles.py` | `python/preparer.py`                        |
| Affichage                                     | `carte.html` (Leaflet, fond Esri)                                           | `carte_mp.html` (Leaflet, sans fond externe)        |
| Service local                                 | `python3 -m http.server 8000`                                               | `python3 -m http.server 8001`               |
| Point d'entrée                               | `lancer.sh`                                                                 | `lancer_mp.sh` (ou Docker)                  |

**Différences** :

- les conflits se mettent à jour en continu, alors que les matières premières sont un instantané ;
- seul le projet des matières premières a une image Docker.

Les ports différents permettent de faire tourner les deux cartes en même temps.

### Ce que git ignore, et pourquoi

Règles du `.gitignore` à la racine qui concernent ce projet :

| Règle                                                           | Pourquoi                                                                                                                                    |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `matieres_premieres/data/` (et la règle générale `data/`) | Données téléchargées ou régénérables (~5 Mo), mises à jour par les sources : on versionne le code qui les produit, pas les données |
| `__pycache__/`, `*.pyc`                                      | Code compilé par Python, propre à chaque machine                                                                                          |
| `.DS_Store`                                                    | Fichier système de macOS                                                                                                                   |
| `.env`                                                         | Clés éventuelles (aucune n'est nécessaire pour ce projet)                                                                                |

---

## 8. Points à surveiller dans le code

Ces points ont été relevés en lisant le code et en vérifiant les données. Ils ne bloquent pas la v0, mais peuvent fausser certains chiffres affichés.

| Point                                                                                                                  | Où                            | Effet                                                                                                                                                                        | Piste                                                           |
| ---------------------------------------------------------------------------------------------------------------------- | ------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| **Plusieurs lignes de réserves** pour un même pays (64 couples, ex. chrome « Ore » et « Cr₂O₃ content ») | `lire_usgs`                  | La dernière ligne lue écrase les autres ; l'unité affichée vient de la **première** ligne de la matière. Le chiffre et l'unité peuvent donc ne pas correspondre | Choisir le détail de réserves comme celui de production       |
| **Réserves de toutes années** (11 lignes en 2023-2024)                                                         | `lire_usgs`                  | Une valeur ancienne peut remplacer une valeur 2025, selon l'ordre du fichier                                                                                                 | Filtrer sur l'année la plus récente                           |
| **Plusieurs séries de prix USGS** (32 matières)                                                                | `choisir_prix()`             | La première série est retenue, sauf pour les argiles et le titane (même produit que la production). Terres rares : « mischmetal » plutôt que l'oxyde NdPr | Compléter `PRIX_PREFERES` au besoin |
| **« Variation sur un an »** pour les prix USGS                                                                 | `main()`                     | C'est une variation d'une année sur l'autre (2024 → 2025), pas sur 12 mois glissants                                                                                       | Libellé à adapter dans la fiche                               |
| **Champ `sur_carte`**                                                                                          | `main()` / `carte_mp.html` | Calculé mais jamais utilisé par la carte ; il sert seulement au message de fin de `preparer.py`                                                                          | L'utiliser pour signaler, dans la fiche, les pays non dessinés |
| **Noms non traduits**                                                                                            | `lexique_fr.csv`            | Un terme absent du lexique reste en anglais (aujourd'hui : aucune matière)                                                                                 | Compléter `lexique_fr.csv`                                  |
| **Arrêt de `telecharger.sh` à la première erreur**                                                          | `set -e`                     | Si l'USGS ou Natural Earth échoue, la Banque mondiale n'est pas tentée                                                                                                     | Acceptable ; à documenter                                      |
| **Adresse USGS figée**                                                                                          | `telecharger.sh`             | L'édition 2027 demandera de changer l'adresse et le nom du fichier à la main                                                                                               | Prévu par la nature annuelle de la source                      |
| **Dépendances réseau du navigateur**                                                                           | `carte_mp.html`              | Aucune : le navigateur ne contacte que le serveur de la carte (le fond Esri a été retiré le 6/12/2026)                                                                           | Fait : Leaflet embarqué dans `vendor/leaflet/`               |
