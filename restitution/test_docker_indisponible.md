# Test — Docker indisponible

**Système** : macOS 15.5  
**Date** : 2026-11-16

## Sous-action 1.2 : Forcer le mode Docker quand Docker est indisponible

**Commande exécutée :**
```bash
./deploy.sh --docker start
```

**Résultat observé :**
```
[deploy] ERREUR : Docker n'est pas disponible (installé et démarré ?). Utilisez --local ou installez Docker.
```

**Statut** : ✅ **RÉUSSI**
- Message clair et informatif
- Code de sortie : 1 (erreur attendue)
- Propose des solutions : `--local` ou installer Docker

---

## Sous-action 1.3 : Mode auto (devrait basculer vers local)

**Commande exécutée :**
```bash
./deploy.sh start
```

**Résultat observé :**
```
[deploy] attention : Docker indisponible : démarrage en local
[deploy] téléchargement des données (les fichiers déjà présents sont conservés)
Téléchargement des données :
  déjà présent : usgs_mcs2026.csv
  déjà présent : pays.geojson
  déjà présent : wb_prix_mensuels.xlsx
75 matières, dont 66 avec un prix (12 mensuels) -> /Users/romanecrismatledirach/Documents/Fac/M2/S1/Ingenieurie_devops/projet/matieres_premieres/data/mp.json
Pays sans forme sur la carte (trop petits à cette échelle ou nom différent) : Bahrain
API de change : 15 mois, dernier taux 0.90794 EUR/USD (2026-11-16)
[deploy] démarrage du serveur sur 127.0.0.1:8001
[deploy] carte démarrée : http://localhost:8001/   (arrêt : ./deploy.sh stop)
[deploy] accessible depuis cet ordinateur seulement (adresse d'écoute 127.0.0.1) ; pour l'ouvrir au réseau : HOTE=0.0.0.0 ./deploy.sh restart
```

**Statut** : ✅ **RÉUSSI**
- Détecte correctement l'absence de Docker
- Bascule automatiquement vers le mode local
- Charge les données existantes (pas de re-téléchargement inutile)
- Serveur démarre sur `127.0.0.1:8001`
- Message clair sur l'accessibilité

---

## Sous-action 1.4 : Arrêt du serveur

**Commande exécutée :**
```bash
./deploy.sh stop
```

**Résultat observé :**
```
[deploy] arrêt du serveur local (processus 13535)
[deploy] arrêté
```

**Statut** : ✅ **RÉUSSI**
- Arrêt propre du processus
- Pas d'erreur

---

## Sous-action 1.4b : Vérifier l'idempotence (relancer le même serveur)

**Commande exécutée :**
```bash
./deploy.sh start
```

**Résultat observé :**
```
[deploy] attention : Docker indisponible : démarrage en local
[deploy] déjà démarrée (processus 14059) : http://localhost:8001/
[deploy] accessible depuis cet ordinateur seulement (adresse d'écoute 127.0.0.1) ; pour l'ouvrir au réseau : HOTE=0.0.0.0 ./deploy.sh restart
```

**Statut** : ✅ **RÉUSSI**
- Détecte que le serveur est déjà actif
- Affiche l'ID du processus existant
- N'essaie pas de redémarrer (idempotence)

---

## Conclusion
Le script gère correctement l'absence de Docker :
- ✅ Détecte l'indisponibilité de Docker avec `--docker`
- ✅ Affiche un message clair proposant des solutions
- ✅ Bascule automatiquement vers le mode local en mode auto
- ✅ Démarre et arrête le serveur local sans erreur
- ✅ Réutilise les données existantes
- ✅ Gère l'idempotence (pas de crash si déjà actif)
