# Test — Redémarrage des conteneurs (section 6)

**Système** : macOS 15.5, Docker | **Date** : 2026-11-18

| Sous-action | Résultat | Statut |
|---|---|---|
| 6.1 Arrêt puis démarrage (`./deploy.sh stop && ./deploy.sh start`) | Conteneur recréé, « Healthy » en 5,6 s | ✅ |
| 6.2 `docker restart carte-matieres-premieres` | « healthy » de nouveau (démarré à 06:30:00 UTC) | ✅ |
| 6.3 Persistance du volume | Volume `projet_donnees` monté sur `/app/matieres_premieres/data` avant et après recréation ; fichiers bruts datés du 2026-11-14, conservés | ✅ |
| 6.4 Données identiques après redémarrage | Même empreinte de `mp.json` et même prix avant et après `docker restart` | ✅ |

## Détail

6.3 — `docker inspect carte-matieres-premieres | grep -i "mounts" -A 20`, avant et après `./deploy.sh stop && ./deploy.sh start` : même volume `projet_donnees`, nom d'hôte du conteneur changé (`9df25584578a` → `65331afd79dd`, donc conteneur neuf). Fichiers du volume :
```
-rw-r--r-- 1 carte carte  838726 2026-11-14T17:35:28 pays.geojson
-rw-r--r-- 1 carte carte 3189010 2026-11-14T17:35:28 usgs_mcs2026.csv
-rw-r--r-- 1 carte carte  587760 2026-11-14T17:35:29 wb_prix_mensuels.xlsx
```
`mp.json` est recalculé à chaque démarrage à partir de ces fichiers (`docker/entrypoint.sh`).

6.4 — aucun prix n'est modifiable depuis la carte : le test relève un prix avant le redémarrage et vérifie qu'il est identique après.
```
avant : empreinte de mp.json 24a855a89d55ac8b ; cuivre 14508.0 $/mt 2026M10
après : empreinte de mp.json 24a855a89d55ac8b ; cuivre 14508.0 $/mt 2026M10
```
Commandes : `curl -s http://127.0.0.1:8001/data/mp.json | shasum -a 256` et lecture de `matieres.Copper.prix`.
