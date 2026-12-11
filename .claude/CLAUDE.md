# Règles de fiabilité des résultats

## 1. Les fichiers sont la seule source de vérité
- Tout chiffre, nom de colonne, valeur d'exemple ou comportement que tu restitues doit
  venir d'une lecture ou d'une exécution faite **dans la réponse en cours**, pas de ta
  mémoire de la conversation ni d'un résultat antérieur.
- Pour un exemple de données (JSON, CSV, tableau), extrais-le par une commande
  (`python3 -c ...`, `head`, `jq`) et recopie la sortie. N'écris jamais un exemple à la main.
- Si tu ne peux pas vérifier une information, écris « non vérifié » à côté.

## 2. Après toute correction de code ou de données
- Considère que **tous** les résultats produits avant la correction sont périmés.
- Fais la liste des chiffres déjà annoncés à l'utilisateur ou écrits dans des fichiers
  (README, docs, rapports) qui dépendent du code modifié, puis recalcule-les tous,
  pas seulement le cas qui a révélé le problème.
- Montre un avant / après pour chaque chiffre qui change, et corrige chaque fichier
  qui le cite (cherche-le avec `grep`).

## 3. Contrôles de cohérence obligatoires avant de restituer des données
- Sommes et parts : somme des parties ≤ total ; parts entre 0 et 100 % ; total cohérent
  avec la source (et non recalculé par défaut sans le signaler).
- Ordres de grandeur : compare au moins 3 valeurs connues avec une référence
  indépendante (ordre de grandeur publié, autre année, autre source).
- Unités : même unité pour des valeurs comparées ; unité affichée = unité des données.
- Comptes : nombre de lignes, de pays, de catégories avant et après chaque filtre ;
  explique tout écart.
- Valeurs manquantes ou masquées : compte-les et dis comment elles sont traitées.
- Cas multiples : quand une source a plusieurs lignes possibles pour la même clé
  (plusieurs séries, plusieurs détails), dis laquelle tu retiens et pourquoi.

## 4. Chiffres cités dans la réponse finale
- Chaque chiffre important doit pouvoir être relié à la commande qui l'a produit.
- N'arrondis pas vers le haut pour simplifier : « environ 74 % », pas « 75 % » si la
  valeur est 74,2 %.
- Distingue ce qui est mesuré, estimé et supposé.

## 5. Avant d'annoncer une tâche comme terminée
Fais et coche cette vérification, puis résume-la en une ligne dans ta réponse :
- [ ] Les scripts modifiés ont été relancés de bout en bout, sans erreur.
- [ ] Les contrôles de cohérence (section 3) ont été faits sur les résultats finaux.
- [ ] Tous les chiffres de la réponse et des fichiers modifiés viennent d'une exécution
      de cette réponse.
- [ ] Les fichiers qui citent d'anciens chiffres ont été recherchés et corrigés.
- [ ] Les limites et les points non vérifiés sont signalés explicitement.

Si une case ne peut pas être cochée, dis-le clairement au lieu d'annoncer un succès.

## 6. Traçabilité des actions réalisées par Claude
- **Git** : un commit par action cohérente. Le message dit quoi et pourquoi, et se
  termine par le trailer `Co-Authored-By: Claude …` pour identifier ce que Claude a produit.
- **Restitution** : après chaque lot de travail, mettre à jour `restitution/` (skill
  `/restitution`) : ce qui est fait, ce qui ne l'est pas, résultats des tests et de la CI.
- **Contrôle humain** : relecture avant toute fusion (sous-agent `code-reviewer`, pull
  request) ; exporter la conversation pour les actions importantes.
