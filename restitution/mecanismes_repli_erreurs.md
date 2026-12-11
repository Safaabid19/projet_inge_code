# Mécanismes de repli et délais d'attente

Relevé dans le code le 2026-11-17. **auto** = test automatique (`matieres_premieres/tests/` : 99 tests OK, 1 ignoré car Docker est présent) ; **manuel** = test consigné dans `restitution/`.

## Partie 1 — Replis en place

### API de change

| Défaillance | Repli | Code | Vérifié |
|---|---|---|---|
| Frankfurter en panne (erreur HTTP, connexion refusée, réponse invalide) | Secours : API officielle de la BCE ; si elle échoue aussi, dernière réponse réussie ; à défaut, prix en dollars | `api_change.py:122-137, 164-186` | auto (`test_api_change.py`) ; manuel : connexion refusée → BCE en 2 s, 15 mois identiques à Frankfurter ; HTTP 500 simulé (`test_api_indisponible.md`) |
| Frankfurter muet (délai dépassé) | Secours BCE aussi (depuis le 8/12/2026 : la carte n'attend plus la réponse) ; puis dernière réponse réussie ou prix en dollars | `api_change.py` (`interroger`) | auto (`test_api_change.py`) ; manuel non refait |
| API sollicitée souvent ou en panne | 1 appel par heure au plus (`CHANGE_DUREE`), pause de 5 min après un échec (`CHANGE_RETARD_ECHEC`), un appel à la fois | `serveur.py:50-51, 83-103` | auto (`test_serveur.py`) |
| Erreur interne pendant l'appel | `/api/change` répond « indisponible » (code 200), jamais d'erreur serveur | `serveur.py:93-99` | auto (`test_serveur.py`) |
| Panne, secours ou retour de l'API | Une ligne `[alerte]` par changement d'état ; envoi au webhook `ALERTE_URL` s'il est réglé (adresse jamais écrite) | `serveur.py:105-119`, `api_change.py:140-161` | auto (`test_serveur.py`, `test_api_change.py`) ; manuel : 1 alerte et 1 message reçu pour 2 appels en échec |
| Taux absent dans le navigateur | Prix en dollars ; « Prix en euros indisponibles : raison » si l'API a échoué | `carte_mp.js:34-47, 114` | manuel |

`API_CHANGE=0` désactive l'appel, sans alerte (`api_change.py:166-167`, auto).

### Données

| Défaillance | Repli | Code | Vérifié |
|---|---|---|---|
| Téléchargement en échec | Fichier partiel supprimé, fichiers déjà présents conservés | `telecharger.sh:35-47`, `deploy.sh:127`, `entrypoint.sh:18` | manuel : fichier supprimé puis retéléchargé (`test_reproductibilite.md`) ; échec réel non testé |
| Nouvelle publication défectueuse | Ancienne version gardée (3 par fichier) ; `telecharger.sh --restaurer`, puis `./deploy.sh restart` | `telecharger.sh:26-33, 49-62` | auto (`test_telecharger.py`, 5 tests) |
| Fichiers de base absents | Local : arrêt avec message (code 4). Docker : le serveur démarre quand même, la page attend les données | `deploy.sh:128-132`, `entrypoint.sh:4-5, 19-23` | non testé |
| Lien Banque mondiale introuvable | Fichier existant conservé, sinon copie de `secours/` ; sinon prix USGS seuls | `telecharger.sh`, `preparer.py` | auto (`test_telecharger.py`, `test_lexique.py`) |
| Pas de prix mensuel Banque mondiale | Prix annuel USGS | `preparer.py:139-153` | non testé |

### Navigateur

| Défaillance | Repli | Code | Vérifié |
|---|---|---|---|
| Données absentes | Bannière « Données indisponibles » et bouton Réessayer | `carte_mp.js:100-138` | manuel (`amelioration_actions_repli.md`) |
| Pas d'accès à Internet (serveur joignable) | Leaflet servi par la carte et aucun fond externe : carte identique (l'avis « Fond de carte non mis à jour » a été supprimé le 6/12/2026) | `carte_mp.html`, `carte_mp.js:4-13`, `vendor/leaflet/` | auto : fichier servi, empreinte exacte (`test_serveur.py`, `deploy.sh --smoke`) ; navigateur non testé |

### Déploiement

