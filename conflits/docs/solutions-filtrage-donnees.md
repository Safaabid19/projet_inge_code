# Récupérer uniquement les données géopolitiques utiles

> **Place dans le projet.** Ces solutions seront codées dans le pipeline de la couche 1 (voir [SKILL.md](SKILL.md)) :
> - **Solutions 1 à 3, 5, 7** : `python/preparer.py` (nettoyage et filtres)
> - **Solutions 8 et 9** : `python/controle_qualite.py`, pour attribuer le statut de validation : `non_verifie`, `corrobore` (plusieurs sources, solution 8), `confirme` (ACLED ou UCDP, solution 9)
> - **Collecte** des fichiers Mentions, GKG, ACLED et UCDP : `scripts/01_recuperer.sh`
>
> L'objectif est de n'afficher que des données **vérifiées**, portant sur des conflits **toujours actifs**, et **sans faits divers**.

## Le problème

La carte affiche aujourd'hui tout événement GDELT dont le code CAMEO commence par 18 (agression), 19 (combat) ou 20 (violence de masse). Ce filtre pose deux problèmes.

1. **Trop de faits divers.** CAMEO ne sait pas distinguer un meurtre aux Philippines d'une frappe de l'armée. Les deux sont « 190 : usage de la force ».
2. **Seulement l'instantané.** On garde les 24 dernières heures. Un conflit toujours actif mais peu couvert aujourd'hui (Soudan, Sahel, Myanmar…) peut disparaître de la carte. À l'inverse, une fusillade isolée y apparaît.

### Mesure sur un fichier réel

Sur le fichier GDELT du 20/10/2026 à 21h30 (15 minutes de données), 65 événements passent le filtre actuel :

| Constat | Chiffre |
|---|---|
| Événements impliquant un acteur armé (armée, rebelles, insurgés…) | **4 sur 65** |
| Acteurs de type police (`COP`) | 19 |
| Codes les plus fréquents | 193 (armes légères), 190 (usage de la force), 180 (agression) |
| Événements cités par au moins 2 sources | 0 |

La grande majorité des points sur la carte sont donc des faits divers. Le dernier chiffre montre aussi qu'un événement qui vient d'être publié n'a presque jamais plusieurs sources : on ne peut pas juger de son importance au moment où il apparaît.

---

## Partie 1 : écarter les faits divers

### Solution 1 : filtrer sur le type des acteurs (priorité haute, facile)

Chaque événement GDELT décrit ses deux acteurs, avec un code de type :

| Colonne | Contenu |
|---|---|
| `$13` | `Actor1Type1Code` |
| `$23` | `Actor2Type1Code` |
| `$9`, `$19` | Groupe connu (ex. `NAT` pour l'OTAN, `UNO`, `TAL` pour les talibans ; liste dans `info_var.md`) |

**Garder** les événements où au moins un acteur est :

- `MIL` : armée
- `REB` : rebelles
- `INS` : insurgés
- `SEP` : séparatistes
- `UAF` : forces armées non officielles (milices)
- `GOV` : gouvernement, à condition que l'autre acteur soit d'un autre pays ou armé

**Écarter** les événements dont les seuls acteurs sont `COP` (police), `CRM` (criminels), `CVL` (civils) ou ne sont pas renseignés.

C'est le filtre le plus efficace. Il s'ajoute en une ligne dans `maj.sh` :

```awk
($13 ~ /^(MIL|REB|INS|SEP|UAF)$/ || $23 ~ /^(MIL|REB|INS|SEP|UAF)$/ || $9 != "" || $19 != "")
```

> **Testé le 06/11/2026** : en filtre strict, précision 58 % mais rappel 37 % (F1 0,45). Écartée en filtre, gardée comme composante du score. Voir [tests_solutions_filtrage.md](tests_solutions_filtrage.md).

### Solution 2 : affiner les codes CAMEO (priorité haute, facile)

Certains codes sont typiques des conflits armés, d'autres des faits divers :

| Garder (conflit armé) | Écarter ou n'accepter qu'avec un acteur armé |
|---|---|
| 183x : attentats (suicide, voiture piégée) | 180 : agression, sans précision |
| 186 : assassinat politique | 181 : enlèvement |
| 194 : combat à l'artillerie ou en blindés | 182x : agression physique, agression sexuelle |
| 195 : frappes aériennes, drones | 190 : usage de la force, sans précision |
| 196 : violation d'un cessez-le-feu | 193 : combat aux armes légères |
| 20x : violence de masse | |

> **Testé le 06/11/2026** : en filtre strict, précision 36 %, rappel 47 % (F1 0,41). Écartée en filtre, déjà dans le score. Voir [tests_solutions_filtrage.md](tests_solutions_filtrage.md).

### Solution 3 : tenir compte de la gravité (priorité moyenne, facile)

- **Type de lieu** (`$52`) : diminuer drastiquement nombre conflits aux us (max 1,2conflits). la valeur 1 désigne le centre d'un pays (lieu imprécis) et 3 une ville des États-Unis, qui donne beaucoup de faits divers américains. On peut les écarter ou leur donner moins de poids.

> **Testé le 06/11/2026** : ajoutée au pipeline, elle ramène les événements situés aux États-Unis de 36 à 1 par jour, sans perdre de conflit (F1 0,65 → 0,67). **Retenue.** Voir [tests_solutions_filtrage.md](tests_solutions_filtrage.md).

### Solution 4 : croiser avec les thèmes des articles (priorité moyenne, plus complexe)

GDELT publie aussi la base **GKG** (Global Knowledge Graph). Elle attribue des thèmes à chaque article, par exemple `ARMEDCONFLICT`, `MILITARY`, `TERROR`, `REBELLION`, `CEASEFIRE`, `PEACEKEEPING`, ou des thèmes `CRIME_*` pour les faits divers.

**Méthode :**
1. Télécharger aussi le fichier `*.gkg.csv.zip` de chaque quart d'heure.
2. Le relier aux événements par l'adresse de l'article (`SOURCEURL` ↔ `DocumentIdentifier`).
3. Garder les articles qui ont un thème de conflit, et écarter ceux qui n'ont que des thèmes de crime.

C'est plus précis que CAMEO, mais les fichiers GKG sont plus lourds (plusieurs Mo par quart d'heure). Vérifier les noms de thèmes dans la documentation GDELT avant de les utiliser.

