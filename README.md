# Projets de cartographie (ingénierie DevOps, M2)

Contenu dépôt : deux projets data indépendants :

| Projet | Dossier | Carte |
|---|---|---|
| 1. Carte des conflits | [conflits/](conflits/) | <http://localhost:8000> |
| 2. Carte des matières premières | [matieres_premieres/](matieres_premieres/) | <http://localhost:8001> |

- un script **bash** télécharge les données ;
- des scripts **Python** prépare data ;
- une page **Leaflet** affiche data en local.

**Prérequis communs** :
- macOS ou Linux, avec `bash`, `python3` et `curl` (déjà installés sur macOS), plus `unzip` pour le projet 1 ;
- une connexion internet ;
- rien d'autre à installer.

---

## Partie 1 : carte des conflits

### Objectifs

Affiche sur une carte du monde **les conflits armés** détectés dans la presse mondiale par [GDELT](https://www.gdeltproject.org/), après filtrage (écarte le bruit ie faits divers, criminalité locale, blogs, articles mal localisés).

**Ambition projet final** : montrer les **conflits principaux, nommés**, avec une fiche par conflit sur le modèle de [guerillamap.com](https://guerillamap.com), plutôt qu'un point par article. Puis obtenir une carte qui croiser les conflits avec les ressources stratégiques (voir la partie 2) et les dépendances économiques des pays, sans confondre corrélation et causalité.

**État actuel** :
-  Affichage des conflits des dernières 24 heures ;
- Chaîne de nettoyage testée : filtres, relocalisation des événements mal placés, score calibré sur un échantillon classé à la main, croisement avec le GKG de GDELT. Sur l'échantillon, elle atteint 65 % de précision et 89 % de rappel ;
- Regroupement en foyers de conflit.

### Description des fichiers (`conflits/`)

| Fichier ou dossier | Rôle |
|---|---|
| `lancer.sh` | **Point d'entrée** du prototype : lance la collecte, démarre le serveur local, ouvre la carte. `Ctrl+C` arrête tout |
| `maj.sh` | Télécharge GDELT toutes les 15 minutes et garde les conflits des dernières 24 h dans `conflits.csv` |
| `carte.html` | Carte du prototype : un point par événement, relue chaque minute |
| `carte_filtree.html` | Carte des événements retenus par la chaîne de nettoyage complète (filtres GKG), sur 24 h de test |
| `creer_carte.sh` | Recrée `carte.html` et `maj.sh` s'ils ont été supprimés |
| `python/gdelt_schema.py` | Noms officiels des 61 colonnes GDELT : la référence de tous les scripts |
| `python/regles.py` | Règles de nettoyage (codes, blogs, criminalité locale), relocalisation, score et seuils |
| `python/analyse_gdelt.py` | Analyse descriptive d'un lot de fichiers GDELT, avec un rapport en Markdown |
| `python/echantillon_calibrage.py`, `python/evaluer_calibrage.py` | Tirage d'un échantillon à classer à la main, puis mesure de la précision et du rappel |
| `python/tester_solutions.py`, `python/tester_gkg.py` | Tests de chaque filtre, seul ou croisé avec le GKG (précision, rappel, F1) |
| `python/synthese.py` | Regroupe les événements en foyers de conflit et les résume (titres, ou LLM local Ollama) |
| `python/construire_ref_pays.py`, `ref/pays.csv` | Table des pays (codes CAMEO et FIPS, centres), utilisée pour relocaliser les événements |
| `python/exporter_carte.py` | Exporte les événements filtrés pour `carte_filtree.html` |
| `scripts/telecharger_echantillon.sh` | Télécharge des fichiers GDELT pour l'analyse (récents ou mensuels) |
| `calibrage/echantillon_100_annote.csv` | 100 événements classés à la main (pertinent ou non), qui servent de référence |
| `docs/` | Documentation : cahier des charges (`SKILL.md`), variables GDELT (`info_var.md`), analyse et calibrage (`analyse_gdelt.md`), tests des filtres, croisement GKG, synthèse des conflits |
| `data/`, `donnees/`, `conflits.csv` | Données téléchargées ou générées, ignorées par git et recréées par les scripts |

Détail complet, sources et limites : [conflits/README.md](conflits/README.md).


### Lancer le projet

**Carte du prototype** (conflits des dernières 24 heures, mise à jour toutes les 15 minutes) :

```bash
cd conflits
bash lancer.sh
```

La carte s'ouvre sur <http://localhost:8000/carte.html>. Au premier lancement, le téléchargement des 24 h prend environ une minute. `Ctrl+C` arrête tout.

**Carte filtrée** (chaîne de nettoyage complète, sur les 24 h de test des 2 et 3 novembre) :

```bash
cd conflits
python3 python/exporter_carte.py data/calibrage/brut data/calibrage/gkg data/analyse/recent conflits_filtres.json
python3 -m http.server 8000
```

Ouvrir ensuite <http://localhost:8000/carte_filtree.html>. Cette carte suppose que les données de test ont été téléchargées : voir `docs/tests_solutions_filtrage.md`.

**Refaire les analyses et les tests** : voir la section « Reproduire l'analyse » de [conflits/README.md](conflits/README.md).

---

## Partie 2 : carte des matières premières

### Objectifs

Afficher sur une carte du monde, pour chaque matière première :
- **la production et les réserves de chaque pays**, avec leur part mondiale et leur rang ;
- **son prix** et l'évolution de ce prix sur un an.

On voit ainsi d'un coup d'œil qui produit quoi et à quel prix : le cobalt vient à 75 % de RDC, les terres rares à 70 % de Chine.

C'est une **première version (v0)**, qui couvre 75 minerais et métaux. Elle prépare la « couche 2 » du projet des conflits : croiser conflits et ressources stratégiques.

**Sources :**
- **production et réserves** : [USGS, Mineral Commodity Summaries 2026](https://www.usgs.gov/data/mineral-commodity-summaries-2026-data-release), domaine public, estimations 2025 ;
- **prix mensuels mondiaux** : [Banque mondiale, Pink Sheet](https://www.worldbank.org/en/research/commodity-markets), CC BY 4.0, pour 12 matières. Les autres ont un prix annuel tiré de l'USGS ;
- **frontières** : [Natural Earth](https://www.naturalearthdata.com/), domaine public.

### Description des fichiers (`matieres_premieres/`)

| Fichier ou dossier | Rôle |
|---|---|
| `lancer_mp.sh` | **Point d'entrée** : téléchargement si besoin, préparation, serveur local, ouverture de la carte. `Ctrl+C` arrête |
| `telecharger.sh` | Télécharge les trois sources dans `data/brut/`. L'option `--force` retélécharge tout, par exemple après une nouvelle publication |
| `python/preparer.py` | Lit l'USGS et la Banque mondiale, choisit la bonne ligne de production, relie les noms de pays aux frontières, calcule parts et rangs, puis écrit `data/mp.json` |
| `python/lire_xlsx.py` | Lit le fichier Excel de la Banque mondiale sans dépendance externe |
| `carte_mp.html` | La carte : choix de la matière et de la mesure (production ou réserves), pays colorés selon le volume, fiche avec prix et courbe |
| `data/` | Données téléchargées et préparées, ignorées par git |

Détail des sources et limites : [matieres_premieres/README.md](matieres_premieres/README.md).

### Lancer le projet

```bash
cd matieres_premieres
bash lancer_mp.sh
```

La carte s'ouvre sur <http://localhost:8001/carte_mp.html>. `Ctrl+C` arrête le serveur.

**Sur la carte :**
- choisir une matière dans le menu ; ★ indique un minerai critique ;
- basculer entre production et réserves ;
- cliquer sur un pays pour voir sa production, sa part mondiale, son rang et ses réserves.

**Mettre à jour les données** : `bash telecharger.sh --force`, puis relancer `bash lancer_mp.sh`.

---

## Organisation du dépôt

```
projet/
├── README.md               ce fichier
├── conflits/               partie 1 : carte des conflits
│   ├── README.md           détail du projet
│   ├── docs/               cahier des charges, analyses, tests des filtres
│   ├── python/  scripts/   code
│   ├── calibrage/  ref/    données de référence commitées
│   └── lancer.sh, maj.sh, carte.html, carte_filtree.html, creer_carte.sh
└── matieres_premieres/     partie 2 : carte des matières premières
    ├── README.md           détail du projet
    ├── python/             préparation des données
    └── lancer_mp.sh, telecharger.sh, carte_mp.html
```

Les deux cartes utilisent des ports différents (8000 et 8001) et peuvent tourner en même temps. Les données téléchargées ou générées sont ignorées par git : les scripts les recréent.
