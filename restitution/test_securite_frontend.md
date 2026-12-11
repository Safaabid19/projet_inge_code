# Test — Aucune information sensible exposée (section 5)

**Système** : macOS 15.5 | **Date** : 2026-11-18

| Sous-action | Résultat | Statut |
|---|---|---|
| 5.1 Fichiers serveur | `serveur.py` ne lit aucune clé (seulement `CHANGE_DUREE`, `CHANGE_RETARD_ECHEC`, `ADRESSE`, `PORT_MP`) ; tous les chemins sensibles répondent 404 | ✅ |
| 5.2 Fichiers Python | `api_change.py`, `preparer.py`, `serveur.py` → 404 | ✅ |
| 5.3 Code envoyé au navigateur | 0 occurrence de clé, jeton, mot de passe, `/Users/` ou nom d'utilisateur dans la page, `carte_mp.js` et `carte_mp.css` | ✅ |
| 5.4 En-têtes HTTP | Aucune clé ni chemin ; pas de version de Python dans `Server` ; en-têtes de sécurité présents | ✅ |
| 5.5 Journaux Docker | 12 lignes de journal, 0 ligne contenant secret, key, password ou token | ✅ |

## 5.1 Détail

Serveur temporaire sur le port 8137, même code que la carte :
```bash
cd matieres_premieres && python3 python/serveur.py --port 8137 &
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8137/.env
```
```
/sante                         -> 200
/.env                          -> 404
/.env.example                  -> 404
/python/serveur.py             -> 404
/python/api_change.py          -> 404
/telecharger.sh                -> 404
/data/                         -> 404
/data/brut/usgs_mcs2026.csv    -> 404
/data/change.json              -> 404
/vendor/leaflet/LICENSE        -> 404
/%2e%2e/.env                   -> 404
```
- Variables lues par `serveur.py` : `grep -n -i -E "environ|api_key|token|secret|password" matieres_premieres/python/serveur.py` → aucune clé.
- `.env` absent de la machine et exclu de l'image Docker (`.dockerignore`, lignes 10-11).
- Test automatique avec un vrai fichier `.env` dans le dossier servi : `test_tout_le_reste_est_refuse` et `test_pas_de_sortie_du_dossier` → OK.

## 5.2 à 5.4 Détail (serveur temporaire, port 8137, 2026-11-18)

```
/python/api_change.py    -> 404
/python/preparer.py      -> 404
/python/serveur.py       -> 404
/              -> 0 occurrence(s)
/carte_mp.js   -> 0 occurrence(s)
/carte_mp.css  -> 0 occurrence(s)
```
Recherche 5.3 : `curl -s http://127.0.0.1:8137/carte_mp.js | grep -c -i -E "api_key|apikey|token|secret|password|/Users/|romane"`.

En-têtes de `/api/change` (5.4) :
```
HTTP/1.0 200 OK
Server: carte-matieres-premieres
Content-Type: application/json; charset=utf-8
X-Content-Type-Options: nosniff
Referrer-Policy: no-referrer
X-Frame-Options: DENY
Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://server.arcgisonline.com; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'
Cache-Control: no-store
```
`/data/mp.json` répondait 404 au moment du test : le fichier venait d'être supprimé pour un autre test (06:59).

## 5.5 Détail (2026-11-18, conteneur démarré)

`./deploy.sh logs` suit le journal en continu : sans résultat, le terminal attend (Ctrl+C pour quitter). Version qui se termine :
```bash
docker compose logs --no-color | grep -c -i -E "secret|key|password|token"
```
```
lignes de journal : 12 ; lignes suspectes : 0
```
