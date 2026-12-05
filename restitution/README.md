# Restitution : déploiement de la carte des matières premières

État au 11 novembre 2026, branche `romane-v2` (la v2 de Romane, plus le travail de déploiement). Objectif de la consigne : qu'on puisse faire `git clone`, `cd`, `./deploy.sh`, et que l'application soit accessible dans un navigateur sans autre étape.

Ce dossier rassemble **toute la documentation de ce travail**. Ce document est la vue d'ensemble ; le détail de chaque partie est dans le sous-dossier indiqué.

## Arborescence

```
restitution/
├── README.md                          ce document : ce qui est fait, ce qui reste, où lire le détail
├── avancement/
│   └── README.md                      les cases cochées ou non de la consigne (sections 1 à 9) et le plan d'action
├── 1-preparation/
│   └── README.md                      CSS/JS séparés, dépendances, appel d'API, erreurs, .env et secrets
├── 2-serveur-web/
│   └── README.md                      serveur Python restreint, sécurité de la page, /api/change, nginx.conf
├── 3-docker/
│   └── README.md                      Dockerfile, compose.yaml, script d'entrée, vérification sans Docker local
├── 4-deploy-sh/
│   └── README.md                      le script deploy.sh : commandes, modes, tests
├── 5-reseau-permissions/
│   ├── README.md                      ce qui a été fait pour le réseau, le pare-feu et les droits
│   └── guide-reseau.md                le guide d'utilisation : ports, ouvrir à un réseau, pare-feu, permissions
├── 6-verification-ci/
│   └── README.md                      ce que GitHub Actions a vérifié (Ubuntu, macOS, Windows, Docker)
├── test-autre-ordinateur/
│   └── README.md                      la procédure à suivre pour tester le déploiement sur un autre ordinateur
└── outils/
    ├── code-reviewer.md               le sous-agent de revue de code en lecture seule
    └── skill-restitution.md           le skill /restitution qui tient cette documentation à jour
```

Le projet lui-même est dans [matieres_premieres/](../matieres_premieres/) (voir son [README](../matieres_premieres/README.md)) ; les scripts de déploiement sont [deploy.sh](../deploy.sh), [Dockerfile](../Dockerfile) et [compose.yaml](../compose.yaml) à la racine du dépôt.

## Ce qui a été fait

Tout concerne le projet **matières premières** ; le projet des conflits (`conflits/`) n'a pas été touché.

