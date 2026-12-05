# Carte des conflits

> Ce dossier est l'un des deux projets du dépôt. L'autre, [matieres_premieres](../matieres_premieres/), cartographie la production et le prix des matières premières.

Projet data du cours d'ingénierie DevOps (rendu avant mi-décembre 2026). Il s'agit d'une chaîne automatisée qui **récupère** des données de conflits, les **prépare**, **contrôle leur qualité** et les **affiche** sur une carte. L'idée est de se rapprocher le plus possible du concept du site "https://guerillamap.com" dans le cadre du projet.

**Ambition** : croiser les conflits armés, les ressources stratégiques (cobalt, uranium, terres rares…) et les dépendances économiques des pays, pour répondre à trois questions :
- Où se produisent les conflits violents ?
- Quelles ressources sont présentes dans ces territoires ?
- Existe-t-il un lien géographique ou statistique entre ressources et intensité des conflits ?

Une corrélation ne prouve pas une causalité : la présence de cobalt dans une zone en conflit ne signifie pas que le cobalt est à l'origine du conflit.

**Étape en cours : couche 1 (conflits seuls).** L'application affiche des événements de conflit **vérifiés**, toujours actifs et sans faits divers. Ils apparaissent en icônes colorées selon leur code CAMEO, avec des filtres temporels et un lien vers l'article source.

