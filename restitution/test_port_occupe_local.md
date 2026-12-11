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

---

## Relance alors que la carte tourne (repris de `test_port_occupe.md`, fusionné le 11/12/2026)

**Système** : macOS 15.5. La date du test n'était pas notée dans le fichier d'origine ; le suivi parlait de « comptes rendus du 14/11 » (non vérifié). Malgré son ancien titre (« Port déjà utilisé »), ce test montre la **relance**, pas un port pris par un autre programme.

| Étape | Cmd | Sortie | Résultat |
|-------|-----|--------|---------|
| 1re tentative | `./deploy.sh --local start` | Serveur démarre (processus 19165) | ✅ |
| 2e tentative | `./deploy.sh --local start` | `[deploy] déjà démarrée (processus 19165) : http://localhost:8001/` | ✅ |

Le script détecte que le serveur local est déjà actif : message clair (numéro de processus visible), pas de relance, pas d'erreur mais un statut informatif.

## Port pris par un autre programme (code 3)

Aucun compte rendu manuel daté n'existe pour ce cas (la sous-action 2.1 de l'ancien suivi `actions_restantes.md` était cochée « fait » sans fichier de résultat). Il est couvert par le test automatique `test_port_occupe_par_un_autre_programme` ([test_deploy.py](../matieres_premieres/tests/test_deploy.py)) : message `le port 8001 est déjà utilisé` et code de sortie 3. Non rejoué à la main.
