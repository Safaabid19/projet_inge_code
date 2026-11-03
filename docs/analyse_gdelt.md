# Analyse des données GDELT pour les règles de nettoyage

Analyse du 3 novembre 2026. Objectif : construire des règles de nettoyage robustes à partir de données réelles, au lieu de seuils choisis a priori.

## Récapitulatif

| Constat | Chiffre | Conséquence pour les règles |
|---|---|---|
| Seule une petite partie de GDELT concerne des violences | 6,3 % des lignes sont des familles 18/19/20 localisées | Le filtre de départ reste nécessaire |
| **Plus d'un tiers des « conflits » sont situés aux États-Unis** | 35,5 % des candidats ; parmi eux 43 % de faits divers pour 8 % de conflits | **Note de lieu à 0 pour les états et villes US** (types 2 et 3) |
| Les catégories d'acteurs trient bien | Acteur armé : 49 % de conflits pour 6 % de faits divers ; police/crime seuls : 16 % pour 37 % | La composante « acteurs » est la plus utile ; ajout de la catégorie « deux pays » (RUSSIA contre UKRAINE) |
| **`IsRootEvent` ne trie pas**, et va même dans le mauvais sens | Événements principaux : 20 % de conflits ; secondaires : 28 % | **Composante neutralisée** en attendant la table Mentions |
| `NumSources` est inutilisable | 96,8 % des candidats ont une seule source | Confirmé : ne pas l'utiliser seul |
| Goldstein ne départage pas | 73 % à -10, le reste entre -9 et -9,5 | Confirmé : hors du score |
| L'écart entre date des faits et détection est presque toujours nul | 98,4 % à 0 jour, 0,4 % au-delà d'un mois | Le malus d'ancienneté touche peu d'événements, mais reste utile pour les articles d'histoire |
| **Les « zones actives » étaient faussées par les capitales** | Washington et New York apparaissaient actifs 10 jours sur 10 | **Zone calculée sur les seuls combats nets, hors États-Unis, lieu précis** |
| Les conflits majeurs se répètent | Israël, Iran, Yémen, Nigeria, Russie, Ukraine, Pakistan : présents 7 à 10 jours sur 10 | La persistance par zone est un bon indice de conflit actif |
| **Certains conflits sont presque invisibles dans GDELT** | En 9 jours : RDC 1 événement, Birmanie 5, Burkina Faso 1, Centrafrique et Mozambique 0 | **ACLED ou UCDP indispensables** pour ne pas manquer ces conflits |
| Les données et les règles sont stables sur 2 ans | 0 ligne au mauvais format sur 350 000 ; 75 à 90 % gardés après le filtre strict chaque mois | Règles applicables sans réglage mois par mois |

**Effet des nouvelles règles**, mesuré avec l'étiquette faible (voir Méthode) :

| Corpus | Règle | Gardés | Conflits | Faits divers | Part US |
|---|---|---|---|---|---|
| 9 derniers jours | Candidats, sans nettoyage | 14 431 | 23,5 % | 25,1 % | 35,5 % |
| 9 derniers jours | Score initial | 3 209 | 41,7 % | 10,4 % | 19,5 % |
| 9 derniers jours | Score révisé, seuil 60 | 2 572 | 47,4 % | 6,1 % | 3,8 % |
| 9 derniers jours | **Score calibré, seuil 50 (retenu)** | **4 737** | **40,5 %** | **10,3 %** | — |
| 24 derniers mois | Candidats, sans nettoyage | 9 135 | 27,6 % | 19,6 % | 35,0 % |
| 24 derniers mois | Score révisé, seuil 60 | 1 606 | 50,2 % | 4,9 % | — |
| 24 derniers mois | **Score calibré, seuil 50 (retenu)** | **3 108** | **45,3 %** | **7,4 %** | — |

Au seuil de 60, le score divise par 4 la part de faits divers par rapport aux données brutes. Le seuil retenu, 50, en garde un peu plus mais récupère beaucoup plus de vrais conflits : sur l'échantillon classé à la main, sa précision est de 54 % pour un rappel de 79 % (voir « Calibrage manuel »). Il reste du bruit (articles d'opinion, jeux vidéo, finance), que l'étiquette faible ne détecte pas toujours.

---

## Étapes réalisées

### 1. Référence des colonnes : `python/gdelt_schema.py`

