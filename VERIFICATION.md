# Vérification du bon fonctionnement de l'application

Ce guide donne, dans l'ordre, les contrôles à faire pour valider la carte des matières premières : tests automatiques, mode local avec Python, mode local sans Python, mode Docker, état de santé, cas d'erreur, réseau, préproduction, version en ligne et CI.

Chaque étape donne la **commande**, le **résultat attendu** et une case à cocher. Les résultats attendus viennent de `deploy.sh`, de `serveur.py` et du `README.md`. Ils décrivent ce que le code est censé faire : **c'est à toi de constater qu'ils se produisent**.

**Conventions**

- Toutes les commandes se lancent depuis la racine du dépôt, sauf mention contraire.
- Port par défaut : `8001`. Adresse : `http://localhost:8001/`.
- Après chaque section, remettre l'application à l'arrêt : `./deploy.sh stop`.

---

## 0. Préparation

| Contrôle                              | Commande                                           | Attendu                       |
| -------------------------------------- | -------------------------------------------------- | ----------------------------- |
| Rien ne tourne sur le port             | `lsof -nP -iTCP:8001 -sTCP:LISTEN`               | aucune ligne                  |
| Aucune application démarrée          | `./deploy.sh status --local`                     | `[deploy] local : arrêté` |
| Outils présents                       | `bash --version` et `curl --version`           | une version s'affiche         |
| Connexion Internet (premier lancement) | `curl -sI https://api.frankfurter.dev \| head -1` | une ligne `HTTP/…`         |

- [X] Section 0 validée

---

## 1. Tests automatiques (unittest)

```bash
cd matieres_premieres
python3 -m unittest discover -s tests
cd ..
```

**Attendu** : `OK` en dernière ligne (avec éventuellement `skipped=1` sur une machine qui a Docker). Compter environ 100 secondes. Dernier résultat que j'ai observé : 287 tests, `OK (skipped=1)`, le 16/12/2026.

- [X] Section 1 validée

---

## 2. Mode local, avec Python

Prérequis : Python 3.8 ou plus récent (`python3 --version`).

### 2.1 Démarrage

```bash
./deploy.sh --local
```

**Attendu** : la dernière ligne est `[deploy] carte démarrée : http://localhost:8001/   (arrêt : ./deploy.sh stop)`. Au premier lancement, les données sont téléchargées puis préparées. Le démarrage prend 20 secondes au plus.

### 2.2 État de santé

```bash
./deploy.sh status --local
curl -s http://localhost:8001/sante
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8001/pret
```

| Contrôle          | Attendu                                                                                                 |
| ------------------ | ------------------------------------------------------------------------------------------------------- |
| `status --local` | `[deploy] local : en marche (processus …)` puis le JSON de `/sante`                                |
| `/sante`         | JSON, code 200 : statut, fichiers présents, date du dernier téléchargement, état de l'API de change |
| `/pret`          | `200` quand les données sont prêtes (`503` sinon, avec un JSON `{"pret": false, "raison": …}`) |

### 2.3 Pages et données

```bash
for c in / /dashboard_mp.html /carte_mp.js /vendor/leaflet/leaflet.js /data/mp.json /api/change; do
  printf "%s -> " "$c"; curl -s -o /dev/null -w "%{http_code}\n" "http://localhost:8001$c"
done
```

**Attendu** : `200` pour chacune.

### 2.4 Fichiers qui ne doivent pas être servis

```bash
for c in /.env /python/preparer.py /telecharger.sh /data/; do
  printf "%s -> " "$c"; curl -s -o /dev/null -w "%{http_code}\n" "http://localhost:8001$c"
done
```

**Attendu** : `404` pour chacune (le serveur n'a qu'une liste fermée de chemins).

### 2.5 Affichage dans le navigateur

Ouvrir `http://localhost:8001/` et vérifier à l'œil :

- [X] la carte du monde s'affiche (fonds de pays, légende) ;
- [X] choisir une matière première colore les pays ;
- [X] le tableau de bord (`/dashboard_mp.html`) affiche chiffres et évolution des prix ;
- [X] pas de message « Données en préparation » (sinon cliquer sur « Réessayer »).

### 2.6 Journal et arrêt

```bash
./deploy.sh logs --local      # Ctrl+C pour quitter
./deploy.sh stop --local
./deploy.sh status --local    # [deploy] local : arrêté
```

- [ ] Section 2 validée

---

## 3. Test de déploiement automatique (`--smoke`)

```bash
./deploy.sh --smoke --local
```

**Attendu** : le script démarre la carte, contrôle les réponses HTTP, puis **l'arrête**. La dernière ligne est `[deploy] test de déploiement : RÉUSSI` et le code de sortie vaut 0 :

```bash
echo "code : $?"
```

Variante hors ligne (sans téléchargement) : `./deploy.sh --smoke --local --sans-donnees`. Elle fait moins de contrôles (pas de `/data/mp.json` ni `/api/change`).

