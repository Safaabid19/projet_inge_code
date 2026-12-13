# Avancement du déploiement : projet matières premières

Branche `romane-v2`, état du 6 décembre 2026 (précédent : 11 novembre 2026). Périmètre : `matieres_premieres/` uniquement. Le détail de ce qui a été fait est dans la [restitution](../README.md).

Légende : `[x]` fait · `[~]` en partie · `[ ]` pas fait.

**Le projet** : une carte Leaflet de la production et des réserves de 75 matières par pays, avec leur prix. Un script Bash télécharge (USGS, Banque mondiale, Natural Earth), un script Python prépare `data/mp.json`, un serveur local sert la page. Tout fonctionne avec Python et `curl`, sans bibliothèque externe.

## 1. Préparation du projet : terminée

- [x] Dépôt GitHub
- [x] Architecture (`matieres_premieres/` : `python/`, `tests/`, pages, scripts)
- [x] HTML, CSS et JavaScript (CSS maintenant dans `carte_mp.css`)
- [x] Fonctionnement en local vérifié (lancement réel sous Windows, Git Bash)
- [x] Dépendances identifiées : `requirements.txt` (aucune bibliothèque externe, Python ≥ 3.8, `bash` et `curl`)
- [x] `.gitignore` (données, `.venv`, `.env`)
- [x] Objectif et valeur ajoutée documentés (`README.md`)
- [x] API identifiées : Frankfurter (appelée) ; USGS, Banque mondiale, Natural Earth (fichiers téléchargés)
- [x] Appel d'API implémenté : `python/api_change.py` (taux EUR/USD, prix et variations en euros)
- [x] Gestion des erreurs et des réponses de l'API ([détail §4](../1-preparation/README.md)) ; secours BCE et alertes depuis le 5/12/2026 ([détail §42](../6-verification-ci/README.md))
- [x] Interface : navigation, recentrage, infobulles, panneau redimensionnable (bouton « Réinitialiser les filtres » retiré le 6/12/2026, [§50](../1-preparation/README.md)) ([détail §44](../1-preparation/README.md) ; commit `f9ceb60`, vérifié en local et par la CI du 5/12/2026)
- [~] Traduction française : pays faits ([détail §45](../1-preparation/README.md), commit `f62278d`) ; matières faites le 6/12/2026, non commitées : 75 sur 75 validées, IATE non consulté ([détail §47](../1-preparation/README.md)) ; unités et libellés à traduire ([démarche](../demarche_lexique_francais_anglais.md))
- [x] Noms des pays écrits sur la carte, avec case à cocher (6/12/2026, non commité ; vérifié en local sur un port libre, pas encore sous Docker : [détail §48](../1-preparation/README.md))
- [x] Cache : la page est revérifiée à chaque chargement (6/12/2026, non commité ; vérifié par `curl` sous Docker : [détail §49](../2-serveur-web/README.md))
- [x] Clés et variables d'environnement : `.env.example`, `.env` ignoré, lecture sécurisée ; aucune clé nécessaire, rien envoyé au navigateur

- [x] Interface et tableau de bord (12/12/2026, branche `visuel`) : thème sombre, encart des pays, tableau de bord, curseur de période ; captures et 178 tests, CI verte exécution n°22 ([détail](../interface-tableau-de-bord/README.md)) ; navigateurs autres que Chrome et téléphone non regardés
- [x] Prix manquants : 69 matières sur 75 avec un prix (feldspath, éponge de titane, diamant industriel ajoutés) ; 6 sans prix publié ([détail](../interface-tableau-de-bord/prix-retrouves.md))
- [x] Descriptions de prix validées : 55 lignes le 12/12/2026 ([détail](../interface-tableau-de-bord/lexique.md))

## 2. Configuration du serveur web

- [x] Serveur restreint `python/serveur.py` (remplace `http.server`) ; `nginx.conf` écrit mais **non testé** (nginx absent de la machine)
- [x] Fichiers statiques servis par une liste fermée de chemins ; `.env`, `python/` et fichiers bruts répondent 404
- [x] Port d'écoute configurable (`PORT_MP`, défaut 8001), refus si le port est occupé ; adresse `127.0.0.1` par défaut (`ADRESSE`)
- [x] Chargement de la page, du CSS, du JS, des données et du GeoJSON vérifié (HTTP 200) ; page affichée correctement dans Edge avec la politique de contenu
- [x] Communication frontend ↔ backend : la page appelle `GET /api/change`, route calculée par le serveur Python (`python/serveur.py`) ; relais `proxy_pass` prévu dans `nginx.conf` (non testé)
- [x] Appel d'API depuis l'application : le navigateur obtient les taux de l'API Frankfurter **par le serveur**, qui l'appelle au plus une fois par heure ; vérifié en vrai (fichier de cache supprimé, 1er appel 0,55 s, 2e appel 0,2 s sans nouvel appel externe)

