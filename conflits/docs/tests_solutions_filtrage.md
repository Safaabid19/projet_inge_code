# Test des solutions de filtrage (partie 1)

Test du 6 novembre 2026 des cinq solutions de la partie 1 de [solutions-filtrage-donnees.md](solutions-filtrage-donnees.md). Script : [python/tester_solutions.py](../python/tester_solutions.py).

## Conclusion

| Solution | Verdict | Raison |
|---|---|---|
| 1. Type d'acteurs (filtre strict) | Écartée en filtre | Précision élevée, mais elle perd 63 % des conflits. Elle reste utile **dans le score**, où elle est déjà la composante principale |
| 2. Codes CAMEO affinés (filtre strict) | Écartée en filtre | Elle perd plus de la moitié des conflits. Elle aussi est déjà dans le score |
| **3. Limiter les États-Unis** | **Retenue** | Elle ramène les événements situés aux États-Unis de 36 à **1 par jour**, sans perdre aucun conflit |
| **4. Thèmes GKG** | **Retenue, en bonus/malus de ±10 points dans le score** | Meilleur compromis mesuré : il retrouve un conflit de plus et retire des faits divers |
| 5. Médias internationaux | Écartée | Elle perd 84 % des conflits, surtout couverts par la presse locale |

**Gain de la combinaison retenue (3 + 4 en score)** par rapport au pipeline actuel, au seuil de 50 :

| | Précision | Rappel | F1 | Événements affichés (24 h) | Dont aux États-Unis |
|---|---|---|---|---|---|
| Pipeline actuel | 56 % | 79 % | 0,65 | 530 | 36 |
| **+ solutions 3 et 4** | **64 %** | **84 %** | **0,73** | 581 | **1** |

Sur l'échantillon, la combinaison retrouve un conflit de plus et affiche trois fausses alertes de moins (9 au lieu de 12). Les solutions 3 et 4 ne sont pas encore intégrées à `python/regles.py` : à valider.

## Méthode

**Données :**
- **Échantillon classé à la main** : 100 événements, dont 19 pertinents (colonne `opinion_revisee` de [calibrage/echantillon_100_annote.csv](../calibrage/echantillon_100_annote.csv)).
- **Volume** : les 2 023 candidats des 24 fichiers horaires d'où vient l'échantillon (2 et 3 novembre 2026).
- **GKG** : les 23 fichiers des mêmes heures (celui du 2 novembre à 19h manque chez GDELT). 94 % des candidats y sont retrouvés par leur adresse.

**Deux mesures par solution :**
- **seule** : le filtre est appliqué aux candidats bruts ;
- **ajoutée** : le filtre est appliqué en plus du pipeline actuel (`regles.nettoyer`, puis score ≥ 50).

**Indicateurs :**
- **Précision** : part des événements gardés qui sont pertinents.
- **Rappel** : part des événements pertinents qui sont gardés.
- **F1** : moyenne harmonique des deux, de 0 à 1. Elle résume le compromis : elle ne monte que si la précision et le rappel sont tous deux bons.

## Ce qui a été testé

| Solution | Règle testée |
|---|---|
| 1. Type d'acteurs | Garder si un acteur est armé (`MIL`, `REB`, `INS`, `SEP`, `UAF`, `IMG`), est un groupe connu, ou si un gouvernement fait face à un autre pays |
| 2. Codes CAMEO | Garder 183x, 184, 186, 191, 192, 194-196, 20x ; garder 180-182x, 185, 190, 193 seulement avec un acteur armé |
| 3. États-Unis | Écarter les événements situés aux États-Unis (après relocalisation), sauf acteur armé avec un code de conflit |
| 4a. GKG strict | Garder si l'article a un thème `ARMEDCONFLICT`, `MILITARY`, `TERROR`, `REBELLION`, `CEASEFIRE`, `PEACEKEEPING` ou soldats, militants et insurgés ; un article absent du GKG est gardé |
| 4b. GKG large | Même chose, en ajoutant `KILL`, `WB_2433_CONFLICT_AND_VIOLENCE` et `SECURITY_SERVICES` |
| 4 en score | Pas de filtre : +10 points si l'article a un thème de conflit (liste 4a), −10 s'il n'en a pas, 0 s'il est absent du GKG |
| 5. Médias | Garder seulement 34 médias internationaux (Reuters, AP, AFP, BBC, Al Jazeera, DW, Guardian…) |

## Résultats

### Solution seule (sur les candidats bruts)

