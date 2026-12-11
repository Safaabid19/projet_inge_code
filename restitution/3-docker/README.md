# 3. Docker

[Restitution](../README.md) · [État des cases cochées](../avancement/README.md)

Section 3 de la consigne : `Dockerfile`, `compose.yaml`, script d'entrée, et comment le vérifier sans installer Docker. Travail du 11 novembre 2026, branche `romane-v2`. Les numéros de paragraphe (§) se suivent d'un dossier à l'autre.

## Étape 3 : Docker (section 3 de la consigne)

**Important : l'image n'a pas été construite ni lancée.** Docker n'est installé ni sous Windows ni via WSL sur cette machine. Tout ce qui suit est écrit, contrôlé par des tests de lecture et par une exécution locale du script d'entrée, mais pas dans un conteneur.

**Mise à jour du 29 novembre 2026** : depuis, l'image a été construite et lancée sur un Mac (Docker 29.9.2), dans un essai isolé (`./deploy.sh --docker --smoke` réussi).

### 21. Fichiers créés
- [Dockerfile](../../Dockerfile) : `python:3.11-slim` (multi-architecture) ; installe `curl` (utilisé par `telecharger.sh`) sans laisser de cache ; utilisateur sans privilèges (`uid 10001`) ; `pip install` seulement s'il existe une dépendance (aujourd'hui aucune) ; copie uniquement `matieres_premieres/` et `docker/` ; corrige d'éventuelles fins de ligne Windows ; `HEALTHCHECK` sur `/sante` ; `ENTRYPOINT` sur le script d'entrée.
- [docker/entrypoint.sh](../../docker/entrypoint.sh) : **le serveur démarre en premier**, la préparation des données se fait en arrière-plan (téléchargement, préparation, taux de change), puis une actualisation toutes les `ACTUALISER_HEURES` (24). Le contrôle de santé répond donc sans attendre, et la page affiche « Données absentes » au lieu d'une erreur de connexion. Un échec de téléchargement ou d'API est signalé et n'arrête rien.
- [compose.yaml](../../compose.yaml) : nom de fichier demandé par la consigne. Port publié sur `127.0.0.1` par défaut (`HOTE` pour ouvrir au réseau, `PORT_MP` pour changer de port), volume `donnees` pour les données, `restart: unless-stopped`, `init: true`, système de fichiers en lecture seule avec `/tmp` en mémoire, `cap_drop: ALL`, `no-new-privileges`, contrôle de santé.
- [.dockerignore](../../.dockerignore) : exclut `.env`, les données, l'autre projet (`conflits/`), la page `site/` de l'autre branche, les tests, les documents et `numiqo.numbers`.
- [.gitattributes](../../.gitattributes) complété (Dockerfile, compose.yaml : fins de ligne Unix) ; [.env.example](../../.env.example) complété (`HOTE`, `ACTUALISER_HEURES`, `SANS_DONNEES`).

### 22. Amélioration liée
- `preparer.py` écrit maintenant `mp.json` dans un fichier temporaire puis le remplace d'un bloc : le serveur ne peut plus lire un fichier à moitié écrit pendant une actualisation en arrière-plan.

### 23. Tests et vérifications
- [tests/test_docker.py](../../matieres_premieres/tests/test_docker.py) : 19 tests de lecture (sans Docker) : image de base versionnée (jamais `latest`), pas de root, `HEALTHCHECK`, `COPY` de chemins existants, aucun secret copié, cache apt nettoyé, port publié et durcissement dans `compose.yaml`, aucun secret en dur, chaque variable de `compose.yaml` documentée dans `.env.example`, script d'entrée en LF avec `bash -n` valide, serveur lancé avant le travail de fond, `.dockerignore` complet. **55 tests au total, tous passent.**
- **Exécution locale du script d'entrée** (même logique que dans le conteneur, chemins adaptés) : le serveur répond sur `/sante` (200) dès la première seconde, puis la préparation (75 matières) et l'appel d'API de change se terminent en arrière-plan ; la page et `mp.json` sont servis. Processus arrêtés ensuite.

