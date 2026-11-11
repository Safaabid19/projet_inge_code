---
name: restitution
description: "Met à jour la documentation de restitution du projet (dossier restitution/) : ce qui a été fait, ce qui ne l'est pas, avec un document général sommaire qui renvoie vers des documents de détail par section. À utiliser quand l'utilisateur demande de mettre à jour, compléter, vérifier ou relire la restitution ou l'avancement, après un lot de travail à consigner (nouvelle fonctionnalité, correction, résultat d'un test ou de la CI), ou avant un rendu."
argument-hint: "[résumé facultatif du travail à consigner, ou résultat d'un test / de la CI à intégrer]"
allowed-tools: Read, Grep, Glob, Edit, Write, Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git ls-files:*), Bash(python3 .claude/skills/restitution/verifier_liens.py:*), Bash(python .claude/skills/restitution/verifier_liens.py:*)
---

# Skill `restitution` : tenir la documentation de restitution à jour

Tu mets à jour la documentation du dossier `restitution/` pour qu'elle dise **honnêtement** ce qui est fait, ce qui ne l'est pas, et où lire le détail. Tu ne modifies que des documents Markdown de `restitution/` (et, si nécessaire, la ligne qui renvoie vers eux dans un README). **Tu ne touches ni au code, ni aux scripts, ni aux tests ; tu ne fais ni commit ni push** sauf demande explicite de l'utilisateur.

Argument éventuel de l'utilisateur : `$ARGUMENTS` (résumé du travail à consigner, résultat d'un test ou de la CI). S'il est vide, déduis ce qui a changé de l'état du dépôt (étape 1).

## Structure à respecter

```
restitution/
├── README.md                    document GÉNÉRAL : sommaire, ce qui est fait, ce qui reste, preuves, demande de test
├── avancement/README.md         cases à cocher de la consigne (sections 1 à 9) + plan d'action
├── 1-preparation/README.md      détail de la démarche, section 1 de la consigne
├── 2-serveur-web/README.md      … section 2
├── 3-docker/README.md           … section 3
├── 4-deploy-sh/README.md        … section 4
├── 5-reseau-permissions/        README.md (démarche) + guide-reseau.md (guide d'utilisation)
├── 6-verification-ci/README.md  ce que GitHub Actions a vérifié, portabilité et robustesse
├── test-autre-ordinateur/       procédure de test à donner à une autre personne
└── outils/                      documentation des outils d'équipe (sous-agent, skill)
```

Les sections 7 (documentation) et 8 (tests finaux) de la consigne n'ont pas encore de dossier : **crée `7-documentation/README.md` ou `8-tests-finaux/README.md` dès qu'un travail les concerne**, avec le même gabarit que les autres, et ajoute-les à l'arborescence du document général.

Rôle de chaque niveau :
- **Le document général reste court** : un tableau « section, résultat, lien », quelques lignes sur ce qui est fait, la liste de ce qui reste, les preuves. Il ne détaille pas : il renvoie.
- **Les dossiers numérotés contiennent la démarche** : quoi, pourquoi, comment, tests, et **ce qui n'est pas vérifié**.
- **`avancement/` contient les cases** `[x]` / `[~]` / `[ ]`, une ligne par tâche de la consigne, avec un lien vers le détail.

## Règle d'or : aucune case ni affirmation sans preuve

| Case | Signification | Preuve exigée |
|---|---|---|
| `[x]` | fait **et vérifié** | un test qui passe, une exécution réelle, un résultat de CI que tu as vu ou que l'utilisateur t'a communiqué, une capture |
| `[~]` | écrit mais non vérifié, ou fait en partie | dire précisément ce qui manque |
| `[ ]` | pas fait | |

- **N'invente jamais un résultat.** N'écris pas « CI verte » ou « testé sous Linux » si tu ne l'as pas vu : demande à l'utilisateur de le confirmer, ou écris « à vérifier dans l'onglet Actions ».
- Chaque vérification cite sa **preuve** (exécution n°, commit, date, commande) et ses **limites** (« sur un seul ordinateur Windows », « simulé », « jamais appliqué sur un vrai ufw »).
- Un chiffre (nombre de tests, durée, nombre de documents) vient d'une **exécution** ou d'un fichier lu, pas de ta mémoire. Pour les tests, demande à l'utilisateur de les lancer ou utilise le dernier résultat connu en le datant.
- Si une affirmation écrite plus tôt est devenue fausse, **corrige-la** et note la correction (« corrigé le … : … »). N'efface pas l'historique sans trace.
- Dates absolues (« 11 novembre 2026 »), jamais « hier » ou « récemment ». Français, ton factuel.

