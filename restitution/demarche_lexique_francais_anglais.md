# Démarche : traduire en français tous les termes anglais de la carte

**Date** : 2026-11-18, mis à jour le 2026-12-11 | **Statut** : **pays faits** (voir §6) ; **matières faites** (75 sur 75 validées, [§47](1-preparation/README.md)) ; unités et descriptions de prix : lignes en attente de validation ([§54](1-preparation/README.md))

Les textes de l'interface sont déjà en français. Les termes anglais viennent des **données** : fichiers USGS et Banque mondiale, recopiés par `python/preparer.py` dans `data/mp.json`.

## 1. Inventaire (relevé le 2026-11-18 sur `data/mp.json` servi par la carte)

| Catégorie | Nombre | Exemple | Où le texte est produit | Référence pour traduire |
|---|---|---|---|---|
| Noms de pays | 112 | United States of America | clés de `mp.json`, affichées par `carte_mp.js:61-69` | **déjà dans le projet** : champ `NAME_FR` de `data/brut/pays.geojson` (Natural Earth) pour 111 pays ; 1 à ajouter à la main (`Bahrain`) |
| Noms de matières | 75 | Asbestos, Bromine, Feldspar And Nepheline Syenite | `lexique_fr.csv`, lu par `preparer.py` (le dictionnaire `NOMS_FR` a disparu le 2026-12-06) | **fait** : 75 lignes validées ; 18 noms identiques en français et en anglais (Cobalt, Zinc…) |
| Unités | 20 | thousand metric tons, dollars per troy ounce | `preparer.py:146-157` | conventions françaises (tonne, once troy…) à valider |
| Libellés de production | 24 | Mine production, Smelter production | `preparer.py:157` (`detail`) | glossaire à valider |
| Descriptions de prix USGS | 52 | Price, annual average unit value… | `preparer.py:153` (`source`) | à traduire ou à remplacer par une formule courte |