| Défaillance | Repli | Code | Vérifié |
|---|---|---|---|
| Docker absent ou arrêté | Démarrage en local | `deploy.sh:105-110, 202` | manuel (`test_docker_indisponible.md`) |
| Port pris par un autre programme | Arrêt (code 3) et port alternatif proposé | `deploy.sh:141` | auto (`test_deploy.py`) |
| Serveur local muet après 20 essais | Fin du journal affichée, arrêt (code 4) | `deploy.sh:148-152` | non testé |
| Conteneur pas « healthy » | Journaux affichés (code 4) | `deploy.sh:183-184` | non testé |
| Processus qui ne s'arrête pas | Arrêt forcé après 5 s | `deploy.sh:156-164` | non testé |
| Processus serveur arrêté dans le conteneur | Redémarrage automatique (`restart: unless-stopped`) | `compose.yaml:22` | réglage présent (`test_docker.py`) ; redémarrage non testé |
| Serveur figé (processus vivant) | Conteneur marqué « unhealthy » par `/sante`, **sans redémarrage** | `compose.yaml:30-35` | manuel : « unhealthy » 101 s après le gel, 0 redémarrage (`amelioration_actions_repli.md`) |

## Partie 2 — Délais d'attente (timeouts)

### Inventaire

| Délai | Code | Valeur | Repère | Verdict |
|---|---|---|---|---|
| Appel à l'API de change (Frankfurter, puis BCE) | `api_change.py` | 30 s par appel, 60 s au plus avec le secours | 10 s, limite d'attention d'un utilisateur [1] ; mesures précédentes sur 14 mois, à refaire depuis 2021 | ✅ la carte ne l'attend plus (8/12/2026) |
| Lecture d'une requête par le serveur Python | `serveur.py:123` | 60 s (fait le 2026-11-18 ; connexion muette fermée en 61 s, mesuré) | 60 s par défaut dans nginx [2] | ✅ |
| Téléchargements (curl) | `telecharger.sh:39, 74` | connexion 10 s, abandon sous 1 000 octets/s pendant 15 s (fait le 2026-11-29 ; serveur muet : 48 s pour un fichier, 15 s pour la page Banque mondiale, mesurés) | ≤ 1,1 s mesuré par fichier le 2026-11-17 | ✅ |
| Jobs CI `tests` et `docker` | workflow, lignes 18 et 50 | aucun, donc 360 min [5] | 15 min pour le job `telechargement` (ligne 151) | ❌ |
| Relais nginx vers `/api/change` | `nginx.conf` (alternative non testée) | 70 s | couvre les deux appels de 30 s | ⚠️ non testé |
| Contrôle de santé Docker | `compose.yaml:31-35` | requête 3 s, contrôle 5 s, toutes les 30 s, 3 essais | défauts Docker : 30 s, 30 s, 3 essais [4] | ✅ |
| Attente du conteneur | `deploy.sh:183` | 180 s | conteneur déclaré malade 101 s après un gel du serveur (mesuré) | ✅ |
| Attente du serveur local | `deploy.sh:66-72, 148` | 20 essais (requête ≤ 3 s + pause 1 s) | — | ✅ |
| Contrôles HTTP de `deploy.sh` | `deploy.sh:220, 234` | 3 s et 10 s | 10 s [1] | ✅ |
| Arrêt du processus local | `deploy.sh:162` | 5 s puis arrêt forcé | — | ✅ |

Hors application déployée (`conflits/`, non lancé par `deploy.sh`) : `python/synthese.py:64` attend 120 s le modèle local Ollama (durée non mesurée) ; `scripts/telecharger_echantillon.sh:23` appelle curl sans délai, à corriger comme à l'étape 3.

### Mesures (2026-11-17, depuis ce Mac)

Frankfurter, requête du projet, 5 appels :
```
200 connexion=0.012888s total=0.036178s
200 connexion=0.006356s total=0.030359s
200 connexion=0.006763s total=0.029027s
200 connexion=0.006663s total=0.030920s
200 connexion=0.006473s total=0.031311s
```

Secours BCE, même période, 4 appels :
```
-- http=200 total=8.352025s
BCE 200 connexion=0.021262s total=1.165075s
BCE 200 connexion=0.023178s total=0.136574s
BCE 200 connexion=0.023369s total=0.140613s
```

Les 4 téléchargements de `telecharger.sh` :
```
USGS 200 taille=3189010o connexion=0.021555s total=1.083573s
PAYS 200 taille=838726o connexion=0.012596s total=0.240692s
PAGE_WB 200 taille=56230o connexion=0.023116s total=0.094788s
XLSX_WB 200 taille=587760o connexion=0.023058s total=0.087384s
```

