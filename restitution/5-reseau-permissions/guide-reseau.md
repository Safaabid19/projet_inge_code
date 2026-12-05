# Réseau, pare-feu et permissions

Ce document dit **qui peut atteindre la carte**, comment ouvrir l'accès à un autre poste sans l'ouvrir à tout le monde, et quels droits portent les fichiers. Vue d'ensemble : [README.md](../../matieres_premieres/README.md). État de la consigne : [avancement](../avancement/README.md).

## 1. Environnement Linux cible

| Élément | Choix |
|---|---|
| Système | **Ubuntu Server 22.04 ou 24.04 LTS** (Debian et dérivés compatibles), architecture amd64 ou arm64 |
| Pour le mode Docker | Docker Engine et le plugin `docker compose` |
| Pour le mode local | `bash`, `curl`, Python 3.8 ou plus récent (installés par défaut sur Ubuntu, sauf `curl` parfois : `sudo apt install curl`) |
| Pare-feu | `ufw` (`sudo apt install ufw`) |
| Vérifié | Ubuntu (`ubuntu-latest` de GitHub Actions) : tests, `./deploy.sh --local --smoke`, `--docker --smoke` ; macOS et Windows : tests et `--local --smoke` |

Rien n'a été testé sur une vraie machine serveur distante : les vérifications sont faites sur des machines éphémères de GitHub.

## 2. Ports