- Les 61 noms de colonnes du GDELT Event Codebook V2.0 sont enregistrés dans un module Python, ainsi que la liste des 32 colonnes retenues et les adresses des tables CAMEO.
- La fonction `lire_ligne()` transforme une ligne brute en dictionnaire et s'arrête si une ligne n'a pas 61 colonnes.
- Tous les scripts lisent les colonnes par leur nom, plus jamais par leur numéro.

### 2. Téléchargement : `scripts/telecharger_echantillon.sh`

Script bash, compatible macOS et Linux, qui ne retélécharge pas les fichiers déjà présents.

| Corpus | Commande | Contenu | Résultat |
|---|---|---|---|
| Récent | `bash scripts/telecharger_echantillon.sh recent 9` | 1 fichier par heure sur 9 jours (25/10 → 03/11/2026) | **216 fichiers**, 229 000 lignes, 14 Mo, 43 s |
| Mensuel | `bash scripts/telecharger_echantillon.sh mensuel 24` | Le 1er de chaque mois à 0h, 6h, 12h, 18h (12/2024 → 11/2026) | **92 fichiers**, 122 000 lignes, 7 Mo, 31 s |

Le 1er juillet 2025 est absent chez GDELT : 4 fichiers manquants, signalés par le script.

### 3. Règles et score : `python/regles.py`

Les règles de [info_var.md](info_var.md) sont traduites en code dans un module réutilisable, qui servira aussi au futur `controle_qualite.py` :
- filtre de départ (familles 18/19/20 localisées) ;
- filtre strict des faits divers ;
- catégories d'acteurs ;
- score et statut.

Les poids et seuils sont regroupés en haut du fichier.

### 4. Analyse : `python/analyse_gdelt.py`

Pour chaque corpus, le script produit un rapport Markdown (`data/analyse/rapport_recent.md` et `data/analyse/rapport_mensuel.md`, non commités car régénérables) avec :
1. la répartition de chaque variable (codes, acteurs, `IsRootEvent`, sources, articles, précision du lieu, écart de dates, Goldstein) ;
2. l'entonnoir des règles, c'est-à-dire le nombre d'événements après chaque étape, et la distribution du score ;
3. des exemples de scores élevés et moyens, pour un contrôle à la main ;
4. la récurrence des conflits par pays et par région ;
5. les sources les plus fréquentes ;
6. en mode mensuel, l'évolution mois par mois.

L'analyse d'un corpus prend environ 2 secondes. Elle n'utilise que la bibliothèque standard de Python, sans rien à installer.

### 5. Tests de variantes et révision des règles

Trois variantes ont été comparées sur le corpus récent. On mesure, parmi les événements au-dessus du seuil, la part de conflits, de faits divers et d'événements aux États-Unis :

| Variante | Seuil 60 : conflits | Faits divers | Part US |
|---|---|---|---|
| Score initial | 41,7 % | 10,4 % | 19,5 % |
| + zones calculées sur les combats nets hors US | 42,8 % | 9,0 % | 13,1 % |
| + `IsRootEvent` neutralisé | 45,5 % | 7,4 % | 10,6 % |
| + lieu US noté 0 (**retenu**) | 47,7 % | 5,7 % | 3,8 % |

La version retenue a été intégrée dans `regles.py`, puis les deux rapports ont été régénérés.

---

## Méthode : l'étiquette faible

En plus du classement manuel de 100 articles (voir « Calibrage manuel »), qui ne couvre qu'un petit échantillon, chaque article des 308 fichiers est étiqueté automatiquement d'après les mots de son adresse :
- **conflit** : war, military, army, airstrike, missile, rebel, militant, ceasefire, gaza, ukraine, houthi…
- **fait divers** : police, arrest, court, murder, crash, festival, football, election, stock…
- **mixte** ou **inconnu** sinon. Plus de la moitié des articles sont dans ce cas.

Cette étiquette est **grossière**. Elle sert à **comparer les règles entre elles**, pas à mesurer leur précision réelle. Les pourcentages qu'elle donne ne valent pas une évaluation : c'est le classement manuel qui a servi à fixer le seuil.

---

## Résultats détaillés

### Répartition des codes CAMEO (corpus récent, 14 431 candidats)

