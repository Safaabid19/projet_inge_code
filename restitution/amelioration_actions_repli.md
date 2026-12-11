# Améliorations des replis — Actions réalisées

**Date** : 2026-11-17 | **Priorité** : P1-P2 | **replis 1, 2, 4 à 8 faits** (tableau en fin de fichier)

---

## ✅ REPLI #1 : Frontend — Gestion d'erreurs

Affichage d'une bannière d'erreur quand les données JSON ne chargent pas, avec bouton "Réessayer" et instructions.

**Fichiers** : `carte_mp.html`, `carte_mp.css`, `carte_mp.js`

**Résultat** :
```
⚠️ Données indisponibles
Réessayez dans quelques instants
[Bouton Réessayer]

📋 Exécutez les actions suivantes si le problème persiste :
Sur le terminal: ./deploy.sh restart
Puis cliquez sur le bouton Réessayer ci-dessus.
```

**Commandes test** :
```bash
./deploy.sh stop
rm -rf matieres_premieres/data/mp.json matieres_premieres/data/brut/
SANS_DONNEES=1 ./deploy.sh --local start
# → Navigateur : http://localhost:8001/ → Message ✅
# → Terminal: ./deploy.sh restart
# → Navigateur: Cliquer "Réessayer" → Carte charge ✅
```

---

## ✅ REPLI #2 : Healthcheck détaillé

Amélioration du `/sante` pour vérifier fichiers ET API change.

**Fichier** : `serveur.py` (lignes 128-153)

**Réponse** :
```json
{
  "statut": "ok",
  "donnees_presentes": true,
  "fichiers": {
    "mp.json": true,
    "pays.geojson": true,
    "change.json": true
  },
  "age_donnees_secondes": 9,
  "api_change": {
    "disponible": true,
    "dernier_appel": "2026-11-17T21:43:25Z"
  }
}
```

**Test** :
```bash
./deploy.sh start
curl http://localhost:8001/sante | jq .
# → Affiche statut fichiers + API change ✅
```

La clé `donnees_presentes` est conservée : `tests/test_serveur.py` l'utilise (85 tests OK après correction).

---

## ❌ REPLI #3 : Cache navigateur — retiré

Implémenté puis retiré le 2026-11-17 : aucun gain de vitesse (le serveur reste interrogé en premier), inutile hors ligne et à la première visite, données anciennes affichées sans avertissement, bannière du repli #1 masquée.

---

## ✅ REPLI #4 : Secours de l'API de change par la BCE

Si Frankfurter échoue sans délai dépassé (erreur HTTP, connexion refusée, réponse invalide), une requête part vers l'API officielle de la BCE, qui publie les mêmes cours. Après un délai dépassé, pas de secours : l'attente maximale reste d'environ 30 s (un échec rapide, puis au plus 30 s pour la BCE).

**Fichiers** : `python/api_change.py`, `tests/test_api_change.py` (3 tests ajoutés), `.env.example` (`CHANGE_SECOURS_URL`)

**Test** (Frankfurter rendu injoignable) :
```bash
cd matieres_premieres
CHANGE_API_URL=http://127.0.0.1:9 python3 python/api_change.py /tmp/change_test.json
# API de change : 15 mois, dernier taux 0.91 EUR/USD (2026-11-17) ; secours BCE, Frankfurter indisponible
```
Résultats du 2026-11-17 : réponse en 2 s ; 15 mois identiques à ceux de Frankfurter (écart maximal 0,0) ; avec un serveur muet, abandon à 30 s sans secours.

---

## ✅ REPLI #5 : Mode déconnecté partiel

Leaflet est servi par la carte (`vendor/leaflet/`, licence BSD-2, empreintes identiques aux fichiers publiés sur unpkg). Sans Internet, les pays et les données s'affichent ; seul le fond de carte manque, et un avis le signale. Le code proposé au départ reposait sur le cache retiré.

