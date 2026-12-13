# Revenir en arrière après une mauvaise publication

**Retour par Render : testé le 13/12/2026**, de `b34165b` vers `6af629e`. Clic à 08:27:45 ; à 08:28:38, `/sante` annonçait
`6af629e` et les contrôles en ligne réussissaient : **moins d'une minute**. Le retour par Git n'a pas été essayé.
Source des menus : documentation Render ([rollbacks](https://render.com/docs/rollbacks), lue le 13/12/2026).

## Quand revenir en arrière

- le site ne répond plus, ou renvoie des erreurs 5xx ;
- les données affichées sont fausses ;
- la carte ou le tableau de bord est inutilisable.

## Retour par Render (le plus rapide)

**Avant de compter dessus**, vérifier dans *Deploys* que la version voulue propose bien *Rollback*.

1. Noter la version en cause (champ `version` de `/sante`).
2. Render → service → *Deploys* → *Rollback* sur le dernier déploiement sain, puis **`Rollback to this deploy`** sur la page
   de confirmation (deux clics : sans le second, rien ne change).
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
