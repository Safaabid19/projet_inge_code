# Carte des matières premières

Projet d'ingénierie DevOps (M2) : une carte du monde de la production, des réserves et du prix des matières premières, déployée en une commande.

Le dépôt contient aussi un second projet, indépendant : la [carte des conflits](#autre-projet--carte-des-conflits).

## Démarrage rapide

```bash
git clone https://github.com/romanecrmld/projet_ingenieurie_code.git
cd projet_ingenieurie_code
./deploy.sh
```

Ouvrir ensuite [http://localhost:8001/](http://localhost:8001/). Arrêt : `./deploy.sh stop`.

Le dépôt est **privé** : il faut y avoir accès (voir [Cloner le dépôt](#cloner-le-dépôt)).

## Sommaire

1. [Objectif de l&#39;application](#objectif-de-lapplication)
2. [Architecture frontend / backend](#architecture-frontend--backend)
3. [Technologies](#technologies)
4. [Prérequis](#prérequis)
5. [Cloner le dépôt](#cloner-le-dépôt)
6. [Procédure de déploiement](#procédure-de-déploiement)
7. [Le script deploy.sh](#le-script-deploysh)
8. [Variables d&#39;environnement](#variables-denvironnement)
9. [Configuration réseau](#configuration-réseau)
10. [Accéder à l&#39;application](#accéder-à-lapplication)
11. [Arrêter et redémarrer](#arrêter-et-redémarrer)
12. [Résolution des erreurs fréquentes](#résolution-des-erreurs-fréquentes)

## Objectif de l'application

Montrer, pour chaque matière première minérale :

- la **production 2025** et les **réserves** de chaque pays, avec sa part mondiale et son rang ;
- son **prix** et l'évolution de ce prix sur un an, en dollars et en euros.

On voit ainsi qui produit quoi, et à quel prix. La version v0 couvre 75 minerais et métaux, dont 66 avec un prix (12 en prix mensuel, les autres en prix annuel).

| Donnée                             | Source                                                                                                           | Licence                                                                                                     |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| Production, réserves, prix annuels | [USGS, Mineral Commodity Summaries 2026](https://www.usgs.gov/data/mineral-commodity-summaries-2026-data-release) | CC0 ([fiche de métadonnées](https://data.usgs.gov/datacatalog/metadata/USGS.69837e43b66b01367d7ec7c7.xml)) |
| Prix mensuels                       | [Banque mondiale, Pink Sheet](https://www.worldbank.org/en/research/commodity-markets)                            | CC BY 4.0                                                                                                   |
| Frontières des pays                | [Natural Earth](https://www.naturalearthdata.com/)                                                                | Domaine public                                                                                              |
| Taux EUR/USD                        | [Frankfurter](https://frankfurter.dev), secours : Banque centrale européenne                                     | sans clé d'API                                                                                             |

Les limites des données sont détaillées dans [matieres_premieres/README.md](matieres_premieres/README.md).

## Architecture frontend / backend

```
  Sources (Internet)                               Taux de change (Internet)
  USGS, Banque mondiale, Natural Earth             Frankfurter, secours BCE
        |                                                    ^
        | telecharger.sh (Bash, curl)                        | python/api_change.py
        v                                                    |
  data/brut/ --> python/preparer.py --> data/mp.json         |
                                             |               |
                        BACKEND   python/serveur.py (port 8001)
                                             ^
                                             |  HTTP : page, mp.json, pays.geojson, /api/change, /sante
                        FRONTEND  navigateur : carte_mp.html, carte_mp.js, carte_mp.css, Leaflet
```

**Frontend** : une page statique (HTML, CSS, JavaScript, sans framework). Leaflet est servi par l'application elle-même. La page lit `data/mp.json`, `data/brut/pays.geojson` et `/api/change` ; aucun fond de carte externe (mer et terre sont dessinées par la page).

**Backend** : un serveur Python qui ne sert qu'une liste fermée de chemins (tout le reste répond 404), n'accepte que GET et HEAD et envoie des en-têtes de sécurité. C'est lui, et non le navigateur, qui appelle l'API de change (au plus une fois par heure). `/sante` indique son état.

La même application tourne de deux façons :

|                           | Mode Docker                                                         | Mode local                           |
| ------------------------- | ------------------------------------------------------------------- | ------------------------------------ |
| Serveur                   | dans un conteneur (utilisateur non root, système en lecture seule) | processus Python en arrière-plan    |
| Données                  | volume Docker `donnees`                                           | dossier `matieres_premieres/data/` |
| Préparation des données | en arrière-plan, après le démarrage du serveur                   | avant le démarrage du serveur       |
| Actualisation automatique | toutes les 24 h (`ACTUALISER_HEURES`)                             | aucune                               |
| Journal                   | `docker compose logs`                                             | `.run/serveur.log`                 |

| Fichier ou dossier                                         | Rôle                                                                         |
| ---------------------------------------------------------- | ----------------------------------------------------------------------------- |
| `deploy.sh`, `outils.sh`                               | déploiement en une commande, fonctions communes (`.env`, prérequis, port) |
| `Dockerfile`, `compose.yaml`, `docker/entrypoint.sh` | mise en conteneur                                                             |
| `.env.example`                                           | modèle des réglages                                                         |
| `matieres_premieres/telecharger.sh`                      | téléchargement des données                                                 |
| `matieres_premieres/python/`                             | préparation, API de change, serveur web                                      |
| `matieres_premieres/carte_mp.*`, `vendor/leaflet/`     | la page                                                                       |
| `matieres_premieres/secours/`                            | copie de secours du fichier USGS                                              |
| `matieres_premieres/tests/`                              | tests automatiques                                                            |
| `matieres_premieres/pare_feu.sh`, `nginx.conf`         | pare-feu `ufw` ; modèle nginx (jamais exécuté)                           |
| `conflits/`                                              | l'autre projet                                                                |

## Technologies

| Rôle                                | Technologie                                                                |
| ------------------------------------ | -------------------------------------------------------------------------- |
| Page                                 | HTML, CSS, JavaScript, [Leaflet](https://leafletjs.com) 1.9.4               |
| Serveur et préparation des données | Python 3.8 ou plus récent, bibliothèque standard uniquement              |
| Automatisation                       | Bash, curl                                                                 |
| Conteneur (facultatif)               | Docker et Docker Compose, image `python:3.11-slim`                       |
| Intégration continue                | GitHub Actions ([workflow](.github/workflows/carte-matieres-premieres.yml)) |

## Prérequis

| Pour                     | Il faut                                                                         |
| ------------------------ | ------------------------------------------------------------------------------- |
| Cloner                   | `git` et un accès au dépôt privé                                          |
| Mode local               | `bash`, `curl`, Python 3.8 ou plus récent (rien à installer avec `pip`) ; **sans Python**, `deploy.sh` propose de [télécharger un Python portable](#sans-python-installé) |
| Mode Docker (facultatif) | Docker démarré, avec la commande `docker compose`                           |
| Premier lancement        | une connexion Internet                                                          |
| Réseau                  | le port 8001 libre (modifiable avec `PORT_MP`)                                |

Vérifier les outils présents :

```bash
git --version && bash --version && curl --version
python3 --version          # s'il est absent : voir « Sans Python installé » plus bas
docker compose version     # seulement pour le mode Docker
```

Essayé le 28 et le 29/11/2026 sur macOS 15.5 (Apple Silicon) : Python 3.15.2 (et 3.9.6 pour un démarrage sans téléchargement), Docker 29.9.2, Compose v5.6.1. Linux et Windows (Git Bash) sont prévus dans le workflow GitHub, qui n'a pas encore tourné sur les derniers changements.

## Cloner le dépôt

1. Demander à être invité sur le dépôt GitHub (il est privé).
2. S'identifier auprès de GitHub dans le terminal (par exemple avec `gh auth login`). Sans identifiants, le clonage échoue avec `could not read Username for 'https://github.com'` ou une demande de nom d'utilisateur.
3. Cloner puis entrer dans le dossier :

```bash
git clone https://github.com/romanecrmld/projet_ingenieurie_code.git
cd projet_ingenieurie_code
```

**Tant que la branche `romane-v2` n'est pas fusionnée dans `main`**, ajouter `-b romane-v2`, sinon `deploy.sh` est absent :

```bash
git clone -b romane-v2 https://github.com/romanecrmld/projet_ingenieurie_code.git
```

## Procédure de déploiement

1. Facultatif : créer le fichier de réglages.

   ```bash
   cp .env.example .env
   chmod 600 .env
   ```
2. Déployer (`bash deploy.sh` fonctionne aussi) :

   ```bash
   ./deploy.sh
   ```
3. Attendre le message « carte démarrée ». En mode local, il se termine ainsi :

   ```
   [deploy] démarrage du serveur sur 127.0.0.1:8001
   [deploy] carte démarrée : http://localhost:8001/   (arrêt : ./deploy.sh stop)
   [deploy] accessible depuis cet ordinateur seulement (adresse d'écoute 127.0.0.1) ; pour l'ouvrir au réseau : HOTE=0.0.0.0 ./deploy.sh restart
   ```
4. Ouvrir [http://localhost:8001/](http://localhost:8001/).

Le premier lancement en mode Docker construit l'image, puis prépare les données en arrière-plan : si la page affiche « Données indisponibles », attendre un peu et cliquer sur « Réessayer ».

**Contrôler un déploiement** : `./deploy.sh --smoke` démarre la carte, vérifie 12 réponses HTTP (10 avec `--sans-donnees`), puis **l'arrête**, même si elle tournait déjà. La dernière ligne attendue avant l'arrêt est `[deploy] test de déploiement : RÉUSSI`.

## Le script deploy.sh

### Ce qu'il fait au démarrage

1. Il lit `.env` (une variable déjà définie dans le terminal reste prioritaire).
2. Il choisit le mode : celui demandé (`--docker`, `--local`) ; sinon celui qui tourne ; sinon Docker s'il est installé **et** démarré ; sinon local.
3. En **mode local** : il vérifie `curl` et Python (s'il manque, il propose un [Python portable](#sans-python-installé)), refuse un port occupé, télécharge les données absentes, les prépare, interroge l'API de change, lance le serveur en arrière-plan et attend `/sante` (20 s au plus). Le numéro de processus et le journal vont dans `.run/`.
4. En **mode Docker** : `docker compose up -d --build --wait` (180 s au plus pour que le conteneur soit « healthy »).
5. Il indique qui peut atteindre la carte et avertit si `.env` est lisible par les autres utilisateurs.

Il crée un environnement `.venv` seulement si `requirements.txt` liste une dépendance (aucune aujourd'hui).

### Commandes et options

| Commande                       | Effet                                                                                |
| ------------------------------ | ------------------------------------------------------------------------------------ |
| `./deploy.sh` (ou `start`) | démarre la carte                                                                    |
| `./deploy.sh stop`           | l'arrête (en Docker : `docker compose down`, les données restent dans le volume) |
| `./deploy.sh restart`        | l'arrête puis la redémarre                                                         |
| `./deploy.sh status`         | dit si elle tourne et si elle répond                                                |
| `./deploy.sh logs`           | suit le journal (`Ctrl+C` pour quitter)                                            |

| Option                    | Effet                                               |
| ------------------------- | --------------------------------------------------- |
| `--docker`, `--local` | force le mode                                       |
| `--smoke`               | test de déploiement : démarre, contrôle, arrête |
| `--sans-donnees`        | ne télécharge rien                                |
| `--installer-python`    | sans Python ni Docker : installe Python portable sans poser la question |
| `--aide`                | affiche l'aide                                      |

| Code de sortie | Signification                                                             |
| -------------- | ------------------------------------------------------------------------- |
| 0              | succès                                                                   |
| 1              | prérequis manquant (dont Python refusé ou introuvable)                   |
| 2              | mauvaise utilisation (option inconnue, port non numérique)               |
| 3              | port occupé (mode local)                                                 |
| 4              | échec du démarrage ou d'un contrôle (dont port occupé en mode Docker, téléchargement ou empreinte de Python portable en échec) |

### Sans Python installé

Si ni Python 3.8 ou plus récent ni Docker ne sont utilisables, `bash deploy.sh` (mode local) affiche la version et la taille de Python à télécharger, puis demande :

```
Python nécessaire au lancement de l'application, autorisez-vous le téléchargement de Python ? (oui/non)
```

- **oui** : Python 3.11 portable (source officielle [python-build-standalone](https://github.com/astral-sh/python-build-standalone), 27 à 49 Mo selon le système) est téléchargé en HTTPS, **vérifié par son empreinte SHA-256** (fichier [python_portable.csv](python_portable.csv)) avant toute extraction, puis installé dans `.python/` ; rien n'est installé ailleurs. Pour le retirer : supprimer ce dossier.
- **non** : le script s'arrête (code 1) et indique comment installer Python soi-même.
- **Sans terminal** (script, CI) : aucune question et aucun téléchargement, sauf avec `--installer-python`.
- Systèmes pris en charge : macOS (Apple et Intel), Linux (x86-64 et ARM64), Windows (Git Bash, x86-64).
- Avec un zip téléchargé depuis GitHub, le droit d'exécution est perdu : lancer `bash deploy.sh`.

Vérifié le 11/12/2026 : installation réelle sur macOS (Apple), dans deux conteneurs Ubuntu sans Python (ARM64 et x86-64) et par la CI GitHub sur Linux, macOS et Windows (exécution 48733217304). Non vérifié : macOS Intel. Détail : [restitution](restitution/1-preparation/README.md) (§64 à §69) et [plan](config_user_no_python.md).

### Deux comportements à connaître

- Après un démarrage avec `--local` sur une machine qui a Docker, `./deploy.sh restart` **repart en mode Docker**. Utiliser `./deploy.sh restart --local`.
- Quand rien ne tourne et que Docker est disponible, `./deploy.sh status` affiche un tableau Docker vide. `./deploy.sh status --local` affiche `[deploy] local : arrêté`.

## Variables d'environnement

Les réglages se placent dans `.env` à la racine (copie de [.env.example](.env.example), ignorée par git) ou devant la commande : `PORT_MP=8011 ./deploy.sh`. Format : `NOM=valeur`, sans guillemets, **sans commentaire à la suite de la valeur**. Aucune n'est envoyée au navigateur et aucune clé d'API n'est nécessaire.

| Variable                | Défaut                               | Rôle                                                                                              | Mode             |
| ----------------------- | ------------------------------------- | -------------------------------------------------------------------------------------------------- | ---------------- |
| `PORT_MP`             | `8001`                              | port de la carte sur la machine                                                                    | les deux         |
| `HOTE`                | `127.0.0.1`                         | adresse d'écoute ; `0.0.0.0` ouvre au réseau                                                   | les deux         |
| `ADRESSE`             | `127.0.0.1`                         | autre nom du même réglage, prioritaire sur `HOTE` en mode local ; n'utiliser que l'un des deux | les deux         |
| `SANS_DONNEES`        | `0`                                 | `1` : ne rien télécharger                                                                      | les deux         |
| `API_CHANGE`          | `1`                                 | `0` : pas d'appel à l'API, prix en dollars seulement                                            | les deux         |
| `CHANGE_DUREE`        | `3600`                              | secondes entre deux appels de l'API                                                                | les deux         |
| `CHANGE_RETARD_ECHEC` | `300`                               | pause après un échec de l'API, en secondes                                                       | les deux         |
| `ALERTE_URL`          | vide                                  | adresse prévenue quand l'API de change tombe ou revient                                           | les deux         |
| `CHANGE_API_URL`      | `https://api.frankfurter.dev/v1`    | adresse de l'API                                                                                   | local seulement  |
| `CHANGE_SECOURS_URL`  | API de la BCE (voir `.env.example`) | adresse de secours                                                                                 | local seulement  |
| `ACTUALISER_HEURES`   | `24`                                | heures entre deux téléchargements (`0` : jamais)                                               | Docker seulement |
| `ACTUALISER_SECONDES` | vide                                  | même réglage en secondes, pour les essais                                                        | Docker seulement |

`CHANGE_API_URL` et `CHANGE_SECOURS_URL` ne sont pas transmises au conteneur par `compose.yaml`.

Autres variables : `DEPLOY_RUN`, `DEPLOY_ENV`, `USGS_URL`, `PAYS_URL` et `PAGE_WB_URL` servent aux tests. Pour la carte des conflits, `HEURES` et `JOURS` se passent dans le terminal (ses scripts ne lisent pas `.env`) ; `PORT_CONFLITS` figure dans `.env.example` mais aucun script ne la lit.

## Configuration réseau

**Par défaut, la carte n'est visible que depuis l'ordinateur qui la lance** (`127.0.0.1`).

| Port ou destination                                                                                    | Sens                | Usage          |
| ------------------------------------------------------------------------------------------------------ | ------------------- | -------------- |
| 8001/tcp (`PORT_MP`)                                                                                 | entrant             | la carte       |
| `sciencebase.gov`, `worldbank.org`, `thedocs.worldbank.org`, `raw.githubusercontent.com` (443) | sortant, serveur    | données       |
| `api.frankfurter.dev`, `data-api.ecb.europa.eu` (443)                                              | sortant, serveur    | taux de change |

Ouvrir la carte au réseau local :

```bash
HOTE=0.0.0.0 ./deploy.sh restart            # ajouter --local si la carte tourne en mode local
```

Trouver l'adresse de la machine : `ipconfig getifaddr en0` sur macOS ; sous Linux, le script l'affiche lui-même. Refermer : `./deploy.sh restart` sans `HOTE` (et le retirer de `.env` s'il y est).

**Pare-feu (Linux, `ufw`)** : ouvrir la carte à un seul réseau.

```bash
./matieres_premieres/pare_feu.sh --reseau 192.168.1.0/24                    # affiche les commandes, ne change rien
sudo ./matieres_premieres/pare_feu.sh --reseau 192.168.1.0/24 --appliquer   # les applique
sudo ./matieres_premieres/pare_feu.sh --reseau 192.168.1.0/24 --retirer     # retire la règle
```

Attention : les ports publiés par Docker contournent `ufw`. Le serveur Python ne fait pas de HTTPS : en dehors d'un réseau de confiance, placer un serveur avec certificat devant (modèle `nginx.conf`, jamais exécuté). Détails : [guide réseau](restitution/5-reseau-permissions/guide-reseau.md).

Vérifié le 28 et le 29/11/2026, depuis la machine elle-même : l'adresse réseau ne répond pas par défaut et répond avec `HOTE=0.0.0.0`, en mode local et en mode Docker. L'accès depuis un autre appareil et `--appliquer` n'ont pas été rejoués à ces dates (essais antérieurs : [autre appareil](restitution/test_deploiement_autre_ordinateur.md), [pare-feu](restitution/test_pare_feu.md)).

## Accéder à l'application

| Depuis                                      | Adresse                                                   |
| ------------------------------------------- | --------------------------------------------------------- |
| l'ordinateur qui héberge la carte          | [http://localhost:8001/](http://localhost:8001/)           |
| un autre poste, après ouverture au réseau | `http://<adresse-de-la-machine>:8001/`                  |
| contrôle de santé                         | [http://localhost:8001/sante](http://localhost:8001/sante) |

Exemple de réponse de `/sante` :

```
{"statut": "ok", "donnees_presentes": true, "fichiers": {"mp.json": true, "pays.geojson": true, "change.json": true}, "age_donnees_secondes": 5, "api_change": {"disponible": true, "dernier_appel": "2026-11-28T23:18:34Z"}}
```

Sur la carte : choisir une matière dans le menu (★ : minerai critique), basculer entre production et réserves, cliquer sur un pays pour voir sa production, sa part mondiale et son rang.

## Arrêter et redémarrer

| Besoin                                                               | Commande                                                               |
| -------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| Arrêter                                                             | `./deploy.sh stop`                                                   |
| Redémarrer                                                          | `./deploy.sh restart` (mode local : `./deploy.sh restart --local`) |
| Voir l'état                                                         | `./deploy.sh status`                                                 |
| Suivre le journal                                                    | `./deploy.sh logs`                                                   |
| Tout effacer en Docker, **données téléchargées comprises** | `docker compose down -v`                                             |

En Docker, le réglage `restart: unless-stopped` de `compose.yaml` demande à Docker de relancer le conteneur après une panne ou son propre redémarrage (redémarrage de Docker et de la machine non testés). En mode local, la carte ne repart pas seule après un redémarrage.

**Mettre à jour les données (mode local)** : `bash matieres_premieres/telecharger.sh --force`, puis `./deploy.sh restart --local`. Le script s'arrête au premier fichier en échec : si l'USGS refuse le téléchargement, les autres fichiers ne sont pas actualisés (même limite pour l'actualisation automatique en Docker). `--restaurer` remet la version précédente des fichiers.

## Résolution des erreurs fréquentes

| Message ou symptôme                                                         | Cause                                                                                            | Solution                                                                                                                                                                                                                                                                                                   |
| ---------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `permission denied: ./deploy.sh`                                           | droit d'exécution perdu                                                                         | `bash deploy.sh`, ou `chmod +x deploy.sh`                                                                                                                                                                                                                                                              |
| `could not read Username for 'https://github.com'`                         | dépôt privé, pas d'identifiants                                                               | obtenir l'accès puis s'identifier                                                                                                                                                                                                                                                                         |
| `./deploy.sh` introuvable après le clonage                                | branche `main` pas encore à jour                                                              | cloner avec `-b romane-v2`                                                                                                                                                                                                                                                                               |
| `Python 3.8 ou plus récent est introuvable` (code 1)                       | ni Python ni Docker, ou question refusée / pas de terminal                                       | répondre `oui` à la question, ou `bash deploy.sh --installer-python`, ou installer Python ([python.org](https://www.python.org/downloads/)) |
| `fichier refusé, empreinte SHA-256 différente` (code 4)                   | archive de Python portable abîmée ou modifiée                                                    | relancer ; si cela persiste, installer Python soi-même (rien n'a été extrait)                                                                                                                                                                                                                              |
| `option inconnue` (code 2)                                                 | option mal écrite                                                                               | `./deploy.sh --aide`                                                                                                                                                                                                                                                                                     |
| `PORT_MP doit être un nombre` (code 2)                                    | valeur non numérique, souvent un commentaire à la suite dans `.env`                          | mettre le commentaire sur sa propre ligne                                                                                                                                                                                                                                                                  |
| `.env est lisible par tous les utilisateurs`                               | droits trop ouverts                                                                              | `chmod 600 .env`                                                                                                                                                                                                                                                                                         |
| `le port 8001 est déjà utilisé` (code 3, mode local)                    | un autre programme occupe le port                                                                | `lsof -nP -iTCP:8001 -sTCP:LISTEN` pour le trouver, ou `PORT_MP=8011 ./deploy.sh`                                                                                                                                                                                                                      |
| `bind: address already in use` puis code 4 (Docker)                        | même cause                                                                                      | libérer le port ou changer `PORT_MP` ; nettoyer avec `./deploy.sh stop --docker`                                                                                                                                                                                                                      |
| `Docker n'est pas disponible` (code 1)                                     | `--docker` demandé, Docker absent ou arrêté                                                 | démarrer Docker, ou `--local`                                                                                                                                                                                                                                                                           |
| `attention : Docker indisponible : démarrage en local`                    | même cause, sans option                                                                         | rien : la carte démarre en local                                                                                                                                                                                                                                                                          |
| `ÉCHEC : usgs_mcs2026.csv` puis `copie de secours du dépôt utilisée` | le site de l'USGS refuse parfois le téléchargement automatique (réponse 403 constatée le 28/11/2026 ; le lien répond de nouveau le 5/12/2026, fichier identique à la copie de secours) | rien : la copie du 18/11/2026 est utilisée. Pour des données plus récentes (mode local), télécharger le fichier au navigateur depuis la page USGS, le placer dans `matieres_premieres/data/brut/usgs_mcs2026.csv`, puis `./deploy.sh restart --local` (téléchargement au navigateur non testé) |
| `données de base absentes` (code 4)                                       | pas de connexion au premier lancement                                                            | rétablir la connexion, relancer `./deploy.sh`                                                                                                                                                                                                                                                           |
| `API de change indisponible`                                               | API injoignable                                                                                  | rien d'urgent : prix en dollars seulement, nouvel essai plus tard                                                                                                                                                                                                                                          |
| La page affiche « Données indisponibles »                                 | préparation pas terminée ou en échec                                                          | attendre, « Réessayer » ; sinon `./deploy.sh logs`                                                                                                                                                                                                                                                    |
| Autre échec (code 4)                                                        | voir le journal affiché                                                                         | `./deploy.sh logs`                                                                                                                                                                                                                                                                                       |

## Lancer les tests

```bash
cd matieres_premieres
python3 -m unittest discover -s tests
```

173 tests au 11/12/2026 (dont 1 ignoré sur une machine qui a Docker), qui incluent le Python portable.

## Autre projet : carte des conflits

La carte des conflits affiche les conflits armés détectés dans la presse mondiale par [GDELT](https://www.gdeltproject.org/). Elle ne passe ni par `deploy.sh` ni par Docker :

```bash
cd conflits
bash lancer.sh        # http://localhost:8000/carte.html ; Ctrl+C pour arrêter
```

Prérequis, fonctionnement, carte filtrée et limites : [conflits/README.md](conflits/README.md) (commandes non rejouées à l'occasion de cette documentation).

## Pour aller plus loin

- [matieres_premieres/README.md](matieres_premieres/README.md) : données, serveur, sécurité, limites ;
- [guide réseau](restitution/5-reseau-permissions/guide-reseau.md) : ports, pare-feu, permissions ;
- [restitution](restitution/README.md) : démarche et vérifications.
