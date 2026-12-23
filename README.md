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
---
config:
  layout: elk
---
flowchart LR
    subgraph BACK["BACK-END : collecte et préparation des données (Bash, Python)"]
        direction TB
        subgraph FOND["Frontières : dessiner la carte"]
            direction LR
            D1["Natural Earth 1:110m<br/>frontières des pays (GeoJSON)"]
            D2["telecharger.sh<br/>téléchargement (curl)<br/>copie de secours si échec"]
            D3[("data/brut/pays.geojson")]
            D1 --> D2 --> D3
        end
        subgraph PROD["Production et réserves : qui produit, qui détient ?"]
            direction LR
            A1["USGS, Mineral Commodity Summaries 2026<br/>fichier CSV (portail ScienceBase)"]
            A2["telecharger.sh<br/>téléchargement (curl)<br/>copie de secours si échec"]
            A3["preparer.py<br/>production 2024 et 2025, parts mondiales,<br/>rangs, réserves, traduction en français"]
            A4[("data/mp.json<br/>production et réserves")]
            A1 --> A2 --> A3 --> A4
        end
        subgraph PRIX["Prix : combien coûte la matière ?"]
            direction LR
            B1["Banque mondiale, Pink Sheet<br/>prix mensuels (fichier Excel)"]
            B2["USGS, prix annuels<br/>dans le même fichier CSV,<br/>déjà téléchargé"]
            B3["telecharger.sh<br/>lien Excel trouvé sur la page<br/>de la Banque mondiale<br/>copie de secours si échec"]
            B4["preparer.py<br/>prix mensuel s'il existe, sinon annuel ;<br/>unités ramenées à la tonne"]
            B5[("data/mp.json<br/>prix en dollars")]
            B1 --> B3 --> B4
            B2 --> B4
            B4 --> B5
        end
        subgraph CHANGE["Taux de change : convertir les prix en euros"]
            direction LR
            C1["API Frankfurter<br/>taux EUR/USD de la BCE"]
            C2["API officielle de la BCE<br/>secours"]
            C3["api_change.py<br/>moyennes par mois et par année"]
            C4[("data/change.json<br/>dernière bonne réponse")]
            C1 --> C3
            C2 -.->|"si Frankfurter échoue"| C3
            C3 --> C4
        end
    end

    subgraph LIEN["LIEN : serveur.py (HTTP, liste fermée de chemins, tout le reste en 404)"]
        direction TB
        L0["GET pages et fichiers statiques<br/>carte_mp.html, dashboard_mp.html,<br/>CSS, JavaScript, Leaflet"]
        L1["GET /data/mp.json<br/>production, réserves, prix"]
        L2["GET /data/brut/pays.geojson<br/>frontières"]
        L3["GET /api/change<br/>taux EUR/USD ; appel à l'API<br/>au plus 1 fois par heure"]
    end

    subgraph FRONT["FRONT-END : navigateur (HTML, CSS, JavaScript, Leaflet)"]
        direction TB
        F1["carte_mp.js<br/>dessine la carte, convertit<br/>prix × unité × taux en euros"]
        F2["dashboard_mp.js<br/>calcule les chiffres clés, convertit<br/>prix × unité × taux en euros"]
        E1["Carte<br/>pays colorés, onglets Production / Réserves"]
        E2["Encart pays et panneau<br/>production, part, rang, réserves, prix"]
        E3["Tableau de bord<br/>courbe des prix, dix premiers producteurs"]
        F1 --> E1
        F1 --> E2
        F2 --> E3
    end

    D3 --> L2
    A4 --> L1
    B5 --> L1
    C4 --> L3
    C3 -.->|"appelé par le serveur"| L3
    L0 --> F1
    L0 --> F2
    L1 --> F1
    L1 --> F2
    L2 --> F1
    L3 --> F1
    L3 --> F2

    classDef prod fill:#dbe8fb,stroke:#7f9fd3,color:#1f3766
    classDef prix fill:#fde7d6,stroke:#e3a06e,color:#6b3410
    classDef change fill:#d8f0ea,stroke:#7fbfae,color:#1a5a4c
    classDef fond fill:#ece6f7,stroke:#a896d1,color:#3d2c6b
    classDef lien fill:#fff4c2,stroke:#d4a72c,color:#5c4500
    classDef front fill:#f2f2f2,stroke:#9a9a9a,color:#222222
    class A1,A2,A3,A4 prod
    class B1,B2,B3,B4,B5 prix
    class C1,C2,C3,C4 change
    class D1,D2,D3 fond
    class L0,L1,L2,L3 lien
    class F1,F2,E1,E2,E3 front
    style BACK fill:#ffffff,stroke:#333333,stroke-width:2px,color:#111111
    style LIEN fill:#fffbea,stroke:#d4a72c,stroke-width:2px,color:#5c4500
    style FRONT fill:#fafafa,stroke:#333333,stroke-width:2px,color:#111111
    style PROD fill:#f4f8fe,stroke:#7f9fd3,color:#1f3766
    style PRIX fill:#fff7f1,stroke:#e3a06e,color:#6b3410
    style CHANGE fill:#f2faf7,stroke:#7fbfae,color:#1a5a4c
    style FOND fill:#f8f5fd,stroke:#a896d1,color:#3d2c6b
