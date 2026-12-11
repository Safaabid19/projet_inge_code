# Tester le déploiement sur un autre ordinateur

[Restitution](../README.md) · [Avancement](../avancement/README.md)

Jusqu'ici, le déploiement a été essayé depuis **un seul ordinateur** (Windows) et sur les machines temporaires de GitHub. Il faut l'essayer sur un autre poste, avec un autre système et un autre réseau, si possible sur **macOS ou Linux**, qui sont les systèmes visés par le README du projet. Vingt minutes suffisent.

**Prérequis** : `git`, `curl`, `python3` (3.8 ou plus). Docker est facultatif (étape 5). **Sans Python** (ni Docker) : voir la [variante « machine sans Python »](#variante--machine-sans-python) plus bas.

## 1. Récupérer la branche

```bash
git clone https://github.com/romanecrmld/projet_ingenieurie_code.git
cd projet_ingenieurie_code
git checkout romane-v2
```

## 2. Lancer, exactement comme le fera le professeur

```bash
./deploy.sh
```

Résultat attendu : quelques lignes `[deploy] …`, puis `carte démarrée : http://localhost:8001/`. Ouvrez cette adresse : la carte s'affiche ; choisissez « Cuivre », la fiche montre un prix en dollars et un prix en euros.
- Si vous obtenez `Permission denied`, notez-le : ce serait le droit d'exécution du script qui est perdu.
- Premier lancement : le téléchargement des données prend une à deux minutes.

## 3. Vérifier l'état, puis arrêter

```bash
./deploy.sh status
./deploy.sh stop
```

## 4. Le test automatique de déploiement

```bash
./deploy.sh --smoke
```

Résultat attendu : dix lignes `contrôle … -> 200` ou `404`, puis `test de déploiement : RÉUSSI` et un code de sortie 0 (`echo $?`).

## 5. Facultatif, si Docker est installé et démarré

```bash
./deploy.sh --docker
./deploy.sh status        # le conteneur doit être « healthy »
./deploy.sh stop
```

## 6. Facultatif, test depuis un autre appareil du même réseau

Un téléphone sur le même Wi-Fi, par exemple.

```bash
HOTE=0.0.0.0 ./deploy.sh
```

Le script affiche une alerte « visible depuis le réseau » ; sur macOS, il peut ne pas afficher l'adresse : trouvez-la avec `ipconfig getifaddr en0`. Ouvrez `http://<cette adresse>:8001/` sur l'autre appareil. Ensuite `./deploy.sh stop`, puis relancez **sans** `HOTE` : l'autre appareil ne doit **plus** pouvoir ouvrir la carte. Les détails (et le pare-feu) sont dans le [guide réseau](../5-reseau-permissions/guide-reseau.md).

## Variante : machine sans Python

Pour une personne qui n'a **ni Python ni Docker**, seulement un terminal (`bash`, `curl`, `tar`).

**Récupérer le projet.** Soit `git clone` comme ci-dessus, soit le zip de la branche (GitHub, « Code » puis « Download ZIP »). Le zip ne garde pas le droit d'exécution : on lance donc `bash deploy.sh` (et non `./deploy.sh`).

```bash
unzip projet_ingenieurie_code-romane-v2.zip     # le nom dépend de la branche téléchargée
cd projet_ingenieurie_code-romane-v2
bash deploy.sh
```

**La question.** `deploy.sh` affiche la version de Python, sa taille (27 à 49 Mo) et le dossier d'installation, puis demande :

```
Python nécessaire au lancement de l'application, autorisez-vous le téléchargement de Python ? (oui/non)
```

- **oui** : Python 3.11 portable est téléchargé depuis la source officielle (python-build-standalone), son empreinte SHA-256 est vérifiée **avant** toute extraction (fichier `python_portable.csv`), puis il est installé dans `.python/`. La carte démarre ensuite normalement sur `http://localhost:8001/`.
- **non** : le script s'arrête (code 1) et dit comment installer Python soi-même.
- Sans terminal (script, CI) : pas de question ; `bash deploy.sh --installer-python` répond « oui » d'avance.

**Arrêter et désinstaller.** `bash deploy.sh stop` arrête la carte ; supprimer le dossier `.python/` retire Python portable (rien n'est installé ailleurs).

**À renvoyer en plus** : le système et son processeur (`uname -sm`), le texte exact de la question et des messages `[deploy]`, la dernière ligne (`carte démarrée…`), et `.python/python/bin/python3 --version` (sous Windows : `.python/python/python.exe --version`).

**Déjà vérifié (11/12/2026)** :

| Où | Résultat |
|---|---|
| Mac Apple Silicon (Python du système masqué, réponse tapée au clavier) | archive réelle installée, carte démarrée, `/sante` renvoie `"statut": "ok"` ([§66](../1-preparation/README.md)) |
| Conteneurs Ubuntu 24.04 sans Python, ARM64 et x86-64 | installation réelle, test de déploiement réussi ([§67](../1-preparation/README.md)) |
| GitHub Actions, exécution 48733217304 (commit `aa3fddc`) | job « sans Python » réussi sur Linux, macOS et Windows ([§67](../1-preparation/README.md), [§69](../1-preparation/README.md)) |

**Pas encore vérifié** : macOS Intel ; Windows sur un vrai poste (seule la CI l'a essayé) ; relecture par une personne extérieure.

**Erreurs probables** : `Python 3.8 ou plus récent est introuvable` (réponse « non » ou pas de terminal : relancer en répondant « oui », ou avec `--installer-python`) ; `fichier refusé, empreinte SHA-256 différente` (code 4 : archive abîmée, rien n'a été extrait ; relancer) ; pas d'Internet (téléchargement impossible, message clair).

Mettre à jour la version de Python portable : voir [le plan](../../config_user_no_python.md#mettre-à-jour-la-version-de-python-portable).

Résultat du seul essai déjà fait, depuis un téléphone (14/11/2026) : [compte rendu](../test_deploiement_autre_ordinateur.md).

## Ce qu'il faut renvoyer

- Le système et sa version (macOS 14, Ubuntu 24.04, etc.).
- Pour chaque étape : réussie ou non, avec le **texte exact** de l'erreur le cas échéant (copier-coller de la sortie du terminal).
- Si la carte s'affiche bien, et si le prix en euros apparaît.
- Tout ce qui vous a gêné ou paru peu clair.

## Les erreurs les plus probables

- **`Permission denied`** : droit d'exécution des scripts (il est enregistré dans Git, mais c'est le premier endroit où il pourrait manquer).
- **Version trop ancienne de `bash` sur macOS** (3.2) : plusieurs commandes du script n'y ont été essayées que par GitHub Actions, jamais à la main.
- **Port 8001 déjà pris** : message clair, code de sortie 3 ; `PORT_MP=8011 ./deploy.sh` change de port.
- **Pas de connexion internet** : le téléchargement échoue avec un message clair.

Pour comprendre ce que fait chaque commande : [le script deploy.sh](../4-deploy-sh/README.md).
