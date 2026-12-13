
# Traduction en français : ce qui est fait (6 décembre 2026)

## 1. Méthode

- [X] Ordre des sources : règlement UE 2024/1252, BRGM, IATE, Wikidata (IATE jamais consultée)
- [X] Fichier unique `matieres_premieres/lexique_fr.csv` (catégorie ; anglais ; français ; validé ; source)
- [X] Seules les lignes `valide = oui` sont appliquées
- [X] Étape de méthode ajoutée : si deux termes français existent, chercher la distinction avant de choisir
- [X] Méthode décrite dans `restitution/demarche_lexique_francais_anglais.md`

## 2. Pays

- [X] 114 noms de pays validés dans le lexique
- [X] Chine : « Chine » à la place de « République populaire de Chine »
- [X] Infobulles et fenêtres d'information des pays en français (`nomsPays`, noms issus de `mp.json`)

## 3. Matières premières

- [X] 75 matières traduites et validées, avec source (UE, BRGM, Wikidata ou validation de l'utilisateur)
- [X] Barytine retenue plutôt que baryte (décision de l'utilisateur, distinction non sourcée)
- [X] 4 termes sans source validés par l'utilisateur : Chaux, Composés de magnésium, Ponce et pumicite, Éponge de titane
- [X] « industriel » retiré de Diamant, Grenat, Sables et graviers
- [X] Dictionnaire `NOMS_FR` supprimé de `preparer.py`, remplacé par le lexique
- [X] Avertissement dans `preparer.py` si une matière n'a pas de traduction validée
- [X] Documentation mise à jour (`documentation_fichiers_matprem.md`)

## 4. Noms sur la carte

- [X] Diagnostic : les tuiles Esri contiennent des noms anglais, qu'on ne peut pas retirer
- [X] Mer et terre dessinées en opaque pour masquer ces noms (mer #d0cfd4, terre #efefef)
- [X] Noms de pays écrits par l'application, en français, avec une case à cocher
- [X] Noms des pays masqués quand on dézoome, et affichés selon la place disponible
- [X] Noms de pays colorés en blanc, gris foncé sinon
- [X] Pas de halo blanc autour des noms
- [X] 29 noms d'océans et de mers en français (Natural Earth, domaine public)
- [X] Océans toujours visibles, mers visibles seulement en zoomant (zoom ≥ 4)

## 5. Interface

- [X] Légende : « Pas de donnée » devient « absence de données »
- [X] Bouton « Réinitialiser les filtres » supprimé
- [X] Bouton de repli du panneau conservé tel quel

## 6. Serveur et tests

- [X] Cache : `Cache-Control: no-cache` sur les fichiers statiques (le navigateur gardait l'ancien JS), `no-store` conservé pour les données (remplacé le 13/12/2026 par `no-cache` et `ETag`, voir maintenance/PERFORMANCE.md)
- [X] 117 tests, 1 ignoré (test Docker absent, normal ici)
- [X] Restitution : §47 à §49 rédigés

## 7. À faire / non vérifié

- [X] Redéployé (`./deploy.sh restart`) : « Chine » affiché dans le tableau
- [X] Noms de pays en majuscules, 9 px, fins, gris, lettres espacées comme sur le fond Esri, centrés et contenus dans la frontière (police `Avenir Next` en repli `Segoe UI`/`Arial` : choix de ma part, police Esri non identifiée avec certitude)
- [X] Restitution : §50 pour les derniers changements (mer/terre opaques, noms des mers, Chine, zoom, boutons, légende, blanc)
- [X] Infobulle et légende : « Absence de données »
- [X] Fond Esri retiré (tuiles, avis, CSP du serveur, de la page et de nginx, docs) ; plus aucun appel hors `localhost:8001`
- [~] 20 unités et 24 libellés : propositions ajoutées dans `lexique_fr.csv`, non sourcées, colonne `valide` vide (donc non appliquées) : à valider
- [X] Prix affichés en euros par tonne, au taux de leur période (8/12/2026)
- [ ] Rien n'est commité
- [ ] Non vérifié : le rendu final dans le navigateur après redéploiement