| Filtre | Gardés | Pertinents | Précision | Rappel | F1 | Gardés (24 h) | Dont US |
|---|---|---|---|---|---|---|---|
| Aucun filtre | 100 | 19 | 19 % | 100 % | 0,32 | 2 023 | 799 |
| 1. Type d'acteurs | 12 | 7 | 58 % | 37 % | 0,45 | 220 | 44 |
| 2. Codes CAMEO | 25 | 9 | 36 % | 47 % | 0,41 | 408 | 108 |
| 3. Limiter les États-Unis | 61 | 18 | 30 % | 95 % | 0,45 | 1 225 | 1 |
| 4a. GKG strict | 57 | 18 | 32 % | 95 % | **0,47** | 1 150 | 330 |
| 4b. GKG large | 84 | 18 | 21 % | 95 % | 0,35 | 1 766 | 672 |
| 5. Médias internationaux | 12 | 3 | 25 % | 16 % | 0,19 | 171 | 26 |

Aucun filtre seul ne vaut le pipeline actuel (F1 de 0,65) : il faut les combiner.

### Solution ajoutée au pipeline actuel

| Filtre | Gardés | Pertinents | Précision | Rappel | F1 | Gardés (24 h) | Dont US |
|---|---|---|---|---|---|---|---|
| Pipeline actuel (référence) | 27 | 15 | 56 % | 79 % | 0,65 | 530 | 36 |
| + 1. Type d'acteurs | 10 | 7 | 70 % | 37 % | 0,48 | 184 | 20 |
| + 2. Codes CAMEO | 17 | 9 | 53 % | 47 % | 0,50 | 272 | 28 |
| + 3. Limiter les États-Unis | 26 | 15 | 58 % | 79 % | 0,67 | 495 | 1 |
| + 4a. GKG strict | 22 | 14 | 64 % | 74 % | 0,68 | 424 | 21 |
| + 4b. GKG large | 23 | 14 | 61 % | 74 % | 0,67 | 480 | 32 |
| + 5. Médias internationaux | 7 | 3 | 43 % | 16 % | 0,23 | 71 | 7 |

### Combinaisons

| Combinaison | Gardés | Pertinents | Précision | Rappel | F1 | Gardés (24 h) | Dont US |
|---|---|---|---|---|---|---|---|
| 3 + 4a en filtre strict | 22 | 14 | 64 % | 74 % | 0,68 | 404 | 1 |
| 3 + 4 en score (±5) | 24 | 15 | 62 % | 79 % | 0,70 | 544 | 1 |
| **3 + 4 en score (±10)** | **25** | **16** | **64 %** | **84 %** | **0,73** | 581 | 1 |
| 3 + 4 en score (±15) | 30 | 17 | 57 % | 89 % | 0,69 | 630 | 1 |

## Observations

- **Les solutions 1 et 2 en filtre strict** sont trop sévères. Beaucoup de conflits sont codés 190 (usage de la force, sans précision) avec des acteurs sans type, par exemple « Arabie saoudite contre Yémen ». Elles font déjà partie du score, où elles jouent leur rôle sans exclure.
- **La solution 3 atteint l'objectif** de 1 à 2 conflits au plus aux États-Unis : il reste 1 événement par jour. Ajoutée au pipeline, elle ne fait perdre aucun conflit, car la relocalisation a déjà déplacé hors des États-Unis les événements liés à un pays étranger.
- **Le GKG en filtre strict** fait perdre un conflit : les explosions à Qeshm (Iran), classées « catastrophe d'origine humaine ». **En bonus/malus**, ce cas limite reste au-dessus du seuil, tandis que les articles sans thème de conflit perdent 10 points. Exemples : une étude sur l'étiquette au travail au Japon, un article sur la politique commerciale envers la Chine, des mèmes politiques.
- **Le GKG large (4b)** ajoute `KILL` et des thèmes de sécurité très répandus. Il garde presque tout et trie mal.
- **La solution 5** confirme le risque prévu : les conflits du Nigeria, du Yémen ou de Somalie sont couverts surtout par la presse locale ou régionale.

## Limites

- **19 pertinents seulement** : un article qui change de côté fait varier la précision d'environ 4 points et le rappel d'environ 5 points. L'écart entre 0,65 et 0,73 de F1 est une tendance nette, mais le réglage fin (±5, ±10 ou ±15) n'est pas significatif.
- **Le bonus de ±10 a été choisi sur ce même échantillon** : il faudrait le confirmer sur un deuxième échantillon classé à la main.
- **Coût du GKG** : environ 3 à 5 Mo par quart d'heure à télécharger. Au fil de l'eau, on ne garde que les lignes des articles retenus (voir [solutions-filtrage-donnees.md](solutions-filtrage-donnees.md), solution 4).

## Reproduire

```bash
# fichiers GKG des 24 heures de l'échantillon (≈ 120 Mo)
for f in data/calibrage/brut/*.export.CSV.zip; do ts=$(basename $f .export.CSV.zip)
  curl -sfL -o data/calibrage/gkg/$ts.gkg.csv.zip https://data.gdeltproject.org/gdeltv2/$ts.gkg.csv.zip; done
python3 python/tester_solutions.py calibrage/echantillon_100_annote.csv data/calibrage/brut data/calibrage/gkg data/analyse/recent
```
