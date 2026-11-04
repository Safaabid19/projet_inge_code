# Variables des fichiers GDELT

Ce document décrit les colonnes des fichiers d'événements GDELT 2.0 (`AAAAMMJJHHMMSS.export.CSV.zip`), publiés toutes les 15 minutes et téléchargés par `maj.sh`.

## Sources

Les fichiers GDELT n'ont **pas de ligne d'en-tête** : les noms et le sens des colonnes viennent de la documentation officielle.

| Document | Adresse | Contenu |
|---|---|---|
| GDELT Event Codebook V2.0 | <http://data.gdeltproject.org/documentation/GDELT-Event_Codebook-V2.0.pdf> | Liste et définition des 61 colonnes, table Mentions |
| Types d'acteurs | <https://www.gdeltproject.org/data/lookups/CAMEO.type.txt> | Codes `MIL`, `REB`, `COP`… |
| Codes d'événements | <https://www.gdeltproject.org/data/lookups/CAMEO.eventcodes.txt> | Codes CAMEO (180, 190, 195…) |
| Groupes connus | <https://www.gdeltproject.org/data/lookups/CAMEO.knowngroup.txt> | Codes `UNO`, `NAT`, `TAL`… |
| Manuel CAMEO 1.1b3 | <http://gdeltproject.org/data/documentation/CAMEO.Manual.1.1b3.pdf> | Taxonomie complète |

Vérifié le 03/11/2026 en recoupant ces documents avec un fichier réel, celui du 20/10/2026 à 21h30 (`20261020213000.export.CSV`). Ce fichier n'est plus dans le projet, mais on peut le retélécharger : <https://data.gdeltproject.org/gdeltv2/20261020213000.export.CSV.zip>.

## Format

- Une ligne par événement, colonnes séparées par des **tabulations**, 61 colonnes.
- Un événement décrit « **l'acteur 1 fait une action à l'acteur 2**, à tel endroit, à telle date », extrait automatiquement d'un article de presse.
- Les codes d'événement (`EventCode`…) doivent être lus comme du **texte**, pas comme des nombres : certains codes commencent par 0 (par ex. `010`).

## Exemple utilisé

Ligne réelle du fichier du 20/10/2026 à 21h30 : un affrontement au Yémen, tiré d'un article sur le prix du pétrole.

---

## 1. Identifiant et dates (colonnes 1 à 5)

| N° | Variable | Type | Exemple | Sens |
|---|---|---|---|---|
| 1 | `GlobalEventID` | entier | 1328975495 | Identifiant unique. **Ne pas s'en servir pour trier par date.** |
| 2 | `Day` (appelé `SQLDATE` dans GDELT 1.0) | entier | 20261020 | Date **supposée des faits** (AAAAMMJJ) |
| 3 | `MonthYear` | entier | 202610 | Même date, au format AAAAMM |
| 4 | `Year` | entier | 2026 | Même date, au format AAAA |
| 5 | `FractionDate` | décimal | 2026.7945 | Année + part de l'année écoulée, calculée comme (mois × 30 + jour) / 365. Approximatif. |

Les dates des colonnes 2 à 5 sont à la **journée**. Pour l'heure de détection, utiliser `DATEADDED` (colonne 60).

## 2. Acteur 1 : celui qui agit (colonnes 6 à 15)

| N° | Variable | Exemple | Sens |
|---|---|---|---|
| 6 | `Actor1Code` | GOVCOP | Code CAMEO complet : concaténation de codes de 3 lettres (pays, type, groupe…) |
| 7 | `Actor1Name` | GOVERNMENT | Nom détecté dans l'article (pays, ville, ou classe comme POLICE OFFICER) |
| 8 | `Actor1CountryCode` | *(vide)* | Pays d'affiliation, en **code CAMEO à 3 lettres** (`YEM`, `FRA`…), proche de l'ISO |
| 9 | `Actor1KnownGroupCode` | *(vide)* | Organisation connue : ONU, Banque mondiale, groupe rebelle… (voir la table plus bas) |
| 10 | `Actor1EthnicCode` | *(vide)* | Ethnie, si l'article la précise (expérimental) |
| 11 | `Actor1Religion1Code` | *(vide)* | Religion principale (expérimental) |
| 12 | `Actor1Religion2Code` | *(vide)* | Religion secondaire (ex. Christianisme puis Catholicisme) |
| 13 | `Actor1Type1Code` | GOV | **Type ou rôle de l'acteur** (voir la table plus bas) |
| 14 | `Actor1Type2Code` | COP | Deuxième type |
| 15 | `Actor1Type3Code` | *(vide)* | Troisième type |

