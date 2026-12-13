# Restitution : déploiement de la carte des matières premières

État au 11 décembre 2026 (précédent : 6 décembre), branche rendue **`main`** : la pull request n°1 (`romane-v2` → `main`) a été fusionnée le 11/12/2026 (commit `c46adc6`), après une CI entièrement verte (8 jobs, commit `a42f780`). Objectif de la consigne : qu'on puisse faire `git clone`, `cd`, `./deploy.sh`, et que l'application soit accessible dans un navigateur sans autre étape.

**Mise à jour du 12 décembre 2026** : interface, tableau de bord et données (branche **`visuel`**, poussée, non fusionnée) : voir [interface-tableau-de-bord](interface-tableau-de-bord/README.md).

**Mise à jour du 13 décembre 2026** : carte en ligne en HTTPS (version `7a1bf86`) ; `visuel` poussée et prête pour la pull request vers `main`, **non fusionnée**. La CI GitHub de `visuel` n'a **pas** été validée (quota épuisé ; essai chez Safaa en attente). Détail : [1-preparation](1-preparation/README.md), §86 à §88.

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
│   └── README.md                      ce que GitHub Actions a vérifié (Ubuntu, macOS, Windows, Docker), robustesse
├── 7-documentation/
│   └── README.md                      le README à la racine du dépôt
├── interface-tableau-de-bord/
│   ├── README.md                      sommaire du travail du 12/12/2026 (tableau)
│   └── prix-retrouves.md, donnees-par-annee.md, theme-sombre.md, encart-pays.md,
│       tableau-de-bord.md, curseur-periode.md, lexique.md, verifications.md
├── test_*.md, mecanismes_repli_erreurs.md, …   comptes rendus de tests et notes de travail (liste plus bas)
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
| 6. Portabilité et robustesse | Faite (replis, tests de panne sur un Mac) ; CI verte le 5/12/2026 après correction de l'empreinte de `leaflet.css` (§41, §46) | [6-verification-ci](6-verification-ci/README.md), [avancement](avancement/README.md) |
| 7. Documentation | README à la racine réécrit le 5/12/2026 ; pas relu par une personne extérieure | [7-documentation](7-documentation/README.md) |
| 8. Tests finaux | En partie : fonctionnalités et journal Docker vérifiés ; clonage propre et personne extérieure à faire | [avancement](avancement/README.md) |
| Interface, tableau de bord, données (12/12/2026, branche `visuel`) | Thème sombre, encart des pays, tableau de bord, curseur de période, 69 matières avec prix, production 2024 ; CI verte (exécution n°22) | [interface-tableau-de-bord](interface-tableau-de-bord/README.md) |
| Interface et traduction | Navigation et infobulles améliorées, pays en français (commits `f9ceb60`, `f62278d`) ; le 6/12/2026, non commité : matières en français, noms des pays sur la carte, cache de la page | [1-preparation](1-preparation/README.md), §44 à §48 ; [2-serveur-web](2-serveur-web/README.md), §49 |

