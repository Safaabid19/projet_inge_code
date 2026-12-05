# Checklist : de « Docker indisponible » jusqu'au rendu

Établie le 16 novembre 2026 à partir de l'état du dépôt (branche `romane-v2`) et de la consigne « Projet inge code ».
Point de départ : section 6, « Tester le comportement lorsque Docker est indisponible ».

Légende : `[ ]` à faire · `[x]` fait. Chaque test doit laisser une trace dans `restitution/` : commande lancée, sortie copiée-collée, résultat (✅ / ❌), date. C'est le même format que [test_port_occupe.md](test_port_occupe.md).

**Les durées sont estimées** pour une personne qui découvre Docker et le DevOps. Elles comprennent la lecture, les essais ratés et la rédaction de la trace. Elles ne comprennent pas le temps d'attente d'une personne extérieure.

---

## Récapitulatif des durées (estimées)

| Étape | Contenu | Durée estimée |
|---|---|---|
| 0 | Remettre le dépôt en ordre | 20 à 40 min |
| 6.1 | Docker indisponible | 30 à 45 min |
| 6.2 | Port déjà utilisé | 45 min à 1 h |
| 6.3 | API indisponible | 45 min à 1 h |
| 6.4 | Erreurs réseau | 45 min à 1 h |
| 6.5 | Informations sensibles dans le frontend | 30 à 45 min |
| 6.6 | Premier lancement Docker sur ce Mac et redémarrage des conteneurs | 1 h 30 à 2 h 30 |
| 6.7 | Reproductibilité | 1 h à 1 h 30 |
| 7 | Documentation (README) | 3 h à 5 h |
| 8 | Tests finaux | 4 h à 6 h |
| 9 | Livrables et conformité du dépôt | 1 h 30 à 2 h 30 |
| **Total** | | **environ 14 h 35 à 22 h 40**, soit 3 à 4 jours de travail |

Section 6 seule : 5 h 45 à 8 h 30.

---

## Étape 0 : remettre le dépôt en ordre (20 à 40 min)

- [ ] Vérifier la branche active : `git status` (attendu : `romane-v2`).
- [ ] Commiter les deux comptes rendus du 14/11 qui ne sont pas encore suivis par Git : `restitution/test_deploiement_autre_ordinateur.md` et `restitution/test_port_occupe.md`.
- [ ] Décider du sort de `.claude/CLAUDE.md` et de `documentation_fichiers_matprem.md`, eux aussi non suivis : les commiter ou les ajouter à `.gitignore`.
- [ ] Regarder le contenu du stash `version avant avancee safa 11 11` (`git stash show -p stash@{0}`), puis décider de le garder ou de le supprimer. La suppression est définitive : relisez son contenu avant.
- [ ] `git pull` pour récupérer d'éventuels commits de Safa.

---

## 6. Portabilité et robustesse

### 6.1 Docker indisponible (30 à 45 min)

Déjà testé par Safa sous Windows et par GitHub Actions. Ici, il s'agit de le rejouer sur macOS, où Docker est installé.

- [ ] Quitter Docker Desktop : `osascript -e 'quit app "Docker"'`, puis vérifier avec `docker info` (attendu : erreur « Cannot connect to the Docker daemon »).
- [ ] Mode automatique : `./deploy.sh ; echo "code=$?"`
  - attendu : `attention : Docker indisponible : démarrage en local`, puis `carte démarrée`, puis `code=0` ;
  - ouvrir http://localhost:8001/ et vérifier que la carte s'affiche.
- [ ] `./deploy.sh stop`.
- [ ] Mode Docker forcé : `./deploy.sh --docker ; echo "code=$?"` (attendu : `ERREUR : Docker n'est pas disponible…` et `code=1`).
- [ ] `./deploy.sh status` et `./deploy.sh stop` sans Docker : ils doivent répondre sans planter.
- [ ] Relancer Docker Desktop : `open -a Docker`, puis attendre que `docker info` réponde.
- [ ] Trace écrite : `restitution/test_docker_indisponible.md`.

### 6.2 Port déjà utilisé (45 min à 1 h)