Un des deux acteurs peut être vide quand l'article ne permet pas de l'identifier.

## 3. Acteur 2 : celui qui subit (colonnes 16 à 25)

Mêmes champs que l'acteur 1, préfixés par `Actor2`.

| N° | Variable | Exemple |
|---|---|---|
| 16 | `Actor2Code` | YEMCOP |
| 17 | `Actor2Name` | YEMEN |
| 18 | `Actor2CountryCode` | YEM |
| 19 | `Actor2KnownGroupCode` | *(vide)* |
| 20 | `Actor2EthnicCode` | *(vide)* |
| 21 | `Actor2Religion1Code` | *(vide)* |
| 22 | `Actor2Religion2Code` | *(vide)* |
| 23 | `Actor2Type1Code` | COP |
| 24 | `Actor2Type2Code` | *(vide)* |
| 25 | `Actor2Type3Code` | *(vide)* |

## 4. L'action (colonnes 26 à 35)

| N° | Variable | Type | Exemple | Sens |
|---|---|---|---|---|
| 26 | `IsRootEvent` | entier | 0 | 1 si l'événement est dans le **premier paragraphe** de l'article, ce qui est un indice de son importance. Ne concerne que le premier article qui le cite. |
| 27 | `EventCode` | texte | 190 | **Code CAMEO** précis de l'action |
| 28 | `EventBaseCode` | texte | 190 | Code au 2e niveau (3 chiffres) |
| 29 | `EventRootCode` | texte | 19 | Famille (2 chiffres) : 18 agression, 19 combat, 20 violence de masse |
| 30 | `QuadClass` | entier | 4 | 1 coopération verbale, 2 coopération matérielle, 3 conflit verbal, **4 conflit matériel** |
| 31 | `GoldsteinScale` | décimal | -10.0 | Impact théorique sur la stabilité d'un pays, de -10 à +10 |
| 32 | `NumMentions` | entier | 10 | Nombre de mentions de l'événement (y compris plusieurs dans un même article) |
| 33 | `NumSources` | entier | 1 | Nombre de **sources** (médias) différentes qui le mentionnent |
| 34 | `NumArticles` | entier | 10 | Nombre d'**articles** qui le mentionnent |
| 35 | `AvgTone` | décimal | -4.31 | Tonalité moyenne des articles, de -100 à +100 (en pratique entre -10 et +10, 0 = neutre) |

À savoir, d'après le codebook :
- **`GoldsteinScale` dépend du type d'événement, pas de sa taille.** Deux émeutes, une de 10 personnes et une de 10 000, ont le même score.
- **`NumMentions`, `NumSources`, `NumArticles` et `AvgTone` ne comptent que le quart d'heure où l'événement a été vu pour la première fois**, et ne sont **jamais mis à jour**. Pour suivre la couverture dans le temps, il faut la table Mentions (voir plus bas).
- Ces compteurs dépendent du volume total de presse, qui varie dans le temps. Il vaut mieux les normaliser (par exemple en les divisant par la moyenne de la période).

## 5. Les lieux (colonnes 36 à 59)

Trois blocs identiques de 8 colonnes :

| Bloc | Colonnes | Lieu |
|---|---|---|
| `Actor1Geo_*` | 36 à 43 | Lieu de l'acteur 1 |
| `Actor2Geo_*` | 44 à 51 | Lieu de l'acteur 2 |
| `ActionGeo_*` | 52 à 59 | **Lieu de l'action** : celui à utiliser pour la carte |

Détail du bloc `ActionGeo` :

| N° | Variable | Exemple | Sens |
|---|---|---|---|
| 52 | `ActionGeo_Type` | 4 | **Précision** : 1 pays, 2 état US, 3 ville US, 4 ville hors US, 5 région hors US |
| 53 | `ActionGeo_FullName` | Shabwa, Lahij, Yemen | Nom du lieu tel qu'écrit dans l'article (orthographes variables) |
| 54 | `ActionGeo_CountryCode` | YM | Pays, en code **FIPS 10-4** à 2 lettres |
| 55 | `ActionGeo_ADM1Code` | YM24 | Code pays FIPS + code de région (province, état) |
| 56 | `ActionGeo_ADM2Code` | 32898 | Sous-région : code GAUL (hors US) ou code de comté (US). Souvent vide. |
| 57 | `ActionGeo_Lat` | 13.5167 | Latitude |
| 58 | `ActionGeo_Long` | 44.4333 | Longitude |
| 59 | `ActionGeo_FeatureID` | -3191645 | Identifiant unique du lieu (GNS/GNIS). Plus fiable que le nom pour regrouper un même lieu. |

