# Test — Gestion des erreurs réseau (section 4)

**Système** : macOS 15.5, Firefox | **Déploiement** : Docker, port 8001 | **Date** : 2026-11-18

| Sous-action | Résultat | Statut |
|---|---|---|
| 4.1 Délais d'attente et replis | Inventaire, mesures et démarche : [mecanismes_repli_erreurs.md](mecanismes_repli_erreurs.md), partie 2 | ✅ |
| 4.2 Temps de réponse (onglet Réseau) | `change` (= `/api/change`) : 2 ms ; `mp.json` (fetch) : 12 ms | ✅ attendu < 5 s |
| 4.3 Console JavaScript | Aucune erreur « Uncaught » ; seule erreur : `favicon.ico` 404 (icône ajoutée depuis) | ✅ |
| 4.4 Coupure du réseau (Wi-Fi coupé) | Pays, données et fond (tuiles déjà chargées) affichés ; avis affiché ; aucune erreur « Uncaught » | ✅ |

**Lecture de 4.2** : la colonne « Fichier » de Firefox n'affiche que la fin de l'adresse ; `change` est donc la requête `/api/change`. 2 ms : probablement le taux gardé par le serveur (moins d'une heure), sans appel à l'API externe.

**2e relevé (2026-11-18, capture de l'onglet Réseau)** : `change` 3 ms, `mp.json` 3 ms, `pays.geojson` 6 ms ; `leaflet.js` et `leaflet.css` chargés depuis `localhost:8001` (Leaflet bien servi par la carte) ; seule requête en échec : `favicon.ico` 404 (icône d'onglet absente, sans effet sur la carte).

**Correction (2026-11-18)** : icône d'onglet ajoutée (`matieres_premieres/favicon.svg`, déclarée dans la page, servie par le serveur, contrôlée par `./deploy.sh --smoke`) : `/favicon.svg` répond 200 (image/svg+xml). L'erreur 404 sur `favicon.ico` doit disparaître ; à vérifier dans le navigateur après `./deploy.sh restart`.

**Console, Wi-Fi coupé (4.4, 2026-11-18)** :
```
MouseEvent.mozPressure is deprecated. Use PointerEvent.pressure instead. leaflet.js:5:320
MouseEvent.mozInputSource is deprecated. Use PointerEvent.pointerType instead. leaflet.js:5:320
Source map error: Error: request failed with status 404
```
Lecture : aucune erreur de la carte. Les deux premières lignes sont des avertissements de Firefox sur des propriétés anciennes lues par Leaflet 1.9.4 (sans effet). La troisième vient des outils de développement : `leaflet.js` se termine par `//# sourceMappingURL=leaflet.js.map`, fichier d'aide au débogage que le serveur ne sert pas (sans effet pour l'utilisateur).

**Correction après 4.4 (2026-11-18)** : l'avis disait « Fond de carte indisponible » alors que le fond restait visible (tuiles chargées avant la coupure, gardées par la carte ou le cache du navigateur ; seules les nouvelles tuiles échouent). Nouveau texte : « Fond de carte non mis à jour (pas d'accès à Internet ?) : il peut être incomplet ; les pays et les données restent affichés. » Visible après `./deploy.sh restart`.
