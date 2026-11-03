---
name: carte-conflits
description: Construit et fait évoluer le projet data « Carte des conflits » (cours d'ingénierie DevOps) : un pipeline automatisé de scripts bash et Python qui récupère les événements de conflit (GDELT, ACLED, UCDP, OCHA), les nettoie, contrôle leur qualité et les affiche dans une application Streamlit. Couche 1 en cours (conflits seuls) ; couches suivantes : ressources stratégiques et dépendances économiques. À utiliser quand on parle de la carte, du pipeline, de GDELT, ACLED, UCDP, des scripts bash, du contrôle qualité, de Streamlit, des faits divers à écarter ou des matières premières.
---

# Projet data : carte des conflits

## Cadre

- **Livrable** : un projet data **opérationnel**, rendu **avant mi-décembre 2026**.
- **Principe** : l'application est un squelette qui automatise toute la chaîne. On **récupère** les données, on les **prépare**, on **calcule** des indicateurs, puis on les **restitue** dans une interface. Chaque étape démarre quand la précédente a produit ses données.
- **Règle du cours** : au moins un fichier en **bash**. Le projet est découpé en **scripts modulaires qui s'appellent entre eux**. Par exemple :
  - un script bash récupère les données (`curl`) ;
  - un deuxième script bash lance un script Python de préparation (pandas) ;
  - un troisième script bash enchaîne les précédents ;
  - un script installe tout, un autre exécute tout.

## Ambition (toutes couches)

Une application de visualisation géopolitique qui croise les **conflits armés**, les **ressources stratégiques** et les **dépendances économiques** des pays. Elle doit répondre à trois questions :

1. Où se produisent les conflits violents dans le monde ?
2. Quelles ressources stratégiques sont présentes dans ces territoires ?
3. Existe-t-il une relation géographique ou statistique entre la présence de ressources et l'intensité des conflits ?

**Toujours distinguer corrélation et causalité.** La présence de cobalt dans un territoire en conflit ne signifie pas que le cobalt est à l'origine du conflit. L'interface et la documentation doivent le dire explicitement.

| Couche | Contenu | Statut |
|---|---|---|
| **1. Conflits** | Événements de conflit géolocalisés, vérifiés, sans faits divers | **En cours** |
| 2. Ressources stratégiques | Réserves et production de matières critiques par pays (cobalt, uranium, lithium, terres rares, coltan, or…), en échelle de chaleur, avec une fiche pays au clic | Plus tard |
| 3. Dépendances économiques | Dépendance des pays aux importations de ces ressources | Plus tard |

**Ne travailler que sur la couche 1 tant qu'elle n'est pas opérationnelle**, sauf demande explicite.

---

## Couche 1 : application des conflits

### Objectif

Une application simple et opérationnelle :
- les événements de conflit affichés en **icônes géolocalisées** ;
- une **couleur selon le code CAMEO** ;
- des **filtres temporels** ;
- un **accès à l'article source**.

On garde uniquement des **données vérifiées** et des **conflits toujours actifs**, pas seulement les plus récents, et **pas de faits divers**.

### Architecture cible

```
installer.sh                    crée .venv, installe requirements.txt
tout_lancer.sh                  orchestre tout (appelle les scripts ci-dessous)
  │
  ├─ scripts/01_recuperer.sh    curl : GDELT (+ ACLED, UCDP, OCHA)     ──► data/brut/
  ├─ scripts/02_preparer.sh     lance python/preparer.py               ──► data/prepare/
  │                             (nettoyage, variables, filtres)
  ├─ scripts/03_controler.sh    lance python/controle_qualite.py       ──► data/valide/evenements.csv
  │                             (contrôles, statut de validation)          data/qualite/rapport_*.md
  └─ scripts/04_afficher.sh     lance streamlit run app/app.py         ◄── lit data/valide/
```

- Chaque script peut être lancé **seul** (pour tester une étape) ou par `tout_lancer.sh`.
- `tout_lancer.sh` relance les étapes 01 à 03 toutes les 15 minutes, et l'application Streamlit relit les données validées.
- Un script s'arrête avec une erreur claire si son entrée manque (`set -euo pipefail`, message en français).

### Point de départ : le prototype existant

| Fichier | Rôle actuel | Devenir |
|---|---|---|
| `maj.sh` | Télécharge GDELT toutes les 15 min, filtre avec `awk` (`IsRootEvent`, codes 18/19/20, coordonnées), garde 24 h | Base de `scripts/01_recuperer.sh`. Le filtrage passe dans `preparer.py`. |
| `carte.html` | Carte Leaflet, un point par événement | Remplacée par `app/app.py` (Streamlit) |
| `lancer.sh` | Lance `maj.sh` et un serveur local, ouvre la carte | Remplacé par `tout_lancer.sh` |
| `creer_carte.sh` | Régénère `carte.html` et `maj.sh` | À supprimer quand le pipeline fonctionne |

Garder le prototype fonctionnel tant que le pipeline ne le remplace pas.

### Étape 1 : acquisition des données

| Source | Type de données | Fréquence | Utilisation |
|---|---|---|---|
| **GDELT** | Événements extraits automatiquement de la presse | 15 minutes | Détection rapide |
| **ACLED** | Événements de violence politique codés par des chercheurs | Selon la zone | Référence pour les conflits |
| **UCDP** | Conflits armés et violences organisées | Selon le jeu de données | Validation historique |
| **OCHA** (HDX, ReliefWeb) | Données humanitaires et de situation | Variable | Contexte et vérification |

- **GDELT** : fichiers `export.CSV.zip` (événements) et `mentions.CSV.zip` (articles qui reparlent d'un événement, pour compter les sources dans le temps). Pour remplir 30 jours d'un coup, utiliser les fichiers quotidiens (attention, leurs colonnes diffèrent).
- **ACLED** : inscription gratuite pour un usage académique. La clé est lue dans une variable d'environnement (`ACLED_KEY`, `ACLED_EMAIL`), **jamais écrite dans le code ni commitée**. Licence : citer la source, ne pas redistribuer les données brutes.
- **UCDP, OCHA** : vérifier les conditions d'accès et de licence avant de coder la collecte.
- Faire un **test d'accès** sur un petit échantillon avant toute collecte en boucle. Limiter le débit et garder en cache ce qui est déjà téléchargé.

### Étape 2 : variables extraites

Schéma de `data/prepare/` et `data/valide/` :

| Variable | Rôle | Colonne GDELT |
|---|---|---|
| `event_id` | Identifiant de l'événement | `$1` GLOBALEVENTID |
| `date_event` | Date supposée des faits | `$2` SQLDATE |
| `date_detection` | Date de détection par GDELT | `$60` DATEADDED |
| `cameo_code` | Catégorie de violence | `$27` EventCode |
| `latitude`, `longitude` | Localisation | `$57`, `$58` |
| `geo_precision` | Précision géographique | `$52` ActionGeo_Type (1 pays, 2 état US, 3 ville US, 4 ville, 5 région) |
| `source_url` | Article d'origine | `$61` SOURCEURL |
| `source_count` | Nombre de sources indépendantes | `$33` NumSources, complété par la table Mentions |
| `validation_status` | Niveau de validation | Calculé (voir étape 4) |
| `validated_at` | Date de la dernière vérification | Calculé |

Colonnes utiles en plus : `pays` (`$54`, code **FIPS**), `lieu` (`$53`), `acteur1_type` (`$13`), `acteur2_type` (`$23`), `goldstein` (`$31`), `source` (`gdelt`, `acled`, `ucdp`).

### Étape 3 : nettoyage et préparation (`python/preparer.py`)

1. Lire les fichiers bruts, appliquer le schéma ci-dessus, typer les colonnes (dates, nombres).
2. Supprimer les doublons (`event_id`, ou même article + même lieu + même code).
3. **Écarter les faits divers** (détail dans `solutions-filtrage-donnees.md`) :
   - garder les événements avec un acteur armé (`MIL`, `REB`, `INS`, `SEP`, `UAF`) ou un groupe connu ;
   - écarter police et crime seuls (`COP`, `CRM`) ;
   - n'accepter les codes CAMEO vagues (180, 190, 193) qu'avec un acteur armé.
4. **Écarter les faits qui ne sont plus d'actualité** : `date_event` trop éloignée de `date_detection`, ce qui indique un article d'histoire ou un rappel-> cette approche peut retirer certains conflits encore actusl (ex guerre en ukraine), regle et approche a redefinir.
5. **Conflits toujours actifs** : agréger par pays et région sur 30 jours glissants, puis calculer un score de persistance (nombre de jours avec événements). Garder les zones au-dessus d'un seuil, même si elles ont eu peu d'événements aujourd'hui.

### Étape 4 : contrôle de qualité (`python/controle_qualite.py`)

**Contrôles bloquants** (la ligne est rejetée) :
- colonnes obligatoires présentes et typées ;
- coordonnées valides (latitude entre -90 et 90, longitude entre -180 et 180, différentes de 0,0) ;
- dates valides, avec `date_event` antérieure ou égale à `date_detection` ;
- `cameo_code` dans la liste retenue ;
- URL source présente.

**Statut de validation** (`validation_status`), du plus faible au plus fort :

| Statut | Règle (à ajuster) |
|---|---|
| `rejete` | Échoue un contrôle bloquant ou un filtre de faits divers |
| `non_verifie` | Une seule source GDELT |
| `corrobore` | Au moins 3 sources indépendantes (`source_count`) en 48 h |
| `confirme` | Correspond à un événement ACLED ou UCDP (même pays, à moins de 50 km, à 2 jours près) ou se situe dans une zone de conflit actif selon ces bases |

L'application n'affiche par défaut que `corrobore` et `confirme`.

**Rapport** : `data/qualite/rapport_<horodatage>.md`. Il contient le nombre de lignes à chaque étape, le nombre de lignes rejetées par règle, la répartition des statuts et quelques exemples rejetés. Il permet de vérifier qu'un filtre n'élimine pas tout.

### Étape 5 : interface Streamlit (`app/app.py`)

- Carte : `folium` + `streamlit-folium`, qui gèrent bien les icônes et les popups avec lien. Autre option : `pydeck` (IconLayer).
- **Icônes colorées selon le code CAMEO**, avec une légende : par exemple 18x agression, 19x combat, 194/195 artillerie et frappes aériennes, 20x violence de masse.
- **Filtres** dans la barre latérale :
  - période : 24 h, 7 jours, 30 jours, ou dates précises ;
  - codes CAMEO ;
  - statut de validation ;
  - pays.
- **Popup** : lieu, date des faits, date de détection, code CAMEO, nombre de sources, statut, lien vers l'article.
- Indicateurs en haut de page : nombre d'événements affichés, pays les plus touchés, heure de la dernière mise à jour.
- Lecture des données avec `st.cache_data(ttl=...)` pour suivre les mises à jour du pipeline.
- Mention visible des sources (GDELT, ACLED…) et des limites (codage automatique, corrélation et causalité).

## Règles du projet

- **Bash** pour l'orchestration et la collecte, **Python** pour la préparation, le contrôle et l'interface.
- **Une tâche par script , on recherche la simplicite** Un script ne fait qu'une étape, lit ses entrées dans `data/`, écrit ses sorties dans `data/`.
- **Installation reproductible** : `installer.sh` crée `.venv` et installe `requirements.txt`, avec des versions fixées. Ne pas ajouter de dépendance sans la proposer et expliquer pourquoi.
- **Compatible macOS et Linux** (différences BSD/GNU : `date -r` / `date -d`, `sed -i`). Tester chaque script bash avec `bash -n`.
- **Jamais commités** : `data/`, `.venv/`, clés d'API, `__pycache__/`.
- **Langue** : code, commentaires, messages et documentation en français, simples et courts. Docstrings pour les fonctions Python (entrées, sorties, hypothèses).
- **Mettre à jour `README.md`** à chaque changement visible : nouveau script, nouvelle commande, nouveau paramètre.

## Validation avant de livrer une étape

- `bash installer.sh` sur une installation propre, puis `bash tout_lancer.sh` : les étapes s'enchaînent sans erreur et l'application Streamlit s'ouvre.
- Chaque script lancé seul fonctionne, ou échoue avec un message clair si son entrée manque.
- Le rapport qualité est cohérent : pas 0 événement retenu, pas 100 % de rejets.
- Contrôle à la main de 10 événements affichés : ce sont bien des conflits et pas des faits divers.
- Les zones de conflit connues (Ukraine, Soudan, RDC, Sahel, Birmanie, Gaza…) apparaissent sur une fenêtre de 30 jours.
- L'application reste utilisable si une source est injoignable : elle affiche les dernières données valides et un avertissement.
- `git status` ne montre ni données ni clés.

## Planning indicatif (deadline mi-décembre)

| Période | Objectif |
|---|---|
| Début novembre | `installer.sh`, `01_recuperer.sh` (GDELT), schéma des variables |
| Mi-novembre | `preparer.py` (filtres faits divers, conflits actifs) et `controle_qualite.py` avec rapport |
| Fin novembre | `app/app.py` Streamlit (icônes, filtres, popups) et `tout_lancer.sh` |
| Début décembre | ACLED ou UCDP pour le statut `confirme`, tests, README, nettoyage du prototype |
| Mi-décembre | Rendu |

## Plus tard : couches 2 et 3

À ne commencer qu'une fois la couche 1 opérationnelle.

- **Couche 2, ressources stratégiques** :
  - carte du monde des réserves et de la production de matières critiques, en échelle de chaleur par pays ;
  - conflits en icônes par-dessus ;
  - fiche pays au clic : matières, volumes, part mondiale.
  - Sources : USGS Mineral Commodity Summaries (domaine public), BGS, World Mining Data, liste UE des matières critiques. Frontières : Natural Earth.
- **Couche 3, dépendances économiques** : dépendance aux importations de ces matières (par exemple UN Comtrade).
- **Croisement** : corrélation entre présence de ressources et intensité des conflits, en rappelant qu'une corrélation ne prouve pas une causalité.

## Pièges fréquents

- **Codes pays** : GDELT utilise des codes FIPS, ACLED, l'USGS et Natural Earth des codes ISO. `CG` désigne la RDC en FIPS, mais le Congo-Brazzaville en ISO. Il faut une table de correspondance.
- **Faits divers pris pour des conflits** : CAMEO ne distingue pas un meurtre d'une frappe militaire. Filtrer par type d'acteur.
- **Confondre récent et actif** : 24 h de données ne montrent pas les conflits durables. Raisonner sur 30 jours, par zone.
- **`source_count` faible au moment de la détection** : un événement tout juste publié n'a presque jamais plusieurs sources. Réévaluer son statut plus tard avec la table Mentions (d'où `validated_at`).
- **Géolocalisation GDELT** : parfois le lieu du journal ou le centre du pays (`geo_precision = 1`).
- **Clés d'API commitées par erreur** : utiliser des variables d'environnement, et un fichier `.env` ignoré par git.
- **Corrélation n'est pas causalité** (couches 2 et 3).
