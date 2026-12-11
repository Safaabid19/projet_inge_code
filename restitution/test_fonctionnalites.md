# Test — Fonctionnalités principales et journal Docker (section 8)

**Système** : macOS 15.5, Docker, Firefox | **Date** : 2026-11-18

## Journal Docker

| Contrôle | Commande | Résultat | Statut |
|---|---|---|---|
| Lignes lues | `docker compose logs --no-color > /tmp/journal.txt ; wc -l < /tmp/journal.txt` | 76 | ✅ journal non vide |
| Erreurs Python | `grep -c -E "Traceback\|Exception\|Error\|ERREUR" /tmp/journal.txt` | 0 | ✅ |
| Santé du conteneur | `docker inspect --format '{{.State.Health.Status}}' carte-matieres-premieres` | healthy | ✅ |

## Fonctionnalités (navigateur)

| # | Action | Résultat attendu | Statut |
|---|---|---|---|
| F1 | Ouvrir la page | Carte colorée sur le cuivre, panneau avec titre, légende | ✅ |
| F2 | Choisir Lithium, Or, Ciment | Couleurs, fiche, tableau et légende changent | ✅ |
| F3 | Basculer Production 2025 / Réserves | Couleurs et tableau changent | ✅ |
| F4 | Cliquer sur un pays producteur, puis sans production | Production, part, rang ; sinon « Pas de production connue » | ✅ |
| F5 | Survoler un pays | Contour renforcé | ✅ |
| F6 | Fiche du cuivre | Prix en dollars et en euros, variation sur un an, courbe | ✅ |
| F7 | Replier puis déplier le panneau | Le panneau se réduit au titre, puis revient | ✅ |
| F8 | Onglet de la page | Nouveau titre et icône du globe | ✅ |

Résultat : les 8 vérifications réussies, selon le compte rendu de l'utilisatrice (2026-11-18, sans capture).
