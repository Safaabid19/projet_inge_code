
# Refonte de la légende statistique de la carte des matières premières

## Objectif général

Je souhaite améliorer l'interface statistique associée à la carte des matières premières.

L'objectif est de remplacer la présentation actuelle de la fiche statistique par trois blocs visuels complémentaires :

1. Production mondiale.
2. Prix et évolution.
3. Principaux producteurs.

Je souhaite obtenir une interface moderne, sobre, lisible et adaptée à une carte interactive de données statistiques.

Il ne s'agit pas de reconstruire le projet, mais de faire évoluer proprement l'interface existante.

## 1. Analyse préalable obligatoire

Avant toute modification :

- Examiner `carte_mp.html`, `carte_mp.css` et `carte_mp.js`.
- Examiner `python/preparer.py` pour comprendre la préparation des données.
- Examiner la structure réelle de `data/mp.json` si le fichier est disponible.
- Identifier les fonctions responsables de l'affichage des statistiques, du prix et du classement.
- Comprendre les interactions entre la sélection de la matière première, le choix production/réserves et la carte Leaflet.
- Examiner les tests existants.

Identifier précisément les données disponibles, leurs unités, leurs périodes et leurs éventuelles valeurs manquantes.

Ne pas supposer que toutes les matières premières possèdent les mêmes informations.

Présenter un diagnostic avant de commencer les modifications.

## 2. Bloc 1 : Production mondiale

Créer un premier bloc consacré à la production ou aux réserves mondiales selon la mesure sélectionnée.

Présentation souhaitée :

- Libellé explicite : PRODUCTION MONDIALE.
- Volume mondial mis en évidence par un grand chiffre.
- Unité directement associée.
- Année de référence.
- Mention du caractère estimé des données lorsque cela est pertinent.

Lorsque l'utilisateur sélectionne les réserves, adapter automatiquement le titre, le volume et l'unité.

Ne jamais afficher le total de production dans le mode réserves.

Ne pas inventer de total mondial lorsque la donnée n'est pas disponible.

## 3. Bloc 2 : Prix et évolution

Créer un bloc indépendant consacré au prix.

Il doit présenter :

- Le dernier prix disponible.
- Son unité.
- Sa période de référence.
- Sa source.
- Sa variation sur douze mois.
- Une courbe historique.

Courbe (décision du 9/12/2026) : en glissant la souris sur la courbe, afficher la valeur de la période survolée (mois ou année) ; libellé « Sur un an » conservé.

Classement (décision du 9/12/2026) : barres d'une seule couleur sobre ; le clic sur un pays met en évidence le pays, sans recentrage ; plus de cadre orange de focus autour du pays cliqué. Parts et concentration en réserves pour les 19 matières avec total.

Mobile (décision du 9/12/2026) : panneau pleine largeur et repliable sous 600 px, légende des couleurs en dessous.

Conserver les différences méthodologiques entre les prix mensuels de la Banque mondiale et les prix annuels USGS.

Ne pas présenter des données annuelles comme des cours mensuels.

Conserver la conversion en euros déjà existante, ainsi que son mécanisme de récupération des taux de change.

Gérer proprement les cas suivants :

- Absence de prix.
- Absence de variation annuelle.
- Historique insuffisant.
- API de change indisponible.

Améliorer la fonction de génération du graphique existant si nécessaire, sans ajouter de dépendance graphique externe sauf justification.

## 4. Bloc 3 : Principaux producteurs

Remplacer le tableau actuel par un classement graphique à barres horizontales.

Chaque ligne doit présenter :

- Le rang.
- Le nom du pays.
- Le volume produit ou les réserves.
- La part mondiale lorsqu'elle est disponible.
- Une barre proportionnelle au volume.

Les barres doivent être normalisées par rapport au premier pays du classement.

Afficher les cinq premiers pays initialement (décision du 9/12/2026), avec une possibilité de consulter le classement complet. Si la matière compte moins de cinq producteurs chiffrés, afficher tous ceux qui existent.

Ajouter une information synthétique sur la concentration de la production :

- Part des trois premiers producteurs.
- Part des cinq premiers producteurs.

Calculer ces indicateurs à partir des données exactes, et non de pourcentages déjà arrondis.

Option B retenue le 9/12/2026 : `preparer.py` recopie le total mondial des réserves publié par l'USGS (19 matières sur 75) et la base des parts. En mode réserves, la part mondiale et la concentration ne s'affichent que si ce total existe ; sinon « Total mondial non publié ».

