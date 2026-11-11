# Avancement du déploiement : projet matières premières

Branche `romane-v2`, état du 11 novembre 2026. Périmètre : `matieres_premieres/` uniquement. Le détail de ce qui a été fait est dans [ACTIONS_REALISEES.md](ACTIONS_REALISEES.md).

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
- [x] Gestion des erreurs et des réponses de l'API (voir ACTIONS_REALISEES, §4)
- [x] Clés et variables d'environnement : `.env.example`, `.env` ignoré, lecture sécurisée ; aucune clé nécessaire, rien envoyé au navigateur

## 2. Configuration du serveur web

- [x] Serveur restreint `python/serveur.py` (remplace `http.server`) ; `nginx.conf` écrit mais **non testé** (nginx absent de la machine)
- [x] Fichiers statiques servis par une liste fermée de chemins ; `.env`, `python/` et fichiers bruts répondent 404
- [x] Port d'écoute configurable (`PORT_MP`, défaut 8001), refus si le port est occupé ; adresse `127.0.0.1` par défaut (`ADRESSE`)
- [x] Chargement de la page, du CSS, du JS, des données et du GeoJSON vérifié (HTTP 200) ; page affichée correctement dans Edge avec la politique de contenu
- [x] Communication frontend ↔ backend : la page appelle `GET /api/change`, route calculée par le serveur Python (`python/serveur.py`) ; relais `proxy_pass` prévu dans `nginx.conf` (non testé)
- [x] Appel d'API depuis l'application : le navigateur obtient les taux de l'API Frankfurter **par le serveur**, qui l'appelle au plus une fois par heure ; vérifié en vrai (fichier de cache supprimé, 1er appel 0,55 s, 2e appel 0,2 s sans nouvel appel externe)

## 3. Containerisation avec Docker

