# 1. Préparation du projet

[Restitution](../README.md) · [État des cases cochées](../avancement/README.md)

Section 1 de la consigne : CSS et JS séparés, dépendances, appel d'API, gestion des erreurs, variables d'environnement. Travail du 11 novembre 2026, branche `romane-v2`. Les numéros de paragraphe (§) se suivent d'un dossier à l'autre.

## 1. CSS dans un fichier séparé
- Le bloc `<style>` de `carte_mp.html` est déplacé dans [carte_mp.css](../../matieres_premieres/carte_mp.css) ; la page le charge par `<link rel="stylesheet">`. Aucun changement d'apparence.

## 2. Dépendances
- [requirements.txt](../../requirements.txt) créé à la racine. Il dit explicitement qu'**aucune bibliothèque externe** n'est utilisée (vérifié : tous les imports de `matieres_premieres/python/` sont de la bibliothèque standard), donne la version minimale de Python (3.8) et liste les outils système (`bash`, `curl`).
- [outils.sh](../../outils.sh) créé à la racine : fonctions `verifier_prerequis` (dit quelles commandes manquent), `trouver_python` (`python3` ou `python`, version ≥ 3.8), `port_occupe`, `charger_env`.

## 3. Appel d'API REST
- **Choix** : API Frankfurter (taux de change de la BCE), sans clé. Elle répond à une vraie lacune : les prix sont en dollars, une variation « en dollars » ne dit pas ce qu'elle vaut en euros.
- [python/api_change.py](../../matieres_premieres/python/api_change.py) : une requête par lancement (EUR pour 1 USD sur 14 mois), moyenne par mois au format des prix (`2026M10`), écriture de `data/change.json`. Délai maximal 30 s, en-tête `User-Agent` honnête.
- [carte_mp.html](../../matieres_premieres/carte_mp.html) : pour les prix en dollars de la Banque mondiale, affiche « En euros » (prix converti avec le taux du mois du prix) et « Sur un an en euros ». Le libellé des variations devient « Sur un an en dollars » pour éviter toute confusion.
- Exemple réel (données du 11/11/2026, cuivre, octobre 2026) : +35,1 % en dollars, **+40,3 % en euros**, car le dollar a gagné environ 4 % face à l'euro sur la période.
- [lancer_mp.sh](../../matieres_premieres/lancer_mp.sh) appelle `api_change.py` après la préparation des données.

## 4. Gestion des erreurs et des réponses de l'API
- Réseau coupé, code HTTP d'erreur, réponse qui n'est pas du JSON, réponse sans taux, valeurs aberrantes (texte, négatif) : tous traités, jamais d'exception qui arrête le lancement (code de sortie 2 et message sur la sortie d'erreur).
- En cas d'échec, **la dernière réponse réussie est conservée** dans `data/change.json` ; sans ancienne réponse, le fichier note `disponible: false` et la raison.
- Côté page : le fichier de taux est facultatif ; absent ou indisponible, la page affiche seulement les dollars.
- Chargement des données de la page : message explicite (« Données absentes… Lancer `bash lancer_mp.sh` ») si `mp.json` ou `pays.geojson` manque, au lieu d'une page vide.
- Scripts : [lancer_mp.sh](../../matieres_premieres/lancer_mp.sh) vérifie `curl` et Python avant de commencer, refuse de démarrer si le port est déjà pris (message et conseil), vérifie que le serveur a bien démarré, et choisit `open`, `xdg-open` ou affiche l'adresse.
- 10 tests automatisés sans réseau : [tests/test_api_change.py](../../matieres_premieres/tests/test_api_change.py) (adresse, moyennes, réponses invalides, conservation de la dernière bonne réponse, désactivation). Lancer : `cd matieres_premieres && python3 -m unittest discover -s tests`.