## Procédure

### 1. Collecter les faits
- Lis `restitution/README.md` et `restitution/avancement/README.md` : date de l'état, cases actuelles.
- Repère ce qui a changé depuis la dernière mise à jour : `git log --oneline` (commits récents, dont le dernier qui touche `restitution/` : `git log -1 --format=%h -- restitution`), `git status --short`, `git diff --stat`. Lis les fichiers modifiés qui comptent.
- Prends en compte `$ARGUMENTS` (résumé, résultat de test ou de CI donné par l'utilisateur).
- Le prochain numéro de paragraphe libre : `python3 .claude/skills/restitution/verifier_liens.py --prochain` (ou `python` sous Windows).
- Si tu hésites sur un fait (est-ce vérifié ? est-ce poussé ?), **pose la question à l'utilisateur** plutôt que de supposer.

### 2. Classer chaque changement par section
Associe chaque changement à la section de la consigne : 1 préparation, 2 serveur web, 3 Docker, 4 `deploy.sh`, 5 réseau et permissions, 6 portabilité et vérification CI, 7 documentation, 8 tests finaux. Un changement qui ne correspond à aucune section va dans le dossier le plus proche, ou dans un nouveau dossier numéroté.

### 3. Mettre à jour le détail (dossiers numérotés)
Ajoute à la fin du `README.md` du dossier concerné un ou plusieurs paragraphes, **numérotés à la suite** (`### N.`, N = prochain numéro libre ; les numéros se suivent d'un dossier à l'autre). Gabarit :

```markdown
### N. Titre court du travail
- **Fait** : ce qui a été ajouté ou changé, avec des liens vers les fichiers (chemins relatifs, par exemple `../../deploy.sh`).
- **Pourquoi** : le problème résolu ou la consigne visée.
- **Vérifié** : ce qui l'a été, comment, par quelle commande ou quel résultat, à quelle date.
- **Non vérifié** : ce qui reste à confirmer et pourquoi (jamais omis).
```
Ne réécris pas les paragraphes existants, sauf correction d'une erreur (voir la règle d'or).

### 4. Mettre à jour `avancement/README.md`
- Passe les cases concernées à `[x]`, `[~]` ou `[ ]` **selon la table de preuves**, avec le lien vers le paragraphe de détail (`([détail §N](../3-docker/README.md))`).
- Ajoute les tâches nouvelles ; mets à jour la date de l'état et le plan d'action (ce qui est fait disparaît du « reste à faire »).

### 5. Mettre à jour le document général `restitution/README.md`
- Date de l'état et nom de la branche.
- Tableau « Ce qui a été fait » : une ligne par section, résultat en quelques mots, lien vers le dossier. Garde la section **courte**.
- « Ce qui reste à faire » : liste numérotée, la plus importante d'abord ; retire ce qui est fait, ajoute ce qui est apparu.
- « Preuves » : indique ce qui a été vu, avec le commit ou l'exécution, et **ce qui reste à vérifier** (dont les derniers commits).
- Si tu as ajouté un document ou un dossier, mets à jour l'**arborescence**.
- Garde la section « Demande : tester sur votre ordinateur » tant que ce test n'a pas été fait ; si l'utilisateur te communique les résultats d'un test sur un autre poste, consigne-les dans `test-autre-ordinateur/README.md` (système, version, étapes réussies ou erreurs exactes) et coche les cases correspondantes.

### 6. Contrôler la cohérence
Lance `python3 .claude/skills/restitution/verifier_liens.py` (ou `python` sous Windows). Il vérifie les liens relatifs, les documents orphelins, les liens « Restitution » mal dirigés, les numéros de paragraphe en double ou manquants. Corrige jusqu'à « tout est cohérent » ; une alerte que tu laisses doit être justifiée à l'utilisateur.

### 7. Rendre compte à l'utilisateur
En quelques lignes : ce que tu as mis à jour (fichiers), ce qui est passé de `[ ]` à `[~]` ou `[x]` et sur quelle preuve, ce que tu **n'as pas pu vérifier**, et les questions qui restent. Propose le commit sans le faire.

## À ne pas faire

- Cocher `[x]` pour du code seulement écrit.
- Écrire « vérifié », « testé » ou « CI verte » sans preuve vue ou fournie.
- Dupliquer le détail dans le document général, ou laisser un détail sans lien depuis le général.
- Laisser un lien cassé, un document orphelin ou un numéro de paragraphe en double.
- Modifier le code, les tests, les workflows, ou lancer commit, push, déploiement.
- Supprimer un historique de décisions : on corrige, on ne réécrit pas le passé.