> **Testé le 06/11/2026 sur un fichier (03/11/2026, 5h UTC) :**
> - **Taille** : 3,4 Mo compressés par quart d'heure, 50 fois plus qu'un fichier d'événements, soit environ 330 Mo par jour.
> - **Rattachement** : 100 % des articles de nos événements se retrouvent dans le GKG par leur adresse (19 sur 19 après nettoyage).
> - **Titre réel de l'article** (`<PAGE_TITLE>`, dernière colonne) présent pour 100 % des articles. C'est l'apport principal : beaucoup d'adresses n'ont pas de titre lisible (jpost, ynetnews…).
> - **Thèmes** présents pour 86 % des articles, mais **bruités** : une nécrologie porte le thème `ARMEDCONFLICT`. Ils peuvent servir de composante du score, pas de filtre strict.
> - **Organisations et personnes** citées (« Iran Army », « Iranian Foreign Ministry », Abbas Araghchi…) : utiles pour rattacher un article à un conflit nommé.
>
> **Usage conseillé** : télécharger le GKG du quart d'heure, ne garder que les lignes des articles retenus (quelques dizaines), puis supprimer le fichier. Ça demande ~3 Mo par quart d'heure, et rien de lourd n'est stocké. Pour remplir 30 jours d'un coup, il faudrait télécharger environ 10 Go : à réserver aux 7 derniers jours, ou laisser l'historique se construire au fil de l'eau.

> **Testé le 06/11/2026 sur 24 h et l'échantillon classé** : en filtre strict, F1 0,68 mais un conflit perdu (Qeshm, classé « catastrophe »). **En bonus/malus de ±10 points dans le score**, avec la solution 3 : précision 64 %, rappel 84 %, F1 0,73. **Retenue** sous cette forme. Voir [tests_solutions_filtrage.md](tests_solutions_filtrage.md).

### Solution 5 : liste de sources (priorité basse)

Ne garder que des médias internationaux (Reuters, AP, AFP, BBC, Al Jazeera, France 24…), qui couvrent peu les faits divers locaux. C'est simple, mais on perd la presse locale, souvent la seule à couvrir certains conflits.


> **Testé le 06/11/2026** : seule, rappel 16 % (F1 0,19) ; elle perd les conflits couverts par la presse locale (Nigeria, Yémen, Somalie). **Écartée.** Voir [tests_solutions_filtrage.md](tests_solutions_filtrage.md).

---

## Partie 2 : suivre les conflits toujours actifs

