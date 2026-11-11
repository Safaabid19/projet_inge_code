# Tester le déploiement sur un autre ordinateur

[Restitution](../README.md) · [Avancement](../avancement/README.md)

Jusqu'ici, le déploiement a été essayé depuis **un seul ordinateur** (Windows) et sur les machines temporaires de GitHub. Il faut l'essayer sur un autre poste, avec un autre système et un autre réseau, si possible sur **macOS ou Linux**, qui sont les systèmes visés par le README du projet. Vingt minutes suffisent.

**Prérequis** : `git`, `curl`, `python3` (3.8 ou plus). Docker est facultatif (étape 5).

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
