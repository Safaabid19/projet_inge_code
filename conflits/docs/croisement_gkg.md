# Croisement des filtres avec le GKG

Test du 6 novembre 2026. Objectif : mesurer l'apport de **chaque filtre** du pipeline, puis voir si le **GKG** (Global Knowledge Graph de GDELT) permet de les améliorer. Scripts : [python/tester_gkg.py](../python/tester_gkg.py) et, pour les solutions de la partie 1, [python/tester_solutions.py](../python/tester_solutions.py) (résultats dans [tests_solutions_filtrage.md](tests_solutions_filtrage.md)).

## Résultat

| Étape | Précision | Rappel | F1 | Événements affichés (24 h) | Dont aux États-Unis |
|---|---|---|---|---|---|
| Candidats bruts, sans filtre | 19 % | 100 % | 0,32 | 2 023 | 799 |
| Pipeline du 4 novembre (codes, blogs, criminalité, relocalisation, score ≥ 50) | 56 % | 79 % | 0,65 | 530 | 36 |
| + limite États-Unis + thèmes GKG en bonus/malus (±10) | 64 % | 84 % | 0,73 | 581 | 1 |
| **+ codes 18x gardés si thème de conflit GKG + bonus organisation armée (proposé)** | **65 %** | **89 %** | **0,76** | 646 | **1** |

Grâce au GKG, l'échantillon gagne 2 conflits retrouvés (17 sur 19 au lieu de 15) et perd 3 fausses alertes (9 au lieu de 12). Aux États-Unis, il ne reste plus qu'un événement par jour. **Ces règles ne sont pas encore intégrées** à `python/regles.py`.

## Étapes

### 1. Récupérer le GKG

- Un fichier `AAAAMMJJHHMMSS.gkg.csv.zip` par quart d'heure, téléchargé pour les 24 heures de l'échantillon de calibrage. Résultat : 23 fichiers, environ 120 Mo ; celui du 2 novembre à 19h manque chez GDELT.
- Le GKG décrit **les articles**, et non les événements. Les colonnes utilisées sont :

| Colonne GKG | Contenu | Usage testé |
|---|---|---|
| 5 `DocumentIdentifier` | Adresse de l'article | Clé de rattachement avec `SOURCEURL` |
| 9 `V2Themes` | Thèmes (`ARMEDCONFLICT`, `MILITARY`, `TERROR`, `CRIME_*`…) | Bonus/malus, condition sur les codes 18x |
| 10 `V2Locations` | Lieux cités dans l'article | Relocalisation |
| 12, 14 `Persons`, `Organizations` | Personnes et organisations citées | Bonus « organisation armée » |
| 27 `Extras` → `<PAGE_TITLE>` | Vrai titre de l'article | Filtre criminalité sur le titre |

### 2. Croiser avec les événements

- **Rattachement** par l'adresse de l'article : **94 %** des 2 023 candidats sont retrouvés dans le GKG, et tous ceux-là ont un titre. Les 6 % restants viennent surtout de l'heure manquante.
- Un article absent du GKG n'est jamais pénalisé : il garde son score sans bonus ni malus.

### 3. Mesurer

- **Échantillon classé à la main** : 100 événements, dont 19 pertinents (`opinion_revisee`). On mesure la précision, le rappel et le F1.
- **Volume** : les 2 023 candidats des mêmes 24 heures. On compte les événements gardés, ceux situés aux États-Unis et ceux relocalisés.
- Les nouveaux événements gardés par chaque variante ont été **relus d'après leur titre GKG** : l'échantillon de 100 est trop petit pour juger seul.

## Résultats

### Contribution de chaque filtre

On part du pipeline complet (avec la limite États-Unis et les thèmes GKG ±10), puis on retire un filtre à la fois. Si le F1 baisse quand on retire un filtre, c'est que ce filtre est utile.

| Configuration | Gardés | Pertinents | Précision | Rappel | F1 | Gardés (24 h) | Dont US | Verdict |
|---|---|---|---|---|---|---|---|---|
| Pipeline complet | 25 | 16 | 64 % | 84 % | 0,73 | 581 | 1 | — |
| sans filtre des codes | 26 | 17 | 65 % | 89 % | **0,76** | 619 | 1 | **Le filtre des codes nuit**, il est à assouplir |
| sans blogs et tribunes | 26 | 16 | 62 % | 84 % | 0,71 | 583 | 1 | Utile (faible volume) |
| sans criminalité locale | 27 | 16 | 59 % | 84 % | 0,70 | 605 | 1 | Utile |
| sans relocalisation | 24 | 15 | 62 % | 79 % | 0,70 | 553 | 1 | Utile : un conflit perdu sans elle |
| sans limite États-Unis | 25 | 16 | 64 % | 84 % | 0,73 | 632 | **52** | Indispensable pour la carte (52 événements US → 1) |
| sans thèmes GKG | 26 | 15 | 58 % | 79 % | 0,67 | 495 | 1 | **Le plus utile après le score** |
| sans seuil de score | 43 | 18 | 42 % | 95 % | 0,58 | 950 | 1 | Indispensable |

