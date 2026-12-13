# Carte des matières premières

Projet d'ingénierie DevOps : application web de visualisation de la répartition des matières premières stratégiques dans le monde, qui se déploie en une commande.

**Version en ligne** : <https://carte-matieres-premieres.onrender.com> (hébergement gratuit : après un temps sans visite, la première ouverture peut prendre environ une minute).

## Démarrage rapide

```bash
git clone https://github.com/romanecrmld/projet_ingenieurie_code.git
cd projet_ingenieurie_code
./deploy.sh
```

Ouvrir ensuite [http://localhost:8001/](http://localhost:8001/). Arrêt : `./deploy.sh stop`.

Le dépôt est **privé** : il faut y avoir accès (voir [Cloner le dépôt](#cloner-le-dépôt)).

## Sommaire

1. [Objectif](#objectif)
2. [Architecture de l&#39;application](#architecture-de-lapplication)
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

## Objectif

Pouvoir visualiser, pour chaque matière première stratégique sa production, ses **réserves** ainsi que la répartition de cette matière dans le monde. Egalement, l'évolution de son prix est affiché, en dollars et en euros.

| Donnée                             | Source                                                                                                           | Licence                                                                                                     |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| Production, réserves, prix annuels | [USGS, Mineral Commodity Summaries 2026](https://www.usgs.gov/data/mineral-commodity-summaries-2026-data-release) | CC0 ([fiche de métadonnées](https://data.usgs.gov/datacatalog/metadata/USGS.69837e43b66b01367d7ec7c7.xml)) |
| Prix mensuels                       | [Banque mondiale, Pink Sheet](https://www.worldbank.org/en/research/commodity-markets)                            | CC BY 4.0                                                                                                   |
| Frontières des pays                | [Natural Earth](https://www.naturalearthdata.com/)                                                                | Domaine public                                                                                              |
| Taux EUR/USD                        | [Frankfurter](https://frankfurter.dev), API de backup : Banque centrale européenne                              | sans clé d'API                                                                                             |

## Architecture de l'application

![Architecture applicative : pipeline de données, des sources à la carte](docs/schema-architecture.svg)


- **Chaîne de données** : `telecharger.sh` (Bash, curl) → `data/brut/` → `preparer.py` → `data/mp.json`, servi par `serveur.py` sur le port 8001.
- **Frontend** : une page statique HTML, CSS et JavaScript, sans framework ; Leaflet est servi par l'application, sans fond de carte externe.
- **Backend** : un serveur Python à liste blanche de chemins (tout le reste répond 404), GET et HEAD seulement, en-têtes de sécurité ; `/sante` donne son état.
- **API de change** : appelée par le serveur (au plus une fois par heure), jamais par le navigateur.
- **Mode de lancement de l'application :**

|               | Mode Docker                                     | Mode local                        |
| ------------- | ----------------------------------------------- | --------------------------------- |
| Serveur       | conteneur (non root, système en lecture seule) | processus Python en arrière-plan |
| Données      | volume Docker `donnees`                       | `matieres_premieres/data/`      |
| Actualisation | toutes les 24 h (`ACTUALISER_HEURES`)         | aucune                            |
| Journal       | `docker compose logs`                         | `.run/serveur.log`              |

| Fichier ou dossier                                     | Rôle                                   |
| ------------------------------------------------------ | --------------------------------------- |
| `deploy.sh`, `outils.sh`                           | déploiement en une commande            |
| `Dockerfile`, `compose.yaml`, `docker/`          | mise en conteneur                       |
| `matieres_premieres/telecharger.sh`, `python/`     | téléchargement, préparation, serveur |
| `matieres_premieres/carte_mp.*`, `vendor/leaflet/` | la page                                 |
| `matieres_premieres/tests/`                          | tests automatiques                      |
| `.github/workflows/`                                 | intégration continue                   |

## Technologies

| Rôle                                | Technologie                                                                |
| ------------------------------------ | -------------------------------------------------------------------------- |
| Page                                 | HTML, CSS, JavaScript, [Leaflet](https://leafletjs.com) 1.9.4               |
| Serveur et préparation des données | Python 3.8 ou plus récent, bibliothèque standard uniquement              |
| Automatisation                       | Bash, curl                                                                 |
| Conteneur (facultatif)               | Docker et Docker Compose, image `python:3.11-slim`                       |
| Intégration continue                | GitHub Actions ([workflow](.github/workflows/carte-matieres-premieres.yml)) |

## Prérequis

| Pour                     | Il faut                                                                                                                                          |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| Cloner                   | `git` (ou, sans git, le zip du dépôt) et un accès au dépôt privé                                                                                                           |
| Mode local               | `bash`, `curl`, Python 3.8 ou plus récent ; sans Python, `deploy.sh` propose de [télécharger un Python portable](#sans-python-installé) |
| Mode Docker (facultatif) | Docker démarré, avec `docker compose`                                                                                                        |
| Premier lancement        | une connexion Internet                                                                                                                           |
| Réseau                  | le port 8001 libre (modifiable avec `PORT_MP`)                                                                                                 |

Vérifier les outils présents :

```bash
git --version && bash --version && curl --version
python3 --version          # absent : voir « Sans Python installé »
docker compose version     # mode Docker seulement
```

**Testé** : macOS 15.5 (Apple Silicon) les 28 et 29/11/2026 ; **GitHub Actions le 11/12/2026 sur Linux, macOS et Windows (Git Bash)**, Python 3.11 et Docker, 8 jobs verts sur le commit `a42f780` ([workflow](.github/workflows/carte-matieres-premieres.yml)) ; clone propre de `main` en mode local le 11/12/2026. 


## Cloner le dépôt

1. Se faire inviter sur le dépôt GitHub (il est privé), puis s'identifier dans le terminal (`gh auth login`). Sans identifiants, le clonage échoue avec `could not read Username for 'https://github.com'`.
2. Cloner et entrer dans le dossier :

```bash
git clone https://github.com/romanecrmld/projet_ingenieurie_code.git
cd projet_ingenieurie_code
```

**Sans git** : sur la page GitHub du dépôt (connecté avec un compte qui y a accès), cliquer sur **Code** puis **Download ZIP**, décompresser l'archive, entrer dans le dossier obtenu, puis lancer `./deploy.sh` (ou `bash deploy.sh` si le droit d'exécution manque).

## Procédure de déploiement

1. Facultatif : `cp .env.example .env && chmod 600 .env`.
2. Déployer : `./deploy.sh` (ou `bash deploy.sh`).
3. Attendre `[deploy] carte démarrée : http://localhost:8001/`, puis ouvrir cette adresse.

Au premier lancement en mode Docker, l'image est construite puis les données sont préparées en arrière-plan : si la page affiche « Données indisponibles », attendre un peu et cliquer sur « Réessayer ».

**Contrôler un déploiement** : `./deploy.sh --smoke` démarre la carte, vérifie 14 réponses HTTP (12 avec `--sans-donnees`), puis **l'arrête**. La dernière ligne attendue est `[deploy] test de déploiement : RÉUSSI`.

**Un seul exemplaire à la fois en mode Docker** : le nom du conteneur et le port 8001 sont fixes. Pour tester une seconde copie, arrêter la première (`./deploy.sh stop`) ou utiliser le mode local sur un autre port (`PORT_MP=8012 ./deploy.sh --local`).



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

| Option                    | Effet                                                                   |
| ------------------------- | ----------------------------------------------------------------------- |
| `--docker`, `--local` | force le mode                                                           |
| `--smoke`               | test de déploiement : démarre, contrôle, arrête                     |
| `--sans-donnees`        | ne télécharge rien                                                    |
| `--installer-python`    | sans Python ni Docker : installe Python portable sans poser la question |
| `--aide`                | affiche l'aide                                                          |

| Code de sortie | Signification                                                                                                                         |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| 0              | succès                                                                                                                               |
| 1              | prérequis manquant (dont Python refusé ou introuvable)                                                                              |
| 2              | mauvaise utilisation (option inconnue, port non numérique)                                                                           |
| 3              | port occupé (mode local)                                                                                                             |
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

Vérifié le 11/12/2026 : installation réelle sur macOS (Apple), dans deux conteneurs Ubuntu sans Python (ARM64 et x86-64) et par la CI GitHub sur Linux, macOS et Windows (exécution 48733217304).


### Deux comportements à connaître

- Après un démarrage avec `--local` sur une machine qui a Docker, `./deploy.sh restart` **repart en mode Docker**. Utiliser `./deploy.sh restart --local`.
- Quand rien ne tourne et que Docker est disponible, `./deploy.sh status` affiche un tableau Docker vide. `./deploy.sh status --local` affiche `[deploy] local : arrêté`.

## Variables d'environnement

À placer dans `.env` (copie de [.env.example](.env.example), ignorée par git) ou devant la commande : `PORT_MP=8011 ./deploy.sh`. Format `NOM=valeur`, sans guillemets et **sans commentaire à la suite**. Aucune clé d'API n'est nécessaire et rien n'est envoyé au navigateur.

| Variable              | Défaut       | Rôle                                                    | Mode     |
| --------------------- | ------------- | -------------------------------------------------------- | -------- |
| `PORT_MP`           | `8001`      | port de la carte sur la machine                          | les deux |
| `HOTE`              | `127.0.0.1` | adresse d'écoute ; `0.0.0.0` ouvre au réseau         | les deux |
| `SANS_DONNEES`      | `0`         | `1` : ne rien télécharger                            | les deux |
| `API_CHANGE`        | `1`         | `0` : pas d'appel à l'API de change, prix en dollars  | les deux |
| `ALERTE_URL`        | vide          | adresse prévenue quand l'API de change tombe ou revient | les deux |
| `ACTUALISER_HEURES` | `24`        | heures entre deux téléchargements (`0` : jamais)     | Docker   |

Autres réglages, détaillés dans `.env.example` : `ADRESSE` (autre nom de `HOTE` en mode local), `CHANGE_DUREE` (3600 s) et `CHANGE_RETARD_ECHEC` (300 s), `CHANGE_API_URL` et `CHANGE_SECOURS_URL` (mode local seulement), `ACTUALISER_SECONDES`. `DEPLOY_RUN`, `DEPLOY_ENV`, `USGS_URL`, `PAYS_URL` et `PAGE_WB_URL` servent aux tests.

## Configuration réseau

**Par défaut, la carte n'est visible que depuis l'ordinateur qui la lance** (`127.0.0.1`).

| Port ou destination                                                                              | Sens            | Usage          |
| ------------------------------------------------------------------------------------------------ | --------------- | -------------- |
| 8001/tcp (`PORT_MP`)                                                                           | entrant         | la carte       |
| `sciencebase.gov`, `worldbank.org`, `thedocs.worldbank.org`, `raw.githubusercontent.com` | sortant (HTTPS) | données       |
| `api.frankfurter.dev`, `data-api.ecb.europa.eu`                                              | sortant (HTTPS) | taux de change |

- **Ouvrir au réseau local** : `HOTE=0.0.0.0 ./deploy.sh restart` (ajouter `--local` si la carte tourne en mode local). Refermer : `./deploy.sh restart` sans `HOTE`.
- **Pare-feu Linux (`ufw`)** : `sudo ./matieres_premieres/pare_feu.sh --reseau 192.168.1.0/24 --appliquer` ouvre la carte à ce seul réseau ; sans `--appliquer`, le script affiche les commandes sans rien changer ; `--retirer` enlève la règle.
- **Limites** : les ports publiés par Docker contournent `ufw` ; en local, le serveur n'a pas de HTTPS (la version en ligne sur Render l'a ; modèle `nginx.conf` fourni, jamais exécuté). Détails : [guide réseau](restitution/5-reseau-permissions/guide-reseau.md).

**Vérifié** : l'adresse réseau ne répond pas par défaut et répond avec `HOTE=0.0.0.0`, en mode local et Docker (macOS les 28 et 29/11/2026, Linux par la CI le 11/12/2026) ; accès depuis un téléphone le 14/11/2026 ([compte rendu](restitution/test_deploiement_autre_ordinateur.md)). 


## Accéder à l'application

| Depuis                                      | Adresse                                                   |
| ------------------------------------------- | --------------------------------------------------------- |
| l'ordinateur qui héberge la carte          | [http://localhost:8001/](http://localhost:8001/)           |
| un autre poste, après ouverture au réseau | `http://<adresse-de-la-machine>:8001/`                  |
| contrôle de santé                         | [http://localhost:8001/sante](http://localhost:8001/sante) |

`/sante` renvoie un JSON : statut, fichiers présents, date du dernier téléchargement de chaque source et état de l'API de change.

**Sur la carte** : choisir une matière (★ : minerai critique), basculer entre production et réserves, cliquer sur un pays. La fiche à gauche affiche la production (ou les réserves) mondiale, le **prix en euros par tonne avec sa courbe** (survol pour une date) et le **classement des 5 premiers pays** avec leur part et la concentration ; un clic sur un pays du classement le met en évidence sur la carte.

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

**Changement prévu chez l'USGS (2027)** : ScienceBase, d'où vient le fichier de production et de réserves, passe en lecture seule en avril 2027 et ferme en juin 2027 ([FAQ de l'USGS](https://www.usgs.gov/sciencebase-instructions-and-documentation/sciencebase-modernization-faqs), consultée le 13/12/2026). L'adresse à la ligne 19 de `matieres_premieres/telecharger.sh` cessera probablement de fonctionner (la FAQ ne le précise pas) : la carte utiliserait alors la copie du dépôt, jusqu'à la mise à jour de l'adresse.

## Résolution des erreurs fréquentes

| Message ou symptôme                                                                                                          | Cause                                                                                   | Solution                                                                                                                 |
| ----------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| `permission denied: ./deploy.sh`                                                                                            | droit d'exécution perdu (zip)                                                          | `bash deploy.sh`, ou `chmod +x deploy.sh`                                                                            |
| `could not read Username for 'https://github.com'`                                                                          | dépôt privé, pas d'identifiants                                                      | obtenir l'accès, puis `gh auth login`                                                                                 |
| `.env est lisible par tous les utilisateurs`                                                                                | droits trop ouverts                                                                     | `chmod 600 .env`                                                                                                       |
| `option inconnue` ou `PORT_MP doit être un nombre` (code 2)                                                              | option mal écrite, commentaire à la suite dans `.env`                               | `./deploy.sh --aide` ; mettre le commentaire sur sa propre ligne                                                       |
| `le port 8001 est déjà utilisé` (code 3), `bind: address already in use` ou `container name already in use` (Docker) | un autre programme ou une autre copie occupe le port ou le nom                          | `lsof -nP -iTCP:8001 -sTCP:LISTEN` ; `./deploy.sh stop` dans l'autre copie ; ou `PORT_MP=8011 ./deploy.sh --local` |
| `Docker n'est pas disponible` (code 1)                                                                                      | `--docker` demandé, Docker absent ou arrêté                                        | démarrer Docker, ou `--local` ; sans option, la carte démarre en local                                               |
| `Python 3.8 ou plus récent est introuvable` (code 1) ; `empreinte SHA-256 différente` (code 4)                          | ni Python ni Docker, question refusée ; archive abîmée                               | répondre `oui` ou `--installer-python` ; sinon installer Python ; relancer                                          |
| `ÉCHEC : usgs_mcs2026.csv` puis `copie de secours du dépôt utilisée` ; `données de base absentes` (code 4)         | le site USGS refuse parfois (403 le 28/11/2026) ; pas de connexion au premier lancement | rien pour l'USGS (copie du 18/11/2026) ; sinon rétablir la connexion et relancer                                        |
| `API de change indisponible` ; « Données indisponibles » ; autre échec (code 4)                                         | API injoignable ; préparation pas terminée ou en échec                               | prix en dollars seulement, nouvel essai plus tard ; « Réessayer » ; sinon `./deploy.sh logs`                        |

## Lancer les tests

```bash
cd matieres_premieres
python3 -m unittest discover -s tests
```

286 tests au 13/12/2026 (dont 1 ignoré sur une machine qui a Docker) ; la CI GitHub les rejoue sur Linux, macOS et Windows.

## Pour aller plus loin

- Version publiée sur Render : [publication](docs/maintenance/DEPLOYMENT.md) et [retour arrière](docs/maintenance/ROLLBACK.md).
- [Référencement, partage et comptage des pages](docs/maintenance/SEO.md) ; [accessibilité et réseaux lents](docs/maintenance/ACCESSIBILITY.md).

- [matieres_premieres/README.md](matieres_premieres/README.md) : données, serveur, sécurité, limites ;
- [guide réseau](restitution/5-reseau-permissions/guide-reseau.md) : ports, pare-feu, permissions ;
- [restitution](restitution/README.md) : démarche et vérifications.
