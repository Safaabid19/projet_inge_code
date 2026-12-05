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
