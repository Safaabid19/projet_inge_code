# Actions réalisées : projet matières premières (étapes 1 et 2)

Branche `romane-v2`, travail du 11 novembre 2026. La première partie couvre la section 1 (préparation) ; la dernière, « Étape 2 », couvre le serveur web. Périmètre : uniquement `matieres_premieres/` (le projet des conflits est mis de côté). Rien n'est commité.

Légende : voir l'état de chaque tâche dans [AVANCEMENT_DEPLOIEMENT.md](AVANCEMENT_DEPLOIEMENT.md).

## 1. CSS dans un fichier séparé
- Le bloc `<style>` de `carte_mp.html` est déplacé dans [carte_mp.css](carte_mp.css) ; la page le charge par `<link rel="stylesheet">`. Aucun changement d'apparence.

## 2. Dépendances
- [requirements.txt](../requirements.txt) créé à la racine. Il dit explicitement qu'**aucune bibliothèque externe** n'est utilisée (vérifié : tous les imports de `matieres_premieres/python/` sont de la bibliothèque standard), donne la version minimale de Python (3.8) et liste les outils système (`bash`, `curl`).
- [outils.sh](../outils.sh) créé à la racine : fonctions `verifier_prerequis` (dit quelles commandes manquent), `trouver_python` (`python3` ou `python`, version ≥ 3.8), `port_occupe`, `charger_env`.

## 3. Appel d'API REST
- **Choix** : API Frankfurter (taux de change de la BCE), sans clé. Elle répond à une vraie lacune : les prix sont en dollars, une variation « en dollars » ne dit pas ce qu'elle vaut en euros.
- [python/api_change.py](python/api_change.py) : une requête par lancement (EUR pour 1 USD sur 14 mois), moyenne par mois au format des prix (`2026M10`), écriture de `data/change.json`. Délai maximal 30 s, en-tête `User-Agent` honnête.
- [carte_mp.html](carte_mp.html) : pour les prix en dollars de la Banque mondiale, affiche « En euros » (prix converti avec le taux du mois du prix) et « Sur un an en euros ». Le libellé des variations devient « Sur un an en dollars » pour éviter toute confusion.
- Exemple réel (données du 11/11/2026, cuivre, octobre 2026) : +35,1 % en dollars, **+40,3 % en euros**, car le dollar a gagné environ 4 % face à l'euro sur la période.
- [lancer_mp.sh](lancer_mp.sh) appelle `api_change.py` après la préparation des données.

## 4. Gestion des erreurs et des réponses de l'API
- Réseau coupé, code HTTP d'erreur, réponse qui n'est pas du JSON, réponse sans taux, valeurs aberrantes (texte, négatif) : tous traités, jamais d'exception qui arrête le lancement (code de sortie 2 et message sur la sortie d'erreur).
- En cas d'échec, **la dernière réponse réussie est conservée** dans `data/change.json` ; sans ancienne réponse, le fichier note `disponible: false` et la raison.
- Côté page : le fichier de taux est facultatif ; absent ou indisponible, la page affiche seulement les dollars.
- Chargement des données de la page : message explicite (« Données absentes… Lancer `bash lancer_mp.sh` ») si `mp.json` ou `pays.geojson` manque, au lieu d'une page vide.
- Scripts : [lancer_mp.sh](lancer_mp.sh) vérifie `curl` et Python avant de commencer, refuse de démarrer si le port est déjà pris (message et conseil), vérifie que le serveur a bien démarré, et choisit `open`, `xdg-open` ou affiche l'adresse.
- 10 tests automatisés sans réseau : [tests/test_api_change.py](tests/test_api_change.py) (adresse, moyennes, réponses invalides, conservation de la dernière bonne réponse, désactivation). Lancer : `cd matieres_premieres && python3 -m unittest discover -s tests`.