**Fichiers** : `carte_mp.html`, `carte_mp.js`, `carte_mp.css`, `vendor/leaflet/`, `python/serveur.py` et `nginx.conf` (politique de contenu sans unpkg), `deploy.sh` (contrôle `--smoke`), `tests/test_serveur.py`

**Test** :
```bash
curl -s -o /dev/null -w '%{http_code} %{content_type}\n' http://localhost:8001/vendor/leaflet/leaflet.js
# 200 text/javascript
```
Résultats (serveur lancé sur un port libre) : fichier servi avec l'empreinte inscrite dans la page ; `/vendor/` et `/vendor/leaflet/LICENSE` répondent 404. Dans le conteneur Docker : `200 application/javascript` (2026-11-18).
Correction du 2026-11-18 : l'avis s'affichait dès qu'une seule tuile échouait, même avec le fond visible ; il n'apparaît plus que si aucune tuile d'un chargement n'a réussi.
À tester dans le navigateur : couper le Wi-Fi, recharger `http://localhost:8001/` → pays et données affichés, avis « Fond de carte non mis à jour ».

---

## ✅ REPLI #6 : Versions des fichiers téléchargés

Quand `telecharger.sh --force` remplace un fichier par un contenu différent, l'ancien est gardé dans `data/brut/versions/` (3 versions par fichier). On garde les fichiers téléchargés plutôt que `mp.json`, recalculé à chaque démarrage.

**Fichiers** : `telecharger.sh`, `tests/test_telecharger.py` (5 tests)

**Revenir à la version précédente** (relancer `--restaurer` pour annuler) :
```bash
bash matieres_premieres/telecharger.sh --restaurer
./deploy.sh restart
```
Docker (non testé) : `docker compose exec carte bash matieres_premieres/telecharger.sh --restaurer`, puis `docker compose restart`. Limite : l'actualisation automatique (toutes les 24 h) retélécharge la dernière publication.

---

## ✅ REPLI #7 : Contrôle de santé Docker — déjà en place

Le contrôle de santé existait avant cette liste (`compose.yaml:30-35`, `Dockerfile:42-43`) : `/sante` toutes les 30 s, 3 essais. Vérifié en réel le 2026-11-18, sur le port 8031 :
```bash
PORT_MP=8031 ./deploy.sh --docker start
docker exec carte-matieres-premieres sh -c 'for d in /proc/[0-9]*; do p=${d#/proc/}; [ "$p" = "$$" ] && continue; grep -q "serveur[.]py" "$d/cmdline" 2>/dev/null && kill -STOP "$p"; done'   # gèle le serveur
docker inspect --format '{{.State.Health.Status}}' carte-matieres-premieres
./deploy.sh --docker stop
```
```
== état de santé au départ : healthy
processus 7 gelé
état : unhealthy après 101 s de gel
== 30 s plus tard : Up 2 minutes (unhealthy) ; redémarrages : 0
```
**Limite mesurée** : Docker signale le conteneur malade mais ne le redémarre pas ; `restart: unless-stopped` n'agit que si le processus s'arrête.

---

## ✅ REPLI #8 : Alertes sur les pannes de l'API de change

Chaque changement d'état de l'API (panne, passage au secours BCE, retour à la normale) écrit une seule ligne `[alerte]` dans le journal du serveur. Si `ALERTE_URL` est réglée dans `.env`, le message part aussi vers ce webhook, en texte brut (format de ntfy.sh). L'adresse du webhook n'est jamais écrite dans le journal. Au démarrage (`deploy.sh`, conteneur), un échec de l'API est aussi envoyé au webhook.

**Fichiers** : `python/api_change.py` (`alerter`, `envoyer_alerte`), `python/serveur.py` (`Taux._suivre`), `compose.yaml`, `.env.example`, tests (5 ajoutés)