À savoir :
- Pour les types **1, 2 et 5**, les coordonnées sont le **centre** du pays ou de la région, et non le lieu exact. `FeatureID` est alors vide ou textuel.
- Le **lieu** d'un acteur peut différer de son **pays d'affiliation**. Par exemple, le président russe en visite à Washington a comme pays d'affiliation la Russie, mais Washington comme lieu.
- **Codes pays différents selon les colonnes** : `ActorXCountryCode` (colonnes 8 et 18) est en CAMEO 3 lettres, `ActionGeo_CountryCode` (colonne 54) en FIPS 2 lettres. Exemples : Yémen `YEM` / `YM`, RDC `COD` / `CG`, Niger `NER` / `NG`.
- Pour les zones de conflit, le codebook recommande de filtrer sur le **pays du lieu** (colonne 54) plutôt que sur le pays des acteurs, souvent vide dans ces zones.

## 6. Détection et source (colonnes 60 et 61)

| N° | Variable | Exemple | Sens |
|---|---|---|---|
| 60 | `DATEADDED` | 20261020213000 | Date et heure d'ajout à GDELT (AAAAMMJJHHMMSS, **UTC**). À utiliser pour travailler au quart d'heure. |
| 61 | `SOURCEURL` | https://tribune.com.pk/story/2635975/… | Adresse d'un des **premiers** articles qui citent l'événement (pas toujours le tout premier) |

---

## Tables de codes

### Types d'acteurs (colonnes 13-15 et 23-25)

Source : `CAMEO.type.txt`.

| Code | Sens | Pour le projet |
|---|---|---|
| `MIL` | Armée | **Acteur armé** |
| `REB` | Rebelles | **Acteur armé** |
| `INS` | Insurgés | **Acteur armé** |
| `SEP` | Rebelles séparatistes | **Acteur armé** |
| `UAF` | Forces armées non alignées (milices) | **Acteur armé** |
| `IMG` | Groupe militarisé international | **Acteur armé** |
| `PKO` | Casques bleus | Acteur armé (maintien de la paix) |
| `GOV` | Gouvernement | Selon le contexte |
| `SPY` | Renseignement d'État | Selon le contexte |
| `OPP` | Opposition politique | Selon le contexte |
| `RAD`, `MOD` | Radicaux, modérés | Selon le contexte |
| `COP` | Police | Souvent un fait divers |
| `CRM` | Criminels | Souvent un fait divers |
| `CVL` | Civils | Victime ou fait divers |
| `JUD` | Justice | — |
| `LEG` | Parlement | — |
| `REF` | Réfugiés | Contexte humanitaire |
| `HRI` | Droits de l'homme | — |
| `MED` | Médias | — |
| `BUS`, `MNC` | Entreprises, multinationales | — |
| `AGR`, `DEV`, `EDU`, `ELI`, `ENV`, `HLH`, `LAB` | Agriculture, développement, éducation, élites, environnement, santé, syndicats | — |
| `IGO`, `NGO`, `NGM`, `INT` | Organisations internationales, ONG, mouvements, transnational | — |
| `UNO`, `IRC`, `AMN`, `GRP` | ONU, Croix-Rouge, Amnesty, Greenpeace | — |
| `UIS` | Acteur étatique non identifié | — |
| `SET` | Colons | Selon le contexte |

### Groupes connus (colonnes 9 et 19)

Exemples tirés de `CAMEO.knowngroup.txt` (118 codes au total) :

| Code | Groupe |
|---|---|
| `UNO` | Nations unies |
| `NAT` | OTAN |
| `TAL` | Talibans |
| `HMS` | Hamas |
| `IRC` | Croix-Rouge |

### Codes d'événements de conflit (colonnes 27 à 29)

Source : `CAMEO.eventcodes.txt`.

