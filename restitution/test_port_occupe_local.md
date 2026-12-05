# Test — Port occupé (Mode local)

**Système** : macOS 15.5  
**Date** : 2026-11-16

## Sous-action 2.3 : Tester sur un port alternatif

**Commande exécutée :**
```bash
./deploy.sh stop
PORT_MP=8011 ./deploy.sh start
```

**Résultat observé :**
```
[deploy] attention : Docker indisponible : démarrage en local
[deploy] téléchargement des données (les fichiers déjà présents sont conservés)
...
[deploy] démarrage du serveur sur 127.0.0.1:8011
[deploy] carte démarrée : http://localhost:8011/   (arrêt : ./deploy.sh stop)
```

**Vérification de la carte :** ✅
- Ouvrir `http://localhost:8011/` → carte charge correctement
- Prix en euros affichés → ✅
- Pas d'erreur → ✅

**Statut** : ✅ **RÉUSSI**
- Le script accepte le changement de port
- La carte fonctionne sur le port alternatif
- Les données sont cohérentes

---

## Conclusion
Le script gère correctement les ports alternatifs. Comportement normal : 
- ✅ Arrêter puis relancer sur un port différent fonctionne
- ✅ Empêche de lancer 2 serveurs à la fois (protection)