**Le test du 14/11 ne couvre pas ce cas.** Il a relancé la carte alors qu'elle tournait déjà, et le script a répondu « déjà démarrée ». Il faut tester un **autre programme** qui occupe le port 8001.

- [ ] Arrêter la carte : `./deploy.sh stop`.
- [ ] Occuper le port avec un autre programme : `python3 -m http.server 8001 --bind 127.0.0.1 &`
- [ ] Voir qui occupe le port : `lsof -i :8001`
- [ ] Mode local : `./deploy.sh --local ; echo "code=$?"` (attendu : `le port 8001 est déjà utilisé…` et `code=3`).
- [ ] Contournement documenté : `PORT_MP=8011 ./deploy.sh --local`, puis ouvrir http://localhost:8011/, puis `PORT_MP=8011 ./deploy.sh stop`.
- [ ] Mode Docker, avec le port toujours occupé : `./deploy.sh --docker ; echo "code=$?"`
  - Point à surveiller : `deploy.sh` ne vérifie pas le port en mode Docker. Je suppose que l'échec viendra de `docker compose`, avec le message « le conteneur n'est pas devenu healthy » et le code 4, ce qui serait trompeur. Notez le message réel.
  - Si le message est trompeur : ajouter `port_occupe "$PORT"` au début de `docker_demarrer` dans `deploy.sh`, comme pour le mode local. Faire relire la modification par Safa.
- [ ] Libérer le port : `kill %1` (ou `kill <PID>` relevé par `lsof`).
- [ ] Compléter `restitution/test_port_occupe.md`.

### 6.3 API indisponible (45 min à 1 h)

Testé en simulation seulement (tests unitaires). Il faut un essai réel.

- [ ] Mettre de côté le cache des taux : `mv matieres_premieres/data/change.json /tmp/change.json.bak`
- [ ] Démarrer la carte avec une adresse d'API qui ne répond pas : `CHANGE_API_URL=http://127.0.0.1:9/v1 ./deploy.sh --local restart`
  - attendu : un avertissement « API de change indisponible », mais la carte démarre.
- [ ] Interroger la route : `curl -s -w "\nHTTP %{http_code}\n" http://127.0.0.1:8001/api/change`. Noter le code HTTP et la réponse.
- [ ] Dans le navigateur : la carte s'affiche, les prix sont en dollars, il n'y a pas d'écran blanc. Ouvrir la console (Cmd+Option+I) et noter les erreurs.
- [ ] Variante hors ligne volontaire : `API_CHANGE=0 ./deploy.sh --local restart`.
- [ ] Remettre le cache en place : `mv /tmp/change.json.bak matieres_premieres/data/change.json`, puis `./deploy.sh restart`.
- [ ] Limite à noter : `compose.yaml` ne transmet pas `CHANGE_API_URL` au conteneur, donc ce test ne marche qu'en mode local. En mode Docker, seule la variante `API_CHANGE=0` est testable telle quelle.
- [ ] Trace écrite : `restitution/test_api_indisponible.md`.

### 6.4 Erreurs réseau (45 min à 1 h)

- [ ] Carte lancée, couper le Wi-Fi, puis recharger la page :
  - Leaflet (la bibliothèque de carte) est servi par la carte ; seul le fond de carte vient d'internet (arcgisonline.com). Attendu : pays et données affichés, fond absent, avis « Fond de carte non mis à jour ». Noter ce qui s'affiche et ce qui manque ;
  - noter si un message d'erreur apparaît dans la page.
- [ ] Wi-Fi coupé, données déjà présentes : `./deploy.sh --local restart` (attendu : démarrage avec les données existantes, et des avertissements de téléchargement).
- [ ] Wi-Fi coupé : `./deploy.sh --local --sans-donnees --smoke ; echo "code=$?"`
- [ ] Rallumer le Wi-Fi, puis `./deploy.sh restart`.
- [ ] Trace écrite : `restitution/test_erreurs_reseau.md`. Si la carte est inutilisable sans internet, le dire honnêtement dans le README : c'est une limite, pas forcément un défaut.

### 6.5 Aucune information sensible dans le frontend (30 à 45 min)