**Recevoir les alertes sur un téléphone** (non testé ici) : application ntfy, abonnement à un sujet difficile à deviner (le nom sert de mot de passe), puis dans `.env` :
```bash
ALERTE_URL=https://ntfy.sh/<sujet-difficile-a-deviner>
```

**Test** (Frankfurter et BCE injoignables, faux webhook local, 2 appels à `/api/change`) :
```
[alerte] 2026-11-17T23:01:10Z etat=panne API de change indisponible : réseau indisponible (<urlopen error [Errno 61] Connection refused>) ; secours BCE : réseau indisponible (<urlopen error [Errno 61] Connection refused>) (prix en dollars seulement)
```
Résultats : 1 alerte pour 2 appels en échec, 1 message reçu par le webhook, adresse du webhook absente du journal. Limite : le serveur ne vérifie l'API que lorsqu'une page la demande (au plus une fois par heure).

---

## ✅ Délai de lecture du serveur (étape 4 des délais)

Une connexion ouverte sans rien envoyer était gardée sans limite ; le serveur la ferme maintenant après 60 s (valeur par défaut de nginx). Cause la plus réaliste d'un serveur figé, traitée à la source à la place du chien de garde (mis de côté).

**Fichiers** : `python/serveur.py` (`timeout = 60`), `tests/test_serveur.py` (1 test)

**Test** : connexion muette → fermée par le serveur en 61 s (mesuré le 2026-11-18) ; 99 tests OK.

---

## 📊 Synthèse

| # | Repli | Effort | Statut |
|---|-------|--------|--------|
| 1 | Frontend errors | ⭐ | ✅ Testé |
| 2 | Healthcheck détaillé | ⭐ | ✅ Testé |
| 3 | Cache navigateur | ⭐⭐ | ❌ Retiré |
| 4 | Secours BCE | ⭐⭐ | ✅ Testé |
| 5 | Mode déconnecté partiel | ⭐⭐ | ✅ Testé côté serveur, navigateur à tester |
| 6 | Versions des fichiers téléchargés | ⭐⭐ | ✅ Testé (Docker non testé) |
| 7 | Contrôle de santé Docker | — | ✅ Déjà en place, vérifié (pas de redémarrage automatique) |
| 8 | Alertes sur les pannes de l'API | ⭐⭐ | ✅ Testé (envoi réel vers ntfy non testé) |

**Impact** : UX, diagnostics, carte utilisable sans Internet ou sans Frankfurter

---

## Non réalisés (repris de `replis_a_ameliorer.md`, fusionné le 11/12/2026)

Priorités retenues le 18/11/2026 : P1 (1, 2 ; le 3, cache navigateur, **abandonné**), P2 (4 à 7), P3 (8). Mis de côté, **non faits** :

- **9. File d'attente et nouvel essai progressif (retry exponentiel) pour l'API de change.** Problème : si l'API est surchargée, tous les visiteurs attendent ensemble. Piste : une file et un délai croissant dans `serveur.py` (classe `Taux`). Effort estimé : élevé (4 à 5 h). Le serveur limite déjà les appels (au plus un par heure, pause de 5 min après un échec) ; depuis le 11/12/2026 un visiteur n'attend plus pendant qu'un autre actualise.
- **10. Plusieurs instances avec bascule automatique** (répartiteur de charge, Docker Swarm ou Kubernetes). Hors de portée du projet étudiant (effort estimé : plus de 10 h).
- **Chien de garde Docker** : redémarrer un conteneur « unhealthy » (complément du contrôle de santé, repli 7). `restart: unless-stopped` ne le fait pas : il ne relance qu'un conteneur arrêté, pas un conteneur « unhealthy ».
- **Étape 2 de réduction des délais** : voir [mecanismes_repli_erreurs.md](mecanismes_repli_erreurs.md).

## 🔗 Références

- Mécanismes : [`mecanismes_repli_erreurs.md`](mecanismes_repli_erreurs.md)
- Suivi général : [avancement](avancement/README.md)