Un conflit n'est pas un événement isolé mais une **zone où les violences se répètent dans la durée**. Il faut donc regarder une période plus longue, et raisonner par zone plutôt que par point.

### Solution 7 : fenêtre glissante de 30 jours, agrégée par zone (priorité haute)

1. **Garder 30 jours** au lieu de 24 h. Pour limiter le volume, ne stocker qu'un résumé par jour et par zone (pays, ou région via `$55` `ActionGeo_ADM1Code`), au lieu des événements bruts. Ça représente quelques Ko par jour.
2. **Calculer un score par zone**, par exemple :
   - nombre de jours avec au moins un événement filtré sur les 30 derniers jours (persistance) ;
   - nombre total d'événements et d'articles (`$34` `NumArticles`) ;
   - tendance : les 7 derniers jours comparés aux 30 derniers.
3. **Déclarer un conflit actif** si la zone dépasse un seuil, par exemple au moins 10 jours sur 30 avec des événements armés.
4. **Sur la carte**, colorer les zones selon leur score, et ajouter par-dessus les événements des dernières 24 h en points.

Effets :
- un meurtre isolé apparaît 1 jour et n'atteint jamais le seuil ;
- un conflit actif reste affiché même un jour où il est peu couvert.

Pour remplir les 30 premiers jours d'un coup, GDELT publie aussi **un fichier par jour** (`http://data.gdeltproject.org/events/AAAAMMJJ.export.CSV.zip`). Ça fait 30 téléchargements au lieu de 2 880. Attention : les colonnes de ces fichiers ne sont pas exactement les mêmes que celles des fichiers de 15 min, il faut vérifier les numéros.

### Solution 8 : mesurer la couverture dans le temps (priorité moyenne)

La table **Mentions** de GDELT (`*.mentions.CSV.zip`) indique chaque nouvel article qui reparle d'un événement, même plusieurs jours après. Un événement géopolitique continue d'être cité ; un fait divers s'éteint vite. On peut garder les événements cités par au moins 3 sources différentes dans les 48 h.

C'est ce qui manque aujourd'hui : au moment où un événement apparaît, il n'a presque jamais plus d'une source (voir la mesure plus haut).

### Solution 9 : s'appuyer sur une liste de référence des conflits (priorité haute, très fiable)

Des organismes de recherche tiennent des bases de conflits vérifiées par des humains :

| Source | Contenu | Accès |
|---|---|---|
| **ACLED** | Événements de conflit et de manifestation dans le monde, mis à jour chaque semaine | API gratuite pour un usage académique, inscription obligatoire |
| **UCDP** (Uppsala) | Conflits armés et nombre de morts, mise à jour annuelle et mensuelle | Téléchargement libre |
| **CrisisWatch** (International Crisis Group) | Bilan mensuel des crises pays par pays | Site web |

**Usage proposé :**
- ACLED ou UCDP fournit la **liste des zones en conflit actif**, fiable mais mise à jour moins souvent ;
- GDELT fournit l'**actualité en direct** dans ces zones, filtrée par les solutions 1 à 3.

On peut aussi ne garder que les événements GDELT situés dans un pays de la liste ACLED/UCDP. C'est la façon la plus sûre d'éliminer les faits divers des pays en paix.

---

## Recommandation

Procéder en trois étapes, de la plus simple à la plus complète :

| Étape | Solutions | Effort | Résultat |
|---|---|---|---|
| 1 | Acteurs armés (1) + codes CAMEO (2) + gravité (3) | Quelques lignes dans `maj.sh` | La plupart des faits divers disparaissent |
| 2 | Fenêtre de 30 jours par zone (7) | Nouveau script d'agrégation + carte par zones | Les conflits durables restent visibles |
| 3 | Liste ACLED/UCDP (9) | Inscription ACLED + script de croisement | Les zones affichées correspondent à des conflits reconnus |

Les solutions 4, 5, 6 et 8 servent à affiner ensuite si du bruit subsiste.

## Points d'attention

- **Trop filtrer** fait perdre de vrais événements : beaucoup d'articles ne renseignent pas le type des acteurs. Il faut comparer le nombre de points avant et après chaque filtre.
- **Géolocalisation GDELT** : le lieu est parfois celui où le journal est publié, ou le centre du pays. Raisonner par zone (solution 7) atténue ce problème.
- **Licence** : ACLED impose de citer la source et limite la redistribution des données brutes. Vérifier les conditions d'utilisation avant de publier les données sur GitHub.