### Variantes croisées avec le GKG

| Variante | Précision | Rappel | F1 | Gardés (24 h) | Relocalisés | Verdict |
|---|---|---|---|---|---|---|
| Référence (pipeline complet) | 64 % | 84 % | 0,73 | 581 | 28 | — |
| Criminalité détectée sur le titre GKG au lieu de l'adresse | 64 % | 84 % | 0,73 | 579 | 28 | Neutre |
| Criminalité sur l'adresse **ou** le titre GKG | 64 % | 84 % | 0,73 | 576 | 28 | Légèrement utile : 5 événements de plus retirés par jour, sans perte sur l'échantillon |
| Relocalisation d'après les lieux cités dans l'article | 57 % | 84 % | 0,68 | 635 | 83 | **Écartée** |
| Codes 18x gardés si thème de conflit GKG | 65 % | 89 % | **0,76** | 619 | 32 | **Retenue** |
| Malus thèmes de crime (−10) | 64 % | 84 % | 0,73 | 579 | 28 | Neutre : le malus « pas de thème de conflit » couvre déjà ces cas |
| Bonus organisation armée citée (+10) | 64 % | 84 % | 0,73 | 606 | 29 | **Retenue** : neutre sur l'échantillon, bons ajouts sur 24 h |

### Ce que montrent les articles ajoutés (relus d'après leur titre GKG)

- **Codes 18x assouplis** (+22 articles par jour), surtout de vrais conflits :
  - « Ethiopia attacks kill civilians… » ;
  - « Jordan's King promises to confront terrorists after Karak attack » ;
  - « Bandits abduct Niger pupils… » ;
  - « Powerful Haitian gang leader writes UN… as clashes intensify » ;
  - « IDF arrests 18 Israeli rioters… in West Bank » ;
  - « Black November for Ukraine… ».

  Il reste du bruit : manifestations en Allemagne, élections au Liberia, enlèvement de pêcheurs en 1973. Le filtre des codes du 3 novembre écartait ces conflits parce qu'ils sont codés « agression » (180, 181, 182). Avec les thèmes GKG, on peut les récupérer.
- **Bonus organisation armée** (+8 articles par jour), presque tous pertinents :
  - « Drone strikes hit 15 power stations across Sudan » ;
  - « Saudi-backed forces strike market in Yemen's Taiz » ;
  - « OPWS troops raid Kogi kidnappers' camp » ;
  - « … decline in terror violence » au Cachemire.

  Une exception : le portrait d'un militaire du Vermont.
- **Relocalisation par les lieux GKG** (+25 articles par jour), presque tous hors sujet : elle déplace à l'étranger des articles de politique intérieure américaine (élections de mi-mandat, vin de Napa, Ford…). Les lieux cités dans un article ne disent pas où a lieu l'action. La relocalisation par les acteurs reste la bonne méthode.

## Règles proposées (à intégrer dans `python/regles.py`)

1. **Limite États-Unis** : écarter un événement situé aux États-Unis après relocalisation, sauf acteur armé avec un code de conflit.
2. **Thèmes GKG** : +10 points si l'article a un thème de conflit, −10 s'il n'en a pas, 0 s'il est absent du GKG.
3. **Codes 18x assouplis** : une agression (famille 18) est gardée si un acteur est armé **ou** si l'article a un thème de conflit GKG.
4. **Organisation armée citée** : +10 points si le GKG cite une organisation armée (Hamas, Hezbollah, Houthis, talibans, al-Shabaab, Boko Haram, ISWAP, État islamique, RSF, armée, milices…) et que les acteurs GDELT ne sont pas déjà armés.
5. **Criminalité** : tester l'adresse **et** le titre GKG.

**À ne pas faire** : relocaliser d'après les lieux GKG ; ajouter un malus « thèmes de crime », redondant.

**Pour le pipeline** : télécharger le GKG du quart d'heure dans `scripts/01_recuperer.sh` (3 à 5 Mo), ne garder que les lignes des articles retenus (quelques dizaines), puis supprimer le fichier. Le **titre GKG** servira aussi aux résumés par LLM et au rattachement aux conflits nommés, à la place des titres devinés à partir des adresses.

## Limites

- **19 pertinents** dans l'échantillon : le passage de 0,73 à 0,76 de F1 tient à un seul article (n° 96, détroit d'Ormuz). La relecture des articles ajoutés sur 24 h va dans le même sens, mais un **deuxième échantillon classé à la main** est nécessaire pour confirmer.
- Les **bonus de 10 points** et la liste des organisations armées ont été réglés sur ces mêmes données.
- Le GKG ne couvre que les articles en ligne qu'il a traités : 94 % ici.

## Reproduire

```bash
# fichiers GKG des 24 heures de l'échantillon (≈ 120 Mo), voir tests_solutions_filtrage.md
python3 python/tester_gkg.py calibrage/echantillon_100_annote.csv data/calibrage/brut data/calibrage/gkg data/analyse/recent
```