En pratique :
- **`./deploy.sh`** démarre la carte (Docker s'il est installé, sinon en local), attend qu'elle réponde et affiche `http://localhost:8001/`. Aussi : `stop`, `restart`, `status`, `logs`, `--smoke` (test de déploiement). Aide : `./deploy.sh --aide`.
- **Sans Python ni Docker** (ajouté le 11/12/2026) : `deploy.sh` propose de télécharger un Python portable (question « oui/non », empreinte SHA-256 vérifiée, installé dans `.python/`) ; CI verte sur Linux, macOS et Windows ; détail dans [§64 à §70](1-preparation/README.md) et la [procédure de test](test-autre-ordinateur/README.md#variante--machine-sans-python).
- **Les prix sont affichés en euros par tonne** (depuis le 8/12/2026) ; les sources les donnent en dollars. L'API de taux de change Frankfurter (secours : BCE), appelée par le serveur, fournit les taux mensuels et annuels depuis 2021.
- **Sécurité** : la carte n'est visible que depuis l'ordinateur qui la lance, tant qu'on ne demande pas autrement ; le conteneur ne tourne pas en administrateur ; aucune clé n'est nécessaire.
- **Tests** : 173 tests sans accès à Internet au 11 décembre 2026 (commités ; 129 le 8 décembre), dont 1 ignoré quand Docker est présent (109 au commit `368971c` ; `cd matieres_premieres && python3 -m unittest discover -s tests`) ; 104 au commit `684b002` (85 au 11 novembre).
- **Un outil de revue** : le sous-agent [code-reviewer](outils/code-reviewer.md), en lecture seule, relit les changements par rapport à `main`.
- **Un skill pour tenir cette documentation à jour** : [`/restitution`](outils/skill-restitution.md) met à jour le détail, les cases et ce document général à partir de l'état du dépôt, avec une règle de preuve (aucune case cochée sans vérification) et un contrôle des liens.

**Preuves.** Le workflow [carte-matieres-premieres.yml](../.github/workflows/carte-matieres-premieres.yml) (onglet « Actions » du dépôt) construit l'image, lance le conteneur et déroule les contrôles sous Ubuntu, macOS et Windows ([détail](6-verification-ci/README.md)). Les jobs étaient verts jusqu'au commit `8444a9f` (28/11/2026). Le commit `684b002` (5/12/2026) a échoué sur les trois systèmes à cause de l'empreinte de `leaflet.css` ([§41](6-verification-ci/README.md)) ; **après correction, l'exécution `47536588602` du commit `368971c` est verte sur les 5 jobs**, tests Ubuntu, macOS, Windows et les deux jobs Docker ([§46](6-verification-ci/README.md)) ; la CI n'a pas tourné sur les changements non commités des 6, 8 et 9 décembre ([§47 à §56](1-preparation/README.md)). Les essais à la main ont été faits sur un ordinateur Windows (Git Bash) jusqu'au 11 novembre, puis sur un Mac (macOS 15.5, Docker 29.9.2) ; corrigé le 5 décembre 2026 (le texte disait « un seul ordinateur Windows »).

## Ce qui reste à faire

0. **Fusionner `visuel` dans `main`** (pull request à ouvrir) et vérifier la CI du commit `3bb75eb` ([détail](interface-tableau-de-bord/verifications.md)).
1. ~~Fusionner `romane-v2` dans `main`~~ : **fait le 11/12/2026** (pull request n°1). Un clone propre sans `-b` reçoit bien `deploy.sh`, le Dockerfile et `compose.yaml` ; le test de déploiement en mode local y réussit (§73). Le mode Docker sur un clone propre a réussi le 12/12/2026 (§74).
2. **Tests finaux** (section 8) : test par une personne extérieure, démonstration. Le clonage propre est fait (local le 11/12, Docker le 12/12/2026).
3. **Commiter** les changements des 6, 8 et 9 décembre (§47 à §56, dans 1-preparation sauf §49) et relancer la CI ; ~~valider les descriptions de prix~~ : **fait le 12/12/2026**, 55 lignes ([détail](interface-tableau-de-bord/lexique.md)) ; matières, unités et libellés sont faits, mais IATE n'a pas été consulté.
4. **Points écrits mais jamais vérifiés** : `nginx.conf` (`nginx -t`) ; la règle `DOCKER-USER` ; le port occupé en mode Docker ; l'accès depuis un second ordinateur (un téléphone a été testé).
5. **Décisions** : `numiqo.numbers` supprimé le 11/12/2026 (fichier sans lien avec le projet, décision de l'utilisatrice ; il reste dans l'historique Git) ; `journal.txt` remplacé par `data/journal.txt`, ignoré par Git (§62) ; `python/validation_llm.py` gardé pour plus tard (dépend de bibliothèques externes, lancé nulle part, plante à l'import sans `pydantic`) ; à décider : mise à jour des actions GitHub (avertissement Node.js 20).

Le détail des cases cochées et non cochées est dans [avancement](avancement/README.md).

## Comptes rendus de tests et notes de travail

- Plan et suivi : [avancement](avancement/README.md) (reprend les anciennes checklist et actions restantes).
- Tests (section 6 et 8) : [Docker indisponible](test_docker_indisponible.md), [port occupé, relance et port alternatif](test_port_occupe_local.md), [API indisponible](test_api_indisponible.md), [erreurs réseau](test_erreurs_reseau.md), [sécurité du frontend](test_securite_frontend.md), [redémarrage des conteneurs](test_redemarrage_conteneurs.md), [reproductibilité](test_reproductibilite.md), [autre ordinateur](test_deploiement_autre_ordinateur.md), [pare-feu](test_pare_feu.md), [fonctionnalités](test_fonctionnalites.md).
- Replis et délais : [mécanismes en place](mecanismes_repli_erreurs.md), [replis réalisés et non réalisés](amelioration_actions_repli.md).
- Interface : [traduction des termes anglais](demarche_lexique_francais_anglais.md).

## Demande : tester sur votre ordinateur

Jusqu'ici, le déploiement a été essayé par l'équipe (Windows, puis un Mac) et sur les machines temporaires de GitHub, mais pas par une personne extérieure. Il faut le tester sur un autre poste, avec un autre système et un autre réseau, si possible sur **macOS ou Linux** (les systèmes visés par le README du projet). Vingt minutes suffisent.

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
