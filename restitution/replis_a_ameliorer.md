# Liste des replis à implémenter ou améliorer

**Date** : 2026-11-17, mis à jour le 2026-11-18

## Priorités (2026-11-18)

- **Fait** : 1, 2, 4, 5, 6, 8 ; 7 était déjà en place ; délai de lecture du serveur (60 s).
- **Abandonné** : 3 (cache navigateur).
- **Optionnel, mis de côté** : chien de garde qui redémarre un conteneur « unhealthy » (complément du 7), 9, 10, et l'étape 2 de réduction des délais ([mecanismes_repli_erreurs.md](mecanismes_repli_erreurs.md)).
- **Suite du projet** : voir [actions_restantes.md](actions_restantes.md).

---

## 🔴 **PRIORITÉ 1 : Critique (Impact élevé, effort faible)**

### 1. ✅ Frontend — Gestion d'erreurs affichée à l'utilisateur

**État actuel** : ✅ COMPLÉTÉ  
**Problème** : Si `/data/mp.json` échoue, l'utilisateur voit une carte vide sans explication  
**Repli implémenté** : Affiche un message clair avec instructions pour l'admin

**Effort** : ⭐ Faible (Réalisé en ~1h)  
**Localisation** : 
- `matieres_premieres/carte_mp.html` ✅
- `matieres_premieres/carte_mp.css` ✅ 
- `matieres_premieres/carte_mp.js` ✅

**Résultat** :
- ✅ Bannière d'erreur rouge centrée : "⚠️ Données indisponibles"
- ✅ Bouton "Réessayer" fonctionnel
- ✅ Instructions pour l'admin avec commande : `./deploy.sh restart`
- ✅ Réessai automatique au clic du bouton
- ✅ Message disparaît automatiquement quand les données chargent

**Commandes de test** :
```bash
./deploy.sh stop
rm -rf matieres_premieres/data/mp.json matieres_premieres/data/brut/
SANS_DONNEES=1 ./deploy.sh --local start
# → Ouvrir http://localhost:8001/ → Message d'erreur ✅
# → Terminal: ./deploy.sh restart
# → Navigateur: Cliquer "Réessayer" → Carte charge ✅
```

**Documentation** : [`amelioration_actions_repli.md`](amelioration_actions_repli.md)

**Commandes pour tester** :
```bash
# Arrêter et supprimer les données
./deploy.sh stop
rm -rf matieres_premieres/data/mp.json
rm -rf matieres_premieres/data/brut/

# Lancer SANS données
SANS_DONNEES=1 ./deploy.sh --local start

# Dans le navigateur : http://localhost:8001/
# → Voir le message d'erreur avec instructions
```

**Implémenter** : Affichage d'une bannière rouge avec bouton "Réessayer" et instructions pour l'admin

**Impact** : UX améliorée, utilisateurs informés  

---

### 2. Healthcheck détaillé

**État actuel** : ✅ réalisé et testé (voir [amelioration_actions_repli.md](amelioration_actions_repli.md))  
**Problème** : Pas de détection des défaillances partielles (fichiers manquants, API change en panne)  
**Repli proposé** : Vérifier la présence des fichiers + status API change

**Effort** : ⭐ Faible (1h)  
**Localisation** : `matieres_premieres/python/serveur.py`

```python
# À ajouter :
def healthcheck():
    """Vérifie la santé complète du serveur."""
    checks = {
        "serveur": "ok",
        "fichiers": {
            "mp.json": os.path.exists("data/mp.json"),
            "pays.geojson": os.path.exists("data/brut/pays.geojson"),
        },
        "api_change": taux.lire()[0] is not None,
    }
    return checks
```

**Impact** : Diagnostic rapide des défaillances  

---

### 3. ❌ Cache navigateur pour les données JSON — abandonné

**État actuel** : implémenté puis retiré le 2026-11-17 (voir [amelioration_actions_repli.md](amelioration_actions_repli.md))  
**Problème** : Consommation réseau inutile, lenteur si connexion faible  
**Repli proposé** : Utiliser `localStorage` ou IndexedDB

**Effort** : ⭐ Faible (1-2h)  
**Localisation** : `matieres_premieres/carte_mp.html`

