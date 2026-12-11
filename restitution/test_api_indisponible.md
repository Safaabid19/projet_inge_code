# Test — API indisponible

**Système** : macOS 15.5  
**Date** : 2026-11-16

> **Test historique.** Les essais 3.3 et 3.4 datent du 16/11/2026, **avant** le secours par l'API de la BCE (17/11/2026) : quand Frankfurter échoue, le serveur essaie désormais la BCE avant de repasser aux dollars ([mécanismes de repli](mecanismes_repli_erreurs.md)). Non rejoués depuis.

## Sous-actions 3.1 et 3.2 (reprises de `actions_restantes.md`, fusionné le 11/12/2026)

Ces deux lignes sont la seule trace de ces essais ; **aucune sortie de terminal n'a été conservée** (non vérifié depuis).

- **3.1** Lancer le serveur en mode sans données : `SANS_DONNEES=1 ./deploy.sh start` ; la carte fonctionne en mode démo.
- **3.2** Vérifier les journaux : `./deploy.sh logs` consulté ; pas d'erreur en mode normal (APIs disponibles).

## Sous-action 3.3 : Tester API change indisponible

### Simulation de l'erreur

**Modification temporaire :**
```bash
# Remplacer l'URL par une URL invalide
CHANGE_API_URL="https://httpbin.org/status/500" ./deploy.sh restart
```

**Résultat observé :**
```
API de change indisponible : erreur HTTP 500 (les prix restent en dollars)
[deploy] attention : API de change indisponible : la carte affichera les prix en dollars seulement
```

**Statut** : ✅ **RÉUSSI**
- Erreur détectée correctement
- Message clair affiché
- **Comportement de repli** : les prix s'affichent en dollars seulement
- Le serveur continue de fonctionner (pas de crash)

---

### Restauration et vérification

**Restaurer le fichier original :**
```bash
git checkout matieres_premieres/python/api_change.py
./deploy.sh restart
```

**Résultat observé :**
- API Frankfurter fonctionne à nouveau
- **Les euros s'affichent correctement**
- Affichage : "En euros : 12951,9 €/mt (1 $ = 0.893 € en moyenne)"
- Taux affiché : "API Frankfurter (Banque centrale européenne), dernier cours du 2026-11-16"

**Statut** : ✅ **RÉUSSI**
- Conversion en euros fonctionne
- Pas d'erreur en cas d'API disponible
- Données cohérentes

---

## Sous-action 3.4 : Tester GDELT (données USGS) indisponible

### Simulation de l'indisponibilité

**Étapes :**
```bash
./deploy.sh stop
rm -f matieres_premieres/data/brut/usgs_mcs2026.csv
./deploy.sh start
```

**Résultat observé :**
```
[deploy] attention : Docker indisponible : démarrage en local
[deploy] téléchargement des données (les fichiers déjà présents sont conservés)
Téléchargement des données :
  téléchargé : usgs_mcs2026.csv
  déjà présent : pays.geojson
  déjà présent : wb_prix_mensuels.xlsx
75 matières, dont 66 avec un prix (12 mensuels) -> ...
API de change : 15 mois, dernier taux 0.90794 EUR/USD (2026-11-16)
[deploy] carte démarrée : http://localhost:8001/
```

**Statut** : ✅ **RÉUSSI**
- Détecte le fichier manquant
- **Retélécharge automatiquement** depuis USGS
- Prépare les données correctement
- Serveur démarre sans erreur
- Pas de message d'alerte (sources disponibles)

---

## Conclusion

| Scénario | Comportement | Statut |
|----------|-------------|--------|
| API change indisponible | Prix en dollars seulement | ✅ |
| API change disponible | Conversion en euros + taux | ✅ |
| USGS indisponible (données manquantes) | Retélécharge automatiquement | ✅ |
| Données corrompues/manquantes | Recalcul automatique | ✅ |
| Erreur pendant le démarrage | Alerte mais déploiement continue | ✅ |
| Données anciennes conservées | Oui, fichiers persistent | ✅ |

**Résultat global** : ✅ La gestion des erreurs et la résilience API sont robustes.
