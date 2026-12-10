# Plan : lancer la carte quand l'utilisateur n'a pas Python

Statut : **plan, rien n'est encore implémenté** (version du 11 décembre 2026, branche de travail `python-portable`).

## Objectif

Sur une machine qui n'a que `bash` et `curl` (plus `tar` et `gzip`, présents par défaut sur macOS, Linux et Git Bash), la commande `bash deploy.sh` doit pouvoir démarrer la carte, **après que la personne a accepté** l'installation d'un Python portable.

Décisions de l'utilisateur (11/12/2026) :
- les trois systèmes sont couverts : macOS, Linux, Windows (Git Bash) ;
- l'installation de Python est **demandée par une question « o/n » posée dans le terminal** ; aucun téléchargement silencieux.

## Principes

1. **Docker garde la priorité.** Si Docker est installé et démarré, `deploy.sh` l'utilise comme aujourd'hui et ne touche à rien d'autre.
2. **Python du système d'abord.** Le Python portable n'est proposé que si aucun Python 3.8 ou plus récent n'est trouvé. On vise une version unique, **3.11**, la même que le Dockerfile et la CI.
3. **Rien n'est installé hors du dossier du projet.** Tout va dans `.python/` (ignoré par Git et par Docker). Pour désinstaller : supprimer ce dossier.
4. **Aucun programme n'est lancé avant la vérification de son empreinte SHA-256.** L'empreinte vient d'un fichier **versionné dans le dépôt** (relu en revue), pas d'un fichier téléchargé au même moment au même endroit. HTTPS seulement, jamais `curl … | sh`.
5. **Pas de question sans terminal.** Sans terminal (CI, tube, cron), le script s'arrête avec un message et le code 1, sans rien télécharger.

## Étapes

### Étape 1 : relever les sources officielles (avec l'accord de l'utilisateur)
- Choisir une version fixée de Python 3.11 dans les publications de **python-build-standalone** (dépôt officiel à confirmer : il a changé de propriétaire ; de mémoire, non vérifié).
- Pour chaque système, relever le nom exact de l'archive, son adresse HTTPS et son empreinte SHA-256, publiée avec la version : macOS Intel, macOS Apple, Linux x86-64, Linux ARM64, Windows x86-64.
- Les enregistrer dans **`python_portable.csv`** (à la racine, à côté de `outils.sh`) : système, processeur, adresse, empreinte, taille, date du relevé, version.
- Choisir les archives « install_only » en `.tar.gz` (de mémoire, non vérifié) : Git Bash et macOS n'ont pas de décompresseur `zstd` par défaut.
- **Fait quand** : chaque ligne a une adresse et une empreinte relevées sur la page officielle, et la taille réelle de chaque archive est notée.
- Besoin de l'accord de l'utilisateur pour télécharger la liste d'empreintes (quelques Ko) ; pas besoin des archives complètes.

### Étape 2 : détecter le système et trouver Python (`outils.sh`)
- Nouvelle fonction qui lit `uname -s` et `uname -m` : `Darwin`, `Linux`, `MINGW*`/`MSYS*`/`CYGWIN*` ; `x86_64`, `arm64`/`aarch64`. Système inconnu : message clair, arrêt.
- `trouver_python` regarde **d'abord** `.python/` (chemins différents selon le système : `bin/python3` sous Linux et macOS, `python.exe` sous Windows ; à vérifier sur l'archive), puis `python3`, puis `python`.
- **Piège macOS** : `python3` peut être un faux programme qui ouvre une fenêtre d'installation des outils Apple. On teste donc `python3 -c 'import sys…'` et pas seulement `command -v`.
- **Fait quand** : le test d'un `python3` factice (script qui échoue) est refusé ; un Python 3.8 ou plus récent réel est accepté.

### Étape 3 : télécharger, vérifier, installer (`outils.sh`)
- Télécharger avec `curl -fL --proto '=https'` dans un dossier temporaire, avec les délais déjà utilisés par `telecharger.sh`.
- Calculer l'empreinte avec l'outil disponible : `sha256sum` (Linux, Git Bash), `shasum -a 256` (macOS), à défaut `openssl dgst -sha256`.
- **Empreinte différente** : supprimer le téléchargement, message « fichier refusé », code 4. Rien n'est extrait ni lancé.
- Empreinte correcte : extraire avec `tar -xzf` dans `.python/`, puis lancer `--version` pour confirmer.
- Téléchargement interrompu ou disque plein : supprimer le fichier partiel, code 4.
- **Fait quand** : un test avec une archive locale à mauvaise empreinte est refusé, et avec la bonne empreinte l'installation réussit.

