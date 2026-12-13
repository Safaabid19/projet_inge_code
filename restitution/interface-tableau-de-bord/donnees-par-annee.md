# Données par année : production 2024, prix depuis 2021, absence de 2026

[Retour au sommaire](README.md)

> **Méthode en bref** : lecture de toutes les années présentes dans le fichier USGS (`Year` de la section « World ») et dans le fichier de la Banque mondiale ; export dans `mp.json` de la production 2024 à côté de 2025 (part et rang recalculés avec les mêmes fonctions) et de la série mensuelle à partir de 2021 ; décompte, matière par matière, de la dernière période disponible.

- **Fait** ([preparer.py](../../matieres_premieres/python/preparer.py), commit `127c117`) :
  - `lire_usgs(chemin, annee)` lit l'année demandée ; champs ajoutés par pays : `production_2024`, `part_2024`, `rang_2024`, et par matière : `monde_2024`, `base_parts_2024` ;
  - série mensuelle de la Banque mondiale à partir de `2021` (au lieu des 36 derniers mois) : 71 mois pour le cuivre ;
  - liens vers les sources dans `mp.json` (`sources.liens` : USGS, Banque mondiale, Frankfurter, BCE, Natural Earth).
- **Ce que contiennent les sources** (relevé du 12/12/2026) :

  | Donnée | Années disponibles |
  |---|---|
  | Production par pays (USGS, édition 2026) | 2024 et 2025 (estimation) ; 2026 paraîtra dans l'édition 2027 (début 2027) |
  | Prix mensuels (Banque mondiale), 12 matières | jusqu'à novembre 2026 |
  | Prix annuels (USGS), 54 matières | jusqu'en 2025 ; 3 autres matières s'arrêtent en 2024, 2022 et 2021 |

- 75 matières sur 75 ont un total mondial 2024 ; un seul pays n'a que 2025 (Kazakhstan, tungstène).
- **Vérifié** : décomptes faits sur `data/mp.json` régénéré ; tests du lexique (qui appellent `lire_usgs`) passés.
- **Cohérence des parts** : toutes entre 0 et 100 % ; la somme des parts **arrondies au dixième** atteint au plus 100,2 % (rhénium et zéolithes, 2024) alors que la somme exacte reste ≤ 100 % : effet d'arrondi seulement.
- **Non vérifié** : les données 2024 n'ont pas été comparées à la main à la publication papier de l'USGS.