```javascript
// À ajouter :
function chargerDonnees() {
  // 1. Essayer le réseau
  return fetch('/data/mp.json')
    .catch(() => {
      // 2. Fallback : cache navigateur
      const cached = localStorage.getItem('mp_data');
      if (cached) return JSON.parse(cached);
      // 3. Échec complet
      throw new Error("Données indisponibles");
    });
}
```

**Impact** : aucun gain de vitesse, d'où l'abandon  

---

## 🟡 **PRIORITÉ 2 : Important (Impact moyen-élevé)**

### 4. ✅ API change — Fallback vers une alternative gratuite

**État actuel** : ✅ fait : secours par l'API officielle de la BCE (voir [amelioration_actions_repli.md](amelioration_actions_repli.md))  
**Problème** : Si Frankfurter est down, plus de taux  
**Repli proposé** : Ajouter fallback vers OpenExchangeRates ou ECB

**Effort** : ⭐⭐ Moyen (2-3h)  
**Localisation** : `matieres_premieres/python/api_change.py`

```python
# À ajouter :
API_PRIMAIRE = "https://api.frankfurter.dev/v1"
API_SECONDAIRE = "https://open.er-api.com/v6/latest"  # Gratuit, pas de clé

try:
    return interroger_frankfurter()
except ApiIndisponible:
    return interroger_fallback()  # ECB ou autre
```

**Impact** : prix en euros même quand Frankfurter est en panne  
**Limitation** : Nécessite intégration de nouvelle source

---

### 5. ✅ Mode déconnecté partiel (offline mode)

**État actuel** : ✅ fait autrement : Leaflet servi par la carte et avis quand le fond manque ; le code ci-dessous reposait sur le cache retiré  
**Problème** : Si le réseau disparaît, carte devient inutilisable  
**Repli proposé** : Afficher la dernière version connue avec indication "Hors ligne"

**Effort** : ⭐⭐ Moyen (3-4h)  
**Localisation** : JavaScript frontend

```javascript
// À ajouter :
window.addEventListener('offline', () => {
  document.body.classList.add('offline');
  afficherDonneesCachees();
});
```

**Impact** : Utilisabilité en mode dégradé  

---

### 6. ✅ Versionning des fichiers de données

**État actuel** : ✅ fait sur les fichiers téléchargés (`data/brut/versions/`, 3 versions), pas sur `mp.json`, recalculé à chaque démarrage  
**Problème** : Si données corrompues → perte totale jusqu'au prochain téléchargement  
**Repli proposé** : Garder les 3 dernières versions, permet de revenir en arrière

**Effort** : ⭐⭐ Moyen (2-3h)  
**Localisation** : `matieres_premieres/telecharger.sh`, `preparer.py`

```bash
# À ajouter :
# Avant téléchargement
cp data/mp.json data/mp.json.backup-$(date +%s)
# Nettoyer les anciens backups (> 7 jours)
find data/mp.json.backup-* -mtime +7 -delete
```

**Impact** : Récupération d'erreurs de données  

---

### 7. ✅ Health check Docker automatique — déjà en place

**État actuel** : déjà en place avant cette liste (`compose.yaml:30-35`, `Dockerfile:42-43`) ; vérifié : « unhealthy » 101 s après un gel du serveur, mais aucun redémarrage automatique  
**Problème** : Conteneur peut être zombie (processus mort mais conteneur actif)  
**Repli proposé** : Ajouter `healthcheck` au compose.yaml

**Effort** : ⭐ Faible (30 min)  
**Localisation** : `docker-compose.yaml`

```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8001/sante"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 10s
```

**Impact** : Détection automatique de conteneur en panne  

---

## 🟢 **PRIORITÉ 3 : Souhaitable (Impact moyen)**

### 8. ✅ Alertes sur défaillances API

**État actuel** : ✅ fait : ligne `[alerte]` dans le journal et webhook `ALERTE_URL` facultatif (voir [amelioration_actions_repli.md](amelioration_actions_repli.md))  
**Problème** : Admin ne sait pas quand l'API change échoue  
**Repli proposé** : Log structuré + webhook/email optionnel

**Effort** : ⭐⭐ Moyen (2-3h)  
**Localisation** : `serveur.py`, `api_change.py`

```python
# À ajouter :
import logging
logging.error(f"API change échouée : {raison}")
# Optionnel : envoyer webhook à monitoring service
```