| Code | Sens (traduit) | Plutôt | Décision pour le projet |
|---|---|---|---|
| **18** | **Agression** | | **Famille retirée**, sauf 183x, 184 et les agressions impliquant un acteur armé |
| 180 | Violence non conventionnelle, sans précision | Ambigu | Retiré |
| 181 | Enlèvement, détournement, prise d'otage | Ambigu | Retiré |
| 182 | Agression physique, sans précision | Fait divers | Retiré |
| 1821 | Agression sexuelle | Fait divers | Retiré |
| 1822 | Torture | Ambigu | Retiré |
| 1823 | Meurtre par agression physique | Fait divers | Retiré |
| 183 | Attentat (suicide, voiture piégée, autre), sans précision | Conflit | **Gardé** (score plein) |
| 1831 | Attentat suicide | Conflit | **Gardé** (score plein) |
| 1832 | Attentat à la voiture piégée | Conflit | **Gardé** (score plein) |
| 1833 | Engin explosif en bord de route | Conflit | **Gardé** (score plein) |
| 184 | Utilisation de boucliers humains | Conflit | **Gardé** (score plein) |
| 185 | Tentative d'assassinat | Ambigu | Retiré |
| 186 | Assassinat | Ambigu | Retiré |
| **19** | **Combat** | | **Famille gardée** |
| 190 | Usage de la force militaire conventionnelle, sans précision | Ambigu | Gardé, score réduit |
| 191 | Blocus, restriction de mouvement | Conflit | Gardé (score plein) |
| 192 | Occupation de territoire | Conflit | Gardé (score plein) |
| 193 | Combat aux armes légères | Ambigu | Gardé, score réduit |
| 194 | Combat à l'artillerie et aux chars | Conflit | Gardé (score plein) |
| 195 | Frappes aériennes | Conflit | Gardé (score plein) |
| 196 | Violation de cessez-le-feu | Conflit | Gardé (score plein) |
| **20** | **Violence de masse non conventionnelle** | | **Famille gardée** |
| 200 | Violence de masse, sans précision | Conflit | Gardé (score plein) |
| 201 | Expulsion massive | Conflit | Gardé (score plein) |
| 202 | Massacres | Conflit | Gardé (score plein) |
| 203 | Nettoyage ethnique | Conflit | Gardé (score plein) |
| 204 | Armes de destruction massive, sans précision | Conflit | Gardé (score plein) |
| 2041 | Armes chimiques, biologiques ou radiologiques | Conflit | Gardé (score plein) |
| 2042 | Explosion nucléaire | Conflit | Gardé (score plein) |

La colonne « Plutôt » est une appréciation pour le projet, pas une information de GDELT.

**Règles retenues** :
- **Tout ce qui relève du fait divers est retiré.** C'est un filtre strict, appliqué avant le calcul du score.
- **Les codes ambigus gardés (190, 193) reçoivent un score plus faible** que les codes de conflit (voir le score plus bas).
- La famille 18 est retirée, sauf les attentats (183x), les boucliers humains (184) et **toute agression commise par ou contre un acteur armé** (`MIL`, `REB`, `INS`…). Le calibrage manuel a montré qu'une frappe de l'armée birmane sur une clinique était codée 182 « agression physique ».

---

## Table Mentions (`*.mentions.CSV.zip`)

GDELT publie un deuxième fichier toutes les 15 minutes : une ligne par **article qui mentionne un événement**, même plusieurs jours après. C'est la seule façon de savoir si un événement continue d'être couvert, et donc de calculer un vrai `source_count`.

| N° | Variable | Sens |
|---|---|---|
| 1 | `GlobalEventID` | Événement mentionné (lien avec la colonne 1 des événements) |
| 2 | `EventTimeDate` | Quand l'événement a été vu la première fois (= son `DATEADDED`) |
| 3 | `MentionTimeDate` | Quand cette mention a été vue |
| 4 | `MentionType` | 1 web, 2 citation seule, 3 CORE, 4 DTIC, 5 JSTOR, 6 source non textuelle (TV) |
| 5 | `MentionSourceName` | Nom lisible de la source (ex. nom de domaine) |
| 6 | `MentionIdentifier` | Adresse de l'article |
| 7 | `SentenceID` | Numéro de la phrase où l'événement apparaît (1 = première phrase) |
| 8-10 | `Actor1CharOffset`, `Actor2CharOffset`, `ActionCharOffset` | Position dans le texte |
| 11 | `InRawText` | 1 si l'événement est dans le texte d'origine, 0 s'il a fallu le reformuler |
| 12 | `Confidence` | **Confiance dans l'extraction**, de 10 à 100 % |
| 13 | `MentionDocLen` | Longueur de l'article : un article long qui cite l'événement en passant est moins fiable |
| 14 | `MentionDocTone` | Tonalité de cet article |
| 15 | `MentionDocTranslationInfo` | Langue d'origine si l'article a été traduit automatiquement |
| 16 | `Extras` | Réservé, vide |

Les numéros de colonne de cette table sont déduits de l'ordre du codebook. Les vérifier sur un vrai fichier avant de coder.

---

## Correspondance avec les variables du projet