| Code | Part | Conflits (étiquette faible) | Faits divers | Lecture |
|---|---|---|---|---|
| 190 Force militaire, sans précision | 52,0 % | 27,8 % | 23,1 % | Code fourre-tout : score réduit justifié |
| 193 Armes légères | 14,9 % | 12,8 % | 36,2 % | Surtout des fusillades : score réduit justifié |
| 180 Violence non conventionnelle | 10,5 % | 17,0 % | 34,5 % | Retiré à raison |
| 192 Occupation de territoire | 7,5 % | 18,4 % | 14,3 % | Plus bruité que prévu : à surveiller |
| 194 Artillerie, chars | 2,3 % | 64,1 % | 0,6 % | Très fiable |
| 195 Frappes aériennes | 1,5 % | 51,4 % | 12,1 % | Fiable |
| 1821 Agression sexuelle | 2,0 % | 3,1 % | 36,8 % | Retiré à raison |
| 203 Nettoyage ethnique | 0,3 % | 59,1 % | 9,1 % | Fiable mais rare |

### Catégories d'acteurs

| Catégorie | Part | Conflits | Faits divers | Note dans le score |
|---|---|---|---|---|
| Acteur armé | 11,4 % | 48,9 % | 6,4 % | 1 |
| Deux pays différents | 13,2 % | 39,0 % | 12,1 % | 0,7 |
| État (gouvernement, opposition…) | 14,7 % | 24,0 % | 21,0 % | 0,5 |
| Autre (presse, justice, éducation…) | 18,9 % | 13,4 % | 31,0 % | 0,2 |
| Police, crime, civils seuls | 17,9 % | 15,7 % | 37,1 % | 0 |
| Aucun acteur | 23,9 % | 16,4 % | 30,0 % | 0 |

L'ordre des notes correspond à l'ordre observé : plus la note est haute, plus la part de conflits est forte.

### Précision du lieu

| Type | Part | Conflits | Faits divers | Ancienne note | Nouvelle note |
|---|---|---|---|---|---|
| 4 Ville hors US | 45,7 % | 36,5 % | 12,1 % | 1 | 1 |
| 3 Ville US | 19,4 % | 7,9 % | 47,9 % | 1 | **0** |
| 1 Centre d'un pays | 16,9 % | 31,6 % | 16,4 % | 0,2 | **0,5** |
| 2 État US | 15,1 % | 7,4 % | 38,9 % | 0,6 | **0** |
| 5 Région hors US | 2,9 % | 20,6 % | 17,5 % | 0,6 | 0,6 |

Les événements localisés au seul niveau d'un pays sont plutôt des conflits : ils viennent souvent d'articles internationaux. Leur note passe donc de 0,2 à 0,5.

### Récurrence des conflits (corpus récent, 10 jours)

Pays où des événements avec acteur armé reviennent le plus souvent :

| Pays | Événements armés | Jours présents / 10 |
|---|---|---|
| Israël | 232 | 10 |
| Iran | 106 | 10 |
| Yémen | 75 | 10 |
| Nigeria | 76 | 9 |
| Russie | 51 | 9 |
| Arabie saoudite | 44 | 9 |
| Pakistan | 50 | 8 |
| Afghanistan | 29 | 8 |
| Ukraine | 42 | 7 |
| Éthiopie | 32 | 7 |
| Cisjordanie, Liban | 15, 14 | 7 |
| Somalie | 42 | 6 |
| Soudan | 35 | 5 |

Les régions les plus persistantes (combats nets) sont Téhéran, Hébron, Moscou, Tel-Aviv, Kiev, Riyad, Sanaa, le Tigré, Bajaur au Pakistan et la Cisjordanie. Toronto ou Trappes y figurent aussi : il reste du bruit dans le calcul des zones.

Le Nigeria compte beaucoup d'événements (496 candidats), mais 28 % de faits divers : la presse nigériane couvre largement la criminalité locale.

### Évolution sur 24 mois (corpus mensuel)

| Indicateur | Minimum | Maximum | Lecture |
|---|---|---|---|
| Candidats par jour échantillonné | 235 | 885 (mars 2026) | Le pic de mars 2026 correspond à la guerre avec l'Iran |
| Part gardée après le filtre strict | 74,6 % | 90,3 % | Stable |
| Part avec acteur armé | 8,3 % | 24,3 % | Varie avec l'actualité |
| Part `IsRootEvent = 1` | 43,2 % | 64,8 % | Stable |

