# Carte des matières premières (version v0)

Mini-projet : une carte du monde qui montre, pour chaque matière première, **la production et les réserves de chaque pays**, avec **son prix** et l'évolution de ce prix. Il reprend la méthode de la carte des conflits : un script bash télécharge, un script Python prépare, une page Leaflet affiche, le tout servi en local.

## Lancer

```bash
cd matieres_premieres
bash lancer_mp.sh
```

La carte s'ouvre sur <http://localhost:8001/carte_mp.html>. `Ctrl+C` l'arrête.

## Ce que montre la carte

- **Choix de la matière** : 75 minerais et métaux (cuivre, cobalt, lithium, terres rares, or, minerai de fer…). ★ = minerai critique selon l'USGS.
- **Choix de la mesure** : production 2025 ou réserves.
- **Couleur des pays** selon le volume, en échelle logarithmique, pour que les petits producteurs restent visibles à côté des géants. En gris : pas de donnée.
- **Clic sur un pays** : production, unité, part mondiale, rang, réserves.
- **Fiche de la matière** : total mondial, premiers producteurs, prix actuel, variation sur un an et courbe du prix.

## Données

| Donnée | Source | Licence | Couverture |
|---|---|---|---|
| Production et réserves par pays | [USGS Mineral Commodity Summaries 2026](https://www.usgs.gov/data/mineral-commodity-summaries-2026-data-release) | Domaine public (CC0) | 85 matières minérales, estimations 2025 |
| Prix mensuels mondiaux | [Banque mondiale, Pink Sheet](https://www.worldbank.org/en/research/commodity-markets) | CC BY 4.0 | 12 matières de la carte : aluminium, minerai de fer, cuivre, plomb, étain, nickel, zinc, or, platine, argent, phosphate, potasse. Jusqu'en octobre 2026 |
| Prix annuels | USGS (même fichier) | Domaine public | Les 54 autres matières : prix américain, 2021-2025 |
| Frontières | [Natural Earth](https://www.naturalearthdata.com/) 1:110m | Domaine public | 177 pays |

**Source proposée au départ** : [CommoPrices](https://www.data.gouv.fr/reuses/commoprices-le-portail-des-cours-de-matieres-premieres) est un portail commercial. Sa seule source publique déclarée est le jeu de données « Statistiques nationales du commerce extérieur » des douanes françaises, qui ne couvre que les échanges de la France. Pour une carte mondiale, on lui a préféré l'USGS et la Banque mondiale.

## Fichiers

| Fichier | Rôle |
|---|---|
| `lancer_mp.sh` | Point d'entrée : téléchargement, préparation, serveur local, ouverture de la carte |
| `telecharger.sh` | Télécharge les trois sources dans `data/brut/` (`--force` pour tout retélécharger) |
| `python/preparer.py` | Lit l'USGS et la Banque mondiale, choisit la bonne ligne de production, relie les noms de pays, calcule parts et rangs, puis écrit `data/mp.json` |
| `python/lire_xlsx.py` | Lit un fichier Excel sans dépendance (bibliothèque standard) |
| `python/api_change.py` | Appelle l'API REST Frankfurter (taux de change BCE) et écrit `data/change.json` ; échec sans gravité |
| `python/serveur.py` | Serveur HTTP restreint (liste fermée de chemins, en-têtes de sécurité, `/sante`), remplace `http.server` |
| `pare_feu.sh` | Règles `ufw` pour n'ouvrir la carte qu'à un réseau précis (simulation par défaut) |
| `nginx.conf` | Configuration nginx équivalente pour un serveur public (non testée) |
| `carte_mp.html`, `carte_mp.css`, `carte_mp.js` | La page Leaflet, son style et son script (aucun script en ligne) |
| `tests/` | 55 tests sans réseau : client d'API, serveur, sécurité de la page, fichiers Docker (`python3 -m unittest discover -s tests`) |
| `../Dockerfile`, `../compose.yaml`, `../.dockerignore`, `../docker/entrypoint.sh` | Mise en conteneur (voir « Docker » ci-dessous) |
| `../outils.sh` | Fonctions communes : lecture de `.env`, prérequis, port libre, recherche de Python |
| `data/` | Données téléchargées et préparées (ignorées par git) |

## Serveur web et sécurité

`lancer_mp.sh` démarre `python/serveur.py` au lieu de `python3 -m http.server`, qui exposait tout le dossier. Le nouveau serveur ne sert qu'une liste fermée de chemins (la page, son CSS et son JS, `data/mp.json`, `data/brut/pays.geojson`) et la route `/api/change` ; `.env`, `python/`, les fichiers bruts et temporaires répondent 404. Il n'accepte que GET et HEAD, envoie les en-têtes de sécurité (politique de contenu, `nosniff`, pas de référent, pas d'encadrement), ne met pas les données en cache, et écoute sur `127.0.0.1` seulement : pour ouvrir la carte au réseau, `ADRESSE=0.0.0.0 bash lancer_mp.sh`. `GET /sante` répond 200 tant qu'il tourne. La page n'a plus de script en ligne, et Leaflet (chargé depuis unpkg) est vérifié par une empreinte d'intégrité : un fichier modifié est refusé par le navigateur. Pour un serveur public, `nginx.conf` applique les mêmes règles.

## Déploiement en une commande

```bash
git clone <url-du-depot>
cd <nom-du-depot>
./deploy.sh                 # ou : bash deploy.sh
```

Le script vérifie les prérequis, utilise **Docker s'il est installé et démarré, sinon le mode local** (téléchargement des données, préparation, serveur en arrière-plan), attend que la carte réponde et affiche l'adresse : http://localhost:8001. Aucune étape manuelle.

| Commande | Effet |
|---|---|
| `./deploy.sh stop` | arrête la carte |
| `./deploy.sh restart` | arrête puis redémarre |
| `./deploy.sh status` | dit si elle tourne et si elle répond |
| `./deploy.sh logs` | suit le journal |
| `./deploy.sh --smoke` | test de déploiement : démarre, fait 10 contrôles, arrête ; code de sortie 0 si tout va bien |
| `--docker`, `--local` | force le mode ; `--sans-donnees` : aucun téléchargement ; `--aide` : l'aide |

Réglages : fichier `.env` (copier `.env.example`) ou variables, par exemple `PORT_MP=8011 ./deploy.sh`. Codes de sortie : 0 succès, 1 prérequis manquant, 2 mauvaise utilisation, 3 port occupé, 4 échec du démarrage ou d'un contrôle. Le mode local écrit son processus et son journal dans `.run/` (ignoré par Git).

## Réseau et permissions

Par défaut la carte n'est visible que depuis l'ordinateur qui la lance (`127.0.0.1`). Pour l'ouvrir à un réseau précis, `HOTE=0.0.0.0 ./deploy.sh restart` puis `pare_feu.sh --reseau <réseau>` ; `deploy.sh` affiche l'adresse à utiliser depuis un autre poste. Ports, pare-feu, droits des fichiers, procédure de vérification : [guide réseau](../restitution/5-reseau-permissions/guide-reseau.md).

## Docker

```bash
docker compose up --build -d        # construit l'image et démarre la carte
# ouvrir http://localhost:8001
docker compose logs -f              # suivre le téléchargement et la préparation des données
docker compose down                 # arrêter (les données restent dans le volume « donnees »)
```

- **Image** : `python:3.11-slim` plus `curl`, utilisateur sans privilèges (`uid 10001`), serveur `python/serveur.py`, contrôle de santé sur `/sante`.
- **Démarrage** : le serveur démarre tout de suite ; les données sont téléchargées et préparées en arrière-plan (la page affiche « Données absentes » en attendant), puis actualisées toutes les 24 h (`ACTUALISER_HEURES`).
- **Données** : dans le volume Docker `donnees` (`/app/matieres_premieres/data`), donc conservées entre deux démarrages. L'image ne contient ni données, ni `.env`, ni l'autre projet.
- **Durcissement** : système de fichiers en lecture seule (sauf `/tmp` et le volume), aucune capacité Linux (`cap_drop: ALL`), `no-new-privileges`, redémarrage automatique (`unless-stopped`).
- **Réseau** : la carte n'est publiée que sur `127.0.0.1`. Pour l'ouvrir au réseau : `HOTE=0.0.0.0 docker compose up -d`. Autre port : `PORT_MP=8011 docker compose up -d`.
- **Sans compose** : `docker build -t carte-matieres-premieres .` puis `docker run --init -p 127.0.0.1:8001:8001 -v donnees:/app/matieres_premieres/data carte-matieres-premieres`.
- **État** : ces fichiers ont été contrôlés par des tests de lecture et par une exécution locale du script d'entrée, mais **l'image n'a pas été construite sur la machine de développement** (Docker n'y est pas installé). Le workflow `.github/workflows/carte-matieres-premieres.yml` la construit et la teste sur GitHub (santé, utilisateur non root, lecture seule, volume, redémarrage, arrêt, téléchargement réel, actualisation) : son résultat, visible dans l'onglet « Actions », est la vérification.

## Prix en euros : le navigateur, le serveur et l'API

Les prix sont en dollars. La page appelle `GET /api/change` sur le serveur de la carte, et **c'est le serveur qui appelle l'API** [Frankfurter](https://frankfurter.dev) (taux de la Banque centrale européenne, sans clé). Le navigateur ne contacte jamais l'API externe : la politique de contenu ne l'autoriserait pas, aucune clé ne passerait par lui si l'API en demandait une, et le serveur limite les appels. La carte affiche en plus le prix en euros et sa variation sur un an en euros, calculée avec le taux moyen de chaque mois. Les deux variations peuvent différer nettement : si le dollar monte, une hausse en dollars est plus forte en euros. Le serveur interroge l'API au plus **une fois par heure** quel que soit le nombre de visiteurs, attend 5 minutes après un échec avant de réessayer, et renvoie alors la dernière réponse réussie (avec la mention « dernière réponse conservée »). Sans aucune réponse, la carte garde les prix en dollars et l'indique. `lancer_mp.sh` préchauffe ce cache au démarrage.

Réglages dans un fichier `.env` à la racine (copier `.env.example`, ignoré par git) ou dans le terminal : `PORT_MP` (défaut 8001), `ADRESSE` (défaut 127.0.0.1), `CHANGE_DUREE` (secondes entre deux appels, défaut 3600), `CHANGE_RETARD_ECHEC` (défaut 300), `API_CHANGE=0` (pas d'appel d'API), `CHANGE_API_URL`. Aucune clé n'est nécessaire ; rien de ce fichier n'est envoyé au navigateur.

## Limites de la v0

- **Pas de produits agricoles ni d'énergie par pays** : l'USGS ne couvre que les minerais. Les prix du pétrole, du gaz, du blé ou du café existent dans la Pink Sheet, mais il faudrait ajouter la FAO (agriculture) et l'Energy Institute (énergie) pour les volumes par pays.
- **Le prix est mondial, pas par pays.** Un prix par pays d'origine se calculerait à partir des statistiques du commerce extérieur (valeur ÷ quantité), comme le fait CommoPrices avec les douanes françaises, ou avec UN Comtrade.
- **Les prix annuels USGS** sont des prix du marché américain et leurs unités varient (dollars par tonne, par kilogramme, par livre…).
- **Données confidentielles** : l'USGS masque certains pays (« W ») ; ils apparaissent en gris.
- **Bahreïn** est trop petit pour figurer sur un fond de carte à cette échelle.