Serveur muet de l'étape 1 (accepte la connexion, ne répond jamais) :
```
API de change indisponible : réseau indisponible (timed out) (les prix restent en dollars)
code de sortie : 2 ; duree : 30 s
options proposees : abandon apres 48 s (code curl 28)
options actuelles : toujours en attente apres 48 s
```

### Démarche de réduction

Principe : délai = durée mesurée avec une large marge, sans dépasser 10 s quand un utilisateur attend [1]. Un délai dépassé déclenche les replis de la partie 1 ; aucun n'arrête la carte.

**Statut (2026-11-29)** : étapes 3, 4 et 5 faites. Étape 2 mise de côté (optionnel) : cas rare et déjà couvert par un repli.

1. **Préparer un serveur muet** pour les tests (port 8199, s'arrête seul après 150 s) :
   ```bash
   python3 -c "import socket,time; s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); s.bind(('127.0.0.1',8199)); s.listen(8); c=[s.accept()[0] for _ in range(2)]; time.sleep(150)" &
   ```
2. *(optionnel)* **API de change : 30 s → 5 s pour Frankfurter, 15 s pour le secours BCE.**
   - `api_change.py:34` : `DELAI = int(os.environ.get("CHANGE_DELAI", "5"))` (plus de 100 fois la latence mesurée de Frankfurter) ; dans `_ouvrir_http`, 15 s pour l'adresse de la BCE (jusqu'à 8,4 s mesurées).
   - `nginx.conf:56` : `proxy_read_timeout 25s;` (5 s + 15 s + marge).
   - `carte_mp.js:114-115` : afficher la carte sans attendre `/api/change`, puis ajouter les prix en euros à l'arrivée du taux ; l'utilisateur n'attend alors plus l'API.
   - Tester : `time env CHANGE_API_URL=http://127.0.0.1:8199 python3 python/api_change.py /tmp/change_test.json` → environ 5 s attendues, contre 30 s mesurées aujourd'hui.
3. ✅ **Téléchargements : attente illimitée → abandon après 48 s de blocage** (fait).
   - `telecharger.sh:39` et `:74` : variable `DELAIS` contenant `--connect-timeout 10 --speed-limit 1000 --speed-time 15` (abandon sous 1 000 octets/s pendant 15 s [3] ; 3 essais avec `--retry 2`).
   - Tester : `time curl -sfL --retry 2 --connect-timeout 10 --speed-limit 1000 --speed-time 15 -o /dev/null http://127.0.0.1:8199/` → 48 s mesurées.
4. ✅ **Serveur Python : illimité → 60 s** (fait).
   - `serveur.py:123` : `timeout = 60` dans `Gestionnaire` ; Python l'applique à chaque connexion (`socketserver.StreamRequestHandler.setup`).
   - Test : connexion ouverte sans rien envoyer → fermée par le serveur en 61 s (mesuré) ; test automatique `test_connexion_muette_fermee`.
5. ✅ **CI : 360 min → 15 min** (fait, commit `8444a9f`) pour les jobs `tests` et `docker` (`timeout-minutes: 15`, comme le job `telechargement`), à ajuster à environ 3 fois la durée affichée dans l'onglet Actions.
6. **Vérifier** : `cd matieres_premieres && python3 -m unittest discover -s tests`, puis `./deploy.sh --smoke`.

### Sources (consultées le 2026-11-17)

1. J. Nielsen, « Response Times: The 3 Important Limits », Nielsen Norman Group, 1993, mis à jour en 2014 : https://www.nngroup.com/articles/response-times-3-important-limits/
2. nginx, `client_header_timeout`, `client_body_timeout` et `proxy_read_timeout` (60 s par défaut) : https://nginx.org/en/docs/http/ngx_http_core_module.html et https://nginx.org/en/docs/http/ngx_http_proxy_module.html
3. curl : connexion 300 s par défaut, transfert sans limite, `--speed-limit` en octets/s : https://curl.se/libcurl/c/CURLOPT_CONNECTTIMEOUT.html, https://curl.se/libcurl/c/CURLOPT_TIMEOUT.html, https://curl.se/libcurl/c/CURLOPT_LOW_SPEED_LIMIT.html
4. Docker, `HEALTHCHECK` (intervalle 30 s, délai 30 s, 3 essais par défaut) : https://docs.docker.com/reference/dockerfile/#healthcheck
5. GitHub Actions, `timeout-minutes` (360 min par défaut) : https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions
6. BCE, portail de données, série `EXR/D.USD.EUR.SP00.A` (cours de référence USD/EUR, secours des taux) : https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A