### Étape 4 : poser la question (`deploy.sh`)
- La question est écrite sur **stderr** et la réponse lue sur **`/dev/tty`**, car `trouver_python` est appelé dans `$(…)` qui capture la sortie standard.
- Texte : « Python 3.8 ou plus récent est absent. Télécharger Python 3.11 (environ N Mo) dans `.python/` ? (o/n) ». Le N vient du fichier de l'étape 1.
- **Oui** : étapes 3 puis la suite normale de `deploy.sh`.
- **Non** : le message explique comment installer Python soi-même (une ligne par système) et le script s'arrête avec le code 1.
- **Pas de terminal** : arrêt avec le code 1, sans question. Option `--installer-python` pour répondre « oui » d'avance (scripts, CI).
- Les commandes `stop`, `status` et `logs` ne posent jamais la question.
- Le même mécanisme sert à `matieres_premieres/lancer_mp.sh`, qui utilise aussi `trouver_python`.
- Pour les tests, la réponse peut être imposée par une variable d'environnement (`DEPLOY_REPONSE=o|n`), comme `DEPLOY_ENV` pour les droits de `.env`.
- **Fait quand** : « n » s'arrête avec le code 1 et le message ; « o » installe ; sans terminal, aucune question.

### Étape 5 : cas particuliers par système
- **Windows (Git Bash)** : vérifier le format de l'archive et l'emplacement de `python.exe` ; confirmer que `tar` et l'outil d'empreinte existent. Sinon, message qui renvoie vers python.org et code 1.
- **macOS** : le piège du faux `python3` (étape 2), et le premier lancement d'un programme téléchargé peut être bloqué par Gatekeeper (à vérifier ; de mémoire, non vérifié).
- **Linux** : vérifier le cas d'une distribution minimale sans `tar` ou sans certificats (`ca-certificates`).
- Réseau absent ou proxy : message explicite (« téléchargement impossible, vérifiez la connexion »).

### Étape 6 : fichiers d'accompagnement
- `.gitignore` et `.dockerignore` : ajouter `.python/`.
- Code de sortie documenté dans l'en-tête de `deploy.sh` : 1 pour « Python refusé ou introuvable », 4 pour « téléchargement ou empreinte en échec ».
- Procédure de mise à jour : comment relever à nouveau les empreintes quand on change de version de Python (à écrire dans ce fichier une fois la procédure vécue).

### Étape 7 : tests automatiques (`matieres_premieres/tests/`)
- Choix de la ligne du CSV selon le système et le processeur (dont un système inconnu).
- Empreinte mauvaise : refus et fichier supprimé ; empreinte bonne : installation.
- Saut du téléchargement si `.python/` contient déjà un Python valide.
- Réponse « n », réponse « o », absence de terminal.
- Faux `python3` refusé.
- Sources locales `file://`, comme les tests de `telecharger.sh` : aucun accès au réseau.

### Étape 8 : tests réels et CI
- **Conteneur Ubuntu** minimal avec seulement `bash`, `curl`, `tar`, `gzip` : `bash deploy.sh --installer-python --local --smoke`. Nécessite de télécharger l'image Ubuntu (accord de l'utilisateur).
- **CI GitHub** : un job avec un `PATH` réduit sans Python, sur Linux, macOS et Windows ; téléchargement réel, donc `continue-on-error` comme le job « téléchargement ». C'est le seul moyen de tester Windows et macOS depuis ici.
- **Fait quand** : `/sante` répond 200 depuis la machine sans Python.

### Étape 9 : documentation et livraison
- Section « sans Python » dans `restitution/test-autre-ordinateur/README.md` : décompression du zip (le zip perd le droit d'exécution : `bash deploy.sh`, pas `./deploy.sh`), la question « o/n », comment supprimer `.python/`.
- `README.md` et un paragraphe dans la restitution (§64).
- Deux commits (code et tests, puis documentation), `/code-review`, puis décision de l'utilisateur de pousser. Puis fusion dans `romane-v2` ; la branche de travail protège `romane-v2` d'ici là.

## Risques

| Risque | Parade |
|---|---|
| L'adresse d'une archive disparaît ou change | version fixée dans le CSV ; message d'échec clair ; procédure de mise à jour |
| Archive compromise | empreinte vérifiée avant toute exécution ; limite : on fait confiance à la source officielle au moment du relevé |
| Windows ou macOS non testable ici | CI GitHub ; résultats à consigner dans la restitution |
| Archive lourde, connexion lente | question avec la taille annoncée avant le téléchargement ; délais de `curl` |
| Le faux `python3` de macOS | test d'exécution, pas seulement de présence |
| Question lue dans `$(…)` | lecture sur `/dev/tty`, écriture sur stderr |

## Hypothèses non vérifiées (à contrôler à l'étape 1)

- Existence, pour chaque système, d'archives « install_only » en `.tar.gz` avec leurs empreintes publiées.
- Emplacement de `python3` et `python.exe` après extraction.
- Taille de chaque archive et espace disque après extraction.
- Comportement de Gatekeeper sur macOS.
- Présence de `tar` et d'un outil SHA-256 dans toutes les installations de Git Bash.

## Questions ouvertes

1. Accord pour télécharger la liste d'empreintes officielles (étape 1) ?
2. Accord pour télécharger l'image Ubuntu du test réel (étape 8) ?
3. Fusion finale : dans `romane-v2` directement, ou par pull request ?