- [ ] `./deploy.sh --smoke`. Il contrôle déjà que `/.env`, `/python/preparer.py`, `/telecharger.sh` et `/data/` répondent 404.
- [ ] Dans le navigateur : clic droit, « Afficher la source ». Vérifier qu'aucune clé, adresse IP, chemin de votre Mac (`/Users/...`) ou nom d'utilisateur n'apparaît.
- [ ] Outils de développement, onglet Réseau : le navigateur ne doit appeler que `localhost:8001` et arcgisonline.com. Aucun appel direct à Frankfurter.
- [ ] Recherche dans les fichiers servis : `grep -nE "key|token|secret|password|/Users/" matieres_premieres/carte_mp.*`
- [ ] Trace écrite : un paragraphe dans `restitution/test_docker_indisponible.md` ou dans un fichier dédié.

### 6.6 Premier lancement Docker sur ce Mac, puis redémarrage des conteneurs (1 h 30 à 2 h 30)

Le mode Docker n'a jamais été lancé sur une machine de l'équipe, seulement par GitHub Actions. Docker tourne sur ce Mac : c'est le moment.

**Mini-lexique.**
- **Image** : le modèle, fabriqué à partir du `Dockerfile`.
- **Conteneur** : l'image en train de tourner.
- **`compose.yaml`** : la recette qui lance le conteneur avec ses réglages (port, volume, sécurité).
- **Volume** : un dossier qui survit à l'arrêt du conteneur. Ici, il garde les données téléchargées.

- [ ] Lire [3-docker/README.md](3-docker/README.md), puis le `Dockerfile` et `compose.yaml` ligne par ligne (environ 30 min) : pour chaque ligne, savoir dire à quoi elle sert.
- [ ] Premier lancement : `./deploy.sh --docker ; echo "code=$?"`. La première construction est longue, car il faut télécharger `python:3.11-slim`.
- [ ] Observer :
  - `docker images` : l'image `carte-matieres-premieres` existe ;
  - `docker compose ps` : l'état est `healthy` ;
  - `./deploy.sh logs` (Ctrl+C pour quitter) ;
  - `docker volume ls` : le volume des données existe.