| Variable du projet | Colonne GDELT | Remarque |
|---|---|---|
| `event_id` | 1 `GlobalEventID` | |
| `date_event` | 2 `Day` | Date supposée des faits |
| `date_detection` | 60 `DATEADDED` | UTC |
| `cameo_code` | 27 `EventCode` | À lire comme du texte |
| `latitude`, `longitude` | 57, 58 | Lieu de l'action |
| `geo_precision` | 52 `ActionGeo_Type` | 1 et 5 = centre du pays ou de la région |
| `source_url` | 61 `SOURCEURL` | |
| `source_count` | 33 `NumSources`, puis table Mentions | `NumSources` seul est figé au premier quart d'heure |
| `pays` | 54 `ActionGeo_CountryCode` | FIPS, à convertir en ISO |
| `acteur1_type`, `acteur2_type` | 13, 23 | Filtre des faits divers |
| `validation_status`, `validated_at` | — | Calculés par le contrôle qualité |

## Ce que montre l'exemple

- **Article hors sujet** : il parle du prix du pétrole, et l'affrontement au Yémen n'est qu'une mention secondaire (`IsRootEvent = 0`).
- **10 mentions mais une seule source** : un seul média le cite pour l'instant.
- **Gravité maximale** (Goldstein -10), simplement parce que le code 190 vaut toujours -10, alors que les acteurs sont la police (`COP`).
- **Code pays FIPS `YM`**, alors que l'acteur 2 est en `YEM`.

---

## Colonnes retenues pour le nettoyage

Sur les 61 colonnes, le projet n'en garde que 44 (liste dans `python/gdelt_schema.py`, `COLONNES_UTILES`). Les autres (dates en double, ethnie, religion, `NumMentions`…) sont ignorées.

| Groupe | Colonnes gardées |
|---|---|
| Identifiant et date | 1 `GlobalEventID`, 2 `Day` |
| Acteur 1 | 6 `Actor1Code`, 7 `Actor1Name`, 8 `Actor1CountryCode`, 9 `Actor1KnownGroupCode`, 13-15 `Actor1Type1Code` à `Type3Code` |
| Acteur 2 | 18 `Actor2CountryCode`, 19 `Actor2KnownGroupCode`, 23-25 `Actor2Type1Code` à `Type3Code` |
| Action | 26 `IsRootEvent`, 27 `EventCode`, 28 `EventBaseCode`, 29 `EventRootCode`, 30 `QuadClass`, 31 `GoldsteinScale`, 33 `NumSources`, 34 `NumArticles`, 35 `AvgTone` |
| Lieu de l'action | 52 `ActionGeo_Type` à 58 `ActionGeo_Long` |
| Lieux des acteurs (relocalisation) | 36-42 `Actor1Geo_Type` à `Actor1Geo_Long` (sauf 40 `ADM2Code`), 44-50 `Actor2Geo_*` (même chose) |
| Détection et source | 60 `DATEADDED`, 61 `SOURCEURL` |

## Synthèse des modifications pour le nettoyage

Les décisions ci-dessous ont été mesurées sur un fichier réel (`20261020213000.export.CSV` : 1 394 événements, dont 69 combats ou violences de masse localisés).

| Annotation | Mesure | Décision |
|---|---|---|
| Enregistrer les noms de colonnes dans un script Python, relu à chaque exécution | — | Créer `python/gdelt_schema.py` (voir plus bas) |
| Retirer l'agression (famille 18) | 31 % des événements de conflit localisés sont de la famille 18 | Retirer 18, sauf 183x (attentats) et 184 (boucliers humains) |
| Retirer tout ce qui relève du fait divers | — | Filtre strict sur les codes « Fait divers » (voir la table des codes) |
| Score plus faible pour les codes ambigus | — | 190 et 193 valent la moitié d'un code de conflit dans le score |
| Goldstein : « on veut un gros impact » | 67 des 69 combats ont -10, les 2 autres -9,5 | Condition toujours remplie dès qu'on garde 19 et 20. Goldstein **ne départage pas** les événements : il n'entre pas dans le score |
| `NumSources > 2` | 1 382 événements sur 1 394 ont `NumSources = 1`, et **aucun** combat n'a plus de 2 sources | Seuil inapplicable, car le champ est figé au premier quart d'heure. Compter les sources avec la **table Mentions** sur 48 h |
| `NumArticles > 2` | 41 combats sur 69 passent | Utilisé comme composante du score, pas comme filtre strict |
| Écarter les faits anciens (`date_event` éloignée de `date_detection`), remarque du SKILL.md | Écart nul pour les 69 combats de ce fichier, mais des écarts d'un mois ont été vus ailleurs | Ne pas supprimer : appliquer un **malus** dans le score, annulé si la zone est en conflit actif (cas de l'Ukraine) |

