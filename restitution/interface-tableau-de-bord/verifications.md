# Vérifications

[Retour au sommaire](README.md)

> **Méthode en bref** : tests automatiques sans réseau (`python -m unittest discover -s tests`), test de déploiement `./deploy.sh --smoke`, CI GitHub sur la branche poussée, captures d'écran de Chrome sans fenêtre pour le rendu ; chaque résultat est daté et chaque limite notée.

| Vérification | Résultat | Date, preuve |
|---|---|---|
| Suite complète de tests | 178 tests, tous passent (6 ignorés) | 12/12/2026, sur Windows, avant les commits `55445ff`, `6773d56` et `3bb75eb` |
| Tests après ces commits | `test_serveur`, `test_deploy`, `test_docker`, `test_lexique` passent | 12/12/2026 |
| `./deploy.sh --smoke --sans-donnees` (mode local) | tous les contrôles à 200 ou 404 comme prévu, dont `/dashboard_mp.html` et `/dashboard_mp.js` | 12/12/2026, Windows (Git Bash) |
| CI GitHub (`carte-matieres-premieres`) | **verte**, exécution n°22, commit `6773d56` (Docker compris) | capture transmise par l'utilisatrice le 12/12/2026 |
| Rendu | carte, encart, tableau de bord, messages 2026 | captures Chrome sans fenêtre, 12/12/2026 |

**Non vérifié** :
- la CI sur le dernier commit `3bb75eb` (lexique) : à voir dans l'onglet « Actions » ;
- l'image Docker construite sur cet ordinateur (Docker n'y est pas installé ; seule la CI l'a construite) ;
- `nginx.conf` (nouvelles lignes du tableau de bord comprises) : jamais exécuté ;
- les calculs JavaScript (moyennes, évolutions, conversions) : contrôlés à l'œil sur les captures, sans test automatique ;
- les autres navigateurs et le téléphone.