## 3. Containerisation avec Docker

**Vérifiée sur un Linux propre par le workflow GitHub** (workflow GitHub, exécution n°2 du commit `b0e0cf8`, 11/11/2026 : les cinq jobs sont verts). Pas encore sur la machine de développement (Docker n'y est pas installé ; WSL2 en cours d'installation). *Mise à jour du 29 novembre 2026 : image construite et lancée sur un Mac, dans un essai isolé.*

- [x] Docker installé et vérifié **sur la machine de développement** : Mac, Docker 29.9.2, `./deploy.sh --docker --smoke` réussi le 29/11/2026 ; conteneur « healthy » observé le 5/12/2026 (corrigé le 5 décembre 2026 : la case disait « pas ici »)
- [x] `Dockerfile` (`python:3.11-slim`, `curl`, utilisateur non root, `HEALTHCHECK`, sans cache apt)
- [x] Image avec serveur web : le serveur restreint `python/serveur.py` (pas de Nginx dans l'image)
- [x] Copie des fichiers dans le conteneur : `matieres_premieres/` et `docker/` seulement, sans données ni secrets (vérifié : ni `.env`, ni `conflits/` dans l'image)
- [x] Construction de l'image (`docker compose build` : vert)
- [x] Lancement du conteneur, état « healthy » atteint (`up --wait`)
- [x] Accessibilité : page, `/sante` et en-têtes de sécurité répondent, 404 sur `/.env`, `/python/preparer.py`, `/telecharger.sh`, `/data/` (depuis l'hôte du runner, pas depuis un autre poste)
- [x] Variables d'environnement dans le conteneur : `compose.yaml` les transmet, `.env.example` les documente
- [x] `compose.yaml` (port, volume `donnees`, redémarrage, lecture seule, `cap_drop: ALL`, `no-new-privileges`, santé)
- [x] Test complet dans Docker : construction, lancement, utilisateur non root (uid 10001), écriture refusée dans `/app` et permise dans le volume et `/tmp`, redémarrage, arrêt en moins de 10 s avec code 0, téléchargement réel des données depuis le conteneur, `/api/change`, actualisation périodique, données conservées après redémarrage (volume)

**Limites de cette vérification** : j'ai vu le résultat global (vert) et le nom des jobs, pas le journal de chaque étape. L'étage « téléchargement réel » dépend de sites externes et est configuré pour ne pas bloquer ; il est vert cette fois, ce qui ne garantit pas qu'il le soit toujours.

## 4. Automatisation du déploiement

`./deploy.sh` à la racine. Testé en **mode local** sous Windows (Git Bash) et, par le workflow GitHub (workflow GitHub, exécution n°2 du commit `b0e0cf8`, 11/11/2026), sous Ubuntu, macOS et Windows ; le **mode Docker** (`--docker --smoke`) est vert sur Ubuntu.

- [x] `deploy.sh` (démarrer, `stop`, `restart`, `status`, `logs`, `--docker`, `--local`, `--smoke`, `--sans-donnees`, `--aide`)
- [x] Prérequis vérifiés automatiquement : `curl`, Python ≥ 3.8, et détection de Docker (installé **et** démarré, `docker compose` présent) ; message clair sinon
- [x] Construction automatique de l'image : `docker compose up --build` en mode Docker (vérifié par le workflow)
- [x] Lancement automatique du conteneur, attente de l'état « healthy » (`--wait`) : idem
- [x] Dépendances du backend : aucune aujourd'hui ; si `requirements.txt` en liste une, `deploy.sh` crée `.venv` et l'installe (branche écrite, non exercée faute de dépendance)
- [x] Configuration des services : lecture de `.env`, port et adresse, téléchargement, préparation, appel d'API
- [x] Gestion des erreurs : `set -euo pipefail`, codes de sortie distincts (1 prérequis, 2 usage, 3 port occupé, 4 échec du démarrage ou d'un contrôle), erreurs non fatales signalées (téléchargement incomplet, API de change)
- [x] Permissions d'exécution : les scripts sont enregistrés en `100755` dans Git (commit `e6ae6e7`) ; le workflow le contrôle désormais et n'exécute plus `chmod +x` lui-même
- [x] Lancement **sans Python ni Docker** : `deploy.sh` propose (question « oui/non ») de télécharger un Python 3.11 portable, vérifié par SHA-256 puis installé dans `.python/` ; option `--installer-python`. Vérifié le 11/12/2026 sur un Mac, dans deux conteneurs Ubuntu sans Python et par la CI sur Linux, macOS et Windows (exécution 48733217304) ; **pas vérifié** : macOS Intel, un vrai poste Windows, une personne extérieure ([détail §64 à §70](../1-preparation/README.md), [procédure de test](../test-autre-ordinateur/README.md#variante--machine-sans-python))
- [x] Arrêt et redémarrage : `./deploy.sh stop` et `restart`, sans processus orphelin (vérifié : port libéré)
- [x] Test du déploiement automatisé : `./deploy.sh --smoke` (12 contrôles HTTP, 10 sans données) et des tests Python qui lancent le vrai script (`test_deploy.py` : 13 tests ; chiffres corrigés le 29 novembre 2026)

**Le bit exécutable.** Sous Windows, Git n'enregistre pas le droit d'exécution : il faut le faire au commit (`git add --chmod=+x deploy.sh`, idem pour les autres scripts), sinon `./deploy.sh` donne « Permission denied » après un clone sous Linux ou macOS (`bash deploy.sh` marcherait toujours). C'est fait pour les cinq scripts, et le workflow échoue maintenant si l'un d'eux repasse en `100644`.

## 5. Configuration réseau et permissions

Guide complet : [guide réseau](../5-reseau-permissions/guide-reseau.md). **Aucun serveur distant ni deuxième ordinateur n'a été utilisé** : les vérifications réseau se font sur la machine elle-même (voir les limites).

- [x] Environnement Linux cible identifié : Ubuntu Server 22.04/24.04 LTS, Docker Engine + `docker compose` ou `bash`/`curl`/Python 3.8+ (vérifié sur `ubuntu-latest` de GitHub, pas sur un vrai serveur)
- [x] Ports réseau configurés et documentés : 8001 (carte, `PORT_MP`), 80/443 (nginx, facultatif), 22 (SSH), connexions sortantes listées ; **par défaut, écoute sur `127.0.0.1`** (cet ordinateur seulement)
- [~] Règles de pare-feu : `matieres_premieres/pare_feu.sh` (ufw : SSH d'abord, refus par défaut, ouverture du port **seulement pour un réseau donné**, simulation par défaut, entrées validées). Appliqué sur un vrai `ufw` le 18/11/2026 dans des conteneurs Linux jetables ([test](../test_pare_feu.md)) ; pas sur un vrai serveur. La règle `DOCKER-USER` pour Docker est documentée mais non testée (corrigé le 5 décembre 2026)
- [x] Accès depuis le navigateur vérifié (page affichée dans Edge en local, `curl` en CI)
- [x] Permissions des fichiers et des scripts : scripts en 755 dans Git (contrôlé par le workflow), `.env` en 600 (`deploy.sh` avertit sinon, Linux/macOS), `.run/` en 700
- [x] Privilèges du conteneur limités (non root, `cap_drop: ALL`, `no-new-privileges`, lecture seule) : vérifié par le workflow
- [x] Communications avec les API sécurisées : HTTPS avec vérification des certificats, délais, `User-Agent`, le navigateur ne parle qu'au serveur de la carte ; pas de HTTPS sur le serveur Python lui-même (nginx pour cela)
- [x] Gestion des clés et des secrets : aucune clé nécessaire ; `.env` ignoré par Git et par l'image, droits vérifiés, jamais envoyé au navigateur
- [~] Accès depuis un autre poste autorisé : la procédure est écrite et `deploy.sh` affiche l'adresse à utiliser ; testé en connectant la machine à sa propre adresse réseau (injoignable quand la carte écoute en local, joignable sur `0.0.0.0`, vérifié sous Linux par le workflow, avec et sans Docker). **Pas testé depuis un vrai deuxième ordinateur**, ni avec un vrai pare-feu actif

## 6. Portabilité et robustesse

- [x] Intégration continue : verte sur le commit `368971c` (exécution `47536588602`, 5/12/2026, 5 jobs verts, [détail §46](../6-verification-ci/README.md)) ; elle avait échoué sur `684b002` à cause de l'empreinte de `leaflet.css` ([§41](../6-verification-ci/README.md), corrigé)
- [x] Linux : tests et `./deploy.sh --local --smoke` sous Ubuntu, et mode Docker, par le workflow (workflow GitHub, exécution n°2 du commit `b0e0cf8`, 11/11/2026)
- [x] Windows : lancement réel réussi en local (Git Bash), et tests + `deploy.sh --smoke` par le workflow
- [x] macOS : tests et `deploy.sh --local --smoke` par le workflow ; depuis le 14/11/2026, aussi à la main sur un Mac (macOS 15.5), mode local et Docker (corrigé le 5 décembre 2026)
- [x] Pas de chemin absolu propre à une machine
- [x] Comportement sans Docker : `./deploy.sh` retombe sur le mode local avec un avertissement ; `--docker` sans Docker donne l'erreur claire (code 1), testé
- [~] Port déjà utilisé : rejoué en mode local sur un Mac ([test](../test_port_occupe_local.md)) ; pas en mode Docker (sous-action 2.2)
- [x] API indisponible : tests automatiques et essai réel sur un Mac ([test](../test_api_indisponible.md)), prix en dollars conservés ; secours BCE ([détail §42](../6-verification-ci/README.md))
- [x] Erreurs réseau : message dans la page, téléchargements avec reprise
- [x] Aucune information sensible dans le frontend
- [x] Redémarrage des conteneurs : `docker compose restart` puis retour à l'état « healthy » vérifié par le workflow (la reprise après un redémarrage de la machine, avec `restart: unless-stopped`, n'est pas testée)
- [~] Reproductibilité du déploiement : redéploiement complet et redémarrages successifs sur un Mac le 16/11/2026 ([test](../test_reproductibilite.md)) ; clonage propre sans `-b` impossible avant la fusion dans `main` (le défaut d'empreinte de `leaflet.css`, §41, est corrigé : §46)

## 7. Documentation

README à la racine réécrit le 5 décembre 2026 ([détail §43](../7-documentation/README.md)).

- [x] `README.md` : clonage, déploiement, réseau et erreurs fréquentes ajoutés
- [x] Objectif, prérequis, technologies
- [x] Architecture : schéma frontend / backend et comparaison des modes Docker et local
- [x] Procédure de déploiement et `deploy.sh` (commandes, options, codes de sortie)
- [x] Variables d'environnement (`.env.example`, tableau du README)
- [x] Configuration réseau (adresse d'écoute, ouverture au réseau, pare-feu)
- [x] Accès, arrêt et redémarrage
- [x] Erreurs fréquentes (tableau symptôme, cause, solution)
- [~] Relecture par une personne extérieure : pas faite

## 8. Tests finaux

- [x] Fonctionnalités principales (F1 à F8) et journal Docker sans erreur (76 lignes, 0 erreur, « healthy ») sur un Mac le 18/11/2026, selon le compte rendu de l'utilisatrice ([test](../test_fonctionnalites.md))
- [~] Accès depuis un autre appareil : téléphone sur le même réseau, carte et prix en euros affichés le 14/11/2026 ([test](../test_deploiement_autre_ordinateur.md)) ; pas de second ordinateur
- [~] Clonage propre sans `-b`, comme le professeur : fait le 11/12/2026 après la fusion dans `main` (commit `c46adc6`) ; `bash deploy.sh --local --smoke --sans-donnees` : 10 contrôles et `RÉUSSI` ([§73](../1-preparation/README.md)) ; **mode Docker sur un clone propre : `bash deploy.sh --smoke` RÉUSSI le 12/12/2026** (12 contrôles, [§74](../1-preparation/README.md))
- [ ] Test par une personne extérieure
- [ ] Démonstration préparée

*Corrigé le 5 décembre 2026 : cette section indiquait « Rien de fait ».*

## 9. Livrables

| Livrable | État |
|---|---|
| Dépôt structuré | [x] |
| Application HTML/CSS/JS | [x] |
| Backend Python | [x] (préparation, client d'API, serveur restreint `python/serveur.py`) |
| `Dockerfile` | [x] |
| `nginx.conf` | [~] (écrit, jamais exécuté) |
| `deploy.sh` | [x] |
| `compose.yaml` | [x] |
| `.gitignore` | [x] |
| `.env.example` | [x] |
| Fichier de dépendances | [x] |
| `README.md` | [x] (README racine réécrit le 5/12/2026) |
| Déploiement reproductible | [~] (essai sur ce Mac : [test](../test_reproductibilite.md) ; clonage sans `-b` impossible tant que `romane-v2` n'est pas fusionnée dans `main`) |

## Plan d'action pour la suite

*Mis à jour le 5 décembre 2026 ; l'ancien plan (étapes 1 à 5 du 11 novembre) est fait pour l'essentiel : `deploy.sh`, serveur web, Docker, portabilité, README.*

*Fait du 6 au 9 décembre 2026 (non commité) : prix en euros par tonne (§54), matières en français, noms des pays sur la carte, cache de la page ([§47, §48, §50 à §56](../1-preparation/README.md) et [§49](../2-serveur-web/README.md)).*

*Fait le 5 décembre 2026 : empreinte de `leaflet.css` corrigée, interface et lexique des pays commités, CI verte ([§46](../6-verification-ci/README.md)).*

1. ~~Fusionner `romane-v2` dans `main`~~ : **fait le 11/12/2026** (pull request n°1, commit `c46adc6`).
2. **Tests finaux** : clonage propre, personne extérieure, démonstration.
0. **Fusionner `visuel`** dans `main` (pull request) ; vérifier la CI du commit `3bb75eb`.
3. ~~Validation des descriptions de prix~~ : fait le 12/12/2026 ([détail](../interface-tableau-de-bord/lexique.md)) ; matières (§47), unités et libellés (§54) sont faits. **Commiter** les changements des 6, 8 et 9 décembre (§47 à §56) puis relancer la CI.
4. Points jamais vérifiés : `nginx.conf` (`nginx -t`), règle `DOCKER-USER`, port occupé en mode Docker.
5. **Avant juin 2027** : remplacer l'adresse de téléchargement USGS, ScienceBase devant fermer ([détail §75](../1-preparation/README.md)).
6. **Anomalie ouverte** : pays non dessinés une fois sur le site (cause inconnue, [détail](../../docs/maintenance/ACCESSIBILITY.md)). **Plus tard** : annonces pour lecteurs d'écran.
7. **Lot 7 publié le 13/12/2026**, codes et cache contrôlés en ligne ; reste : veille de Render, aperçus de partage, export des journaux ([suivi](../../docs/maintenance/SEO.md)). **Contact** de la page de confidentialité à ajouter.

## Reprise des anciens suivis (`checklist.md` et `actions_restantes.md`, fusionnés le 11/12/2026)

Ces deux fichiers étaient des plans du 16 et du 6 décembre dont presque toutes les cases étaient restées vides alors que le travail était fait. Les informations qui n'existent nulle part ailleurs sont reprises ici ; les durées estimées sont abandonnées.

- **Démonstration à préparer** (environ 1 h) : un scénario de 5 minutes (clone, `./deploy.sh`, la carte, un cas d'erreur comme un port occupé, `./deploy.sh stop`) ; un plan B hors ligne (`--sans-donnees` avec des données déjà téléchargées) ; les questions probables : pourquoi pas Nginx dans l'image ? pourquoi un utilisateur non root ? à quoi sert le volume ?
- **Valider `nginx.conf` sans installer Nginx** : `docker run --rm -v "$PWD/matieres_premieres/nginx.conf:/etc/nginx/conf.d/default.conf:ro" nginx:1.27 nginx -t`. Les lignes `ssl_certificate` sont commentées alors que le serveur écoute en `443 ssl` : `nginx -t` devrait échouer pour cette raison (hypothèse, non vérifiée). Soit un certificat de test, soit indiquer que le fichier est un modèle.
- **Décisions sur les fichiers** : `numiqo.numbers` (840 Ko, versionné depuis le 6/11/2026 sans explication) : **supprimé le 11/12/2026** sur décision de l'utilisatrice (reste dans l'historique Git) ; `Risk Sentiment Letter.pdf` (présent dans le dossier de sauvegarde) ; le stash « version avant avancee safa 11 11 » (à regarder avec `git stash show -p`).
- **Jamais fait** : redémarrage de Docker Desktop lui-même (simule un redémarrage de la machine, `restart: unless-stopped`) ; le compte rendu `test_docker_macos.md` prévu n'a jamais été écrit ; mode Docker avec port occupé (sous-action 2.2 : l'ancien suivi la cochait sans compte rendu, elle est donc considérée **non faite**).
- **Résultats sans sortie conservée** : sous-actions 3.1 (`SANS_DONNEES=1`, mode démo) et 3.2 (`./deploy.sh logs`) : reportées dans [test_api_indisponible.md](../test_api_indisponible.md).
- **Ordre conseillé si le temps manque** : fusion dans `main`, README, Docker sur ce Mac, tests finaux (clonage propre et personne extérieure), puis les tests de panne.