### Le fichier `python/gdelt_schema.py`

Ce fichier contient les noms officiels des colonnes. Chaque exécution s'en sert pour nommer les colonnes des fichiers bruts, qui n'ont pas d'en-tête. C'est la référence unique : aucun autre script ne doit utiliser un numéro de colonne en dur.

```python
"""Noms des colonnes GDELT 2.0, d'après le GDELT Event Codebook V2.0."""

# 61 colonnes du fichier export.CSV, dans l'ordre
COLONNES_EVENTS = [
    "GlobalEventID", "Day", "MonthYear", "Year", "FractionDate",
    "Actor1Code", "Actor1Name", "Actor1CountryCode", "Actor1KnownGroupCode",
    # ... (liste complète des 61 noms, sections 1 à 6)
    "DATEADDED", "SOURCEURL",
]

# Colonnes gardées après le nettoyage (voir « Colonnes retenues »)
COLONNES_UTILES = ["GlobalEventID", "Day", "Actor1Code", ...]

# Tables de codes officielles, téléchargées par scripts/01_recuperer.sh dans data/ref/
TABLES_CAMEO = {
    "type": "https://www.gdeltproject.org/data/lookups/CAMEO.type.txt",
    "eventcodes": "https://www.gdeltproject.org/data/lookups/CAMEO.eventcodes.txt",
    "knowngroup": "https://www.gdeltproject.org/data/lookups/CAMEO.knowngroup.txt",
}
```

- Utilisation : `pd.read_csv(fichier, sep="\t", header=None, names=COLONNES_EVENTS, dtype=str)`. Le `dtype=str` évite que pandas transforme `010` en `10`.
- Contrôle à chaque exécution : si un fichier n'a pas exactement 61 colonnes, arrêter avec un message clair. Ce cas signale que GDELT a changé son format.

---

## Filtres sur la source et relocalisation

Ajoutés le 04/11/2026 dans `python/regles.py` (fonction `nettoyer`). Mesures et évaluation dans [analyse_gdelt.md](analyse_gdelt.md), section « Filtres du 4 novembre ».

### Blogs et tribunes (`est_blog`)

Un blog ou une tribune donne un avis : ce n'est pas un compte rendu de faits. Sont retirés :
- les plateformes de blog : blogspot, wordpress, substack, medium, tumblr, livejournal, over-blog, ou un domaine en `blog.` ;
- les adresses dont le chemin contient `/blog/`, `/blogs/`, `/column(s)/`, `/columnist(s)/`, `/commentary/`, `/editorial(s)/`, `/op-ed/` ;
- les pages de liste `/tag/` et `/tags/`.

Ne sont **pas** retirés :
- les **live-blogs** des médias (`live-blog`, `liveblog`), qui sont des fils d'actualité, par exemple sur Gaza ;
- les rubriques `/category/` : certains médias y rangent leurs articles (`/category/world/`). C'était le cas de la frappe en Birmanie de l'échantillon ;
- les rubriques `/opinion/` : elles mêlent faits et avis, et une tribune sur la guerre en Ukraine y était jugée pertinente.

### Criminalité locale et faits divers (`est_crime_local`)