Pays en tête sur 24 mois : Israël (23 mois sur 23), États-Unis, Pakistan, Iran, Ukraine (17 mois), Russie (15 mois), Syrie, Inde, Nigeria, Soudan. Le format des fichiers n'a pas changé (0 erreur), et les règles donnent des résultats comparables d'un mois à l'autre.

---

## Règles révisées

Modifications intégrées dans `python/regles.py` et reportées dans [info_var.md](info_var.md) :

1. **Lieu** : note 0 pour les états et villes des États-Unis (types 2 et 3), et 0,5 au lieu de 0,2 pour le centre d'un pays (type 1).
2. **Importance** : `IsRootEvent` ne compte plus. La composante vaut 0,5 pour tous, en attendant la confiance d'extraction de la table Mentions.
3. **Zone active** : calculée uniquement sur les combats nets. Il faut un acteur armé ou deux pays, un code de conflit ou 190, une ville ou une région précise, hors États-Unis.
4. **Acteurs** : deux nouvelles catégories, « deux pays différents » (note 0,7) et « autre » (0,2). Les colonnes 8 et 18 (pays des acteurs) sont ajoutées aux colonnes retenues, qui passent à 32.

5. **Filtre strict** : les agressions (famille 18) sont gardées quand un acteur armé est impliqué.
6. **Seuil d'affichage** : 50 au lieu de 60, d'après le calibrage manuel ci-dessous. Environ 470 événements par jour passent ce seuil ; au-delà de 60 (haute confiance), environ 260.

## Calibrage manuel (100 événements)

### Données

- Échantillon : 100 événements tirés au hasard (graine 42) parmi 2 023 candidats de 24 fichiers du 2 au 3 novembre 2026, un seul par article (`python/echantillon_calibrage.py`).
- Classement à la main dans un tableur Numbers (colonne `Opinion` : y = pertinent, n = non pertinent), exporté en CSV dans [calibrage/echantillon_100_annote.csv](../calibrage/echantillon_100_annote.csv).
- Résultat : **16 pertinents sur 100**. GDELT est donc très bruité : sur 6 « conflits », 5 ne sont pas pertinents.

### Vérification du classement