| Port | Sens | Pourquoi | Ouvert par défaut ? |
|---|---|---|---|
| **8001/tcp** | entrant | la carte (`PORT_MP` pour le changer) | **non** : écoute sur `127.0.0.1` |
| 80/tcp, 443/tcp | entrant | seulement si vous placez nginx devant (voir `nginx.conf`) | sans objet |
| 22/tcp | entrant | SSH pour administrer la machine | à garder ouvert |
| 443/tcp | **sortant** (navigateur) | `server.arcgisonline.com` (fond de carte ; sans lui, la carte s'affiche sans fond) | |
| 443/tcp | **sortant** (serveur) | `sciencebase.gov` (USGS), `worldbank.org` et `thedocs.worldbank.org` (prix), `raw.githubusercontent.com` (frontières), `api.frankfurter.dev` (taux de change), `data-api.ecb.europa.eu` (secours des taux) | |

Le serveur n'initie aucune autre connexion et n'écoute que sur le port de la carte.

## 3. Trois niveaux d'exposition

| Niveau | Réglage | Qui peut ouvrir la carte |
|---|---|---|
| **1. Cet ordinateur seulement** (défaut) | rien à faire | uniquement la machine elle-même (`http://localhost:8001`) |
| **2. Un réseau précis** | `HOTE=0.0.0.0 ./deploy.sh restart` **et** une règle de pare-feu limitée à ce réseau | les postes du réseau autorisé |
| **3. Internet** | nginx devant, certificat TLS, nom de domaine (voir `nginx.conf`) | tout le monde : à n'envisager qu'avec HTTPS |

`HOTE` est lu dans le fichier `.env` ou le terminal (`ADRESSE` pour le mode local ; `HOTE` suffit aux deux modes). `./deploy.sh` annonce clairement le niveau choisi, et, à partir du niveau 2, affiche l'adresse à taper depuis un autre poste (par exemple `http://192.168.1.20:8001/`).

**Ouvrir la carte au réseau sans règle de pare-feu l'ouvre à tous les postes qui atteignent la machine.** Le niveau 2 n'est sûr qu'avec la règle ci-dessous.

## 4. Pare-feu : `pare_feu.sh`

[pare_feu.sh](../../matieres_premieres/pare_feu.sh) prépare les règles `ufw` pour ouvrir le port de la carte **à un réseau précis** :

```bash
./matieres_premieres/pare_feu.sh --reseau 192.168.1.0/24                  # AFFICHE les commandes, ne change rien
sudo ./matieres_premieres/pare_feu.sh --reseau 192.168.1.0/24 --appliquer # les applique
sudo ./matieres_premieres/pare_feu.sh --reseau 192.168.1.0/24 --retirer   # retire la règle
sudo ufw status verbose                                                    # vérifier
```

Garanties du script :
- **Simulation par défaut** : sans `--appliquer`, il n'exécute rien.
- **SSH d'abord** : la règle SSH est posée avant l'activation du pare-feu, pour ne pas vous enfermer dehors.
- **Refus par défaut** de tout ce qui entre, ouverture du seul port de la carte, et **seulement depuis le réseau donné**.
- `0.0.0.0/0` (tout Internet), les réseaux mal formés et les ports invalides sont refusés ; les valeurs sont validées strictement parce qu'elles finissent dans des commandes exécutées en administrateur.
- Il ne fait rien sans `ufw` installé ni droits administrateur (code de sortie 1).

### Attention : Docker contourne `ufw`
Docker écrit ses propres règles réseau, qui passent **avant** celles d'`ufw`. Un port publié par Docker peut donc rester joignable malgré un `ufw deny`. C'est pourquoi `compose.yaml` publie le port sur `127.0.0.1` par défaut : la carte n'est pas joignable depuis le réseau, **sans** dépendre d'`ufw`. Pour ouvrir un réseau précis avec Docker :
1. `HOTE=0.0.0.0 docker compose up -d` (ou dans `.env`) ;
2. ajouter une règle dans la chaîne `DOCKER-USER`, qui s'applique aux ports publiés par Docker :
   ```bash
   sudo iptables -I DOCKER-USER -p tcp -m conntrack --ctorigdstport 8001 --ctdir ORIGINAL ! -s 192.168.1.0/24 -j DROP
   ```
   (à rendre persistante avec `iptables-persistent`). **Cette règle n'a pas été testée** ; vérifiez-la depuis un poste hors du réseau autorisé avant de vous y fier.

Un pare-feu de fournisseur cloud (groupe de sécurité) ou de routeur se règle dans leur interface, pas avec ce script.

## 5. Vérifier l'accès depuis un autre poste

1. Sur le serveur : `HOTE=0.0.0.0 ./deploy.sh restart`. Le script affiche `depuis un autre poste du réseau : http://<adresse>:8001/`.
2. Sur le serveur : appliquez la règle de pare-feu de la section 4.
3. Sur un **poste autorisé** : ouvrez cette adresse dans un navigateur, ou `curl http://<adresse>:8001/sante` (réponse `{"statut": "ok", …}`).
4. Sur un **poste non autorisé** (autre réseau) : la même commande doit **échouer** (délai dépassé ou refus). Si elle réussit, le pare-feu n'est pas en place.
5. Pour fermer : `./deploy.sh restart` sans `HOTE` (retour au niveau 1) et `--retirer` de la règle.

**Ce qui a été testé** : une connexion à l'adresse du réseau de la machine (comme le ferait un autre poste atteignant cette interface) échoue quand la carte écoute en local, et réussit quand elle écoute sur `0.0.0.0` ; vérifié sur Linux par le workflow GitHub, avec le conteneur Docker et avec le serveur seul. **Ce qui n'a pas été testé** : un vrai deuxième ordinateur, un vrai pare-feu `ufw` activé, la règle `DOCKER-USER`.

## 6. Permissions des fichiers et des scripts

| Élément | Droits | Pourquoi / comment |
|---|---|---|
| `deploy.sh`, `outils.sh`, `docker/entrypoint.sh`, `matieres_premieres/*.sh` | **755** (exécutables) | enregistrés ainsi dans Git (`git add --chmod=+x`) ; le workflow échoue s'ils repassent en 644 |
| Fichiers de code, pages, documents | 644 | lisibles, non exécutables |
| **`.env`** | **600** (`chmod 600 .env`) | peut contenir des clés ; ignoré par Git et par l'image Docker ; `deploy.sh` **avertit** si les autres utilisateurs peuvent le lire (Linux et macOS) |
| `.run/` (processus et journal du mode local) | **700** | créé ainsi par `deploy.sh` |
| `matieres_premieres/data/` | droits par défaut de l'utilisateur | téléchargements et fichiers préparés ; dans Docker : volume appartenant à l'utilisateur `carte` |

Le serveur ne s'exécute **jamais en administrateur** : en mode local avec l'utilisateur qui lance `deploy.sh`, en mode Docker avec un utilisateur sans privilèges (uid 10001).

## 7. Le conteneur

Utilisateur non root ; système de fichiers en **lecture seule** (écriture permise seulement dans le volume de données et `/tmp` en mémoire) ; **toutes les capacités Linux retirées** (`cap_drop: ALL`) ; `no-new-privileges` ; port publié sur `127.0.0.1` par défaut ; pas de `.env`, de données ni de l'autre projet dans l'image. Vérifié par le workflow GitHub : `id -u` = 10001, écriture refusée dans `/app`, `docker inspect`.

## 8. Communications avec les API et secrets

- Les appels sortants du serveur (téléchargements, taux de change) sont en **HTTPS** avec vérification des certificats (comportement par défaut de Python), délai maximal de 30 s, en-tête `User-Agent` honnête. Une API en panne n'arrête rien (voir [préparation](../1-preparation/README.md) §4 et [serveur web](../2-serveur-web/README.md) §17).
- **Le navigateur ne contacte que le serveur de la carte** pour les données (`connect-src 'self'`) ; il charge Leaflet depuis le serveur de la carte (avec une empreinte d'intégrité) et seulement le fond de carte depuis Esri. Aucune clé ne passe par lui.
- **Aucune clé d'API n'est nécessaire aujourd'hui.** Si une clé devient nécessaire : dans `.env` (permissions 600), jamais dans le code, la page ou l'image ; elle resterait côté serveur.
- Pas de HTTPS sur le serveur Python lui-même : en dehors d'un réseau de confiance, passer par nginx avec un certificat (niveau 3).