- [X] Section 3 validée

---

## 4. Mode local sans Python installé

Objectif : vérifier que `deploy.sh` propose un Python portable quand ni Python ni Docker ne sont utilisables.

⚠️ À faire dans **une copie propre** du dépôt (sans `.python/` ni `.venv/`), sinon un Python déjà présent est réutilisé :

```bash
rm -rf /tmp/essai_sans_python && git clone . /tmp/essai_sans_python && cd /tmp/essai_sans_python
```

### 4.1 Masquer Python

`deploy.sh` cherche `python3` puis `python` dans le `PATH`. Lancer avec un `PATH` réduit :

```bash
PATH=/usr/bin:/bin bash deploy.sh --local
```

⚠️ Sur macOS, `/usr/bin/python3` peut exister (outil de développement Apple) et être détecté : le test ne prouve alors rien. Dans ce cas, utiliser plutôt un conteneur Ubuntu sans Python (voir 4.4) ou un autre ordinateur.

### 4.2 Réponse « non »

```bash
DEPLOY_REPONSE=non PATH=/usr/bin:/bin bash deploy.sh --local ; echo "code : $?"
```

**Attendu** : la taille et la version de Python à télécharger s'affichent, puis le script s'arrête avec le code `1` et indique comment installer Python soi-même. Rien n'est téléchargé : `ls .python` échoue.

### 4.3 Réponse « oui »

```bash
PATH=/usr/bin:/bin bash deploy.sh --local --installer-python
```

**Attendu** :

- téléchargement de Python 3.11 portable (27 à 49 Mo) ;
- vérification de l'empreinte SHA-256 (fichier `python_portable.csv`) ;
- installation dans `.python/` uniquement ;
- ligne `[deploy] Python portable utilisé : …`, puis `carte démarrée`.

Contrôles :

```bash
ls .python | head -3
curl -s http://localhost:8001/sante
./deploy.sh stop --local
```

Pour retirer Python portable : `rm -rf .python`.

### 4.4 Variante : conteneur Ubuntu sans Python (non exécutée par moi)

Le README indique que cette méthode a été utilisée le 11/12/2026 (ARM64 et x86-64). Elle demande Docker sur la machine de test, mais pas dans l'application :

```bash
docker run --rm -it -v "$PWD":/depot:ro ubuntu:24.04 bash
# dans le conteneur : installer curl, copier le dépôt puis lancer l'application
apt-get update && apt-get install -y curl ca-certificates git
cp -r /depot /essai && cd /essai
bash deploy.sh --local --installer-python
```

D'autres paquets (par exemple `tar`, `xz-utils`) peuvent manquer : lire le message d'erreur du script.

- [ ] Section 4 validée

---

## 5. Mode Docker

Prérequis : Docker démarré (`docker info`) et `docker compose version`.

### 5.1 Démarrage

```bash
./deploy.sh --docker
```

**Attendu** : l'image est construite, puis `[deploy] carte démarrée : http://localhost:8001/`. Le conteneur doit devenir « healthy » en 180 secondes au plus. Au premier lancement, les données se préparent en arrière-plan : « Données en préparation » peut s'afficher un court instant.

### 5.2 État

```bash
./deploy.sh status --docker
docker inspect carte-matieres-premieres --format '{{.State.Health.Status}}'
curl -s http://localhost:8001/sante
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8001/pret
```

**Attendu** : conteneur `Up … (healthy)`, `healthy`, JSON de `/sante`, puis `/pret` à `200` une fois les données prêtes.

### 5.3 Durcissement du conteneur

```bash
docker inspect carte-matieres-premieres --format '{{.Config.User}}'
docker inspect carte-matieres-premieres --format '{{.HostConfig.CapDrop}} {{.HostConfig.SecurityOpt}} {{.HostConfig.ReadonlyRootfs}}'
```

**Attendu** : `carte` (utilisateur non root), puis `[ALL] [no-new-privileges:true] true`.

### 5.4 Pages, données et chemins interdits

Refaire les contrôles des sections 2.3 et 2.4 : mêmes résultats attendus.

### 5.5 Redémarrage et conservation des données

```bash
./deploy.sh restart --docker
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8001/sante    # 200
docker volume ls | grep donnees
```

**Attendu** : la carte revient et le volume `donnees` existe encore.

### 5.6 Test automatique et arrêt

```bash
./deploy.sh stop --docker
./deploy.sh --smoke --docker
```

**Attendu** : `[deploy] test de déploiement : RÉUSSI`. Pour tout effacer, données comprises : `docker compose down -v`.

- [X] Section 5 validée

---

## 6. Choix automatique du mode

Sans option, `./deploy.sh` garde le mode en cours, sinon prend Docker s'il est installé **et** démarré, sinon le mode local.