Les articles douteux ont été relus (10 lus en entier, les autres d'après leur titre). Cinq corrections sûres sont reportées dans une colonne séparée, `opinion_revisee`. La colonne d'origine est conservée.

| N° | Avant | Après | Article |
|---|---|---|---|
| 13 | n | **y** | Frappe russe sur une école servant d'abri en Ukraine, des dizaines de morts |
| 88 | n | **y** | Frappes de l'armée birmane sur une clinique et une école, 15 morts (lieu mal géocodé en Thaïlande) |
| 92 | n | **y** | Attaques contre des civils en Éthiopie (Amhara) |
| 49 | n | **y** | Explosions à Qeshm et Bandar Abbas (Iran), sur fond de tensions militaires avec les États-Unis |
| 32 | y | **n** | Grève et affrontements d'ouvriers du textile au Bangladesh : conflit social, pas géopolitique |

**Cas à trancher selon la définition de « pertinent »**, laissés tels quels :
- **Analyses et spéculations sur une guerre.** Le n°86 (« les États-Unis préparent-ils une reprise de la guerre avec l'Iran ? ») est classé n « car hypothèse ». Les n°14, 36 et 37, de même nature, sont classés y. Il faut une règle unique : soit on garde les analyses d'un conflit en cours, soit on ne garde que les faits.
- **Diplomatie autour d'un conflit.** Le n°61 (le ministre saoudien de la Défense discute des attaques houthies) et le n°55 (négociations pour mettre fin à la guerre avec l'Iran) sont classés n. Le n°77 (retrait des casques bleus du Liban) est classé y.
- **Violence armée non étatique.** Le n°62 (des hommes armés enlèvent six personnes dans l'État de Benue, au Nigeria) et le n°74 (meurtre d'un maire mexicain opposé aux cartels) sont classés n. ACLED les compterait comme violence politique.
- **Essai de missiles.** Le n°73 (tir de missiles de croisière nord-coréens) est classé y : c'est une tension militaire, pas un combat.

### Résultats (classement révisé, 19 pertinents, zone active mesurée sur les 9 jours du corpus récent)

| Seuil | Gardés | Dont pertinents | Précision | Rappel |
|---|---|---|---|---|
| Aucun (filtre strict seul) | 83 | 18 | 22 % | 95 % |
| 40 | 41 | 17 | 41 % | 89 % |
| **50** | **28** | **15** | **54 %** | **79 %** |
| 55 | 17 | 10 | 59 % | 53 % |
| 60 | 13 | 9 | 69 % | 47 % |
| 70 | 5 | 3 | 60 % | 16 % |

Avec le classement d'origine (16 pertinents), le seuil de 50 donne 43 % de précision pour 75 % de rappel, et le seuil de 60 donne 62 % pour 50 %.

- **Précision** : part des événements affichés qui sont pertinents.
- **Rappel** : part des événements pertinents qui sont affichés.

### Décisions

1. **Seuil d'affichage abaissé de 60 à 50.** Il garde 4 conflits sur 5, et un événement affiché sur deux est pertinent, contre un sur cinq sans score. Au seuil de 60, on perdait plus de la moitié des conflits.
2. **Famille 18 gardée avec un acteur armé.** Avant, le filtre strict éliminait 2 événements pertinents sur 19 : la frappe birmane (n°88, codée 182) et le n°96 (Iran, codé 182). La variante récupère le premier. Sur le corpus récent, les 197 événements récupérés comptent 34 % de conflits pour 13 % de faits divers, mieux que la moyenne.

### Erreurs restantes

| Type | Exemples | Piste |
|---|---|---|
| Non pertinents avec un score élevé | n°61 diplomatie saoudienne (79), n°12 ambassade israélienne au Somaliland (75), n°70 manifestations lycéennes à Paris (66) | Code 192 (« occupation ») et 191 (« blocus ») souvent utilisés au sens figuré ; table Mentions pour la confiance |
| Pertinents avec un score faible | n°25 tribune sur l'Ukraine (43), n°37 (41), n°77 casques bleus (38) | Articles d'analyse sans acteur armé identifié : normal qu'ils soient bas |
| Pertinent retiré par le filtre | n°96 (Iran, détroit d'Ormuz, code 182, acteurs « ministère » et Arabie saoudite) | Cas isolé, accepté |

**Limite** : 19 pertinents, c'est peu. Avec un si petit échantillon, la précision et le rappel ont une marge d'erreur d'environ ±10 à 20 points. Un deuxième échantillon de 100 permettrait de confirmer le seuil.

## Limites

- **Étiquette faible** : basée sur les adresses des articles, elle ne remplace pas une lecture.
- **Couverture inégale de GDELT** : les conflits africains et birmans, peu couverts par la presse anglophone, sont presque absents. GDELT sous-représente des conflits majeurs (RDC, Sahel, Birmanie).
- **Persistance sur 10 jours seulement** : la fenêtre prévue est de 30 jours.
- **Pas encore de table Mentions** : le nombre réel de sources et la confiance d'extraction ne sont pas encore utilisés.
- **Corpus mensuel** : un seul jour par mois, donc un instantané, pas une moyenne mensuelle.

## Prochaines étapes

1. ~~Remplir le classement manuel~~ : fait (voir « Calibrage manuel »). **Trancher les cas ambigus** (analyses de guerre, diplomatie, violence armée non étatique), puis classer un **deuxième échantillon** de 100 pour confirmer le seuil.
2. **Télécharger la table Mentions** et remplacer la composante « importance » par la confiance d'extraction, et la couverture par le nombre de sources distinctes sur 48 h.
3. **Intégrer ACLED ou UCDP** pour couvrir les conflits que GDELT voit mal et obtenir le statut `confirme`.
4. **Passer la fenêtre de persistance à 30 jours** dans le pipeline.
5. Surveiller le code 192 (occupation de territoire), plus bruité que prévu.
6. Traiter les acteurs `GOV` + `COP` sans autre type (police gouvernementale) comme de la police : l'exemple du Yémen dans [info_var.md](info_var.md) obtient 68 alors que l'article parle du prix du pétrole.

## Reproduire l'analyse

```bash
bash scripts/telecharger_echantillon.sh recent 9
bash scripts/telecharger_echantillon.sh mensuel 24
python3 python/analyse_gdelt.py recent  data/analyse/recent  data/analyse/rapport_recent.md
python3 python/analyse_gdelt.py mensuel data/analyse/mensuel data/analyse/rapport_mensuel.md
```
