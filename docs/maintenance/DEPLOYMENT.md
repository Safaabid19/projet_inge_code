# Publier sur Render

Adresse publique : <https://carte-matieres-premieres.onrender.com> (branche `ameliorations`).
Un `git push` **ne publie plus rien** (`autoDeployTrigger: "off"` dans [`render.yaml`](../../render.yaml)).

**État (13/12/2026)** : première publication réelle réussie avec `--publier` (commit `6af629e`). Le job GitHub `publier` n'a jamais tourné.

## Mise en place (une seule fois)

1. **Avant tout envoi** de ces changements : Render → service → *Settings* → *Auto-Deploy* → **Off**.
2. *Settings* → *Deploy Hook* : copier l'adresse. C'est un **secret**.
3. La ranger dans le **Trousseau de macOS** (recommandé : chiffrée, hors du dossier du projet). La commande demande l'adresse
   à l'invite, sans l'afficher :

   ```bash
   security add-generic-password -U -a "$USER" -s render-deploy-hook -w
   ```

   Autre possibilité (Linux) : la ligne `RENDER_DEPLOY_HOOK=<adresse>` dans `.env` (ignoré par Git), puis `chmod 600 .env`.
   Si l'adresse fuit : *Regenerate hook* dans Render.

## À chaque publication

```bash
git push origin ameliorations
```

```bash
RENDER_DEPLOY_HOOK="$(security find-generic-password -s render-deploy-hook -w)" ./deploy.sh --publier
```

Avec le hook dans `.env`, `./deploy.sh --publier` suffit.

`--publier` enchaîne, et s'arrête à la première étape en échec :

| Étape | Refus ou échec | Code |
|---|---|---|
| branche `ameliorations`, rien à commiter, commit identique à `origin/ameliorations`, hook présent | aucune publication demandée | 1 |
| suite complète des tests | aucune publication demandée | 4 |
| préproduction locale (`--preprod`, Docker) | aucune publication demandée | 4 (3 si le port 10000 est pris) |
| appel du hook avec `ref=<commit>` | Render refuse | 4 |
| `/sante` annonce ce commit (au plus `ATTENTE_PUBLICATION` = 900 s), puis `/pret`, puis les contrôles | « publication demandée, version non confirmée » : voir [ROLLBACK.md](ROLLBACK.md) | 4 |

Il n'existe pas d'option pour sauter les tests ou la préproduction.

## Préproduction seule

```bash
./deploy.sh --preprod
```

Construit l'image, la lance avec `PORT=10000` et les variables de `render.yaml`, fait les contrôles, puis supprime le conteneur.
Elle télécharge les données comme Render (Internet nécessaire).

**Écarts avec Render** : le processeur et la mémoire ne sont pas limités, et il n'y a ni proxy ni HTTPS devant le conteneur.
Une préproduction réussie ne garantit donc pas le comportement en ligne : les contrôles en ligne restent nécessaires.

## Par GitHub Actions

Le job `publier` ne tourne que sur un envoi de `ameliorations`, après les jobs `tests` et `docker`. Sans le secret
`RENDER_DEPLOY_HOOK` dans le dépôt, il affiche « publication non tentée ». **Jamais essayé** : quota de minutes épuisé
jusqu'en janvier. À chaque envoi les tests ne tournent que sous Linux ; les trois systèmes se lancent à la main
(*Actions* → *Run workflow*).

## Limites

- Le tableau de bord Render permet toujours de publier à la main, sans aucun test.
- `kill -9` ou une coupure de courant empêche le script de nettoyer : `docker rm -f carte-matieres-premieres-preprod`.

Surveillance et quota d'heures : [MONITORING.md](MONITORING.md).