Un article est retiré si son titre (lu dans l'adresse) contient un mot de **criminalité** et **aucun** mot de **conflit armé**.
- **Criminalité** : plead, guilty, sexual, rape, porn, abuse, murder, homicide, stabbing, robbery, arrest, charged, sentenced, jail, prison, court, trial, suspect, sheriff, deputy, gang, cartel, drug, trafficking, kidnap, domestic, crash, accident, obituary…
- **Conflit armé (protège l'article)** : war, military, army, troops, soldier, airstrike, missile, drone, rebel, militant, insurgent, jihad, terror, ceasefire, shelling, bomb, IDF, Hamas, Hezbollah, Houthi, ISIS, ISWAP, Boko Haram, al-Shabaab, RSF, junta, militia, invasion, frontline, offensive, occupation, Gaza, Ukraine, genocide, massacre, coup, armed.

Exemples retirés : « Mexican cops search for child porn in storage unit… », « Cape Breton man pleads not guilty to sexually assaulting… », « St. Paul man charged in Green Line shooting ».

Les listes complètes sont dans `regles.py` (`MOTS_CRIME`, `MOTS_CONFLIT_ARME`).

### Relocalisation (`localiser`, `relocaliser`)

GDELT place souvent un événement là où il est **commenté**, pas là où il **se produit**. Exemple : « Iran's army claims it shot down US drone over southern Iran » est situé à Washington.

**Règle** : si le lieu de l'action est aux États-Unis et qu'un acteur est d'un autre pays, l'événement est déplacé :
1. vers le **lieu de cet acteur cité dans l'article** (colonnes `Actor1Geo_*`, `Actor2Geo_*`), s'il est hors des États-Unis ;
2. sinon vers le **centre du pays de l'acteur**, lu dans [ref/pays.csv](../ref/pays.csv), avec la précision « pays » (type 1).

L'événement relocalisé porte le champ `lieu_corrige = 1`.

**Table `ref/pays.csv`** : code CAMEO de l'acteur (3 lettres), code FIPS du lieu (2 lettres), nom, centre. Elle est construite à partir des données par `python/construire_ref_pays.py` : pour chaque code CAMEO, on prend le code FIPS le plus fréquent parmi les lieux de cet acteur. Elle contient 199 pays. Deux cas particuliers : la Palestine (PSE) est rattachée au centre d'Israël ; la RDC (COD) est bien rattachée à CG.

---

## Score de pertinence pour garder ou écarter un événement

### Pourquoi un score plutôt que des filtres

Une suite de filtres stricts (« acteur armé **et** plus de 2 articles **et** événement principal… ») élimine trop de cas : un seul critère manquant suffit à rejeter un vrai conflit. Par exemple, un bombardement en Ukraine peut être raconté dans un article qui n'en parle qu'au 3e paragraphe.

Un **score** additionne plusieurs indices : un événement faible sur un critère peut être compensé par les autres. Le seuil se règle ensuite à partir d'exemples vérifiés à la main.

Avant le score, trois filtres stricts écartent les cas évidents, puis les événements mal placés sont relocalisés (voir la section suivante) :
1. codes de faits divers (famille 18, sauf attentats, boucliers humains et agressions par ou contre un acteur armé) ;
2. blogs, tribunes et éditoriaux ;
3. criminalité locale repérée dans le titre.

### Composantes (score sur 100)

| Composante | Poids | Variables | Calcul (valeur entre 0 et 1) |
|---|---|---|---|
| **Acteurs** | 30 | 8, 9, 13-15, 18, 19, 23-25 | 1 si un acteur est armé (`MIL`, `REB`, `INS`, `SEP`, `UAF`, `IMG`) ; 0,7 si deux pays différents sans type (ex. RUSSIA contre UKRAINE) ; 0,5 si `GOV`, `SPY`, `OPP`, `PKO` ou groupe connu ; 0,2 pour les autres rôles (presse, justice, éducation…) ; 0 si seulement `COP`, `CRM`, `CVL` ou vide |
| **Type d'action** | 20 | 27 `EventCode` | 1 pour les codes « Conflit » (183x, 184, 191, 192, 194-196, 20x) ; **0,5 pour les codes ambigus** (190, 193) |
| **Couverture** | 20 | 34 `NumArticles`, puis table Mentions | Au début : `min(log(1 + articles) / log(11), 1)`, soit 1 à partir de 10 articles. Avec la table Mentions : `min(sources distinctes en 48 h / 5, 1)` |
| **Importance dans l'article** | 10 | Plus tard : `Confidence` (Mentions) | **0,5 pour tous** : `IsRootEvent` ne distingue pas les conflits (voir [analyse_gdelt.md](analyse_gdelt.md)). Avec Mentions : confiance moyenne / 100 |
| **Précision du lieu** | 10 | 52 `ActionGeo_Type` | 1 pour une ville hors US (4), 0,6 pour une région hors US (5), 0,5 pour le centre d'un pays (1), **0 pour un état ou une ville des États-Unis (2, 3)**, surtout des faits divers |
| **Zone de conflit actif** | 10 | 54, 55, historique 30 jours | Part des 30 derniers jours où la région (`ADM1`) a eu au moins un **combat net** : acteur armé avec un code de conflit ou 190, ou deux pays avec un code de conflit (pas 190) ; ville ou région précise, hors États-Unis. Zone active au-delà de 30 % des jours |
| **Malus d'ancienneté** | −15 | 2 `Day`, 60 `DATEADDED` | −15 si l'écart dépasse 7 jours **et** que la zone n'est pas active, sinon 0 |

**Exclues du score :**
- `GoldsteinScale` : redondant avec le code d'action, presque toujours -10.
- `NumSources` seul : presque toujours 1 au premier quart d'heure.
- `IsRootEvent` : les événements principaux ne sont pas plus souvent des conflits (20 % contre 28 % pour les secondaires).
- `AvgTone` : à tester plus tard. La tonalité d'un article sur l'économie ne dit rien de la gravité du conflit qu'il cite.

### De la note à la décision

| Score | Décision | `validation_status` |
|---|---|---|
| 50 ou plus | Gardé et affiché | `corrobore` |
| 40 à 49 | Gardé, masqué par défaut, réévalué plus tard avec la table Mentions | `non_verifie` |
| Moins de 40 | Écarté | `rejete` |
| Retrouvé dans ACLED ou UCDP | Gardé et affiché, quel que soit le score | `confirme` |

Le seuil d'affichage est passé de 60 à 50 après le calibrage manuel (voir [analyse_gdelt.md](analyse_gdelt.md), « Calibrage manuel ») : c'est le meilleur équilibre entre précision et rappel. Avec les filtres du 4 novembre, la précision est de 56 % et le rappel de 79 % (54 % et 79 % lors du calibrage du 3 novembre, avant ces filtres). Au-delà de 60, l'événement peut être signalé comme « haute confiance ».

Exemple avec la ligne du Yémen (acteur 1 `GOVCOP` : gouvernement et police ; acteur 2 `YEMCOP` : police ; code 190, 10 articles, ville), calculé par `python/regles.py` :

| Composante | Calcul | Points |
|---|---|---|
| Acteurs (catégorie « État », à cause de `GOV`) | 0,5 × 30 | 15 |
| Action | 0,5 × 20 | 10 |
| Couverture | 1 × 20 | 20 |
| Importance | 0,5 × 10 | 5 |
| Lieu | 1 × 10 | 10 |
| Zone (selon l'historique, par exemple) | 0,8 × 10 | 8 |
| **Total** | | **68** |

Avec 68 sur 100, l'événement serait `corrobore` et affiché, alors que l'article parle du prix du pétrole. Ce cas montre deux limites : une police gouvernementale (`GOVCOP`) compte comme un acteur d'État, et le score ne lit pas le sujet de l'article. **Point à surveiller** : traiter `GOV` + `COP` sans autre type comme de la police, et utiliser la table Mentions (confiance d'extraction) pour pénaliser les mentions secondaires.

### Mise en œuvre

- Le calcul se fait dans `python/controle_qualite.py`. Les **poids et seuils** sont regroupés en haut du fichier (ou dans `python/config.py`), pour être réglés sans toucher au code.
- On garde **une colonne par composante** (`score_acteurs`, `score_action`…) en plus du score total. Chaque décision peut ainsi être expliquée dans le rapport qualité et dans la popup de la carte.
- Le score est **recalculé** à chaque passage pour les événements des dernières 48 h, car la couverture augmente avec la table Mentions. `validated_at` est mis à jour à chaque fois.

### Calibrage (à faire avant de figer les poids)

1. Tirer au hasard 100 événements avec une graine fixe : `python3 python/echantillon_calibrage.py DOSSIER_ZIP calibrage/echantillon_100.csv`. Fait, avec la graine 42 ; le résultat classé est dans `calibrage/echantillon_100_annote.csv`.
2. Les classer à la main en « conflit » ou « fait divers / hors sujet », en lisant l'article. Fait : `calibrage/echantillon_100_annote.csv`, colonnes `Opinion` et `opinion_revisee`.
3. Calculer le score de chacun, puis choisir le seuil qui garde le plus de vrais conflits avec le moins de faits divers (précision et rappel). Fait : `python3 python/evaluer_calibrage.py calibrage/echantillon_100_annote.csv data/calibrage/brut data/analyse/recent`.
4. Noter les poids, le seuil et les résultats dans le rapport. Refaire l'exercice si les filtres changent.

---

## Prochaines étapes

> L'analyse des 200 fichiers et la comparaison sur 24 mois sont faites : voir [analyse_gdelt.md](analyse_gdelt.md). Les règles ci-dessus en tiennent compte.

- Récupérer au moins 200 fichiers publiés par GDELT, puis les analyser pour construire des règles et un code de nettoyage robustes.
- Étudier les conflits importants (se répètent-ils dans le temps et l'espace ?) et les variables ou valeurs à prendre en compte dans les règles.
- Écrire les étapes et le récapitulatif de cette analyse dans un fichier Markdown.
- Si les données sont disponibles, faire une deuxième analyse comparative avec un fichier par mois sur les deux dernières années.