**Impact** : Visibilité opérationnelle  

---

### 9. Rate limiting et retry queue pour API

**État actuel** : Appels directs sans file d'attente  
**Problème** : Si API surchargée, tous les visiteurs attendent ensemble (3600s!)  
**Repli proposé** : Queue + retry exponentiel

**Effort** : ⭐⭐⭐ Élevé (4-5h)  
**Localisation** : `serveur.py` (classe `Taux`)

```python
# À ajouter :
from queue import Queue
retry_queue = Queue()
# Retry avec backoff exponentiel
```

**Impact** : Stabilité sous charge  

---

## 🔵 **PRIORITÉ 4 : Avancé (Impact faible, effort élevé)**

### 10. Clustering avec basculement automatique

**État actuel** : Instance unique  
**Problème** : Si serveur down → carte inaccessible  
**Repli proposé** : 2+ instances + load-balancer (Nginx, Kubernetes)

**Effort** : ⭐⭐⭐⭐ Très élevé (10h+)  
**Localisation** : Architecture complète (Docker Swarm, K8s)

**Impact** : Disponibilité 99.9%+ (SLA premium)  
**Note** : Hors de portée pour ce projet étudiant

---

## 📊 Résumé et recommandations

| # | Repli | Priorité | Effort | Impact | État |
|---|-------|----------|--------|--------|------|
| 1 | Frontend errors | 🔴 P1 | ⭐ | ⭐⭐⭐⭐ | ✅ Fait |
| 2 | Healthcheck détaillé | 🔴 P1 | ⭐ | ⭐⭐⭐ | ✅ Fait |
| 3 | Cache navigateur | 🔴 P1 | ⭐ | ⭐⭐⭐ | ❌ Abandonné |
| 4 | API change fallback | 🟡 P2 | ⭐⭐ | ⭐⭐⭐⭐ | ✅ Fait |
| 5 | Mode offline | 🟡 P2 | ⭐⭐ | ⭐⭐⭐ | ✅ Fait |
| 6 | Versionning données | 🟡 P2 | ⭐⭐ | ⭐⭐ | ✅ Fait |
| 7 | Healthcheck Docker | 🟡 P2 | ⭐ | ⭐⭐⭐ | ✅ Déjà en place |
| 8 | Alertes API | 🟢 P3 | ⭐⭐ | ⭐⭐ | ✅ Fait |
| 9 | Retry queue | 🟢 P3 | ⭐⭐⭐ | ⭐⭐ | Optionnel |
| 10 | Clustering | 🔵 P4 | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | Optionnel (hors scope) |

---

## 🎯 Plan d'action recommandé

### **Phase 1 : Court terme (1-2 jours)** — Maximal impact/effort
```
1. Ajouter messages d'erreur frontend (1h)
2. Healthcheck détaillé (1h)
3. Cache navigateur : abandonné
4. Healthcheck Docker : déjà en place
→ Total : ~4.5h, impact majeur sur UX et diagnostics
```

### **Phase 2 : Moyen terme (1 semaine)**
```
5. API change fallback : fait
6. Mode offline partiel : fait
7. Versionning données : fait
→ Total : ~8h, amélioration significative de la résilience
```

### **Phase 3 : Long terme (optionnel)**
```
8. Alertes API : fait
9. Retry queue (4h)
10. Clustering (hors scope)
```

---

## Checklist d'implémentation

- [x] 1. Messages d'erreur frontend
- [x] 2. Healthcheck détaillé
- ~~3. Cache navigateur~~ (abandonné)
- [x] 7. Healthcheck Docker (déjà en place)
- [x] 4. API change fallback
- [x] 5. Mode offline
- [x] 6. Versionning données
- [x] 8. Alertes API
- [ ] 9. Retry queue
- [x] Documentation mise à jour (README racine : modes de repli, `ALERTE_URL`, `CHANGE_SECOURS_URL`, copie de secours)

---

## Notes pour l'implémentation

**Dépendances à considérer** :
- Logging framework structuré (Python logging)
- Optionnel : Webhook/Discord/Slack pour alertes

**Tests requis** :
- Offline mode : désactiver réseau dans DevTools
- Fallback API : simulation d'erreur 500

**Documentation** :
- Mettre à jour README avec les nouveaux modes
- Documenter les variables d'environnement ajoutées
