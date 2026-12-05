# Test — Règles de pare-feu réelles (`pare_feu.sh` avec `ufw`)

**Date** : 2026-11-18 | **Environnement** : 2 conteneurs Linux jetables (`python:3.11-slim`, Debian) sur le réseau Docker de test `172.30.0.0/24`, `ufw` 0.36.2 | **Votre Mac n'est pas modifié**

| Étape | Commande | Résultat | Statut |
|---|---|---|---|
| 1 | aucune règle | client → 200 | ✅ |
| 2 | `pare_feu.sh --reseau 192.168.1.0/24` (simulation) | 5 commandes affichées, rien appliqué | ✅ |
| 3 | `--reseau 192.168.1.0/24 --appliquer` (autre réseau que le client) | `ufw` actif ; client 172.30.0.x **bloqué** | ✅ |
| 4 | `--reseau 172.30.0.0/24 --appliquer` (réseau du client) | client → **200** | ✅ |
| 5 | `--reseau 172.30.0.0/24 --retirer` | client **bloqué** de nouveau | ✅ |
| 6 | `--reseau 0.0.0.0/0 --appliquer` ; `--reseau 300.1.1.0/24` | refusés, code 2 | ✅ |

Règles actives après l'étape 3 (`ufw status`) :
```
22/tcp                     ALLOW       Anywhere
8001/tcp                   ALLOW       192.168.1.0/24
22/tcp (v6)                ALLOW       Anywhere (v6)
```

Méthode : serveur `python -m http.server 8001` dans un conteneur avec la capacité `NET_ADMIN` (nécessaire à `ufw`), `pare_feu.sh` monté en lecture seule ; client dans un second conteneur du même réseau. Conteneurs et réseau supprimés à la fin.

**Limites** : test dans des conteneurs, pas sur un serveur Linux complet ; la règle `DOCKER-USER` pour les ports publiés par Docker (guide réseau §4) n'est toujours pas testée.