- [ ] Test de fumée en Docker : `./deploy.sh stop`, puis `./deploy.sh --docker --smoke ; echo "code=$?"` (attendu : `RÉUSSI` et `code=0`).
- [ ] Redémarrage simple : `./deploy.sh --docker`, puis `docker compose restart`, puis `docker compose ps` (attendu : retour à `healthy` en moins d'une minute environ, car le `start_period` est de 30 s).
- [ ] `./deploy.sh restart` en mode Docker : la page répond toujours, et les données sont conservées (pas de nouveau téléchargement complet).
- [ ] Redémarrage de Docker lui-même, ce qui simule un redémarrage de la machine (`restart: unless-stopped`) :
  - le conteneur tournant, faire `osascript -e 'quit app "Docker"'`, puis `open -a Docker` ;
  - attendu : le conteneur repart seul (`docker compose ps`). Ce point n'a encore jamais été testé.
- [ ] `./deploy.sh stop`.
- [ ] Trace écrite : `restitution/test_docker_macos.md`.

### 6.7 Reproductibilité (1 h à 1 h 30)

- [ ] Cloner dans un dossier vierge : `cd /tmp && git clone -b romane-v2 https://github.com/romanecrmld/projet_ingenieurie_code.git essai && cd essai`
- [ ] `./deploy.sh --smoke ; echo "code=$?"` une première fois, puis une deuxième fois. Le résultat doit être identique.
- [ ] Reconstruire l'image sans cache : `docker compose build --no-cache`, puis `./deploy.sh --docker --smoke`.
- [ ] Vérifier que les versions sont figées :
  - Leaflet est en `1.9.4`, avec une empreinte d'intégrité ;
  - l'image de base `python:3.11-slim` n'est fixée qu'à la version mineure : le noter comme limite ;
  - `requirements.txt` ne contient aucune dépendance externe.
- [ ] Vérifier qu'aucune étape manuelle n'a été nécessaire : pas de `chmod`, pas de `.env` à créer, pas d'installation en plus.
- [ ] Nettoyer : `./deploy.sh stop`, puis `cd /tmp && rm -rf essai`. Vérifiez le chemin avant le `rm -rf`.
- [ ] Trace écrite : `restitution/test_reproductibilite.md`.

---

## 7. Documentation (3 h à 5 h)

**Constat** : le `README.md` à la racine ne mentionne pas `deploy.sh`, et sa section « Lancer le projet » renvoie encore à `bash lancer_mp.sh`. Or c'est le premier fichier que lira le professeur. Une grande partie du contenu existe déjà dans `restitution/` : il faut la reprendre et la condenser.

- [ ] Plan du README, dans cet ordre : objectif, démarrage rapide (3 commandes), architecture, technologies, prérequis, déploiement, variables, réseau, accès, arrêt et redémarrage, erreurs fréquentes.
- [ ] **Démarrage rapide** en tête de fichier : `git clone …`, `cd projet_ingenieurie_code`, `./deploy.sh`, puis l'adresse http://localhost:8001/.
- [ ] Objectif et valeur ajoutée de l'application (reprendre la partie 2 du README actuel).
- [ ] Architecture frontend/backend : un schéma texte simple (navigateur → `serveur.py` → API Frankfurter ; `telecharger.sh` → `preparer.py` → `data/mp.json`), et le mode Docker comparé au mode local.
- [ ] Technologies : HTML/CSS/JS, Leaflet 1.9.4, Python ≥ 3.8 sans bibliothèque externe, Bash, curl, Docker et Docker Compose (facultatifs).
- [ ] Prérequis par système (macOS, Linux, Windows avec Git Bash), et ce qui se passe si Docker manque (renvoi au test 6.1).
- [ ] Clonage du dépôt (avec la branche, voir l'étape 9).
- [ ] Procédure de déploiement et fonctionnement de `deploy.sh` : commandes, options, codes de sortie. Reprendre l'aide de `./deploy.sh --aide` et [4-deploy-sh/README.md](4-deploy-sh/README.md).
- [ ] Variables d'environnement : tableau à partir de `.env.example`.
- [ ] Configuration réseau : `127.0.0.1` par défaut, `HOTE=0.0.0.0` pour ouvrir au réseau, pare-feu. Résumer [guide-reseau.md](5-reseau-permissions/guide-reseau.md) et y renvoyer.
- [ ] Accès à l'application, depuis le poste lui-même et depuis un autre poste.
- [ ] Arrêt et redémarrage : `./deploy.sh stop`, `restart`, `status`, `logs`.
- [ ] Erreurs fréquentes, construites à partir des tests 6.1 à 6.4 :

  | Symptôme | Cause | Solution |
  |---|---|---|
  | `Permission denied` sur `./deploy.sh` | | `bash deploy.sh` ou `chmod +x deploy.sh` |
  | Port déjà utilisé (code 3) | | |
  | Docker indisponible | | |
  | Prix seulement en dollars | | |
  | Carte vide sans internet | | |
  | Conteneur pas « healthy » (code 4) | | |

- [ ] Mettre à jour [avancement/README.md](avancement/README.md). Son tableau des livrables indique encore `Dockerfile`, `deploy.sh` et `compose.yaml` comme « pas faits », alors qu'ils existent.
- [ ] Vérifier les liens. Le skill `/restitution` contient un contrôle des liens (`verifier_liens.py`).

---

## 8. Tests finaux (4 h à 6 h, plus l'attente d'une personne extérieure)

- [ ] Cloner sur un environnement propre, **sans `-b`**, comme le fera le professeur : `git clone https://github.com/romanecrmld/projet_ingenieurie_code.git`. Ce test n'a de sens qu'une fois l'étape 9 (fusion dans `main`) faite.
- [ ] Exécuter `./deploy.sh` sans aucune autre commande.
- [ ] Vérifier le démarrage du serveur web : `./deploy.sh status`.
- [ ] Vérifier l'affichage de la page HTML, le chargement du CSS et du JS (onglet Réseau : tout en 200), et l'appel `/api/change` (prix en euros).
- [ ] Tester les fonctionnalités principales : choix d'une matière, bascule entre production et réserves, clic sur un pays.
- [ ] Lire les logs Docker : `./deploy.sh logs` ou `docker compose logs --tail 50`. Vérifier l'absence d'erreur et de trace Python.
- [ ] Vérifier que le workflow GitHub Actions est vert sur le dernier commit (onglet « Actions »). Les commits postérieurs à `b0e0cf8` n'ont pas été vérifiés.
- [ ] Faire tester par une personne extérieure, idéalement sous Linux ou Windows :
  - lui envoyer [test-autre-ordinateur/README.md](test-autre-ordinateur/README.md) ;
  - récupérer ses sorties de terminal.
- [ ] Corriger les erreurs trouvées, puis refaire le clonage propre et `./deploy.sh --smoke`.
- [ ] Préparer la démonstration (environ 1 h) :
  - un scénario de 5 minutes : clone, `./deploy.sh`, la carte, un cas d'erreur (port occupé), `./deploy.sh stop` ;
  - un plan B hors ligne : `--sans-donnees` et des données déjà téléchargées ;
  - les questions probables : pourquoi pas Nginx dans l'image ? pourquoi un utilisateur non root ? à quoi sert le volume ?

---

## 9. Livrables et conformité du dépôt (1 h 30 à 2 h 30)

- [ ] **Bloquant : fusionner `romane-v2` dans `main`.** Aujourd'hui, `origin/main` ne contient que `.gitignore`, `README.md`, `conflits/`, `matieres_premieres/` et `numiqo.numbers`. Il n'y a ni `deploy.sh`, ni `Dockerfile`, ni `compose.yaml`. Un `git clone` sans option donne `main`, donc `./deploy.sh` n'existerait pas pour le professeur.
  - Se mettre d'accord avec Safa, et décider aussi du sort de la branche `deploiement-html`.
  - Passer par une pull request sur GitHub (relecture possible), plutôt que par une fusion directe.
- [ ] Valider `nginx.conf`, qui n'a jamais été exécuté. Pas besoin d'installer Nginx : `docker run --rm -v "$PWD/matieres_premieres/nginx.conf:/etc/nginx/conf.d/default.conf:ro" nginx:1.27 nginx -t`
  - Les lignes `ssl_certificate` sont commentées alors que le serveur écoute en `443 ssl`. Je suppose que `nginx -t` échouera pour cette raison. Soit générer un certificat de test, soit indiquer dans le README que ce fichier est un modèle pour une mise en production, non utilisé par `deploy.sh`.
- [ ] Décider du sort de `numiqo.numbers` (840 Ko, versionné sans explication) et de `Risk Sentiment Letter.pdf`.
- [ ] Contrôler les fichiers suivis : `git ls-files`. Aucun `.env`, aucune donnée téléchargée, aucun fichier personnel.
- [ ] Vérifier que le bit exécutable est présent sur les scripts : `git ls-files -s deploy.sh outils.sh matieres_premieres/*.sh` (attendu : `100755`).
- [ ] Cocher chaque livrable de la consigne :
  - [ ] dépôt structuré ;
  - [ ] application HTML/CSS/JS ;
  - [ ] backend Python ;
  - [ ] `Dockerfile` ;
  - [ ] `nginx.conf` ;
  - [ ] `deploy.sh` ;
  - [ ] `compose.yaml` ;
  - [ ] `.gitignore` ;
  - [ ] `.env.example` ;
  - [ ] `requirements.txt` ;
  - [ ] `README.md` ;
  - [ ] déploiement reproductible.

---

## Ordre conseillé si le temps manque

1. **Étape 9, fusion dans `main`** : sans elle, l'objectif final (`git clone`, puis `./deploy.sh`) échoue.
2. **Section 7, README** : c'est ce que le professeur lit en premier.
3. **6.6, Docker sur ce Mac** : c'est la partie la moins maîtrisée de l'équipe, et la plus probable en question à l'oral.
4. **Section 8** : clonage propre et personne extérieure.
5. Les autres tests de la section 6 (6.1 à 6.5 et 6.7).