**Écrite et contrôlée, mais jamais construite ni lancée sur la machine de développement** (Docker n'y est pas installé). Un workflow GitHub Actions ([carte-matieres-premieres.yml](../.github/workflows/carte-matieres-premieres.yml)) construit et teste l'image sur un Linux propre dès que la branche est envoyée sur GitHub : **les cases ci-dessous ne seront cochées qu'après un résultat vert de ce workflow**.

- [ ] Docker installé et vérifié (absent de cette machine)
- [x] `Dockerfile` (`python:3.11-slim`, `curl`, utilisateur non root, `HEALTHCHECK`, sans cache apt)
- [x] Image avec serveur web : le serveur restreint `python/serveur.py` (pas d'Nginx dans l'image)
- [x] Copie des fichiers dans le conteneur : `matieres_premieres/` et `docker/` seulement, sans données ni secrets (`.dockerignore`)
- [ ] Construction de l'image (jamais exécutée)
- [ ] Lancement du conteneur
- [~] Accessibilité dans le navigateur : la logique du script d'entrée a été exécutée en local (serveur répond avant les téléchargements, `/sante` 200, page et `mp.json` servis) ; pas dans un conteneur
- [x] Variables d'environnement dans le conteneur : `compose.yaml` les transmet, `.env.example` les documente (un test vérifie que chacune est documentée)
- [x] `compose.yaml` (port, volume `donnees`, redémarrage, lecture seule, `cap_drop: ALL`, `no-new-privileges`, santé)
- [ ] Test complet dans Docker

## 4. Automatisation du déploiement

`./deploy.sh` à la racine. Testé pour de vrai **en mode local sous Windows (Git Bash)** ; le mode Docker est écrit mais n'a jamais tourné (pas de Docker ici).

- [x] `deploy.sh` (démarrer, `stop`, `restart`, `status`, `logs`, `--docker`, `--local`, `--smoke`, `--sans-donnees`, `--aide`)
- [x] Prérequis vérifiés automatiquement : `curl`, Python ≥ 3.8, et détection de Docker (installé **et** démarré, `docker compose` présent) ; message clair sinon
- [~] Construction automatique de l'image : `docker compose up --build` en mode Docker (jamais exécuté ici)
- [~] Lancement automatique du conteneur, attente de l'état « healthy » (`--wait`) : idem
- [x] Dépendances du backend : aucune aujourd'hui ; si `requirements.txt` en liste une, `deploy.sh` crée `.venv` et l'installe (branche écrite, non exercée faute de dépendance)
- [x] Configuration des services : lecture de `.env`, port et adresse, téléchargement, préparation, appel d'API
- [x] Gestion des erreurs : `set -euo pipefail`, codes de sortie distincts (1 prérequis, 2 usage, 3 port occupé, 4 échec du démarrage ou d'un contrôle), erreurs non fatales signalées (téléchargement incomplet, API de change)
- [~] Permissions d'exécution : voir le point d'attention ci-dessous (le bit exécutable doit être enregistré dans Git au commit)
- [x] Arrêt et redémarrage : `./deploy.sh stop` et `restart`, sans processus orphelin (vérifié : port libéré)
- [x] Test du déploiement automatisé : `./deploy.sh --smoke` (10 contrôles HTTP) et 12 tests Python qui lancent le vrai script

**Point d'attention : le bit exécutable.** Sous Windows, Git n'enregistre pas le droit d'exécution. Pour que `./deploy.sh` marche après un `git clone` sous Linux ou macOS, il faut l'enregistrer au moment du commit : `git add --chmod=+x deploy.sh` (idem pour les autres scripts). Sinon : `bash deploy.sh` fonctionne toujours. Le workflow GitHub fait `chmod +x` lui-même et ne détecterait donc pas l'oubli.

## 5. Configuration réseau et permissions

- [ ] Environnement Linux cible identifié
- [~] Ports : liste fermée, écoute locale par défaut ; pare-feu non configuré
- [~] Accès depuis le navigateur : en local seulement
- [ ] Permissions des fichiers et scripts
- [x] Privilèges du conteneur limités (utilisateur non root, `cap_drop: ALL`, `no-new-privileges`, lecture seule) : écrit, pas vérifié dans un conteneur
- [x] Communications avec l'API : HTTPS, délai, `User-Agent` ; pas de clé à protéger ; politique de contenu (`connect-src 'self'`), Leaflet avec empreinte d'intégrité
- [x] Gestion des secrets : `.env` ignoré, jamais envoyé au navigateur
- [ ] Test depuis un autre poste

## 6. Portabilité et robustesse

- [ ] Linux
- [~] Windows : lancement réel réussi (Git Bash) après correction de l'encodage
- [ ] macOS
- [x] Pas de chemin absolu propre à une machine
- [~] Comportement sans Docker : `lancer_mp.sh` fonctionne sans Docker ; le repli automatique viendra avec `deploy.sh`
- [~] Port déjà utilisé : détecté, message clair (pas rejoué de bout en bout)
- [x] API indisponible : testé en simulation (10 tests), prix en dollars conservés
- [x] Erreurs réseau : message dans la page, téléchargements avec reprise
- [x] Aucune information sensible dans le frontend
- [~] Redémarrage des conteneurs : `restart: unless-stopped` écrit, pas testé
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
| Backend Python | [x] (préparation et client d'API ; pas de serveur applicatif) |
| `Dockerfile` | [ ] |
| `nginx.conf` | [ ] |
| `deploy.sh` | [ ] |
| `compose.yaml` | [ ] |
| `.gitignore` | [x] |
| `.env.example` | [x] |
| Fichier de dépendances | [x] |
| `README.md` | [~] |
| Déploiement reproductible | [ ] |

## Plan d'action pour la suite

1. **`deploy.sh` unique : fait** (voir ACTIONS_REALISEES, §29 à 33). Reste : tester le mode Docker, et une actualisation périodique des données en mode local (aujourd'hui `restart` ou `./deploy.sh` après suppression de `data/brut` les rafraîchit).
2. **Serveur web : fait** (voir ACTIONS_REALISEES, étape 2) : serveur Python restreint, en-têtes de sécurité, Leaflet avec empreinte ; `nginx.conf` reste à valider avec `nginx -t`.
3. **Docker** (1 à 2 jours) : `Dockerfile` (image légère, utilisateur non root, `HEALTHCHECK`), `compose.yaml` (port, volume `data/`, redémarrage, `.env`), `deploy.sh` utilisant Docker s'il est présent.
4. **Portabilité et tests** (1 jour) : Linux, macOS, cas d'échec rejoués (Docker absent, port occupé, API coupée), test de fumée du déploiement, intégration continue.
5. **Documentation et rendu** (1 jour) : README complet (clonage, `./deploy.sh`, arrêt et redémarrage, réseau, erreurs fréquentes), essai sur une machine propre, test par une personne extérieure, démonstration.

**Priorité si le temps manque** : 1, puis 3, puis 5 (l'étape 2 est faite) (ce sont elles qui permettent `git clone` puis `./deploy.sh`).

**À réutiliser** : la branche `deploiement-html` contient un `deploy.sh`, un `Dockerfile`, un `docker-compose.yml`, un serveur Python restreint et une intégration continue déjà écrits et testés pour le projet des conflits ; les adapter aux matières premières sera plus rapide que de les refaire.
