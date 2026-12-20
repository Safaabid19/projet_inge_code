# Carte des matières premières

**Projet d'ingénierie du code, DevOps** : application web de visualisation de la répartition des matières premières stratégiques dans le monde.

**Version en ligne** : [https://carte-matieres-premieres.onrender.com](https://carte-matieres-premieres.onrender.com)


## Sommaire

1. [Objectif](#objectif)
2. [Architecture applicative](#architecture-applicative)
3. [Technologies](#technologies)
4. [Déploiement de l'application](#déploiement-de-lapplication)
5. [Commandes utiles](#commandes-utiles)
6. [Configuration réseau](#configuration-réseau)
7. [Variables d'environnement](#variables-denvironnement)
8. [Mise à jour et redémarrage de l'application](#mise-à-jour-et-redémarrage-de-lapplication)
9. [Résolution des erreurs fréquentes](#résolution-des-erreurs-fréquentes)
10. [Lancement des tests](#lancement-des-tests)
11. [Pour aller plus loin](#pour-aller-plus-loin)

## Objectif

Pouvoir visualiser, pour chaque matière première stratégique, sa production, ses **réserves** ainsi que la répartition de cette matière dans le monde. L'évolution de son prix est également affichée, en dollars et en euros.


## Architecture applicative

### Pipeline de données

![Architecture applicative : pipeline de données, des sources à la carte](docs/schema-architecture.svg)

Flowchart de l'application :

```mermaid
flowchart LR
    subgraph SRC["1. Sources"]
        U["USGS MCS 2026<br/>production, réserves, prix annuels (CSV)"]
        W["Banque mondiale, Pink Sheet<br/>prix mensuels (XLSX)"]
        N["Natural Earth 1:110m<br/>frontières (GeoJSON)"]
        F["API Frankfurter<br/>taux EUR/USD (BCE)"]
        B["API officielle BCE<br/>secours de Frankfurter"]
    end

    subgraph EXT["2. Extraction (Bash + curl)"]
        T["telecharger.sh<br/>3 sources, 3 versions gardées par fichier"]
        S[("secours/<br/>copies versionnées")]
    end

    BR[("3. data/brut/<br/>csv · xlsx · geojson")]

    subgraph TRA["4. Transformation (Python)"]
        X["lire_xlsx.py<br/>lecture Excel"]
        P["preparer.py<br/>pays, unités en $/t, parts, rangs, lexique FR"]
        C["api_change.py<br/>moyennes EUR/USD par mois et par année"]
    end

    MP[("data/mp.json")]
    CH[("data/change.json")]

    subgraph SRV["5. Serveur (serveur.py, 127.0.0.1:8001)"]
        L["Liste fermée de chemins<br/>en-têtes de sécurité, GET/HEAD"]
        A["/api/change<br/>au plus 1 appel par heure"]
    end

    subgraph FRO["6. Navigateur (Leaflet, JavaScript)"]
        K["Carte des pays"]
        D["Tableau de bord"]
    end

    U --> T
    W --> T
    N --> T
    S -.->|"si échec et aucun fichier"| T
    T --> BR
    BR --> P
    X --> P
    P --> MP
    F --> C
    B -.->|"si Frankfurter échoue"| C
    C --> CH
    MP --> L
    BR -->|"pays.geojson"| L
    CH --> A
    F -.->|"appel serveur, jamais le navigateur"| A
    L --> K
    L --> D
    A --> K
    A --> D

    classDef src fill:#dbe8fb,stroke:#8fa9d6,color:#243b6b
    classDef ext fill:#d9ecf6,stroke:#8fbad0,color:#1d4a63
    classDef tra fill:#d8f0ea,stroke:#8cc7b9,color:#1a5a4c
    classDef srv fill:#d9f0df,stroke:#8cc79d,color:#1b5a34
    classDef fro fill:#e3f2d6,stroke:#aacd88,color:#3c5a1b
    class U,W,N,F,B src
    class T,S,BR ext
    class X,P,C,MP,CH tra
    class L,A srv
    class K,D fro
    style SRC fill:none,stroke:none,color:#243b6b
    style EXT fill:none,stroke:none,color:#1d4a63
    style TRA fill:none,stroke:none,color:#1a5a4c
    style SRV fill:none,stroke:none,color:#1b5a34
    style FRO fill:none,stroke:none,color:#3c5a1b
```

### Données utilisées

| Donnée                             | Source                                                                                                           |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Production, réserves, prix annuels | [USGS, Mineral Commodity Summaries 2026](https://www.usgs.gov/data/mineral-commodity-summaries-2026-data-release) |
| Prix mensuels                       | [Banque mondiale, Pink Sheet](https://www.worldbank.org/en/research/commodity-markets)                            |
| Frontières des pays                | [Natural Earth](https://www.naturalearthdata.com/)                                                                |
| Taux EUR/USD                        | [Frankfurter](https://frankfurter.dev) (API de backup)                                                           |

### Précisions sur les éléments de l'application

|               | Mode Docker                                     | Mode local                        |
| ------------- | ----------------------------------------------- | --------------------------------- |
| Serveur       | conteneur (non root, système en lecture seule) | processus Python en arrière-plan |
| Données      | volume Docker `donnees`                       | `matieres_premieres/data/`      |
| Actualisation | toutes les 24 h (`ACTUALISER_HEURES`)         | aucune                            |
| Journal       | `docker compose logs`                         | `.run/serveur.log`              |


## Technologies

| Technologie                            | Utilisation                                   |
| -------------------------------------- | --------------------------------------------- |
| Python 3.8+ (bibliothèque standard)   | Serveur web et préparation des données      |
| HTML, CSS, JavaScript                  | Interface et visualisation de la carte        |
| Leaflet 1.9.4                          | Affichage cartographique                      |
| Bash et curl                           | Déploiement et téléchargement des données |
| Docker et Docker Compose (facultatifs) | Déploiement en conteneur                     |
| Render                                 | Hébergement public en HTTPS                  |
| GitHub Actions                         | Exécution des tests automatisés             |

Les fichiers principaux se trouvent dans `matieres_premieres/`. Les fichiers de tests sont contenus dans `matieres_premieres/tests/`.


## Déploiement de l'application

### 1. Récupérer le projet

```bash
git clone https://github.com/romanecrmld/projet_ingenieurie_code.git
cd projet_ingenieurie_code
```

### 2. Lancer l'application

```bash
./deploy.sh
```

Le script choisit automatiquement le mode de déploiement. Pour imposer un mode :

- `./deploy.sh --local` : lancement avec Python, sans Docker.
- `./deploy.sh --docker` : lancement avec Docker.

Si ni Python 3.8+ ni Docker ne sont disponibles, le script propose de télécharger Python 3.11 portable dans `.python/`, sans installation sur le système. Pour lancer directement ce téléchargement sans confirmation : `./deploy.sh --installer-python`.

**Arbre de décision selon le mode de déploiement choisi**

```
              Application « carte des matières premières »
                                    │
         ┌──────────────────────────┼──────────────────────────┐
         │                          │                          │
 1. EN LIGNE                2. EN LOCAL, sans Docker   3. EN LOCAL, avec Docker
 (rien à installer)
                            ./deploy.sh --local        ./deploy.sh --docker
 carte-matieres-premieres
   .onrender.com            Python 3.8+ présent :      Docker + Compose
                              utilisé tel quel         démarrés requis
 Render construit le        sinon Python portable
 Dockerfile (HTTPS)           dans .python/            conteneur
                              (oui/non ou
                              --installer-python)
                                    │                          │
                                    └────────────┬─────────────┘
                                          serveur Python
                                        (HTTP, sans HTTPS)

Choix automatique de ./deploy.sh sans option :
  1. l'application tourne déjà : il garde ce mode (Docker ou local) ;
  2. sinon, Docker installé ET démarré : mode Docker ;
  3. sinon : mode local.
```

Attendre le message : `[deploy] carte démarrée : http://localhost:8001/`, puis ouvrir `http://localhost:8001/`.

Au premier lancement en mode Docker, l'image est construite puis les données sont préparées en arrière-plan : si la page affiche « Données indisponibles », attendre un peu moins d'une minute avant de cliquer sur « Réessayer ».

Par défaut, la carte n'est accessible que depuis l'ordinateur qui l'héberge (`127.0.0.1`). Pour l'ouvrir au réseau local, voir [Configuration réseau](#configuration-réseau).

### 3. Arrêter l'application

`./deploy.sh stop`

### 4. Vérifier le déploiement de l'application

`./deploy.sh --smoke` démarre l'application, vérifie ses réponses HTTP puis l'arrête.

La dernière ligne attendue est : `[deploy] test de déploiement : RÉUSSI`.


## Commandes utiles

| Commande                        | Fonction                                                                                          |
| ------------------------------- | ------------------------------------------------------------------------------------------------- |
| `./deploy.sh`                   | Démarrer l'application                                                                            |
| `./deploy.sh stop`              | Arrêter l'application                                                                             |
| `./deploy.sh restart`           | Redémarrer l'application                                                                          |
| `./deploy.sh status`            | Vérifier si l'application fonctionne                                                              |
| `./deploy.sh logs`              | Consulter les journaux (`Ctrl+C` pour quitter)                                                    |
| `./deploy.sh --smoke`           | Tester le déploiement puis arrêter l'application                                                  |
| `./deploy.sh --smoke --url URL` | Contrôler une carte déjà hébergée, sans rien démarrer ni arrêter                                  |
| `./deploy.sh --preprod`         | Tester en local l'image Docker lancée comme sur Render (Docker requis)                            |
| `./deploy.sh --publier`         | Publier sur Render après les tests et la préproduction (demande `RENDER_DEPLOY_HOOK` dans `.env`) |
| `./deploy.sh --aide`            | Afficher les options disponibles                                                                  |

**Options de lancement :**

- `--local` : forcer le mode local.
- `--docker` : forcer le mode Docker.
- `--sans-donnees` : désactiver le téléchargement des données.
- `--installer-python` : installer Python portable sans demander de confirmation.

**Attention :** en mode Docker, une seule instance peut fonctionner à la fois (nom du conteneur et port 8001 fixes). Pour tester une seconde copie, arrêter la première ou utiliser le mode local sur un autre port :

```bash
PORT_MP=8012 ./deploy.sh --local
```


## Configuration réseau

Par défaut, la carte est accessible uniquement depuis l'ordinateur qui l'héberge (`127.0.0.1`).

**Accéder à la carte depuis d'autres appareils**

Il est possible de consulter la carte depuis d'autres ordinateurs, téléphones ou tablettes connectés au même réseau local.

Pour autoriser ces connexions, lancer :

```bash
HOTE=0.0.0.0 ./deploy.sh restart
```

Ajouter `--local` si l'application fonctionne en mode local :

```bash
HOTE=0.0.0.0 ./deploy.sh restart --local
```

Depuis un autre appareil connecté au même réseau, ouvrir :

```
http://adresse-ip-de-la-machine:8001/
```

Remplacer `adresse-ip-de-la-machine` par l'adresse IP locale de l'ordinateur qui héberge l'application.

Le pare-feu doit autoriser les connexions entrantes sur le port TCP 8001.

Pour revenir à un accès limité à l'ordinateur hôte, redémarrer sans définir `HOTE=0.0.0.0` :

```bash
./deploy.sh restart
```

**Configuration du pare-feu Linux**

Le script `matieres_premieres/pare_feu.sh` permet d'autoriser uniquement un réseau local donné avec `ufw` :

```bash
sudo ./matieres_premieres/pare_feu.sh --reseau 192.168.1.0/24 --appliquer
```

Sans `--appliquer`, le script affiche les commandes sans modifier le pare-feu. L'option `--retirer` permet de supprimer la règle.

**Connexions sortantes**

Une connexion Internet est nécessaire pour télécharger les données et récupérer les taux de change.


## Variables d'environnement

Les paramètres peuvent être définis dans un fichier `.env` (copie de [.env.example](.env.example), ignorée par Git) ou directement devant une commande.

Exemple :

```bash
PORT_MP=8011 ./deploy.sh
```

| Variable              | Défaut       | Fonction                                                                                     |
| --------------------- | ------------- | -------------------------------------------------------------------------------------------- |
| `PORT_MP`           | `8001`      | Port utilisé par l'application                                                              |
| `HOTE`              | `127.0.0.1` | Adresse d'écoute ; `0.0.0.0` autorise les connexions réseau                             |
| `SANS_DONNEES`      | `0`         | `1` désactive le téléchargement des données                                            |
| `API_CHANGE`        | `1`         | `0` désactive la récupération des taux de change                                       |
| `ACTUALISER_HEURES` | `24`        | Délai entre deux téléchargements en Docker ; `0` désactive l'actualisation automatique |

D'autres paramètres sont disponibles dans `.env.example`.


## Mise à jour et redémarrage de l'application

### Redémarrage automatique

En mode Docker, le paramètre `restart: unless-stopped` demande à Docker de relancer le conteneur après une panne ou son propre redémarrage.

En mode local, l'application doit être relancée manuellement après un redémarrage de la machine.

### Actualisation des données

En mode local, pour télécharger les dernières données :

```bash
bash matieres_premieres/telecharger.sh --force
./deploy.sh restart --local
```

En mode Docker, les données sont actualisées automatiquement toutes les 24 heures par défaut. Le délai peut être modifié avec `ACTUALISER_HEURES`. La valeur `0` désactive cette actualisation automatique.


## Résolution des erreurs fréquentes

| Problème                                      | Solution                                                                                                      |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| `permission denied: ./deploy.sh`             | Utiliser `bash deploy.sh` ou `chmod +x deploy.sh`.                                                        |
| `Docker n'est pas disponible`                | Démarrer Docker ou utiliser `./deploy.sh --local`.                                                         |
| `Python 3.8 ou plus récent est introuvable` | Accepter le téléchargement de Python portable proposé par le script.                                       |
| `le port 8001 est déjà utilisé`           | Arrêter l'autre application ou choisir un autre port avec `PORT_MP=8011 ./deploy.sh --local`.              |
| `Données indisponibles`                     | Attendre la préparation des données puis cliquer sur « Réessayer ».                                      |
| `API de change indisponible`                 | Les prix restent disponibles en dollars. La récupération des taux de change sera retentée ultérieurement. |
| `ÉCHEC : usgs_mcs2026.csv`                  | Une copie de secours du dépôt peut être utilisée automatiquement.                                         |

Pour consulter les journaux en cas de problème :

```bash
./deploy.sh logs
```


## Lancement des tests

```bash
cd matieres_premieres
python3 -m unittest discover -s tests
```

La CI GitHub rejoue les tests sur Linux, macOS et Windows.


## Pour aller plus loin

- **Fonctionnement de l'application :** [matieres_premieres/README.md](matieres_premieres/README.md).