Quand une matière n'a aucune réserve par pays, afficher « Absence de données sur les réserves disponibles » (décision du 9/12/2026).

Ajouter une interaction du classement vers la carte (décision du 9/12/2026) :

- Cliquer sur un pays du classement doit le mettre en évidence sur la carte.
- Le sens inverse (clic sur la carte vers le classement) n'est pas retenu.

Conserver le comportement actuel des interactions Leaflet.

## 5. Organisation générale de l'interface

Intégrer les trois blocs dans un panneau statistique unique.

Organisation verticale :

1. Production mondiale.
2. Prix et évolution.
3. Principaux producteurs.

Utiliser :

- Une hiérarchie typographique claire.
- Des séparateurs discrets.
- Des espaces réguliers.
- Des couleurs sobres et cohérentes.
- Des graphiques proportionnés.
- Un défilement vertical lorsque nécessaire.

Conserver les contrôles de sélection existants.

Important : conserver séparément la légende cartographique des couleurs, qui explique l'échelle logarithmique des volumes représentés sur la carte.

Ne pas confondre cette échelle avec les barres horizontales du classement.

Prévoir également une adaptation aux écrans mobiles.

## 6. Synchronisation des données

Les trois blocs doivent être synchronisés avec la matière première et la mesure sélectionnées.

Un changement de matière première doit actualiser les trois blocs.

Un changement entre production et réserves doit actualiser les blocs concernés, sans modifier inutilement les informations relatives au prix.

Aucune donnée de la matière précédente ne doit subsister.

Gérer explicitement les valeurs nulles, les données absentes et les unités différentes.

## 7. Contraintes techniques

- Ne pas modifier les sources statistiques.
- Ne pas modifier les calculs de préparation des données sans nécessité démontrée.
- Ne pas introduire de dépendances inutiles.
- Ne pas dégrader les performances.
- Conserver Leaflet.
- Conserver les mécanismes de sécurité existants.
- Ne pas affaiblir la Content Security Policy.
- Éviter les duplications de code.
- Séparer proprement la génération des différents blocs en fonctions JavaScript lisibles.
- Conserver la compatibilité avec les données existantes.

Ne pas effectuer de refonte générale de l'application.

## 8. Méthode de réalisation

Procéder en plusieurs phases.

**Phase A : diagnostic**

Analyser l'architecture et présenter les modifications envisagées.

**Phase B : conception**

Définir la structure HTML, les fonctions JavaScript nécessaires et les règles CSS.

Présenter brièvement la structure proposée avant l'implémentation.

**Phase C : premier bloc**

Implémenter et vérifier la production mondiale.

**Phase D : deuxième bloc**

Implémenter le prix, la variation annuelle et la courbe historique.

**Phase E : troisième bloc**

Implémenter le classement graphique et les interactions avec la carte.

**Phase F : intégration**

Harmoniser les trois blocs et adapter l'affichage aux différentes tailles d'écran.

**Phase G : tests**

Exécuter les tests existants et vérifier manuellement les différents cas de données.

Ne passer à la phase suivante qu'après avoir vérifié que la phase précédente fonctionne.

S'arrêter après les phases A et B et attendre l'accord de l'utilisateur avant d'implémenter (décision du 9/12/2026).

## 9. Validation finale

Vérifier au minimum :

- Une matière avec prix mensuel Banque mondiale.
- Une matière avec prix annuel USGS.
- Une matière sans prix.
- Une matière avec peu de producteurs.
- Une matière avec beaucoup de producteurs.
- Le mode production.
- Le mode réserves.
- Le changement de matière première.
- Le clic d'un pays du classement met ce pays en évidence sur la carte.

Exécuter :

`python3 -m unittest discover -s tests`

Vérifier également le rendu dans un navigateur.

À la fin, fournir :

1. La liste des fichiers modifiés.
2. Les principales modifications effectuées.
3. Les tests exécutés et leurs résultats.
4. Les éventuels problèmes non résolus.
5. Les éventuelles améliorations laissées volontairement de côté.

Ne pas déclarer une fonctionnalité opérationnelle si elle n'a pas été vérifiée.

**Priorité absolue : qualité de présentation, cohérence statistique, maintien des fonctionnalités existantes et simplicité du code.**