### 24. Ce qui n'est pas vérifié
- **La construction de l'image** (`docker build`) : si une commande de l'image échoue (installation de `curl`, copie, droits), je ne le sais pas.
- **Le lancement du conteneur** : droits d'écriture du volume pour l'utilisateur non root, système de fichiers en lecture seule (un programme qui écrirait ailleurs que dans `data/` ou `/tmp` échouerait), arrêt propre, `docker compose up` de bout en bout, `HEALTHCHECK`.
- Le téléchargement depuis un conteneur (réseau, certificats) et l'actualisation périodique de 24 h.
- Linux et macOS.

**Pour finir la section 3** : installer Docker Desktop (ou Docker Engine sous Linux), puis `docker compose up --build -d`, ouvrir http://localhost:8001, `docker compose ps` (état « healthy ») et `docker compose logs`. Si quelque chose échoue, il faut me donner le message pour que je corrige.

---

## Étape 3 (suite) : de quoi vérifier Docker sans l'installer

Les points restés non vérifiés (construction de l'image, droits du volume avec un utilisateur non root, système de fichiers en lecture seule, téléchargement depuis un conteneur, actualisation de 24 h) demandent Docker. Il n'est pas installé ici, et l'installer (Docker Desktop, WSL2, droits administrateur, redémarrage probable) modifierait la machine : je ne l'ai pas fait. J'ai préparé à la place une vérification automatique sur GitHub.

### 25. Workflow GitHub Actions
[.github/workflows/carte-matieres-premieres.yml](../../.github/workflows/carte-matieres-premieres.yml), déclenché à chaque envoi (et à la demande). Trois étages :
1. **`tests`** : les 55+ tests sous Ubuntu, macOS et Windows, plus `bash -n` sur tous les scripts. Cela donne aussi la première vérification sous Linux et macOS.
2. **`docker`** (après les tests, sans réseau externe) : `docker compose build`, `up --wait` (attend l'état « healthy »), puis des contrôles : page et `/sante` en 200, en-tête de politique de contenu présent, 404 sur `/.env`, `/python/preparer.py`, `/telecharger.sh`, `/data/` ; **uid 10001** (pas root) ; **écriture refusée dans `/app`, permise dans le volume de données et dans `/tmp`** ; `cap_drop: ALL`, `no-new-privileges` et lecture seule confirmés par `docker inspect` ; **aucun `.env` ni dossier `conflits/` dans l'image** ; redémarrage du conteneur ; arrêt en moins de 10 s avec code de sortie 0.
3. **`telechargement`** (réseau réel, `continue-on-error` car il dépend de sites externes) : téléchargement et préparation depuis le conteneur (`mp.json` avec plus de 50 matières), `/api/change` disponible, **actualisation périodique** vue dans les journaux (réglée à 90 s pour l'essai), données conservées après redémarrage (volume).
- Le fichier YAML a été validé (syntaxe lue par PyYAML) mais **jamais exécuté** : c'est GitHub qui l'exécutera.

### 26. Deux corrections dans le script d'entrée
- Le travail de fond est lancé entre parenthèses `( travail_de_fond & )` : sans cela, comme le serveur remplace le script par `exec`, il serait resté un processus zombie à la fin du premier téléchargement.
- Nouveau réglage `ACTUALISER_SECONDES` (prioritaire sur `ACTUALISER_HEURES`), passé par `compose.yaml` et documenté dans `.env.example` : il permet de voir une actualisation en 90 s au lieu d'attendre 24 h.

### 27. Tests
- 3 tests ajoutés (`TestWorkflow`) : le workflow couvre les trois systèmes, chaque point non vérifié localement y figure, et l'étage réseau ne bloque pas le reste. Tous les tests passent.

### 28. Comment finir la vérification
1. Envoyer la branche sur GitHub (`git push -u origin romane-v2`, après commit). Je ne l'ai pas fait : vous n'avez pas demandé d'envoi pour cette branche.
2. Ouvrir l'onglet « Actions » du dépôt et lire les trois étages.
3. Si une étape est rouge, copier le message d'erreur : je corrigerai le fichier concerné.
4. Quand `docker` est vert, cocher dans le [document d'avancement](../avancement/README.md) : construction de l'image, lancement du conteneur, accessibilité, test complet ; quand `telechargement` est vert, l'actualisation et le téléchargement depuis un conteneur.