Les 43 noms affichés en anglais (une partie s'écrit pareil en français, à confirmer lors de la validation) : Arsenic, Asbestos, Bauxite, Beryllium, Bismuth, Bromine, Cadmium, Clays, Cobalt, Diatomite, Feldspar And Nepheline Syenite, Gallium, Garnet (Industrial), Gemstones, Gypsum, Indium, Iodine, Iron Oxide Pigments, Kyanite And Related Minerals, Lime, Lithium, Magnesium Compounds, Mica (Natural), Nickel, Nitrogen (Fixed)—Ammonia, Palladium, Peat, Perlite, Pumice And Pumicite, Rhenium, Sand And Gravel (Industrial), Selenium, Soda Ash, Strontium, Talc And Pyrophyllite, Tellurium, Titanium Sponge Metal, Vanadium, Vermiculite, Wollastonite, Zeolites (Natural), Zinc, Zirconium.

## 2. Principes

- **Un seul lexique, relu une fois** : `matieres_premieres/lexique_fr.csv`, colonnes `categorie;anglais;francais;valide`. Format CSV, modifiable dans un tableur.
- **Traduire l'affichage, jamais les clés** : les noms anglais servent à relier les données aux formes des pays (`m.pays[f.properties.NAME]`). Les traduire casserait la carte.
- **Terme manquant = terme anglais conservé et signalé** : la préparation affiche la liste des termes sans traduction ; un test automatique échoue s'il en reste.

## 3. Étapes

1. **Extraire** les termes dans un squelette de lexique (colonne `francais` vide), par une commande sur `mp.json` et `pays.geojson`.
2. **Remplir automatiquement** les 111 pays depuis `NAME_FR` ; ajouter `Bahrain` → `Bahreïn`.
3. **Proposer** les traductions des matières, unités et libellés (colonne `valide` vide), puis **valider** avec la référence choisie (cours, glossaire minéral). Seules les lignes validées sont appliquées.
   - **Quand deux termes français existent pour un même mot** (par exemple baryte et barytine), s'arrêter et chercher la distinction avant de choisir : lequel désigne le minéral naturel, lequel le composé chimique, lequel est d'usage dans les sources du domaine. Noter dans la colonne `source` le terme retenu, l'autre terme et la raison. Cas décidé le 2026-12-06 : **Barytine** pour le minéral naturel (la baryte désigne le composé chimique) ; distinction indiquée par l'utilisateur, source de référence à citer.
4. **Appliquer** :
   - `preparer.py` lit le lexique et traduit `nom`, `detail`, `unite`, `reserves_unite` et `prix.unite` ; il ajoute à chaque pays un nom affiché (`nom_fr`) sans toucher à la clé.
   - `carte_mp.js` affiche `nom_fr` dans les fenêtres des pays et le tableau des premiers producteurs ; les pays sans données utilisent `NAME_FR` du fichier des frontières.
   - Descriptions de prix USGS : formule courte « USGS, prix annuel moyen » plus l'unité traduite (recommandé), ou traduction des 52 textes.
5. **Contrôler** :
   - test automatique : chaque terme rencontré a une traduction validée ;
   - comptages avant et après : 112 pays, 75 matières, 20 unités, 24 libellés ;
   - vérification dans le navigateur : liste des matières, fiche, fenêtres des pays, tableau, légende.
6. **Maintenir** : à chaque nouvelle publication USGS ou Banque mondiale, la préparation signale les termes nouveaux, à ajouter au lexique.

## 4. Décisions à prendre

- Référence pour les noms de matières : document de cours, glossaire du BRGM (service géologique français) ou autre.
- Descriptions de prix : formule courte (recommandé) ou traduction complète des 52 textes.
- Qui valide la colonne `francais`.

## 5. Commandes d'inventaire

```bash
curl -s http://127.0.0.1:8001/data/mp.json -o /tmp/mp.json
curl -s http://127.0.0.1:8001/data/brut/pays.geojson -o /tmp/pays.geojson
python3 -c "
import json
d = json.load(open('/tmp/mp.json', encoding='utf-8'))['matieres']
fr = {f['properties']['NAME']: f['properties']['NAME_FR'] for f in json.load(open('/tmp/pays.geojson', encoding='utf-8'))['features']}
pays = sorted({p for m in d.values() for p in m['pays']})
print(len(pays), 'pays ;', sum(p in fr for p in pays), 'avec NAME_FR ; sans :', [p for p in pays if p not in fr])
print(sum(k == m['nom'] for k, m in d.items()), 'matières affichées sous leur nom anglais')
"
```
Résultat du 2026-11-18 : 112 pays, 111 avec `NAME_FR`, sans : `['Bahrain']` ; 43 matières sous leur nom anglais.

## 6. Pays : réalisé le 2026-12-05

- **Lexique** : [`matieres_premieres/lexique_fr.csv`](../matieres_premieres/lexique_fr.csv), colonnes `categorie;anglais;francais;valide;source` (colonne `source` ajoutée pour tracer la référence de chaque ligne). 233 lignes : 114 pays, 75 matières, 20 unités, 24 libellés ; seuls les pays sont remplis.
- **114 pays et non 112** : le lexique couvre tous les pays du fichier USGS (copie `secours/`), y compris 2 qui ne figurent que dans des détails ou des réserves non retenus par la carte ; une nouvelle préparation ne fera donc pas apparaître de pays sans traduction.
- **Source** : 113 pays depuis `NAME_FR` de Natural Earth, marqués validés (`valide=oui`, référence choisie au §1) ; `Bahrain` → `Bahreïn` ajouté à la main.
- **Application** : `python/preparer.py` lit le lexique (lignes validées seulement) et ajoute `nom_fr` à chaque pays, sans changer la clé ; un pays sans traduction validée garde son nom anglais et est signalé (« ATTENTION : pays sans traduction validée ») — c'est le contrôle de maintenance. `carte_mp.js` affiche `nom_fr` dans l'infobulle, la fenêtre et le tableau des premiers producteurs ; un pays sans données utilise `NAME_FR` des frontières.
- **Contrôles** : avant / après la préparation, 75 matières, 112 pays, 814 lignes pays, aucune autre valeur modifiée ; `tests/test_lexique.py` (5 tests : format du fichier, chaque pays du fichier USGS traduit et validé, application des seules lignes validées, terme manquant signalé, lexique absent) ; 109 tests au total, 1 ignoré. Navigateur : tableau du cuivre (Chili, République démocratique du Congo, Pérou…), infobulles et fenêtres en français.
- **À trancher** : `China` → « République populaire de Chine » (texte de Natural Earth), long dans le tableau ; « Chine » serait plus court (modifier la ligne du lexique).

## Annexe — unités et libellés à traduire (sortie de la commande d'inventaire)

Unités (20) : ` thousands of carats` · `$/dmtu` · `$/mt` · `$/troy oz` · `cents per pound` · `dollars per dry metric ton unit` · `dollars per kilogram` · `dollars per metric ton` · `dollars per pound` · `dollars per short ton` · `dollars per ton` · `dollars per troy ounce` · `index` · `kilograms` · `metric tons` · `million carats` · `million cubic meters` · `million metric tons` · `thousand metric dry tons` · `thousand metric tons`

Libellés de production (24) : Alumina, refinery production · Bauxite, mine production · Cement production · Ferrosilicon · Helium Production · Mica (Scrap and flake): production · Mine production · Mine production: Bentonite · Mine production: Ilmenite · Mine production: Natural · Mine production: Palladium · Mine production: Platinum · Mine production: Usable ore · Mine production: andalusite · Pig iron · Plant production · Primary production · Production · Production (arsenic trioxide, gross weight) · Production, all forms · Refinery production · Smelter production · Titanium sponge metal production · Zirconium mineral concentrates, mine production (thousand metric tons, gross weight)
