# Plan : lancer la carte quand l'utilisateur n'a pas Python

Statut : **jalons 1 à 4 faits le 11/12/2026** : sources officielles, installation vérifiée, question « oui/non » dans `deploy.sh`, tests, conteneurs Ubuntu, CI verte sur Linux, macOS et Windows (exécution 48733217304, commit `aa3fddc`), documentation dans `README.md` et `restitution/`. Reste : relecture `/code-review` et fusion. Version 2 du 11 décembre 2026, relue contre le code (`deploy.sh`, `outils.sh`, `matieres_premieres/lancer_mp.sh`, `matieres_premieres/tests/test_deploy.py`, `.gitignore`, `.dockerignore`, workflow CI). Branche de travail : `python-portable`.

## Objectif

Sur une machine qui n'a que `bash` et `curl` (plus `tar` et `gzip`, présents par défaut sur macOS, Linux et Git Bash), la commande `bash deploy.sh` démarre la carte, **après que la personne a accepté** l'installation d'un Python portable.

Décisions de l'utilisateur (11/12/2026) :
- les trois systèmes sont couverts : macOS, Linux, Windows (Git Bash) ;
- l'installation est **demandée par une question « oui/non » dans le terminal** ; aucun téléchargement silencieux.

**Terminé quand** : sur une machine sans Python, `bash deploy.sh` puis « o » donne une carte dont `/sante` répond 200 ; les tests passent sur les trois systèmes de la CI ; la restitution (§64) est écrite.

## Principes

1. **Docker garde la priorité.** Si Docker est installé et démarré, `deploy.sh` l'utilise comme aujourd'hui. S'il est installé mais **arrêté**, la question le signale (« démarrez Docker, ou installez Python portable »).
2. **Python du système d'abord.** Le Python portable n'est proposé que si aucun Python 3.8 ou plus récent ne fonctionne. Seuil vérifié : `serveur.py`, `api_change.py` et `preparer.py` n'utilisent aucune syntaxe de Python 3.9 ou plus (`validation_llm.py` n'est pas lancé par le déploiement). Version installée : **3.11**, la même que le Dockerfile et la CI.
3. **Rien hors du dossier du projet.** Tout va dans `.python/`, à la racine du dépôt, ignoré par Git et par Docker. Désinstaller = supprimer ce dossier.
4. **Rien n'est extrait ni lancé avant la vérification de l'empreinte SHA-256.** L'empreinte vient d'un fichier **versionné dans le dépôt** et relu en revue, pas d'un fichier téléchargé en même temps. HTTPS seulement (`curl --proto '=https' --tlsv1.2`), jamais `curl … | sh`, aucun binaire dans le dépôt.
5. **Pas de question sans terminal.** Sans terminal (CI, tube, tâche planifiée), le script s'arrête avec le code 1 et un message, sans rien télécharger, sauf si l'option `--installer-python` a été donnée.

## Ce que fait la personne (une fois le travail terminé)

```bash
unzip projet_ingenieurie_code-romane-v2.zip
cd projet_ingenieurie_code-romane-v2
bash deploy.sh            # « bash » : le zip ne garde pas le droit d'exécution
```

Elle répond `o` à la question, puis ouvre l'adresse affichée (`http://localhost:8001/`). Arrêt : `bash deploy.sh stop`. Désinstallation de Python portable : supprimer le dossier `.python/`.

Texte prévu de la question :

```
Python 3.8 ou plus récent est introuvable sur cette machine.
Téléchargement prévu : Python 3.11.x portable (environ N Mo, source officielle python-build-standalone,
empreinte vérifiée), dans <dossier du projet>/.python/. Rien n'est installé ailleurs ; pour l'enlever, supprimez ce dossier.
Python nécessaire au lancement de l'application, autorisez-vous le téléchargement de Python ? (oui/non)
```

En cas de refus : une ligne par système pour installer Python soi-même (python.org, `brew install python3`, `sudo apt install python3`), puis arrêt avec le code 1.

## Étapes, regroupées en jalons

Après chaque jalon : tests, commit sur `python-portable`, et **arrêt pour l'accord de l'utilisateur** avant le suivant.

### Jalon 1 : sources, détection et installation (sans réseau dans les tests)

**Étape 1 : relever les sources officielles** (accord de l'utilisateur requis pour télécharger la liste d'empreintes, quelques Ko).
- Choisir une version fixée de Python 3.11 dans les publications de **python-build-standalone** (dépôt officiel à confirmer : il a changé de propriétaire ; de mémoire, non vérifié).
- Pour macOS Intel, macOS Apple, Linux x86-64, Linux ARM64 et Windows x86-64 : nom de l'archive, adresse HTTPS, empreinte SHA-256, taille.
- Fichier **`python_portable.csv`** à la racine, à côté de `outils.sh` : système, processeur, version, adresse, empreinte, taille, date du relevé.
- Archives « install_only » en `.tar.gz` (de mémoire, non vérifié) : macOS et Git Bash n'ont pas de décompresseur `zstd` par défaut.

