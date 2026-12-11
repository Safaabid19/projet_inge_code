# 2. Serveur web et sécurité

[Restitution](../README.md) · [État des cases cochées](../avancement/README.md)

Section 2 de la consigne : serveur Python restreint, en-têtes de sécurité, page sans script en ligne, route `/api/change`, `nginx.conf`. Travail du 11 novembre 2026, branche `romane-v2`. Les numéros de paragraphe (§) se suivent d'un dossier à l'autre.

## Étape 2 : serveur web et sécurité

### 10. Serveur Python restreint
- [python/serveur.py](../../matieres_premieres/python/serveur.py) remplace `python3 -m http.server`, qui servait **tout** le dossier (le code Python, `.env` s'il s'y trouvait, les fichiers bruts et temporaires) sans aucun en-tête de sécurité.
- **Liste fermée de chemins** : la page (`/` et `/carte_mp.html`), `carte_mp.css`, `carte_mp.js`, `data/mp.json`, `data/change.json`, `data/brut/pays.geojson`, plus `/sante`. Tout le reste répond 404 : `.env`, `python/`, `lancer_mp.sh`, `data/brut/usgs_mcs2026.csv`, fichiers temporaires, listes de dossiers, tentatives avec `..` ou `%2e%2e`.
- Méthodes GET et HEAD seulement (POST, PUT, DELETE : 501) ; pas de version de Python dans l'en-tête `Server` ; données jamais mises en cache ; arrêt propre sur Ctrl+C et SIGTERM.
- **Écoute sur `127.0.0.1` par défaut** (la carte n'est pas visible du réseau) ; `ADRESSE=0.0.0.0` pour l'ouvrir. Sous Windows, un port déjà pris provoque une vraie erreur (sans cela, deux serveurs pouvaient se lier au même port).
- `/sante` renvoie `{"statut":"ok","donnees_presentes":…,"fichiers":{…},"age_donnees_secondes":…,"api_change":{…}}` : prêt pour un contrôle de santé Docker et pour `deploy.sh`.
- [lancer_mp.sh](../../matieres_premieres/lancer_mp.sh) démarre ce serveur (variables `PORT_MP` et `ADRESSE`).

### 11. Page : plus de script en ligne, Leaflet vérifié
- Le script de la page est déplacé dans [carte_mp.js](../../matieres_premieres/carte_mp.js) ; `carte_mp.html` n'a plus aucun script en ligne.
- **Politique de contenu** (CSP) en balise `<meta>` dans la page et en en-tête HTTP : scripts servis par la carte seulement (Leaflet compris), connexions vers le serveur seul, aucune base ni formulaire externe. Les styles en ligne restent autorisés (Leaflet et la légende posent des attributs `style`) ; c'est la seule concession.
- **Empreintes d'intégrité (SRI)** sur Leaflet 1.9.4, servi depuis `vendor/leaflet/` (empreintes identiques aux fichiers publiés sur unpkg) : un fichier modifié est refusé par le navigateur, et la carte s'affiche sans Internet.

### 12. Configuration nginx
- [nginx.conf](../../matieres_premieres/nginx.conf) : mêmes règles que le serveur Python (liste fermée, 404 par défaut, GET et HEAD seulement, mêmes en-têtes, pas de cache pour les données, `/sante`) et redirection HTTP vers HTTPS, avec les emplacements des certificats à renseigner.
- **Non testée** : nginx n'est pas installé sur cette machine. À valider avec `nginx -t` avant usage.

### 13. Tests
- [tests/test_serveur.py](../../matieres_premieres/tests/test_serveur.py) : 30 tests (au 5/12/2026) dont un **vrai serveur** sur un port libre (chemins autorisés, 404 pour tout le reste, évasions de dossier, paramètres d'URL, en-têtes, cache, `/sante`, méthodes, port occupé, donnée manquante) et des contrôles statiques de la page (aucun script en ligne, Leaflet local dont l'empreinte correspond au fichier, CSP de la page identique à celle du serveur, chaque ressource et chaque `fetch` figure dans la liste autorisée, aucun mot de type clé ou jeton dans le code de la page).
- Au total **27 tests**, tous passent, sans réseau (environ 1 seconde).

### 14. Vérifications faites
- Lancement réel de `PORT_MP=8772 bash lancer_mp.sh` sous Windows : 200 sur la page, le JS, `mp.json` et `change.json` ; 404 sur `/.env`, `/python/preparer.py` et `/data/brut/usgs_mcs2026.csv` ; 501 pour un POST ; en-têtes de sécurité présents.
- **Page ouverte dans Edge** (capture d'écran) avec la politique de contenu et les empreintes actives : la carte, la légende, le panneau de la fiche, la courbe de prix et le bloc « En euros » s'affichent (cuivre : 14 508 $/mt, 12 951,9 €/mt ; +35,1 % en dollars, +40,3 % en euros). Cela clôt la réserve de l'étape précédente sur l'affichage en euros.
- Serveur de test arrêté ensuite.

### 15. Ce qui n'est pas vérifié
- **`nginx.conf`** : jamais exécuté.
- Pas de test sous Linux ni macOS.
- La console du navigateur n'a pas été lue : seul le rendu a été regardé, donc d'éventuels avertissements de politique de contenu ne sont pas exclus.
- Le téléchargement initial à partir de zéro n'a pas été rejoué à cette étape (les fichiers étaient déjà présents) ; il l'avait été à l'étape précédente.

---

## Étape 2 (suite) : communication frontend ↔ backend et appel d'API depuis l'application

Les deux cases restantes de la section 2 : « communication frontend ↔ backend » et « appel d'API depuis l'application ».

### 16. Un vrai backend : la route `/api/change`
- Avant : le script de lancement appelait l'API une fois et écrivait un fichier, que la page lisait comme un fichier statique. Il n'y avait pas de communication entre la page et un programme.
- Maintenant : [python/serveur.py](../../matieres_premieres/python/serveur.py) expose `GET /api/change`. La page ([carte_mp.js](../../matieres_premieres/carte_mp.js)) l'appelle ; le serveur renvoie les taux EUR/USD au format JSON, avec l'âge de la donnée.
- **Pourquoi par le serveur et pas directement depuis le navigateur** : la politique de contenu n'autorise que `connect-src 'self'` (le navigateur ne peut contacter aucun autre site) ; si une API demandait un jour une clé, elle resterait côté serveur ; et le serveur peut limiter les appels. C'est le schéma habituel d'une application web avec backend.

### 17. Cache et limitation des appels (classe `Taux`)
- **Au plus un appel à l'API par heure** (`CHANGE_DUREE`, 3600 s), quel que soit le nombre de visiteurs. Les visiteurs simultanés attendent la même réponse (un verrou évite deux appels en parallèle).
- **Après un échec, pause de 5 minutes** (`CHANGE_RETARD_ECHEC`) avant de réessayer, pour ne pas marteler une API en panne.
- **En cas de panne, la dernière réponse réussie est renvoyée**, avec la mention « échec, dernière réponse conservée : … » affichée dans la fiche. Sans aucune réponse : `disponible: false` et la raison ; la page affiche « Prix en euros indisponibles » et garde les dollars.
- Une exception inattendue dans l'appel ne fait jamais tomber la page.
- La route n'accepte que GET et HEAD, sans cache navigateur (`no-store`). L'ancien chemin statique `/data/change.json` n'est plus servi (404).
- La fiche affiche maintenant la source et la date du taux : « Taux : API Frankfurter (Banque centrale européenne), dernier cours du 2026-11-10 ».

### 18. nginx
- [nginx.conf](../../matieres_premieres/nginx.conf) relaie `/api/change` vers le serveur Python (`proxy_pass http://127.0.0.1:8001`, délai de 40 s pour couvrir les 30 s de l'API externe) et sert le reste en statique. Toujours **non testé** (pas de nginx sur la machine).

### 19. Tests et vérifications
- 9 tests ajoutés (36 au total, tous passent, sans réseau, environ 1 seconde) : route servie en HTTP réel, méthodes refusées, ancien chemin en 404 ; classe `Taux` avec un faux appel d'API et une horloge simulée : un seul appel pour 5 visiteurs, nouvel appel quand la réponse est trop vieille, échec sans donnée, pause après échec puis nouvel essai, dernière bonne réponse conservée en cas de panne, exception inattendue.
- **Essai réel** : fichier de cache supprimé, serveur lancé, premier `GET /api/change` : le serveur appelle l'API Frankfurter et répond en 0,55 s ; deuxième appel en 0,2 s depuis le cache. En-têtes `no-store` et `nosniff` présents.
- **Page ouverte dans Edge** (capture d'écran) : le bloc « En euros » s'affiche, avec la ligne de source ; cuivre : +35,1 % en dollars, +40,3 % en euros.
- Serveur de test arrêté ensuite.

### 20. Ce qui n'est pas vérifié
- `nginx.conf` (y compris le relais `/api/change`) : jamais exécuté.
- Le cas « API en panne » n'a été vérifié qu'en simulation, pas en coupant vraiment le réseau.
- Le comportement avec plusieurs visiteurs en parallèle n'est testé que par la logique du verrou (appels successifs), pas par des connexions simultanées réelles.
- Linux et macOS non testés.

### 49. Les fichiers de la page sont revérifiés à chaque chargement (6 décembre 2026, non commité)
- **Fait** ([serveur.py](../../matieres_premieres/python/serveur.py)) : en-tête `Cache-Control: no-cache` sur tout ce qui n'est pas une donnée (page, styles, scripts, Leaflet) ; les données, `/api/change` et `/sante` gardent `no-store`. Le navigateur garde une copie mais redemande au serveur si elle est à jour.
- **Pourquoi** : sans consigne de cache, le navigateur intégré a gardé l'ancien `carte_mp.js` après un redéploiement (cache « heuristique » fondé sur la date du fichier), donc la nouvelle case et les noms de pays n'apparaissaient pas. Un rechargement forcé a tout corrigé. Un affichage en anglais signalé par l'utilisateur après `restart` n'a pas été reproduit : l'ancienne version en cache en est l'explication probable, pas une preuve.
- **Vérifié** (6/12/2026) : `curl` sur `carte_mp.js` après redéploiement Docker : `Cache-Control: no-cache` ; requête avec `If-Modified-Since` : HTTP 304, 0 octet, sans : HTTP 200, 16 376 octets ; données servies avec noms français (Cuivre, Chili, Pérou) ; test ajouté dans [test_serveur.py](../../matieres_premieres/tests/test_serveur.py) ; 114 tests passent.
- **Non vérifié** : [nginx.conf](../../matieres_premieres/nginx.conf) n'est pas modifié (il ne fixe que `no-store` pour les données, jamais exécuté) ; l'affichage en anglais chez l'utilisateur après un rechargement forcé.

