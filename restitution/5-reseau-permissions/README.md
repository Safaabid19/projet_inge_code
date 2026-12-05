# 5. Réseau, pare-feu et permissions

[Restitution](../README.md) · [État des cases cochées](../avancement/README.md)

Section 5 de la consigne. Le guide à lire pour utiliser ces fonctions est le [guide réseau](guide-reseau.md). Travail du 11 novembre 2026, branche `romane-v2`. Les numéros de paragraphe (§) se suivent d'un dossier à l'autre.

## Étape 5 : réseau, pare-feu et permissions (section 5 de la consigne)

Guide : [guide réseau](guide-reseau.md).

### 36. `deploy.sh` dit qui peut atteindre la carte
- Après chaque démarrage : « accessible depuis cet ordinateur seulement » (défaut) ou, si `HOTE` n'est pas local, un **avertissement** « visible depuis le réseau » avec l'adresse à taper depuis un autre poste (`http://<ip>:8001/`, adresses lues avec `hostname -I`) et un renvoi vers le pare-feu.
- **Droits de `.env`** : avertissement si les autres utilisateurs peuvent le lire (Linux et macOS ; ignoré sous Windows qui n'a pas de droits Unix). Le fichier n'est jamais modifié.
- **`.run/` créé en 700** : le journal du mode local reste privé.

### 37. `pare_feu.sh`
- [matieres_premieres/pare_feu.sh](../../matieres_premieres/pare_feu.sh) : règles `ufw` pour ouvrir le port de la carte à **un réseau précis**. Simulation par défaut ; `--appliquer` et `--retirer` exigent `ufw` et les droits administrateur (code 1 sinon).
- **SSH autorisé avant l'activation** (pour ne pas s'enfermer dehors) ; refus par défaut des connexions entrantes ; `0.0.0.0/0`, réseaux mal formés, ports invalides, injections de commande (`; rm -rf /`, `$(id)`) refusés (code 2).

### 38. Exposition réseau testée pour de vrai
- [tests/test_reseau.py](../../matieres_premieres/tests/test_reseau.py) (15 tests) : le test **se connecte à l'adresse du réseau de la machine**, comme le ferait un autre poste atteignant cette interface. Résultat réel sur cette machine (Windows) : la carte qui écoute sur `127.0.0.1` **ne répond pas** sur l'adresse du réseau ; sur Linux (workflow), elle répond sur `0.0.0.0`. Les tests qui ouvrent un port au réseau sont ignorés sur un poste Windows hors CI (ils feraient apparaître une fenêtre du pare-feu Windows).
- Autres tests : `compose.yaml` et `.env.example` n'ouvrent pas le réseau par défaut ; la simulation de `pare_feu.sh` n'appelle pas `ufw` (un faux `ufw` enregistre ses appels) ; SSH avant l'activation ; jamais d'ouverture à tout le monde ; entrées invalides ; avertissement sur `.env` en 644 et silence en 600 ; `.run` en 700 ; annonces de `deploy.sh`.
- Le workflow vérifie aussi **avec le conteneur** : sans réglage, l'adresse du réseau de la machine ne répond pas ; avec `HOTE=0.0.0.0`, elle répond. Ces deux étapes n'ont pas encore tourné.

### 39. Docker et le pare-feu
- Docker contourne `ufw` pour les ports publiés. `compose.yaml` publie donc sur `127.0.0.1` par défaut (indépendant d'`ufw`), et [guide réseau](guide-reseau.md) §4 documente la règle `DOCKER-USER` pour un réseau précis. **Cette règle n'a pas été testée.**

### 40. Ce qui n'est pas vérifié
- Aucun deuxième ordinateur ni serveur distant : « tester l'accès depuis un autre poste autorisé » n'est vérifié que par la connexion de la machine à sa propre adresse réseau.
- `pare_feu.sh --appliquer` et `--retirer` testés sur un vrai `ufw` le 2026-11-18, dans des conteneurs Linux jetables : port bloqué pour un autre réseau, ouvert pour le réseau autorisé, bloqué après retrait ([test_pare_feu.md](../test_pare_feu.md)). Pas encore sur un serveur Linux complet.
- La règle `DOCKER-USER`.
- Les tests de droits Unix (`.env`, `.run`) ne tournent que sous Linux et macOS (workflow) ; sous Windows ils sont ignorés.