**Étape 2 : détecter le système et trouver Python (`outils.sh`).**
- Fonction de détection : `uname -s` (`Darwin`, `Linux`, `MINGW*`/`MSYS*`/`CYGWIN*`) et `uname -m` (`x86_64`, `arm64`/`aarch64`). Système inconnu : message clair, arrêt.
- Le chemin de `.python/` est calculé depuis l'emplacement de `outils.sh` (`BASH_SOURCE`), car `lancer_mp.sh` s'exécute depuis `matieres_premieres/`.
- `trouver_python` reste **sans effet de bord** : il regarde d'abord `.python/` (`bin/python3` sous Linux et macOS, `python.exe` sous Windows ; à vérifier sur l'archive), puis `python3`, puis `python`. Il teste toujours l'exécution (`-c 'import sys…'`), ce qui écarte le faux `python3` de macOS, qui ouvre une fenêtre d'installation des outils Apple.

**Étape 3 : télécharger, vérifier, installer (`outils.sh`).**
- Téléchargement avec `curl -fL --proto '=https' --tlsv1.2` et les délais de `telecharger.sh`, dans un fichier temporaire.
- Empreinte calculée avec `sha256sum` (Linux, Git Bash), `shasum -a 256` (macOS), sinon `openssl dgst -sha256`.
- Empreinte différente : fichier supprimé, message « fichier refusé », **code 4**, rien n'est extrait.
- Empreinte correcte : extraction dans **`.python.tmp/`**, puis renommage en `.python/`. Une extraction interrompue ne laisse donc jamais un Python à moitié installé.
- Un fichier témoin (`.python/VERSION`) garde la version installée. Python est considéré valide s'il s'exécute **et** si sa version est celle du CSV ; sinon il est réinstallé (changement de version).
- Facultatif : une ligne dans `matieres_premieres/data/journal.txt` (« python portable 3.11.x installé »).

**Tests du jalon 1** (`matieres_premieres/tests/`) : un **faux paquet** `.tar.gz` local contenant un faux Python qui affiche la version permet de tester tout le parcours sans réseau, avec des sources `file://` comme `tests/test_telecharger.py`. Cas testés : choix de la ligne du CSV (dont un système inconnu), mauvaise empreinte refusée et fichier supprimé, bonne empreinte installée, extraction interrompue, version différente réinstallée, faux `python3` refusé.

### Jalon 2 : la question dans `deploy.sh`