## 5. Variables d'environnement et secrets
- [.env.example](../../.env.example) créé : `PORT_MP`, `API_CHANGE`, `CHANGE_API_URL` (et `PORT_CONFLITS`, `HEURES`, `JOURS` pour l'autre projet). Aucune clé n'est nécessaire pour l'instant ; la section explique où mettre une clé future.
- `.env` est déjà ignoré par git ; `charger_env` le lit sans l'exécuter (pas de `source`), enlève les fins de ligne Windows, et **laisse la priorité aux variables du terminal**. Aucune variable n'est envoyée au navigateur.
- [.gitattributes](../../.gitattributes) créé : scripts et pages en fins de ligne Unix, pour qu'un clonage sous Windows ne casse pas les scripts sous Linux/macOS.

## 6. Anomalie corrigée pendant la vérification (portabilité Windows)
- Lors d'un vrai lancement sous Windows (Git Bash), `preparer.py` plantait : `UnicodeDecodeError` à la lecture de `pays.geojson` (lecture sans encodage, donc en cp1252).
- Corrections dans [python/preparer.py](../../matieres_premieres/python/preparer.py) : lecture du GeoJSON en UTF-8, écriture de `mp.json` en UTF-8 (sinon les accents seraient abîmés), console réglée en UTF-8 pour les messages.

## 7. Vérifications faites
- Tests : 10 tests de l'API de change, tous passent.
- Appel réel de l'API de change : réponse correcte (15 mois, dernier taux 0,89174 EUR/USD au 10/11/2026).
- Lancement réel de `PORT_MP=8771 bash lancer_mp.sh` sous Windows (Git Bash) : téléchargement, préparation (75 matières, 66 avec un prix, 12 mensuels), appel d'API, serveur démarré ; la page, le CSS, `mp.json` (124 Ko), `change.json` et `pays.geojson` sont servis avec le code 200. Le serveur de test a été arrêté ensuite.
- Cohérence des données : pour le cuivre, l'aluminium et l'or, les périodes de prix (`2026M10` et un an avant) trouvent bien un taux dans `change.json`.

## 8. Ce qui n'est pas vérifié
- **L'affichage dans un navigateur** du bloc « En euros » : je n'ai pas obtenu de capture exploitable. Le calcul a été contrôlé en Python avec la même formule que le JavaScript, pas dans la page.
- Linux et macOS : non testés. Les scripts ont une syntaxe Bash valide (`bash -n`) et évitent les commandes propres à un système, mais seul Windows a servi.
- Le message d'erreur « port déjà utilisé » et le comportement hors ligne n'ont pas été rejoués de bout en bout.

## 9. Hors périmètre, laissé tel quel
- Le projet `conflits/` : mes modifications de départ (API GDELT, panneau « Dans la presse ») ont été **annulées** à votre demande ; `conflits/` est identique au commit `8e71714`.
- Le dossier `site/` non suivi, laissé de la branche `deploiement-html`.

### 44. Interface de la carte : navigation et lisibilité (5 décembre 2026, commit `f9ceb60`)
- **Fait** ([carte_mp.html](../../matieres_premieres/carte_mp.html), [carte_mp.css](../../matieres_premieres/carte_mp.css), [carte_mp.js](../../matieres_premieres/carte_mp.js)) : bouton du panneau réduit à la flèche (▲/▼, libellé conservé pour les lecteurs d'écran) ; un seul monde au dézoom (tuiles sans répétition, déplacement limité aux bords, zoom minimal selon la largeur de la fenêtre) ; bouton ⌂ de recentrage ; bouton « ↺ Réinitialiser les filtres » (cuivre, production 2025) ; infobulle au survol (pays, valeur, part, rang) ; panneau redimensionnable par une poignée (souris ou flèches du clavier, de 220 px à 70 % de la fenêtre). Correction au passage : les écouteurs de la liste des matières n'étaient plus ajoutés en double après « Réessayer ».
- **Vérifié** (5/12/2026, serveur local sur un port libre, navigateur intégré) : zoom minimal 2 pour une fenêtre de 1024 px, impossible de dézoomer au-delà ; réinitialisation (Or + Réserves → Cuivre + Production) ; recentrage ; 177 formes avec infobulle ; largeur du panneau 324 → 384 px au clavier ; 104 tests.
- **Non vérifié** : glisser de la poignée à la souris ; affichage sur téléphone ; absence de répétition sur un écran plus large que 1024 px ; rendu dans le conteneur Docker local (il sert encore la version précédente ; la CI du 5/12/2026 a construit et testé l'image avec cette version, sans contrôle visuel).

### 45. Noms des pays en français (5 décembre 2026, commit `f62278d`)
- **Fait** : lexique [lexique_fr.csv](../../matieres_premieres/lexique_fr.csv) (233 lignes : 114 pays remplis depuis `NAME_FR` de Natural Earth, plus `Bahrain` → `Bahreïn` à la main ; 75 matières, 20 unités, 24 libellés extraits, à traduire) ; [preparer.py](../../matieres_premieres/python/preparer.py) ajoute `nom_fr` à chaque pays sans changer la clé et signale tout pays sans traduction validée ; `carte_mp.js` l'affiche dans l'infobulle, la fenêtre et le tableau. Démarche : [lexique](../demarche_lexique_francais_anglais.md), §6.
- **Vérifié** (5/12/2026) : avant / après la préparation, 75 matières, 112 pays, 814 lignes pays, aucune autre valeur modifiée ; [tests/test_lexique.py](../../matieres_premieres/tests/test_lexique.py), 5 tests (109 au total, 1 ignoré) ; navigateur : tableau du cuivre et infobulles en français.
- **Non vérifié** : la traduction des matières, unités et libellés (pas commencée) ; « République populaire de Chine », long dans le tableau, reste à trancher.

### 47. Noms des matières en français et suppression de `NOMS_FR` (6 décembre 2026, non commité)
- **Fait** : les 75 matières de [lexique_fr.csv](../../matieres_premieres/lexique_fr.csv) ont une traduction et une source. Sources, dans l'ordre demandé : [règlement (UE) 2024/1252](https://eur-lex.europa.eu/legal-content/FR/TXT/HTML/?uri=CELEX:32024R1252), annexe II (liste des matières critiques, lue sur EUR-Lex) ; brochure du BRGM « Les principaux minéraux industriels en France » (2018, texte extrait localement) ; Wikidata (noms français, entrées contrôlées à la main) ; ancien dictionnaire `NOMS_FR`. [preparer.py](../../matieres_premieres/python/preparer.py) lit maintenant les noms de matières dans le lexique ; `NOMS_FR` a disparu ; un terme sans traduction validée reste en anglais et est signalé (« ATTENTION : matières sans traduction validée »). « Industriel » est retiré de Diamant, Grenat, Sables et graviers (demande du 6/12/2026).
- **Décisions de l'utilisateur** (6/12/2026) : **Barytine** (minéral naturel) plutôt que « baryte » (écrit par le règlement) ; validation des 4 noms sans source externe (Chaux, Composés de magnésium, Ponce et pumicite, Éponge de titane). La distinction baryte / barytine vient de l'utilisateur, elle n'est pas sourcée. Une étape « chercher la distinction quand deux termes existent » est ajoutée à la [démarche](../demarche_lexique_francais_anglais.md).
- **Corrections de mon travail** (même jour) : « tourbe » pointait vers un feu de végétation sur Wikidata (corrigé : entrée Q184624) ; un nom de `NOMS_FR` remplacé sans source (« Titane (concentrés) ») est rétabli ; une source attribuait au règlement une distinction qu'il ne fait pas (corrigé).
- **Vérifié** (6/12/2026) : lexique, 75 matières validées sur 75 (+ 114 pays validés ; 20 unités et 24 libellés non validés) ; préparation relancée sur `data/brut` vers un fichier temporaire : 75 matières avant et après, 29 noms modifiés, 18 noms identiques au mot anglais (Cobalt, Zinc, Lithium… : liste fixée dans le test), aucune autre valeur modifiée ; 3 tests ajoutés à [test_lexique.py](../../matieres_premieres/tests/test_lexique.py) (chaque matière affichée a une traduction validée, `nom` diffère de la clé sauf ces 18 mots, `NOMS_FR` supprimé) ; 114 tests passent, 1 ignoré.
- **Non vérifié** : IATE n'a pas été consulté ; le BRGM n'a servi que pour 6 termes (les mémentos de barytine, vermiculite et wollastonite ne sont connus que par leur titre) ; « Chaux », « Composés de magnésium », « Ponce et pumicite », « Éponge de titane » n'ont pas de source externe ; ni les unités ni les libellés ne sont traduits ; « République populaire de Chine » reste à trancher.

### 48. Noms des pays écrits sur la carte (6 décembre 2026, non commité)
- **Fait** ([carte_mp.js](../../matieres_premieres/carte_mp.js), [carte_mp.html](../../matieres_premieres/carte_mp.html), [carte_mp.css](../../matieres_premieres/carte_mp.css)) : le nom français de chaque pays s'écrit au centre de son plus grand morceau, avec un halo blanc, sans gêner l'infobulle ni le clic ; un nom n'apparaît que si le pays est assez grand à l'écran (les petits pays s'affichent en zoomant) ; case « Noms des pays sur la carte » dans le panneau, cochée par défaut, réaffichée par « Réinitialiser les filtres ». Les noms viennent du lexique (`nom_fr`), sinon de `NAME_FR` des frontières.
- **Pourquoi** : la carte n'écrivait aucun nom (ils n'apparaissaient qu'au survol et dans le tableau).
- **Corrigé le même jour** ([§50](#50-carte--fond-opaque-noms-en-majuscules-dans-les-frontières-légende-6-décembre-2026-non-commité), [§52](#52-noms-de-pays-longs--retour-à-la-ligne-6-décembre-2026-non-commité)) : le halo blanc a été supprimé, la case s'appelle « Noms des pays et des mers », le bouton « Réinitialiser les filtres » n'existe plus, les noms sont en majuscules et tiennent dans le contour du pays.
- **Vérifié** (6/12/2026, serveur local sur le port 8002, navigateur intégré) : noms visibles à trois niveaux de zoom (monde, Europe, Afrique), aucune erreur en console, case décochée : plus aucune étiquette ; un test statique ajouté à [test_serveur.py](../../matieres_premieres/tests/test_serveur.py) ; 114 tests passent.
- **Non vérifié** : rendu sur petit écran et avec beaucoup d'étiquettes en zoom fort ; chevauchements (« République démocratique du Congo » et « Gabon » se touchent au zoom moyen) ; le fond Esri écrit lui-même quelques noms en anglais (« Finland », « Saudi Arabia », « Black Sea »), non modifiables ; les valeurs par défaut (tous les pays, case cochée) ont été choisies sans réponse de l'utilisateur.

### 50. Carte : fond opaque, noms en majuscules dans les frontières, légende (6 décembre 2026, non commité)
- **Fait** ([carte_mp.js](../../matieres_premieres/carte_mp.js), [carte_mp.css](../../matieres_premieres/carte_mp.css), [lexique_fr.csv](../../matieres_premieres/lexique_fr.csv)) : mer et terre dessinées en opaque pour masquer les noms anglais du fond Esri ; 29 noms d'océans et de mers en français (Natural Earth), mers visibles à partir du zoom 4 ; noms de pays en majuscules, 9 px, centrés, **affichés seulement s'ils tiennent entièrement dans le contour du pays** (largeur mesurée avec la police, test point dans le contour) ; blancs sur un pays coloré, gris foncé sinon ; aucun nom en vue du monde entier ; « Chine » au lieu de « République populaire de Chine » ; légende et infobulle « Absence de données » ; bouton « Réinitialiser les filtres » supprimé ; 44 propositions de traduction d'unités et de libellés ajoutées au lexique, **non validées** (colonne `valide` vide, donc non appliquées).
- **Pourquoi** : les tuiles Esri contiennent des noms anglais impossibles à retirer ; demandes de l'utilisateur du 6/12/2026.
- **Vérifié** (6/12/2026) : 118 tests OK (1 ignoré) ; conteneur redéployé (`./deploy.sh restart`) ; navigateur intégré sur `localhost:8001` : noms en majuscules, 9 px, dans les frontières au zoom 4 (Europe, Afrique du Nord), « Chine » dans le tableau, légende « Absence de données ».
- **Non vérifié** : la police d'Esri n'est pas identifiée avec certitude (le fond montre des majuscules sans empattement ; `Avenir Next`, puis `Segoe UI` et `Arial` en repli, sont des choix de ma part) ; rendu sur Windows, sur petit écran et à tous les niveaux de zoom ; les 44 traductions d'unités et de libellés (sans source, à valider) ; le fond Esri reste chargé (masqué), la politique de contenu et la documentation le citent encore (**corrigé en §51** : retiré partout). Le contraste du nom des mers a été relevé le même jour (ratio mesuré 3,6 → 4,97 ; noms de pays gris sur terre : 4,43, laissé tel quel pour rester proche d'Esri).

### 51. Retrait du fond de carte Esri (6 décembre 2026, non commité)
- **Fait** ([carte_mp.js](../../matieres_premieres/carte_mp.js), [carte_mp.html](../../matieres_premieres/carte_mp.html), [serveur.py](../../matieres_premieres/python/serveur.py), [nginx.conf](../../matieres_premieres/nginx.conf), [carte_mp.css](../../matieres_premieres/carte_mp.css)) : couche de tuiles Esri supprimée (mer et terre sont déjà dessinées par la page) ; `maxZoom: 10` posé sur la carte ; avis « Fond de carte non mis à jour » supprimé (sans objet) ; `https://server.arcgisonline.com` retiré de la politique de contenu (`img-src 'self' data:`), dans les trois endroits qui la répètent ; README, documentation des fichiers, guide réseau, checklist et mécanismes de repli mis à jour.
- **Pourquoi** : le fond n'était plus visible mais restait chargé (appels réseau et domaine autorisé inutiles) ; décision de l'utilisateur du 6/12/2026.
- **Vérifié** (6/12/2026) : 119 tests OK (1 ignoré), dont `test_aucun_fond_de_carte_externe` ; conteneur redéployé ; navigateur intégré : 0 tuile, une seule origine réseau (`localhost:8001`), zoom 2 à 10, aucune erreur en console, rendu identique à l'avant.
- **Non vérifié** : les comptes rendus datés de `restitution/` (par exemple `test_securite_frontend.md`, `test_erreurs_reseau.md`) citent toujours Esri, volontairement (historique) ; CI sur ce changement ; dossier `conflits/` (autre projet) non touché.

### 52. Noms de pays longs : retour à la ligne (6 décembre 2026, non commité)
- **Fait** ([carte_mp.js](../../matieres_premieres/carte_mp.js), fonction `dispositions`) : un nom qui ne tient pas sur une ligne est coupé aux espaces et après les traits d'union, sur 2, 3 puis 4 lignes ; la première disposition qui tient entièrement dans le contour est retenue. Un mot seul ne se coupe pas.
- **Pourquoi** : « République démocratique du Congo » n'apparaissait qu'à fort zoom ; demande de l'utilisateur du 6/12/2026.
- **Vérifié** (6/12/2026) : 119 tests OK (1 ignoré) ; conteneur redéployé ; navigateur intégré, RDC : nom sur 3 lignes dès le zoom 4 (avant : une ligne, seulement à partir du zoom 5), une ligne au zoom 5 et 6 (zoom 3 non contrôlé après l'animation).
- **Non vérifié** : les autres pays aux noms composés (États-Unis, Guinée-Bissau, Arabie saoudite…) ; mots seuls trop longs (Kazakhstan, Turkménistan), qui restent masqués tant que le pays est trop petit.

### 53. Corrections de traductions par l'utilisateur : 12 matières et 8 libellés (6 décembre 2026, non commité)
- **Fait** ([lexique_fr.csv](../../matieres_premieres/lexique_fr.csv)) : 12 noms de matières remplacés (par exemple « Roche phosphatée », « Pierres précieuses et fines », « Fer et acier », « Concentrés de minerais de titane ») et 8 libellés validés (par exemple « Production minière de bauxite ») ; `valide = oui`, source « validé par l'utilisateur le 2026-12-06 ». « Mine production: Natural » concerne le carbonate de sodium (Soda Ash) : le crochet `[minéral]` de la liste est remplacé par « carbonate de sodium ».
- **Corrections de décisions antérieures** : « industriel » **remis** sur Diamant, Grenat et Sables et graviers (l'utilisateur l'avait fait retirer le même jour ; choix confirmé par lui dans la conversation) ; « Ponce et pumicite » et « Éponge de titane », validés plus tôt, sont remplacés par « Pierre ponce et pumicite » et « Titane métallique spongieux (éponge de titane) ».
- **Vérifié** (6/12/2026) : 119 tests OK (1 ignoré). La liste de l'utilisateur donnait « Titanium Mineral Concentrates » sans traduction (`null`) alors que le lexique avait « Titane (concentrés) » : remplacé.
- **Non vérifié** : aucune source externe pour ces choix (décision de l'utilisateur) ; les libellés ne sont pas encore utilisés par `preparer.py` (le champ `detail` reste en anglais), donc rien ne change à l'écran pour eux ; 36 propositions (20 unités, 16 libellés) restent non validées ; les noms de matières n'ont pas été revus dans l'interface après redéploiement.