> **État actuel : prototype.** La version décrite ci-dessous (`lancer.sh`, `maj.sh`, `carte.html`) fonctionne déjà. Elle affiche les conflits des dernières 24 h à partir de [GDELT](https://www.gdeltproject.org/), une base mondiale d'événements tirés de la presse. Elle sera remplacée par le pipeline décrit dans [Feuille de route](#feuille-de-route).

## Prérequis

- macOS ou Linux, avec `bash`
- `python3`, `curl` et `unzip` (déjà installés sur macOS)
- Une connexion internet, pour la carte, les images satellite et les données GDELT
- Optionnel : Google Chrome, pour ouvrir la carte dans une fenêtre sans barre d'adresse

## Lancer l'application

1. Ouvrir un Terminal et aller dans le dossier du projet :

   ```bash
   cd chemin/vers/projet/conflits
   ```

2. Lancer le script :

   ```bash
   bash lancer.sh
   ```

3. La carte s'ouvre automatiquement à l'adresse <http://localhost:8000/carte.html>.

4. Pour arrêter l'application, faire **Ctrl+C** dans le Terminal.

### Carte filtrée

Carte des événements retenus par la chaîne de nettoyage complète (filtres GKG), sur les 24 h de test des 2 et 3 novembre :

```bash
cd conflits
python3 python/exporter_carte.py data/calibrage/brut data/calibrage/gkg data/analyse/recent conflits_filtres.json
python3 -m http.server 8000
```

Ouvrir ensuite <http://localhost:8000/carte_filtree.html>. Cette carte suppose que les données de test ont été téléchargées : voir [docs/tests_solutions_filtrage.md](docs/tests_solutions_filtrage.md).

## Chaîne de nettoyage : état et objectif

- **Testée** : filtres, relocalisation des événements mal placés, score calibré sur un échantillon classé à la main, croisement avec le GKG de GDELT, regroupement en foyers de conflit.
- **Mesure** (test du 6 novembre, [docs/croisement_gkg.md](docs/croisement_gkg.md)) : les règles proposées atteignent 65 % de précision et 89 % de rappel sur l'échantillon ; elles ne sont pas encore intégrées à `python/regles.py`.
- **Objectif final** : montrer les conflits principaux, **nommés**, avec une fiche par conflit sur le modèle de [guerillamap.com](https://guerillamap.com), plutôt qu'un point par article.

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

## Organisation des fichiers

```
conflits/
├── README.md                     ce fichier : présentation, lancement, organisation
├── docs/                         documentation du projet
│   ├── SKILL.md                  cahier des charges : objectifs, architecture cible, étapes, planning
│   ├── info_var.md               référence des données GDELT, règles de nettoyage, score
│   ├── analyse_gdelt.md          analyse de 308 fichiers GDELT, calibrage manuel, filtres du 4 novembre
│   ├── synthese_conflits.md      carte synthétique : foyers de conflit et résumés par LLM
│   ├── tests_solutions_filtrage.md   test et mesure des solutions de filtrage (partie 1)
│   ├── croisement_gkg.md         apport de chaque filtre et croisement avec le GKG
│   └── solutions-filtrage-donnees.md   premières pistes de filtrage
│
├── lancer.sh                     prototype : lance la carte en une commande
├── maj.sh                        prototype : collecte GDELT en boucle (24 h)
├── carte.html                    prototype : carte Leaflet
├── carte_filtree.html            carte des événements retenus par les filtres GKG (24 h du 2-3 nov.)
├── creer_carte.sh                prototype : recrée carte.html et maj.sh
│
├── python/                       code Python (bibliothèque standard uniquement)
│   ├── gdelt_schema.py           module : noms des 61 colonnes, colonnes retenues
│   ├── regles.py                 module : filtres, relocalisation, catégories d'acteurs, score, statuts
│   ├── analyse_gdelt.py          analyse d'un dossier de fichiers GDELT → rapport Markdown
│   ├── echantillon_calibrage.py  tirage de 100 événements à classer à la main
│   ├── evaluer_calibrage.py      précision et rappel du score d'après le classement manuel
│   ├── construire_ref_pays.py    construit ref/pays.csv à partir des données
│   ├── synthese.py               regroupe les événements en foyers de conflit et les résume
│   ├── tester_solutions.py       mesure précision, rappel et F1 de chaque solution de filtrage
│   ├── tester_gkg.py             apport de chaque filtre et variantes croisées avec le GKG
│   └── exporter_carte.py         exporte les événements filtrés pour carte_filtree.html
├── ref/
│   └── pays.csv                  pays : code CAMEO, code FIPS, nom, centre (relocalisation)
├── scripts/
│   └── telecharger_echantillon.sh   téléchargement de fichiers GDELT pour l'analyse
├── calibrage/
│   └── echantillon_100_annote.csv   100 événements classés à la main
│
├── conflits.csv                  généré : conflits des dernières 24 h, lus par la carte
├── donnees/                      généré : un fichier filtré par quart d'heure (prototype)
└── data/                         généré : données d'analyse
    ├── analyse/recent/           216 fichiers GDELT bruts (9 jours)
    ├── analyse/mensuel/          92 fichiers GDELT bruts (24 mois)
    ├── analyse/rapport_*.md      rapports détaillés de l'analyse
    ├── calibrage/brut/           fichiers bruts d'où vient l'échantillon
    └── synthese/foyers.csv       foyers de conflit (carte synthétique)
```

### Documentation (`docs/`)

| Fichier | Contenu | À lire quand… |
|---|---|---|
| [SKILL.md](docs/SKILL.md) | Objectifs, architecture cible du pipeline, étapes, règles du projet, planning | On se demande ce qu'il reste à construire |
| [info_var.md](docs/info_var.md) | Les 61 colonnes GDELT, les tables de codes CAMEO, les colonnes retenues, le score de pertinence | On touche au nettoyage ou au score |
| [analyse_gdelt.md](docs/analyse_gdelt.md) | Étapes et résultats de l'analyse, calibrage manuel, règles révisées | On veut savoir pourquoi les règles sont ce qu'elles sont |
| [synthese_conflits.md](docs/synthese_conflits.md) | Regroupement en foyers de conflit, résumés par un LLM gratuit (Ollama) | On travaille sur la carte synthétique |
| [croisement_gkg.md](docs/croisement_gkg.md) | Apport de chaque filtre, variantes croisées avec le GKG, règles proposées | On veut améliorer le tri avec le GKG |
| [tests_solutions_filtrage.md](docs/tests_solutions_filtrage.md) | Test des solutions de filtrage : précision, rappel, F1, solutions retenues | On choisit ou modifie un filtre |
| [solutions-filtrage-donnees.md](docs/solutions-filtrage-donnees.md) | Premières pistes pour écarter les faits divers et suivre les conflits durables | Pour l'historique des idées |

Ordre de lecture conseillé : README → SKILL → info_var → analyse_gdelt.

### Prototype de la carte (racine)

| Fichier | Rôle |
|---|---|
| `lancer.sh` | Point d'entrée : lance `maj.sh`, démarre le serveur local, ouvre la carte. `Ctrl+C` arrête tout |
| `maj.sh` | Télécharge et filtre les données GDELT des dernières 24 h, toutes les 15 min |
| `carte.html` | Carte Leaflet : relit `conflits.csv` chaque minute |
| `carte_filtree.html` | Carte des événements retenus par les filtres GKG ; lit `conflits_filtres.json` (serveur local : `python3 -m http.server 8000`) |
| `creer_carte.sh` | Recrée `carte.html` et `maj.sh` s'ils ont été supprimés |

Ce prototype sera remplacé par le pipeline décrit dans la [feuille de route](#feuille-de-route).

### Code d'analyse et de nettoyage (`python/`, `scripts/`)

| Fichier | Rôle |
|---|---|
| `python/gdelt_schema.py` | **Module** : référence unique des colonnes. Aucun script n'utilise de numéro de colonne en dur |
| `python/regles.py` | **Module** : règles de nettoyage (codes, blogs, criminalité locale), relocalisation et score. Les poids, seuils et listes de mots sont réunis dans ce fichier |
| `python/analyse_gdelt.py` | Analyse descriptive d'un dossier de fichiers GDELT, avec un rapport Markdown |
| `python/echantillon_calibrage.py` | Tirage de 100 événements à classer à la main (graine 42) |
| `python/evaluer_calibrage.py` | Précision et rappel du score pour chaque seuil, d'après le classement manuel |
| `python/construire_ref_pays.py` | Construit `ref/pays.csv` (correspondance des codes pays et centres) à partir des données |
| `python/tester_gkg.py` | Retire chaque filtre un par un et teste les variantes croisées avec le GKG (titre, thèmes, lieux, organisations) |
| `python/tester_solutions.py` | Mesure chaque solution de filtrage, seule et ajoutée au pipeline (précision, rappel, F1, volume) |
| `python/exporter_carte.py` | Exporte les événements retenus par les règles GKG proposées vers `conflits_filtres.json`, lu par `carte_filtree.html` |
| `python/synthese.py` | Regroupe les événements retenus en foyers de conflit et les résume (titres, ou LLM local avec `--llm`) |
| `ref/pays.csv` | Table de référence des pays, commitée : utilisée par la relocalisation |
| `scripts/telecharger_echantillon.sh` | Téléchargement de fichiers GDELT : `recent` (1 par heure) ou `mensuel` (1er du mois) |

Les scripts d'analyse importent `gdelt_schema.py` et `regles.py` : il suffit de modifier une règle dans `regles.py` pour qu'elle s'applique partout.

### Calibrage (`calibrage/`)

| Fichier | Contenu |
|---|---|
| `calibrage/echantillon_100_annote.csv` | 100 événements tirés au hasard, avec le classement manuel (`Opinion` : y/n) et le classement corrigé (`opinion_revisee`) |

### Données générées (ignorées par git)

| Emplacement | Contenu | Recréé par |
|---|---|---|
| `conflits.csv`, `donnees/` | Données du prototype | `maj.sh` |
| `data/analyse/recent/`, `data/analyse/mensuel/` | Fichiers GDELT bruts pour l'analyse | `scripts/telecharger_echantillon.sh` |
| `data/analyse/rapport_*.md` | Rapports détaillés | `python/analyse_gdelt.py` |
| `data/calibrage/brut/` | Fichiers bruts de l'échantillon de calibrage | Téléchargement du 03/11/2026 |
| `data/synthese/foyers.csv` | Foyers de conflit | `python/synthese.py` |
| `data/calibrage/gkg/` | Fichiers GKG des 24 heures de l'échantillon | Téléchargement (voir `docs/tests_solutions_filtrage.md`) |
| `conflits_filtres.json` | Événements de la carte filtrée | `python/exporter_carte.py` |

Ces données peuvent être supprimées sans rien perdre : les scripts les recréent.

### Reproduire l'analyse

```bash
bash scripts/telecharger_echantillon.sh recent 9
bash scripts/telecharger_echantillon.sh mensuel 24
python3 python/analyse_gdelt.py recent  data/analyse/recent  data/analyse/rapport_recent.md
python3 python/analyse_gdelt.py mensuel data/analyse/mensuel data/analyse/rapport_mensuel.md
python3 python/evaluer_calibrage.py calibrage/echantillon_100_annote.csv data/calibrage/brut data/analyse/recent
python3 python/construire_ref_pays.py data/analyse/recent ref/pays.csv     # seulement pour reconstruire la table des pays
python3 python/synthese.py data/analyse/recent data/synthese/foyers.csv   # ajouter --llm si Ollama est installé
```

## Dépannage

- **Le port 8000 est déjà utilisé** : changer `PORT=8000` dans `lancer.sh`, par exemple en `PORT=8080`.
- **La carte est vide** : attendre quelques secondes le premier téléchargement, puis vérifier que `conflits.csv` contient des lignes.
- **« échec du téléchargement »** : vérifier la connexion internet.

## Feuille de route

Le prototype sera remplacé par des scripts modulaires, chacun chargé d'une seule étape. Détail complet dans [docs/SKILL.md](docs/SKILL.md).

```
installer.sh                    crée .venv, installe requirements.txt
tout_lancer.sh                  enchaîne les étapes ci-dessous
  ├─ scripts/01_recuperer.sh    récupère GDELT (+ ACLED, UCDP, OCHA)  ──► data/brut/
  ├─ scripts/02_preparer.sh     python/preparer.py : nettoyage, filtres ──► data/prepare/
  ├─ scripts/03_controler.sh    python/controle_qualite.py : contrôles,
  │                             statut de validation, rapport          ──► data/valide/
  └─ scripts/04_afficher.sh     streamlit run app/app.py
```

Variables extraites pour chaque événement :

| Variable | Rôle |
|---|---|
| `event_id` | Identifiant de l'événement |
| `date_event` | Date supposée des faits |
| `date_detection` | Date de détection par GDELT |
| `cameo_code` | Catégorie de violence |
| `latitude`, `longitude` | Localisation |
| `geo_precision` | Précision géographique |
| `source_url` | Article d'origine |
| `source_count` | Nombre de sources indépendantes |
| `validation_status` | Niveau de validation : `rejete`, `non_verifie`, `corrobore`, `confirme` |
| `validated_at` | Date de la dernière vérification |

| Période | Objectif |
|---|---|
| Début novembre | Installation, récupération GDELT, schéma des variables |
| Mi-novembre | Préparation (filtres faits divers, conflits actifs) et contrôle qualité |
| Fin novembre | Interface Streamlit et script d'orchestration |
| Début décembre | Croisement avec ACLED ou UCDP, tests, documentation |
| Mi-décembre | Rendu |

Ensuite : couche 2 (ressources stratégiques en échelle de chaleur par pays, fiche pays au clic), puis couche 3 (dépendances économiques).

## Limites

- GDELT classe les événements automatiquement à partir des articles, donc les données contiennent du bruit. Par exemple, un article d'histoire sur le « Boston Massacre » peut apparaître comme un combat à Boston. Le contrôle qualité prévu (couche 1) sert à corriger ce problème.
- Le prototype n'affiche que les 24 dernières heures, et pas encore les conflits durables.