## 5. Variables d'environnement et secrets
- [.env.example](../.env.example) créé : `PORT_MP`, `API_CHANGE`, `CHANGE_API_URL` (et `PORT_CONFLITS`, `HEURES`, `JOURS` pour l'autre projet). Aucune clé n'est nécessaire pour l'instant ; la section explique où mettre une clé future.
- `.env` est déjà ignoré par git ; `charger_env` le lit sans l'exécuter (pas de `source`), enlève les fins de ligne Windows, et **laisse la priorité aux variables du terminal**. Aucune variable n'est envoyée au navigateur.
- [.gitattributes](../.gitattributes) créé : scripts et pages en fins de ligne Unix, pour qu'un clonage sous Windows ne casse pas les scripts sous Linux/macOS.

## 6. Anomalie corrigée pendant la vérification (portabilité Windows)
- Lors d'un vrai lancement sous Windows (Git Bash), `preparer.py` plantait : `UnicodeDecodeError` à la lecture de `pays.geojson` (lecture sans encodage, donc en cp1252).
- Corrections dans [python/preparer.py](python/preparer.py) : lecture du GeoJSON en UTF-8, écriture de `mp.json` en UTF-8 (sinon les accents seraient abîmés), console réglée en UTF-8 pour les messages.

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

---

# Étape 2 : serveur web et sécurité

## 10. Serveur Python restreint
- [python/serveur.py](python/serveur.py) remplace `python3 -m http.server`, qui servait **tout** le dossier (le code Python, `.env` s'il s'y trouvait, les fichiers bruts et temporaires) sans aucun en-tête de sécurité.
- **Liste fermée de chemins** : la page (`/` et `/carte_mp.html`), `carte_mp.css`, `carte_mp.js`, `data/mp.json`, `data/change.json`, `data/brut/pays.geojson`, plus `/sante`. Tout le reste répond 404 : `.env`, `python/`, `lancer_mp.sh`, `data/brut/usgs_mcs2026.csv`, fichiers temporaires, listes de dossiers, tentatives avec `..` ou `%2e%2e`.
- Méthodes GET et HEAD seulement (POST, PUT, DELETE : 501) ; pas de version de Python dans l'en-tête `Server` ; données jamais mises en cache ; arrêt propre sur Ctrl+C et SIGTERM.
- **Écoute sur `127.0.0.1` par défaut** (la carte n'est pas visible du réseau) ; `ADRESSE=0.0.0.0` pour l'ouvrir. Sous Windows, un port déjà pris provoque une vraie erreur (sans cela, deux serveurs pouvaient se lier au même port).
- `/sante` renvoie `{"statut":"ok","donnees_presentes":…,"age_donnees_secondes":…}` : prêt pour un contrôle de santé Docker et pour `deploy.sh`.
- [lancer_mp.sh](lancer_mp.sh) démarre ce serveur (variables `PORT_MP` et `ADRESSE`).

## 11. Page : plus de script en ligne, Leaflet vérifié
- Le script de la page est déplacé dans [carte_mp.js](carte_mp.js) ; `carte_mp.html` n'a plus aucun script en ligne.
- **Politique de contenu** (CSP) en balise `<meta>` dans la page et en en-tête HTTP : scripts de la page et d'unpkg seulement, connexions vers le serveur seul, aucune base ni formulaire externe. Les styles en ligne restent autorisés (Leaflet et la légende posent des attributs `style`) ; c'est la seule concession.
- **Empreintes d'intégrité (SRI)** sur Leaflet 1.9.4 (CSS et JS, calculées sur les fichiers téléchargés d'unpkg) : un fichier modifié en route est refusé par le navigateur.

## 12. Configuration nginx
- [nginx.conf](nginx.conf) : mêmes règles que le serveur Python (liste fermée, 404 par défaut, GET et HEAD seulement, mêmes en-têtes, pas de cache pour les données, `/sante`) et redirection HTTP vers HTTPS, avec les emplacements des certificats à renseigner.
- **Non testée** : nginx n'est pas installé sur cette machine. À valider avec `nginx -t` avant usage.

## 13. Tests
- [tests/test_serveur.py](tests/test_serveur.py) : 17 tests dont un **vrai serveur** sur un port libre (chemins autorisés, 404 pour tout le reste, évasions de dossier, paramètres d'URL, en-têtes, cache, `/sante`, méthodes, port occupé, donnée manquante) et des contrôles statiques de la page (aucun script en ligne, empreinte sur toutes les ressources d'unpkg, CSP de la page identique à celle du serveur, chaque ressource et chaque `fetch` figure dans la liste autorisée, aucun mot de type clé ou jeton dans le code de la page).
- Au total **27 tests**, tous passent, sans réseau (environ 1 seconde).

## 14. Vérifications faites
- Lancement réel de `PORT_MP=8772 bash lancer_mp.sh` sous Windows : 200 sur la page, le JS, `mp.json` et `change.json` ; 404 sur `/.env`, `/python/preparer.py` et `/data/brut/usgs_mcs2026.csv` ; 501 pour un POST ; en-têtes de sécurité présents.
- **Page ouverte dans Edge** (capture d'écran) avec la politique de contenu et les empreintes actives : la carte, la légende, le panneau de la fiche, la courbe de prix et le bloc « En euros » s'affichent (cuivre : 14 508 $/mt, 12 951,9 €/mt ; +35,1 % en dollars, +40,3 % en euros). Cela clôt la réserve de l'étape précédente sur l'affichage en euros.
- Serveur de test arrêté ensuite.

## 15. Ce qui n'est pas vérifié
- **`nginx.conf`** : jamais exécuté.
- Pas de test sous Linux ni macOS.
- La console du navigateur n'a pas été lue : seul le rendu a été regardé, donc d'éventuels avertissements de politique de contenu ne sont pas exclus.
- Le téléchargement initial à partir de zéro n'a pas été rejoué à cette étape (les fichiers étaient déjà présents) ; il l'avait été à l'étape précédente.

---

# Étape 2 (suite) : communication frontend ↔ backend et appel d'API depuis l'application

Les deux cases restantes de la section 2 : « communication frontend ↔ backend » et « appel d'API depuis l'application ».

## 16. Un vrai backend : la route `/api/change`
- Avant : le script de lancement appelait l'API une fois et écrivait un fichier, que la page lisait comme un fichier statique. Il n'y avait pas de communication entre la page et un programme.
- Maintenant : [python/serveur.py](python/serveur.py) expose `GET /api/change`. La page ([carte_mp.js](carte_mp.js)) l'appelle ; le serveur renvoie les taux EUR/USD au format JSON, avec l'âge de la donnée.
- **Pourquoi par le serveur et pas directement depuis le navigateur** : la politique de contenu n'autorise que `connect-src 'self'` (le navigateur ne peut contacter aucun autre site) ; si une API demandait un jour une clé, elle resterait côté serveur ; et le serveur peut limiter les appels. C'est le schéma habituel d'une application web avec backend.

## 17. Cache et limitation des appels (classe `Taux`)
- **Au plus un appel à l'API par heure** (`CHANGE_DUREE`, 3600 s), quel que soit le nombre de visiteurs. Les visiteurs simultanés attendent la même réponse (un verrou évite deux appels en parallèle).
- **Après un échec, pause de 5 minutes** (`CHANGE_RETARD_ECHEC`) avant de réessayer, pour ne pas marteler une API en panne.
- **En cas de panne, la dernière réponse réussie est renvoyée**, avec la mention « échec, dernière réponse conservée : … » affichée dans la fiche. Sans aucune réponse : `disponible: false` et la raison ; la page affiche « Prix en euros indisponibles » et garde les dollars.
- Une exception inattendue dans l'appel ne fait jamais tomber la page.
- La route n'accepte que GET et HEAD, sans cache navigateur (`no-store`). L'ancien chemin statique `/data/change.json` n'est plus servi (404).
- La fiche affiche maintenant la source et la date du taux : « Taux : API Frankfurter (Banque centrale européenne), dernier cours du 2026-11-10 ».

## 18. nginx
- [nginx.conf](nginx.conf) relaie `/api/change` vers le serveur Python (`proxy_pass http://127.0.0.1:8001`, délai de 40 s pour couvrir les 30 s de l'API externe) et sert le reste en statique. Toujours **non testé** (pas de nginx sur la machine).

## 19. Tests et vérifications
- 9 tests ajoutés (36 au total, tous passent, sans réseau, environ 1 seconde) : route servie en HTTP réel, méthodes refusées, ancien chemin en 404 ; classe `Taux` avec un faux appel d'API et une horloge simulée : un seul appel pour 5 visiteurs, nouvel appel quand la réponse est trop vieille, échec sans donnée, pause après échec puis nouvel essai, dernière bonne réponse conservée en cas de panne, exception inattendue.
- **Essai réel** : fichier de cache supprimé, serveur lancé, premier `GET /api/change` : le serveur appelle l'API Frankfurter et répond en 0,55 s ; deuxième appel en 0,2 s depuis le cache. En-têtes `no-store` et `nosniff` présents.
- **Page ouverte dans Edge** (capture d'écran) : le bloc « En euros » s'affiche, avec la ligne de source ; cuivre : +35,1 % en dollars, +40,3 % en euros.
- Serveur de test arrêté ensuite.

## 20. Ce qui n'est pas vérifié
- `nginx.conf` (y compris le relais `/api/change`) : jamais exécuté.
- Le cas « API en panne » n'a été vérifié qu'en simulation, pas en coupant vraiment le réseau.
- Le comportement avec plusieurs visiteurs en parallèle n'est testé que par la logique du verrou (appels successifs), pas par des connexions simultanées réelles.
- Linux et macOS non testés.

---

# Étape 3 : Docker (section 3 de la consigne)

**Important : l'image n'a pas été construite ni lancée.** Docker n'est installé ni sous Windows ni via WSL sur cette machine. Tout ce qui suit est écrit, contrôlé par des tests de lecture et par une exécution locale du script d'entrée, mais pas dans un conteneur.

## 21. Fichiers créés
- [Dockerfile](../Dockerfile) : `python:3.11-slim` (multi-architecture) ; installe `curl` (utilisé par `telecharger.sh`) sans laisser de cache ; utilisateur sans privilèges (`uid 10001`) ; `pip install` seulement s'il existe une dépendance (aujourd'hui aucune) ; copie uniquement `matieres_premieres/` et `docker/` ; corrige d'éventuelles fins de ligne Windows ; `HEALTHCHECK` sur `/sante` ; `ENTRYPOINT` sur le script d'entrée.
- [docker/entrypoint.sh](../docker/entrypoint.sh) : **le serveur démarre en premier**, la préparation des données se fait en arrière-plan (téléchargement, préparation, taux de change), puis une actualisation toutes les `ACTUALISER_HEURES` (24). Le contrôle de santé répond donc sans attendre, et la page affiche « Données absentes » au lieu d'une erreur de connexion. Un échec de téléchargement ou d'API est signalé et n'arrête rien.
- [compose.yaml](../compose.yaml) : nom de fichier demandé par la consigne. Port publié sur `127.0.0.1` par défaut (`HOTE` pour ouvrir au réseau, `PORT_MP` pour changer de port), volume `donnees` pour les données, `restart: unless-stopped`, `init: true`, système de fichiers en lecture seule avec `/tmp` en mémoire, `cap_drop: ALL`, `no-new-privileges`, contrôle de santé.
- [.dockerignore](../.dockerignore) : exclut `.env`, les données, l'autre projet (`conflits/`), la page `site/` de l'autre branche, les tests, les documents et `numiqo.numbers`.
- [.gitattributes](../.gitattributes) complété (Dockerfile, compose.yaml : fins de ligne Unix) ; [.env.example](../.env.example) complété (`HOTE`, `ACTUALISER_HEURES`, `SANS_DONNEES`).

## 22. Amélioration liée
- `preparer.py` écrit maintenant `mp.json` dans un fichier temporaire puis le remplace d'un bloc : le serveur ne peut plus lire un fichier à moitié écrit pendant une actualisation en arrière-plan.

## 23. Tests et vérifications
- [tests/test_docker.py](tests/test_docker.py) : 19 tests de lecture (sans Docker) : image de base versionnée (jamais `latest`), pas de root, `HEALTHCHECK`, `COPY` de chemins existants, aucun secret copié, cache apt nettoyé, port publié et durcissement dans `compose.yaml`, aucun secret en dur, chaque variable de `compose.yaml` documentée dans `.env.example`, script d'entrée en LF avec `bash -n` valide, serveur lancé avant le travail de fond, `.dockerignore` complet. **55 tests au total, tous passent.**
- **Exécution locale du script d'entrée** (même logique que dans le conteneur, chemins adaptés) : le serveur répond sur `/sante` (200) dès la première seconde, puis la préparation (75 matières) et l'appel d'API de change se terminent en arrière-plan ; la page et `mp.json` sont servis. Processus arrêtés ensuite.

## 24. Ce qui n'est pas vérifié
- **La construction de l'image** (`docker build`) : si une commande de l'image échoue (installation de `curl`, copie, droits), je ne le sais pas.
- **Le lancement du conteneur** : droits d'écriture du volume pour l'utilisateur non root, système de fichiers en lecture seule (un programme qui écrirait ailleurs que dans `data/` ou `/tmp` échouerait), arrêt propre, `docker compose up` de bout en bout, `HEALTHCHECK`.
- Le téléchargement depuis un conteneur (réseau, certificats) et l'actualisation périodique de 24 h.
- Linux et macOS.

**Pour finir la section 3** : installer Docker Desktop (ou Docker Engine sous Linux), puis `docker compose up --build -d`, ouvrir http://localhost:8001, `docker compose ps` (état « healthy ») et `docker compose logs`. Si quelque chose échoue, il faut me donner le message pour que je corrige.

---

# Étape 3 (suite) : de quoi vérifier Docker sans l'installer

Les points restés non vérifiés (construction de l'image, droits du volume avec un utilisateur non root, système de fichiers en lecture seule, téléchargement depuis un conteneur, actualisation de 24 h) demandent Docker. Il n'est pas installé ici, et l'installer (Docker Desktop, WSL2, droits administrateur, redémarrage probable) modifierait la machine : je ne l'ai pas fait. J'ai préparé à la place une vérification automatique sur GitHub.

## 25. Workflow GitHub Actions
[.github/workflows/carte-matieres-premieres.yml](../.github/workflows/carte-matieres-premieres.yml), déclenché à chaque envoi (et à la demande). Trois étages :
1. **`tests`** : les 55+ tests sous Ubuntu, macOS et Windows, plus `bash -n` sur tous les scripts. Cela donne aussi la première vérification sous Linux et macOS.
2. **`docker`** (après les tests, sans réseau externe) : `docker compose build`, `up --wait` (attend l'état « healthy »), puis des contrôles : page et `/sante` en 200, en-tête de politique de contenu présent, 404 sur `/.env`, `/python/preparer.py`, `/telecharger.sh`, `/data/` ; **uid 10001** (pas root) ; **écriture refusée dans `/app`, permise dans le volume de données et dans `/tmp`** ; `cap_drop: ALL`, `no-new-privileges` et lecture seule confirmés par `docker inspect` ; **aucun `.env` ni dossier `conflits/` dans l'image** ; redémarrage du conteneur ; arrêt en moins de 10 s avec code de sortie 0.
3. **`telechargement`** (réseau réel, `continue-on-error` car il dépend de sites externes) : téléchargement et préparation depuis le conteneur (`mp.json` avec plus de 50 matières), `/api/change` disponible, **actualisation périodique** vue dans les journaux (réglée à 90 s pour l'essai), données conservées après redémarrage (volume).
- Le fichier YAML a été validé (syntaxe lue par PyYAML) mais **jamais exécuté** : c'est GitHub qui l'exécutera.

## 26. Deux corrections dans le script d'entrée
- Le travail de fond est lancé entre parenthèses `( travail_de_fond & )` : sans cela, comme le serveur remplace le script par `exec`, il serait resté un processus zombie à la fin du premier téléchargement.
- Nouveau réglage `ACTUALISER_SECONDES` (prioritaire sur `ACTUALISER_HEURES`), passé par `compose.yaml` et documenté dans `.env.example` : il permet de voir une actualisation en 90 s au lieu d'attendre 24 h.

## 27. Tests
- 3 tests ajoutés (`TestWorkflow`) : le workflow couvre les trois systèmes, chaque point non vérifié localement y figure, et l'étage réseau ne bloque pas le reste. Tous les tests passent.

## 28. Comment finir la vérification
1. Envoyer la branche sur GitHub (`git push -u origin romane-v2`, après commit). Je ne l'ai pas fait : vous n'avez pas demandé d'envoi pour cette branche.
2. Ouvrir l'onglet « Actions » du dépôt et lire les trois étages.
3. Si une étape est rouge, copier le message d'erreur : je corrigerai le fichier concerné.
4. Quand `docker` est vert, cocher dans `AVANCEMENT_DEPLOIEMENT.md` : construction de l'image, lancement du conteneur, accessibilité, test complet ; quand `telechargement` est vert, l'actualisation et le téléchargement depuis un conteneur.

---

# Étape 4 : `deploy.sh` (section 4 de la consigne)

## 29. Le script
[deploy.sh](../deploy.sh) à la racine : `./deploy.sh` démarre la carte ; `stop`, `restart`, `status`, `logs` ; options `--docker`, `--local`, `--smoke`, `--sans-donnees`, `--aide`.
- **Choix du mode** : Docker si installé **et** démarré (`docker info`, `docker compose version`), sinon repli en local avec un avertissement. Pour `stop`, `status` et `logs`, le script retrouve le mode qui tourne.
- **Mode local** : vérifie `curl` et Python ≥ 3.8 ; refuse si le port est pris (code 3) ; crée `.venv` seulement si `requirements.txt` liste une dépendance ; télécharge, prépare les données, appelle l'API de change (erreurs non fatales signalées) ; lance `python/serveur.py` en arrière-plan, enregistre le processus dans `.run/` ; attend jusqu'à 20 s que `/sante` réponde, sinon affiche la fin du journal, nettoie et sort en erreur (code 4). L'arrêt tue le processus et ses fils (sous Windows : `taskkill` sur le vrai numéro de processus), sans laisser le port occupé.
- **Mode Docker** : `docker compose up -d --build --wait` (attend l'état « healthy »), `docker compose down` pour l'arrêt ; si le conteneur ne devient pas sain, affiche le journal et sort en erreur.
- **`--smoke`** : démarre, vérifie 10 réponses (`/sante`, `/`, CSS, JS en 200 ; `/.env`, `/python/preparer.py`, `/telecharger.sh`, `/data/` en 404 ; avec données, `/data/mp.json` et `/api/change` en 200), arrête, et sort en 0 seulement si tout est bon. Un arrêt est garanti même si le test est interrompu (`trap`).
- **Erreurs** : `set -euo pipefail`, quatre codes de sortie distincts, option inconnue ou port invalide refusés avec l'aide.

## 30. Corrections trouvées en testant
- `outils.sh` contenait un vrai caractère retour chariot dans un `$'\r'` ; remplacé par `$(printf '\r')`, plus sûr. Détecté par le nouveau test sur les fins de ligne.
- `outils.sh` n'avait pas de ligne `#!` ; ajoutée (le fichier reste fait pour être chargé avec `. ./outils.sh`).
- `telecharger.sh` (de la branche de Romane) était en fins de ligne Windows sur le disque à cause de la configuration `core.autocrlf` de cette machine, alors que Git le stocke en Unix. Je l'ai ré-extrait pour qu'il suive `.gitattributes` (fichier non modifié, rien de perdu). Une personne qui clone sous Windows avec le `.gitattributes` ajouté obtient des scripts en fins de ligne Unix.

## 31. Tests réalisés (tous réels, en mode local sous Windows)
- Smoke sans données et avec données (10 contrôles, code 0) ; le port est libéré ensuite.
- Démarrage, redémarrage et arrêt ; second démarrage refusé proprement (« déjà démarrée ») ; `status` ; arrêt sans rien en cours (code 0).
- Port occupé par un autre programme : code 3 et message. Port invalide : code 2. `--docker` sans Docker : code 1 et message ; mode automatique sans Docker : repli en local avec avertissement.
- [tests/test_deploy.py](tests/test_deploy.py) : 12 tests qui lancent le vrai script (port libre et dossier d'exécution temporaires pour ne pas toucher à un déploiement de l'utilisateur) ; contrôles de shebang, de fins de ligne Unix, de syntaxe `bash -n`, de gestion d'erreurs, d'absence de chemin de machine. **70 tests au total, tous passent** (environ 27 s : les lancements réels de serveur coûtent ; les anciens tests tournent en 1 s).

## 32. Workflow GitHub
- Les trois systèmes (Ubuntu, macOS, Windows) exécutent maintenant `./deploy.sh --local --smoke --sans-donnees` ; l'étage Docker exécute aussi `./deploy.sh --docker --smoke --sans-donnees`. Rien de cela n'a encore tourné.

## 33. Ce qui n'est pas vérifié
- **Le mode Docker de `deploy.sh`** : jamais exécuté (pas de Docker).
- **Linux et macOS** : le script évite les commandes propres à un système, mais seul Windows (Git Bash) a servi ; le workflow le vérifiera.
- **Le bit exécutable** dans Git (voir AVANCEMENT_DEPLOIEMENT.md) : à enregistrer au commit.
- **La branche `.venv`** (dépendance externe) : écrite, jamais exercée.
- L'actualisation périodique des données en mode local : absente (le mode Docker l'a, toutes les 24 h).

---

# Résultat du workflow GitHub

## 34. Première exécution réussie
- Le workflow a été exécuté sur le commit `b0e0cf8` (exécution n°2) : **les cinq jobs sont verts**, durée totale 5 min 53 s : `tests` sous Ubuntu, macOS et Windows ; `docker (construction, lancement, durcissement)` en 36 s ; `docker (téléchargement réel et actualisation)` en 2 min.
- **La première exécution (n°1, commit `e6ae6e7`) avait un job rouge** : `test_syntaxe_bash` sur Windows. Cause : un test lançait `bash` par son nom ; sous Windows, ce nom désigne le `bash.exe` de WSL (dans `System32`), qui échoue sans distribution installée. Corrigé au commit `b0e0cf8` (chemin complet obtenu par `shutil.which`). Ce n'était pas un défaut du script d'entrée.
- Ce que cela vérifie, qui ne l'était pas : construction de l'image, lancement et état « healthy », utilisateur non root, système de fichiers en lecture seule avec volume et `/tmp` en écriture, capacités retirées, image sans `.env` ni autre projet, redémarrage, arrêt propre en moins de 10 s (code 0), `./deploy.sh --docker --smoke`, téléchargement réel depuis un conteneur, appel de l'API de change par le serveur, actualisation périodique (réglée à 90 s), données conservées après redémarrage.
- Ce qui reste hors de cette preuve : j'ai vu le résultat global et les noms des jobs, pas le détail de chaque étape ; l'étage de téléchargement ne bloque pas le reste par conception ; rien n'a été testé sous Docker en local ni sur macOS à la main ; les avertissements du workflow (Node.js 20 en fin de support pour `actions/checkout@v4` et `actions/setup-python@v5`) sont sans effet aujourd'hui mais demanderont une mise à jour des versions.

## 35. Le workflow contrôle maintenant le bit exécutable
- L'étage `tests` vérifie que `deploy.sh`, `outils.sh`, `docker/entrypoint.sh`, `matieres_premieres/lancer_mp.sh` et `matieres_premieres/telecharger.sh` sont en `100755` dans Git ; les `chmod +x` du workflow sont supprimés, donc `./deploy.sh` est lancé comme le ferait quelqu'un qui vient de cloner. Ce changement n'a pas encore tourné.

---

# Étape 5 : réseau, pare-feu et permissions (section 5 de la consigne)

Guide : [RESEAU.md](RESEAU.md).

## 36. `deploy.sh` dit qui peut atteindre la carte
- Après chaque démarrage : « accessible depuis cet ordinateur seulement » (défaut) ou, si `HOTE` n'est pas local, un **avertissement** « visible depuis le réseau » avec l'adresse à taper depuis un autre poste (`http://<ip>:8001/`, adresses lues avec `hostname -I`) et un renvoi vers le pare-feu.
- **Droits de `.env`** : avertissement si les autres utilisateurs peuvent le lire (Linux et macOS ; ignoré sous Windows qui n'a pas de droits Unix). Le fichier n'est jamais modifié.
- **`.run/` créé en 700** : le journal du mode local reste privé.

## 37. `pare_feu.sh`
- [matieres_premieres/pare_feu.sh](pare_feu.sh) : règles `ufw` pour ouvrir le port de la carte à **un réseau précis**. Simulation par défaut ; `--appliquer` et `--retirer` exigent `ufw` et les droits administrateur (code 1 sinon).
- **SSH autorisé avant l'activation** (pour ne pas s'enfermer dehors) ; refus par défaut des connexions entrantes ; `0.0.0.0/0`, réseaux mal formés, ports invalides, injections de commande (`; rm -rf /`, `$(id)`) refusés (code 2).

## 38. Exposition réseau testée pour de vrai
- [tests/test_reseau.py](tests/test_reseau.py) (15 tests) : le test **se connecte à l'adresse du réseau de la machine**, comme le ferait un autre poste atteignant cette interface. Résultat réel sur cette machine (Windows) : la carte qui écoute sur `127.0.0.1` **ne répond pas** sur l'adresse du réseau ; sur Linux (workflow), elle répond sur `0.0.0.0`. Les tests qui ouvrent un port au réseau sont ignorés sur un poste Windows hors CI (ils feraient apparaître une fenêtre du pare-feu Windows).
- Autres tests : `compose.yaml` et `.env.example` n'ouvrent pas le réseau par défaut ; la simulation de `pare_feu.sh` n'appelle pas `ufw` (un faux `ufw` enregistre ses appels) ; SSH avant l'activation ; jamais d'ouverture à tout le monde ; entrées invalides ; avertissement sur `.env` en 644 et silence en 600 ; `.run` en 700 ; annonces de `deploy.sh`.
- Le workflow vérifie aussi **avec le conteneur** : sans réglage, l'adresse du réseau de la machine ne répond pas ; avec `HOTE=0.0.0.0`, elle répond. Ces deux étapes n'ont pas encore tourné.

## 39. Docker et le pare-feu
- Docker contourne `ufw` pour les ports publiés. `compose.yaml` publie donc sur `127.0.0.1` par défaut (indépendant d'`ufw`), et [RESEAU.md](RESEAU.md) §4 documente la règle `DOCKER-USER` pour un réseau précis. **Cette règle n'a pas été testée.**

## 40. Ce qui n'est pas vérifié
- Aucun deuxième ordinateur ni serveur distant : « tester l'accès depuis un autre poste autorisé » n'est vérifié que par la connexion de la machine à sa propre adresse réseau.
- `pare_feu.sh --appliquer` et `--retirer` n'ont jamais tourné sur un vrai `ufw` (le runner GitHub n'est pas un bon endroit pour couper les connexions entrantes).
- La règle `DOCKER-USER`.
- Les tests de droits Unix (`.env`, `.run`) ne tournent que sous Linux et macOS (workflow) ; sous Windows ils sont ignorés.