- Nouvelle fonction **`assurer_python`**, appelée **directement** dans `local_demarrer` à la place de `PYTHON=$(trouver_python)` (`deploy.sh`, ligne 146). Hors de `$(…)`, la question s'écrit normalement et la réponse se lit sur l'entrée standard, si celle-ci est un terminal (`[ -t 0 ]`).
- Ordre : Python du système valide → on continue. Sinon Python portable valide → on continue. Sinon question (ou `--installer-python`) → étape 3 → on continue. Sinon refus → message et code 1.
- Les commandes `stop`, `status` et `logs` ne posent jamais la question.
- **`lancer_mp.sh`** (recommandé) : il ne pose pas la question ; il affiche un message qui renvoie vers `bash deploy.sh`, le point d'entrée officiel.
- Pour les tests, la réponse peut être imposée par `DEPLOY_REPONSE=o|n`, sur le modèle de `DEPLOY_ENV` et `DEPLOY_RUN`.
- En-tête de `deploy.sh` : option `--installer-python` et codes de sortie (1 : Python refusé ou introuvable ; 4 : téléchargement ou empreinte en échec).
- `.gitignore` et `.dockerignore` : ajouter `.python/` et `.python.tmp/` (absents aujourd'hui).
- **Tests** avec la fonction `deploy()` de `tests/test_deploy.py` : réponse « n » (code 1, message), réponse « o » (installation du faux paquet puis démarrage), pas de terminal (code 1, aucune question), `--installer-python`.

### Jalon 3 : CI et test réel

- **Faux `python3` et `python`** (des scripts qui échouent) placés en tête du `PATH` dans un nouveau job CI : ils simulent l'absence de Python sur les trois systèmes. Un « PATH sans Python » n'est pas faisable, car `python3` est dans `/usr/bin` avec `bash`, `curl` et `tar`. Le job lance `bash deploy.sh --local --installer-python --smoke --sans-donnees` avec le vrai téléchargement. Il est marqué `continue-on-error`, comme le job « téléchargement », car il dépend d'un site externe.
- **Conteneur Ubuntu** minimal, depuis le Mac de l'utilisateur : `ubuntu:24.04` avec `curl` et `ca-certificates` seulement. L'image n'aurait pas Python (de mémoire, non vérifié ; à contrôler avec `command -v python3` dans le conteneur). Le téléchargement de l'image demande l'accord de l'utilisateur.
- **Fait quand** : `/sante` répond 200 dans le conteneur et dans les trois jobs CI.

### Jalon 4 : documentation et livraison

- Section « sans Python » dans `restitution/test-autre-ordinateur/README.md` (zip, `bash deploy.sh`, question, désinstallation) ; `README.md` ; restitution §64 et nombre de tests mis à jour.
- Procédure de mise à jour de la version de Python : relever à nouveau les empreintes, modifier le CSV, relancer les tests.
- `/code-review`, puis décision de l'utilisateur de pousser, puis fusion dans `romane-v2`.

## Mettre à jour la version de Python portable

1. Choisir une publication de [python-build-standalone](https://github.com/astral-sh/python-build-standalone/releases) de plus de deux semaines, avec une version de Python 3.11 (les 5 archives `install_only.tar.gz` : macOS Apple et Intel, Linux x86-64 et ARM64, Windows x86-64).
2. Relever l'adresse, la taille et l'empreinte de chacune : le fichier `SHA256SUMS` de la publication et la liste des fichiers donnent les mêmes empreintes ; **contrôler que les deux sources concordent** avant de recopier.
3. Modifier `python_portable.csv` (même format : `systeme,processeur,version,taille_octets,sha256,adresse`, fins de ligne Unix).
4. Lancer les tests (`cd matieres_premieres && python3 -m unittest discover -s tests`) : `test_fichier_d_empreintes_du_depot` vérifie la forme du fichier.
5. Pousser la branche et lire le job CI « sans Python » (téléchargement réel sur les trois systèmes). Une ancienne installation (`.python/VERSION` différent) est automatiquement refaite.

## Risques

| Risque | Parade |
|---|---|
| L'adresse d'une archive disparaît ou change | version fixée dans le CSV ; message d'échec clair ; procédure de mise à jour |
| Archive compromise | empreinte vérifiée avant extraction ; limite : confiance dans la source officielle au moment du relevé |
| Extraction interrompue | dossier temporaire puis renommage ; contrôle de version |
| Windows ou macOS non testables ici | jobs CI avec faux Python ; résultats consignés dans la restitution |
| Archive lourde, connexion lente | taille annoncée dans la question ; délais de `curl` |
| Faux `python3` de macOS | test d'exécution, pas seulement de présence |
| Docker installé mais arrêté | message qui propose de le démarrer |

## Alternatives écartées

- **Python dans le dépôt** : plusieurs dizaines de Mo par système, à mettre à jour à la main.
- **`uv`** : un exécutable de plus à télécharger et à qui faire confiance, pour le même résultat.
- **Gestionnaire de paquets du système** (`apt`, `brew`, `winget`) : droits administrateur, et absent de certaines machines.

## Hypothèses non vérifiées (à contrôler au jalon 1, sauf mention)

- ~~Archives « install_only » en `.tar.gz`, avec empreintes publiées, pour les cinq combinaisons~~ : **vérifié le 11/12/2026** (publication `20261124`, Python 3.11.18, dépôt `astral-sh/python-build-standalone` ; l'ancien `indygreg/python-build-standalone` y renvoie). Empreintes identiques dans deux sources : celles calculées par GitHub et le fichier `SHA256SUMS` des auteurs. Tailles : 27 Mo (macOS) à 49 Mo (Linux, Windows).
- Emplacement après extraction : `python/bin/python3` **vérifié sur macOS Apple** (test de l'utilisatrice) **et Linux ARM64 et x86-64** (conteneurs, 11/12/2026) ; `python/python.exe` **vérifié sous Windows** par le job CI `sans Python` (exécution 48729879494, 11/12/2026).
- Place occupée après extraction.
- `[ -t 0 ]` sous Git Bash (fenêtre mintty) : la question a été vérifiée dans un vrai terminal sur macOS seulement (jalon 2) ; Windows au jalon 3.
- Pas de blocage Gatekeeper sur macOS pour un fichier téléchargé par `curl`, qui ne poserait pas l'attribut de quarantaine (de mémoire, non vérifié).
- ~~Absence de Python dans l'image `ubuntu:24.04`~~ : **vérifié** le 11/12/2026 (ni `python3`, ni `python`, ni `curl` ; `tar`, `gzip`, `sha256sum` présents).
- ~~Présence de `tar` et d'un outil SHA-256 dans Git Bash~~ : **vérifié** sur le runner Windows de GitHub (même exécution). Attention : ce `tar` ne comprend pas un chemin Windows (« C:\… ») en argument ; l'archive lui est donc passée sur l'entrée standard, sans chemin.

## Décisions (11/12/2026)

1. Téléchargement de la liste d'empreintes officielles : **accordé**.
2. Téléchargement de l'image Ubuntu pour le test réel : **accordé**.
3. Fusion finale : **directement**, `git switch romane-v2`, `git merge python-portable`, puis push (sur décision de l'utilisateur au moment voulu).
4. Option qui répond « oui » d'avance : **`--installer-python`**.
5. `lancer_mp.sh` : **renvoie vers `bash deploy.sh`**, sans poser la question.
