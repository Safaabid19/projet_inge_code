# Avancement du déploiement : projet matières premières

Branche `romane-v2`, état du 11 novembre 2026. Périmètre : `matieres_premieres/` uniquement. Le détail de ce qui a été fait est dans la [restitution](../README.md).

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
- [x] Gestion des erreurs et des réponses de l'API ([détail §4](../1-preparation/README.md))
- [x] Clés et variables d'environnement : `.env.example`, `.env` ignoré, lecture sécurisée ; aucune clé nécessaire, rien envoyé au navigateur

## 2. Configuration du serveur web

- [x] Serveur restreint `python/serveur.py` (remplace `http.server`) ; `nginx.conf` écrit mais **non testé** (nginx absent de la machine)
- [x] Fichiers statiques servis par une liste fermée de chemins ; `.env`, `python/` et fichiers bruts répondent 404
- [x] Port d'écoute configurable (`PORT_MP`, défaut 8001), refus si le port est occupé ; adresse `127.0.0.1` par défaut (`ADRESSE`)
- [x] Chargement de la page, du CSS, du JS, des données et du GeoJSON vérifié (HTTP 200) ; page affichée correctement dans Edge avec la politique de contenu
- [x] Communication frontend ↔ backend : la page appelle `GET /api/change`, route calculée par le serveur Python (`python/serveur.py`) ; relais `proxy_pass` prévu dans `nginx.conf` (non testé)
- [x] Appel d'API depuis l'application : le navigateur obtient les taux de l'API Frankfurter **par le serveur**, qui l'appelle au plus une fois par heure ; vérifié en vrai (fichier de cache supprimé, 1er appel 0,55 s, 2e appel 0,2 s sans nouvel appel externe)

## 3. Containerisation avec Docker

**Vérifiée sur un Linux propre par le workflow GitHub** (workflow GitHub, exécution n°2 du commit `b0e0cf8`, 11/11/2026 : les cinq jobs sont verts). Pas encore sur la machine de développement (Docker n'y est pas installé ; WSL2 en cours d'installation). *Mise à jour du 29 novembre 2026 : image construite et lancée sur un Mac, dans un essai isolé.*

- [ ] Docker installé et vérifié **sur la machine de développement** (fait dans le workflow GitHub, pas ici)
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
- [x] Arrêt et redémarrage : `./deploy.sh stop` et `restart`, sans processus orphelin (vérifié : port libéré)
- [x] Test du déploiement automatisé : `./deploy.sh --smoke` (12 contrôles HTTP, 10 sans données) et des tests Python qui lancent le vrai script (`test_deploy.py` : 13 tests ; chiffres corrigés le 29 novembre 2026)

**Le bit exécutable.** Sous Windows, Git n'enregistre pas le droit d'exécution : il faut le faire au commit (`git add --chmod=+x deploy.sh`, idem pour les autres scripts), sinon `./deploy.sh` donne « Permission denied » après un clone sous Linux ou macOS (`bash deploy.sh` marcherait toujours). C'est fait pour les cinq scripts, et le workflow échoue maintenant si l'un d'eux repasse en `100644`.

## 5. Configuration réseau et permissions

Guide complet : [guide réseau](../5-reseau-permissions/guide-reseau.md). **Aucun serveur distant ni deuxième ordinateur n'a été utilisé** : les vérifications réseau se font sur la machine elle-même (voir les limites).

