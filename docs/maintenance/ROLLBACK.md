# Revenir en arrière après une mauvaise publication

**État (13/12/2026)** : procédure **non testée**. Les menus viennent de la documentation Render
([rollbacks](https://render.com/docs/rollbacks), lue le 13/12/2026). L'essai réel chronométré reste à faire.

## Quand revenir en arrière

- le site ne répond plus, ou renvoie des erreurs 5xx ;
- les données affichées sont fausses ;
- la carte ou le tableau de bord est inutilisable.

## Retour par Render (le plus rapide)

1. Noter la version en cause (champ `version` de `/sante`).
2. Render → service → *Deploys* → bouton *Rollback* sur le dernier déploiement sain, puis confirmer.
3. Vérifier que `/sante` annonce **le commit restauré** :

   ```bash
   curl -s https://carte-matieres-premieres.onrender.com/sante
   ```

4. Vérifier le site :

   ```bash
   ./deploy.sh --smoke --url https://carte-matieres-premieres.onrender.com
   ```

À savoir : en offre gratuite, seuls les **2 déploiements précédents** sont proposés. Le retour ne reconstruit pas l'image, mais
les données sont retéléchargées au démarrage. Il désactive la publication automatique, déjà désactivée ici.

## Retour par Git (si le déploiement voulu n'est plus proposé)

```bash
git revert <commit fautif>
```

```bash
git push origin ameliorations
```

```bash
./deploy.sh --publier
```

`git revert` ajoute un commit qui annule le commit fautif, sans réécrire l'historique. La publication repasse par les tests.
