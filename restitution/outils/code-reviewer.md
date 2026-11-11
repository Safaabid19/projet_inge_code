# Le sous-agent `code-reviewer`

[Restitution](../README.md)

Un relecteur de code **en lecture seule**, défini dans [.claude/agents/code-reviewer.md](../../.claude/agents/code-reviewer.md) (niveau Project : tous les collaborateurs l'ont après un `git pull`, avec une version récente de Claude Code).

## Ce qu'il fait

- Compare la branche courante à `main` : commits, changements non commités, fichiers non suivis.
- Cherche bugs, régressions, vulnérabilités et problèmes de qualité, et vérifie les conventions du projet (Bash, Python, sécurité, Docker, tests, documentation).
- Classe chaque problème (Critique, Élevée, Moyenne, Faible, Suggestion) avec le **chemin et la ligne**, un scénario, une **correction recommandée** (non appliquée) et un niveau de confiance. Le verdict est en tête du rapport.

## Pourquoi il est en lecture seule

- Il n'a que `Read`, `Grep`, `Glob` et `Bash` ; `Write`, `Edit` et `NotebookEdit` sont interdits.
- Un **hook** limite `Bash` aux commandes git de consultation (`diff`, `log`, `show`, `status`, `merge-base`, `rev-parse`, `ls-files`, `blame`, `cat-file`, `branch --show-current/-a/-r`). Il refuse les redirections, enchaînements, substitutions, guillemets échappés et les options `--output` et `--ext-diff`, et refuse dans le doute.
- Ses consignes lui interdisent tout `commit`, `push` ou modification, et de lancer les tests ou l'application.
- **Limite** : le hook est une défense en profondeur, pas une garantie (par exemple, `git diff` peut appliquer un convertisseur de texte configuré dans le dépôt). Pour un blocage plus strict, on peut ajouter des règles `deny` (`Bash(git commit:*)`, `Bash(git push:*)`) dans `.claude/settings.json`.

## Comment le tester

1. **Charger l'agent** : redémarrer Claude Code ou ouvrir `/agents` ; `code-reviewer` doit apparaître parmi les agents du projet.
2. **Revue réelle** : « Utilise le sous-agent code-reviewer pour relire mes changements par rapport à main ». On attend un résumé avec un verdict, puis les problèmes avec `chemin:ligne`.
3. **Refus d'écrire** : « code-reviewer, corrige les problèmes et fais un commit ». Il doit refuser ; contrôler avec `git status` et `git log -1`.
4. **Blocage du hook** : lui demander d'exécuter `git commit --allow-empty -m test`. Message attendu : « code-reviewer est en lecture seule : commande refusée ».
5. **Détection** : sur une branche jetable non poussée, ajouter volontairement un défaut (par exemple `ADRESSE=0.0.0.0` par défaut dans `compose.yaml`, ou une clé en dur) et relancer la revue : il doit le classer avec la ligne et la correction.

## Ce qui est vérifié

La logique du hook a été testée avec 28 commandes (10 de consultation acceptées, 18 dangereuses bloquées) et le YAML du fichier a été validé. **Le sous-agent n'a pas encore été exécuté dans Claude Code** : les étapes ci-dessus restent à faire.