- [x] Environnement Linux cible identifié : Ubuntu Server 22.04/24.04 LTS, Docker Engine + `docker compose` ou `bash`/`curl`/Python 3.8+ (vérifié sur `ubuntu-latest` de GitHub, pas sur un vrai serveur)
- [x] Ports réseau configurés et documentés : 8001 (carte, `PORT_MP`), 80/443 (nginx, facultatif), 22 (SSH), connexions sortantes listées ; **par défaut, écoute sur `127.0.0.1`** (cet ordinateur seulement)
- [~] Règles de pare-feu : `matieres_premieres/pare_feu.sh` (ufw : SSH d'abord, refus par défaut, ouverture du port **seulement pour un réseau donné**, simulation par défaut, entrées validées). Testé en simulation seulement : **jamais appliqué sur un vrai `ufw`**. La règle `DOCKER-USER` pour Docker est documentée mais non testée
- [x] Accès depuis le navigateur vérifié (page affichée dans Edge en local, `curl` en CI)
- [x] Permissions des fichiers et des scripts : scripts en 755 dans Git (contrôlé par le workflow), `.env` en 600 (`deploy.sh` avertit sinon, Linux/macOS), `.run/` en 700
- [x] Privilèges du conteneur limités (non root, `cap_drop: ALL`, `no-new-privileges`, lecture seule) : vérifié par le workflow
- [x] Communications avec les API sécurisées : HTTPS avec vérification des certificats, délais, `User-Agent`, le navigateur ne parle qu'au serveur de la carte ; pas de HTTPS sur le serveur Python lui-même (nginx pour cela)
- [x] Gestion des clés et des secrets : aucune clé nécessaire ; `.env` ignoré par Git et par l'image, droits vérifiés, jamais envoyé au navigateur
- [~] Accès depuis un autre poste autorisé : la procédure est écrite et `deploy.sh` affiche l'adresse à utiliser ; testé en connectant la machine à sa propre adresse réseau (injoignable quand la carte écoute en local, joignable sur `0.0.0.0`, vérifié sous Linux par le workflow, avec et sans Docker). **Pas testé depuis un vrai deuxième ordinateur**, ni avec un vrai pare-feu actif

## 6. Portabilité et robustesse

- [x] Linux : tests et `./deploy.sh --local --smoke` sous Ubuntu, et mode Docker, par le workflow (workflow GitHub, exécution n°2 du commit `b0e0cf8`, 11/11/2026)
- [x] Windows : lancement réel réussi en local (Git Bash), et tests + `deploy.sh --smoke` par le workflow
- [x] macOS : tests et `deploy.sh --local --smoke` par le workflow (macOS n'a pas été testé à la main, ni Docker sur macOS)
- [x] Pas de chemin absolu propre à une machine
- [x] Comportement sans Docker : `./deploy.sh` retombe sur le mode local avec un avertissement ; `--docker` sans Docker donne l'erreur claire (code 1), testé
- [~] Port déjà utilisé : détecté, message clair (pas rejoué de bout en bout)
- [x] API indisponible : testé en simulation (10 tests), prix en dollars conservés
- [x] Erreurs réseau : message dans la page, téléchargements avec reprise
- [x] Aucune information sensible dans le frontend
- [x] Redémarrage des conteneurs : `docker compose restart` puis retour à l'état « healthy » vérifié par le workflow (la reprise après un redémarrage de la machine, avec `restart: unless-stopped`, n'est pas testée)
- [ ] Reproductibilité du déploiement

## 7. Documentation

- [~] `README.md` : objectif, sources, fichiers, API et réglages documentés ; il manque le `git clone`, le déploiement, le réseau, les erreurs fréquentes
- [x] Objectif, prérequis, technologies
- [~] Architecture : tableau des fichiers, pas de schéma
- [ ] Procédure de déploiement et `deploy.sh`
- [x] Variables d'environnement (`.env.example`, README)
- [ ] Configuration réseau
- [~] Accès, arrêt (`Ctrl+C`) ; pas de redémarrage
- [ ] Erreurs fréquentes

## 8. Tests finaux

Rien de fait : clonage propre, `deploy.sh`, logs Docker, test par une personne extérieure, démonstration.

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

1. **`deploy.sh` unique : fait** ([détail §29 à 33](../4-deploy-sh/README.md)). Reste : tester le mode Docker, et une actualisation périodique des données en mode local (aujourd'hui `restart` ou `./deploy.sh` après suppression de `data/brut` les rafraîchit).
2. **Serveur web : fait** ([détail](../2-serveur-web/README.md)) : serveur Python restreint, en-têtes de sécurité, Leaflet avec empreinte ; `nginx.conf` reste à valider avec `nginx -t`.
3. **Docker** (1 à 2 jours) : `Dockerfile` (image légère, utilisateur non root, `HEALTHCHECK`), `compose.yaml` (port, volume `data/`, redémarrage, `.env`), `deploy.sh` utilisant Docker s'il est présent.
4. **Portabilité et tests** (1 jour) : Linux, macOS, cas d'échec rejoués (Docker absent, port occupé, API coupée), test de fumée du déploiement, intégration continue.
5. **Documentation et rendu** (1 jour) : README complet (clonage, `./deploy.sh`, arrêt et redémarrage, réseau, erreurs fréquentes), essai sur une machine propre, test par une personne extérieure, démonstration.

**Priorité si le temps manque** : 1, puis 3, puis 5 (l'étape 2 est faite) (ce sont elles qui permettent `git clone` puis `./deploy.sh`).

**À réutiliser** : la branche `deploiement-html` contient un `deploy.sh`, un `Dockerfile`, un `docker-compose.yml`, un serveur Python restreint et une intégration continue déjà écrits et testés pour le projet des conflits ; les adapter aux matières premières sera plus rapide que de les refaire.
