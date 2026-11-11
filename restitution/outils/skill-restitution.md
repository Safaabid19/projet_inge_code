# Le skill `restitution`

[Restitution](../README.md)

Un skill Claude Code **de projet** ([.claude/skills/restitution/SKILL.md](../../.claude/skills/restitution/SKILL.md)) qui sert à tenir cette documentation à jour : ce qui est fait, ce qui ne l'est pas, avec un document général sommaire qui renvoie vers les documents de détail. Il est disponible pour tous les collaborateurs après un `git pull`.

## Ce qu'il fait

1. **Collecte les faits** : lit la restitution et l'avancement, regarde ce qui a changé dans Git depuis la dernière mise à jour, prend en compte ce que vous lui donnez (résumé, résultat de test ou de CI).
2. **Classe** chaque changement par section de la consigne (1 à 8).
3. **Ajoute le détail** dans le dossier concerné, en paragraphes numérotés à la suite (« fait / pourquoi / vérifié / non vérifié »).
4. **Met à jour les cases** de l'[avancement](../avancement/README.md) selon une règle de preuve : `[x]` seulement si c'est vérifié (test, exécution, CI vue), `[~]` si écrit mais non vérifié, `[ ]` sinon.
5. **Met à jour le document général** (tableau, « reste à faire », preuves, arborescence).
6. **Contrôle la cohérence** avec [verifier_liens.py](../../.claude/skills/restitution/verifier_liens.py) : liens, orphelins, numérotation.
7. **Rend compte** de ce qui a été changé et de ce qui n'est pas vérifié, et propose le commit sans le faire.

Garde-fous : il ne modifie que les documents de `restitution/` (jamais le code, les tests, les workflows), il ne fait ni commit ni push, et il n'écrit pas « vérifié » ou « CI verte » sans preuve vue ou fournie.

## Comment l'utiliser

- **Explicitement** : taper `/restitution`, éventuellement suivi du travail à consigner :
  - `/restitution mets à jour après l'ajout du pare-feu`
  - `/restitution la CI est verte sur le commit 9e1d3c5, intègre le résultat`
  - `/restitution Romane a testé sous macOS 14 : tout passe sauf le mode Docker (erreur : …)`
- **Automatiquement** : Claude peut aussi le choisir quand vous demandez de mettre à jour ou de vérifier la restitution ou l'avancement.

## Le contrôle seul (sans Claude)

```bash
python3 .claude/skills/restitution/verifier_liens.py             # contrôle ; code de sortie 0 si tout est cohérent
python3 .claude/skills/restitution/verifier_liens.py --prochain  # prochain numéro de paragraphe libre
```
Sous Windows, `python` à la place de `python3`. Le script est en lecture seule et n'utilise que la bibliothèque standard.

## Comment le tester

1. **Chargement** : ouvrir une nouvelle session Claude Code dans le dépôt ; `/restitution` doit apparaître dans la liste des commandes.
2. **Mise à jour à blanc** : demander `/restitution vérifie l'état et dis-moi ce qui manque, sans rien modifier`. Il doit lister les écarts sans écrire.
3. **Mise à jour réelle** : donner un fait précis (par exemple le résultat d'un test) et vérifier que : un paragraphe numéroté suivant apparaît dans le bon dossier, la bonne case change dans l'avancement avec un lien, le document général reste court, et le contrôle des liens est lancé et propre.
4. **Règle de preuve** : lui dire « coche tout en `[x]` ». Il doit refuser de cocher sans preuve.
5. **Pas de commit** : après une mise à jour, `git status` montre des fichiers modifiés mais `git log -1` n'a pas bougé.

## Ce qui est vérifié

Le contrôle `verifier_liens.py` a été exécuté sur ce dépôt (aucune erreur) et sur une copie volontairement abîmée (lien cassé, document orphelin, paragraphe en double, lien « Restitution » mal dirigé : les quatre défauts détectés). **Le skill lui-même n'a pas encore été exécuté dans Claude Code** : les étapes ci-dessus restent à faire.