| Situation                                                                             | Commande                        | Mode attendu                |
| ------------------------------------------------------------------------------------- | ------------------------------- | --------------------------- |
| Docker démarré, rien ne tourne                                                      | `./deploy.sh`                 | Docker                      |
| Docker arrêté (quitter Docker Desktop), rien ne tourne                              | `./deploy.sh`                 | local                       |
| Démarrage avec `--local` sur une machine avec Docker, puis `./deploy.sh restart` | `./deploy.sh restart`         | Docker (comportement connu) |
| Même cas avec le mode imposé                                                        | `./deploy.sh restart --local` | local                       |

- [X] Section 6 validée

---

## 7. Cas d'erreur

Les codes de sortie sont : 0 succès, 1 prérequis manquant, 2 mauvaise utilisation, 3 port occupé (local), 4 échec du démarrage ou d'un contrôle.

| Cas                           | Comment le provoquer                                                                   | Attendu                                      |
| ----------------------------- | -------------------------------------------------------------------------------------- | -------------------------------------------- |
| Option inconnue               | `./deploy.sh --nimporte`                                                             | message `option inconnue`, code 2          |
| Port non numérique           | `PORT_MP=abc ./deploy.sh --local`                                                    | code 2                                       |
| Port occupé (local)          | dans un autre terminal : `python3 -m http.server 8001`, puis `./deploy.sh --local` | `le port 8001 est déjà utilisé`, code 3 |
| Docker demandé mais arrêté | quitter Docker, puis `./deploy.sh --docker`                                          | `Docker n'est pas disponible`, code 1      |
| Port alternatif               | `PORT_MP=8012 ./deploy.sh --local`                                                   | carte sur `http://localhost:8012/`         |

Vérifier le code avec `echo "code : $?"` juste après la commande.

- [ ] Section 7 validée

---

## 8. Accès réseau

Par défaut, la carte n'écoute que sur `127.0.0.1`.

```bash
./deploy.sh stop
HOTE=0.0.0.0 ./deploy.sh --local
```

**Attendu** :

- un avertissement indique que la carte est visible depuis le réseau ;
- depuis un autre appareil du même réseau : `http://<adresse-de-la-machine>:8001/` répond ;
- après `./deploy.sh restart --local` sans `HOTE`, l'accès depuis l'autre appareil est refusé.

Trouver l'adresse de la machine : `ipconfig getifaddr en0` (macOS) ou `hostname -I` (Linux).

- [ ] Section 8 validée

---

## 9. Préproduction (image lancée comme sur Render)

Prérequis : Docker démarré, port de préproduction libre.

```bash
./deploy.sh --preprod
```

**Attendu** : l'image du `Dockerfile` est construite, lancée avec les variables de `render.yaml`, contrôlée, puis le conteneur est supprimé. Code de sortie 0 si tout est bon.

- [ ] Section 9 validée

---

## 10. Version en ligne (Render)

```bash
./deploy.sh --smoke --url https://carte-matieres-premieres.onrender.com
curl -s https://carte-matieres-premieres.onrender.com/sante
```

**Attendu** : le script attend que `/pret` réponde `200` (jusqu'à 180 s : le service gratuit peut être endormi), fait les mêmes contrôles que le test local, et n'arrête rien. En HTTPS, le navigateur n'affiche pas d'avertissement de certificat.

Le champ `version` de `/sante` doit correspondre au commit publié (`git rev-parse HEAD` sur la branche `ameliorations`).

- [ ] Section 10 validée

---

## 11. Intégration continue (GitHub Actions)

Dans l'onglet **Actions** du dépôt, ouvrir l'exécution du dernier push sur `ameliorations` et vérifier :

- [ ] job « tests » : vert ;
- [ ] job « docker » : vert (construction, santé, utilisateur, lecture seule, redémarrage) ;
- [ ] job de publication sur Render : vert, seulement sur `ameliorations`.

Pour lancer les tests sur Linux, macOS et Windows : **Run workflow** (lancement à la main) sur le workflow `carte-matieres-premieres`. Le workflow `controle-distant` se lance aussi à la main, après un déploiement, pour contrôler la carte hébergée.

---

## 12. Récapitulatif

| #  | Vérification                 | Résultat | Date | Remarque |
| -- | ----------------------------- | --------- | ---- | -------- |
| 1  | Tests unittest                |           |      |          |
| 2  | Mode local avec Python        |           |      |          |
| 3  | `--smoke` local             |           |      |          |
| 4  | Sans Python (Python portable) |           |      |          |
| 5  | Mode Docker                   |           |      |          |
| 6  | Choix automatique du mode     |           |      |          |
| 7  | Cas d'erreur                  |           |      |          |
| 8  | Accès réseau                |           |      |          |
| 9  | Préproduction                |           |      |          |
| 10 | Version en ligne              |           |      |          |
| 11 | CI GitHub                     |           |      |          |