```

### Données utilisées

| Donnée                             | Source                                                                                                           |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Production, réserves, prix annuels | [USGS, Mineral Commodity Summaries 2026](https://www.usgs.gov/data/mineral-commodity-summaries-2026-data-release) |
| Prix mensuels                       | [Banque mondiale, Pink Sheet](https://www.worldbank.org/en/research/commodity-markets)                            |
| Frontières des pays                | [Natural Earth](https://www.naturalearthdata.com/)                                                                |
| Taux EUR/USD                        | [Frankfurter](https://frankfurter.dev), avec l'API officielle de la BCE en secours                                |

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

Sous Windows : lancer les commandes de ce README dans **Git Bash** (installé avec Git ; clic droit dans le dossier du projet → *Open Git Bash here*), pas dans PowerShell ni dans l'invite de commandes, où `bash` désigne WSL, inutilisable sans distribution Linux installée.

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

Au premier lancement en mode Docker, l'image est construite puis les données sont préparées en arrière-plan : si la page affiche « Données en préparation », patienter : elle réessaie d'elle-même (ou cliquer sur « Réessayer »).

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

**Attention :** en mode Docker, une seule instance peut fonctionner à la fois (le nom du conteneur est fixe, même si `PORT_MP` change le port). Pour tester une seconde copie, arrêter la première ou utiliser le mode local sur un autre port :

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
| `ACTUALISER_HEURES` | `24`        | Délai entre deux téléchargements en Docker (heures entières) ; `0` désactive l'actualisation automatique |
| `ACTUALISER_MINUTES` | (vide)     | Même délai en minutes entières, pour moins d'une heure ; prioritaire sur `ACTUALISER_HEURES` |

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

En mode Docker, les données sont actualisées automatiquement toutes les 24 heures par défaut. Le délai peut être modifié avec `ACTUALISER_HEURES`, ou `ACTUALISER_MINUTES` pour moins d'une heure (par exemple `30`). La valeur `0` désactive cette actualisation automatique.


## Résolution des erreurs fréquentes

| Problème                                      | Solution                                                                                                      |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| `permission denied: ./deploy.sh`             | Utiliser `bash deploy.sh` ou `chmod +x deploy.sh`.                                                        |
| Windows : `Sous-système Windows pour Linux n'a aucune distribution installée` | La commande a été lancée dans PowerShell ou l'invite de commandes : ouvrir **Git Bash** dans le dossier du projet et la relancer. |
| `Docker n'est pas disponible`                | Démarrer Docker ou utiliser `./deploy.sh --local`.                                                         |
| `Python 3.8 ou plus récent est introuvable` | Accepter le téléchargement de Python portable proposé par le script.                                       |
| `le port 8001 est déjà utilisé`           | Arrêter l'autre application ou choisir un autre port avec `PORT_MP=8011 ./deploy.sh --local`.              |
| `Données en préparation` | Patienter : la page réessaie d'elle-même (ou cliquer sur « Réessayer »). |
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

La CI GitHub rejoue les tests sous Windows (à chaque envoi et lorsqu'elle est lancée à la main) ; Linux est couvert par les jobs Docker. macOS n'en fait pas partie (les machines Mac de GitHub sont lentes) : sur un Mac, lancer les tests en local avec la commande ci-dessus.


## Pour aller plus loin

- **Fonctionnement de l'application :** [matieres_premieres/README.md](matieres_premieres/README.md).
- **Rapport du projet :** [rapport_ingenierie_code.pdf](matieres_premieres/docu/rapport_ingenierie_code.pdf).
- **Vidéo de démonstration :** [demo.mp4](demo-video/output/demo.mp4).