| Section de la consigne | Résultat | Détail |
|---|---|---|
| 1. Préparation (CSS/JS séparés, dépendances, `.env.example`, appel d'API, erreurs) | Terminée | [1-preparation](1-preparation/README.md) |
| 2. Serveur web (serveur Python restreint, en-têtes de sécurité, `/api/change`, `nginx.conf`) | Terminée, sauf `nginx.conf` jamais exécuté | [2-serveur-web](2-serveur-web/README.md) |
| 3. Docker (`Dockerfile`, `compose.yaml`, entrée du conteneur) | Terminée, vérifiée par GitHub Actions sur Linux | [3-docker](3-docker/README.md) |
| 4. `deploy.sh` (démarrer, arrêter, redémarrer, tester) | Terminée | [4-deploy-sh](4-deploy-sh/README.md) |
| 5. Réseau, pare-feu, permissions | Terminée, avec des réserves (voir plus bas) | [5-reseau-permissions](5-reseau-permissions/README.md), [guide](5-reseau-permissions/guide-reseau.md) |
| 6. Portabilité et robustesse | Largement faite grâce à GitHub Actions (Ubuntu, macOS, Windows) | [6-verification-ci](6-verification-ci/README.md), [avancement](avancement/README.md) |

En pratique :
- **`./deploy.sh`** démarre la carte (Docker s'il est installé, sinon en local), attend qu'elle réponde et affiche `http://localhost:8001/`. Aussi : `stop`, `restart`, `status`, `logs`, `--smoke` (test de déploiement). Aide : `./deploy.sh --aide`.
- **Les prix sont en dollars** (sources USGS et Banque mondiale). L'API de taux de change Frankfurter, appelée par le serveur, sert à afficher en plus le prix et la variation en euros.
- **Sécurité** : la carte n'est visible que depuis l'ordinateur qui la lance, tant qu'on ne demande pas autrement ; le conteneur ne tourne pas en administrateur ; aucune clé n'est nécessaire.
- **Tests** : 104 tests sans accès à Internet, dont 1 ignoré quand Docker est présent (`cd matieres_premieres && python3 -m unittest discover -s tests`) ; corrigé le 29 novembre 2026 (85 au 11 novembre).
- **Un outil de revue** : le sous-agent [code-reviewer](outils/code-reviewer.md), en lecture seule, relit les changements par rapport à `main`.
- **Un skill pour tenir cette documentation à jour** : [`/restitution`](outils/skill-restitution.md) met à jour le détail, les cases et ce document général à partir de l'état du dépôt, avec une règle de preuve (aucune case cochée sans vérification) et un contrôle des liens.

**Preuves.** Le workflow [carte-matieres-premieres.yml](../.github/workflows/carte-matieres-premieres.yml) (onglet « Actions » du dépôt) construit l'image, lance le conteneur et déroule les contrôles sous Ubuntu, macOS et Windows ([détail](6-verification-ci/README.md)). Les cinq jobs étaient verts sur le commit `b0e0cf8` ; **les commits suivants (réseau, sous-agent, documentation) sont à vérifier dans l'onglet « Actions »**. Tout le reste a été essayé sur un seul ordinateur Windows (Git Bash).

## Ce qui reste à faire

1. **Faire tester le déploiement sur un autre ordinateur** : c'est la priorité (voir la demande ci-dessous).
2. ~~**README final** (section 7)~~ : fait le 5/12/2026, [README à la racine](../README.md) (clonage, déploiement, variables, réseau, erreurs fréquentes).
3. **Tests finaux** (section 8) : cloner sur un environnement propre, faire tester par une personne extérieure, préparer la démonstration.
4. **Points écrits mais jamais vérifiés** :
   - `nginx.conf` (jamais exécuté, à valider avec `nginx -t`) ;
   - `pare_feu.sh --appliquer` sur un vrai `ufw` et la règle `DOCKER-USER` ([guide réseau](5-reseau-permissions/guide-reseau.md), §4) ;
   - l'accès depuis un **second ordinateur** du même réseau.
5. **Décisions à prendre** : fusionner ou non `romane-v2` dans `main` ; que faire de `numiqo.numbers` (840 Ko, versionné sans explication) ; mettre à jour les actions GitHub (avertissement Node.js 20).

Le détail des cases cochées et non cochées est dans [avancement](avancement/README.md).

## Comptes rendus de tests et notes de travail

- Plan et suivi : [checklist](checklist.md), [actions restantes](actions_restantes.md).
- Tests (section 6 et 8) : [Docker indisponible](test_docker_indisponible.md), [port occupé](test_port_occupe.md), [port occupé, mode local](test_port_occupe_local.md), [API indisponible](test_api_indisponible.md), [erreurs réseau](test_erreurs_reseau.md), [sécurité du frontend](test_securite_frontend.md), [redémarrage des conteneurs](test_redemarrage_conteneurs.md), [reproductibilité](test_reproductibilite.md), [autre ordinateur](test_deploiement_autre_ordinateur.md), [pare-feu](test_pare_feu.md), [fonctionnalités](test_fonctionnalites.md).
- Replis et délais : [mécanismes en place](mecanismes_repli_erreurs.md), [replis à améliorer](replis_a_ameliorer.md), [replis réalisés](amelioration_actions_repli.md).
- Interface : [traduction des termes anglais](demarche_lexique_francais_anglais.md).

## Demande : tester sur votre ordinateur

Jusqu'ici, le déploiement a été essayé depuis **un seul ordinateur** (Windows) et sur les machines temporaires de GitHub. Il faut le tester sur un autre poste, avec un autre système et un autre réseau, si possible sur **macOS ou Linux** (les systèmes visés par le README du projet). Vingt minutes suffisent.

**La procédure complète, avec les résultats attendus et ce qu'il faut renvoyer, est dans [test-autre-ordinateur](test-autre-ordinateur/README.md).** En résumé :

```bash
git clone https://github.com/romanecrmld/projet_ingenieurie_code.git
cd projet_ingenieurie_code
git checkout romane-v2
./deploy.sh              # la carte s'ouvre sur http://localhost:8001/
./deploy.sh --smoke      # test automatique : « RÉUSSI », code de sortie 0
./deploy.sh stop
```

À renvoyer : le système et sa version, pour chaque étape « réussie » ou le texte exact de l'erreur, et si la carte et le prix en euros s'affichent.
